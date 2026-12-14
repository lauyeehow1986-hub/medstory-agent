from __future__ import annotations

import math
from typing import Any

from mcp_server.schemas.clinical_ir import ClinicalStoryIR


def check_grim_percentage_plausibility(
    reported_pct: float,
    sample_n: int,
    decimals: int = 1,
) -> dict[str, Any]:
    """
    Deterministic GRIM-style percentage plausibility check:
    tests whether any integer numerator k in [0, sample_n] can round to reported_pct
    at the reported decimal precision.
    """
    if sample_n <= 0:
        return {
            "reported_pct": reported_pct,
            "sample_n": sample_n,
            "decimals": decimals,
            "plausible": False,
            "nearest_integer_k": 0,
            "nearest_pct": 0.0,
        }

    scale = 10**decimals
    target_rounded = round(float(reported_pct), decimals)
    raw_k = (float(reported_pct) * sample_n) / 100.0
    candidates = sorted(
        {
            max(0, min(sample_n, math.floor(raw_k))),
            max(0, min(sample_n, math.ceil(raw_k))),
            max(0, min(sample_n, round(raw_k))),
        }
    )

    best_k = candidates[0]
    best_pct = round((100.0 * best_k) / sample_n, decimals)
    best_diff = abs(best_pct - target_rounded)
    plausible = False

    half_ulp = 0.5 / scale + 1e-9
    for k in candidates:
        exact_pct = (100.0 * k) / sample_n
        rounded_pct = round(exact_pct, decimals)
        if abs(rounded_pct - target_rounded) < 1e-9 or abs(exact_pct - target_rounded) <= half_ulp:
            plausible = True
            best_k = k
            best_pct = rounded_pct
            break
        diff = abs(exact_pct - target_rounded)
        if diff < best_diff:
            best_diff = diff
            best_k = k
            best_pct = rounded_pct

    return {
        "reported_pct": reported_pct,
        "sample_n": sample_n,
        "decimals": decimals,
        "plausible": plausible,
        "nearest_integer_k": best_k,
        "nearest_pct": best_pct,
    }


def screen_paper_forensic_integrity(
    clinical_ir: ClinicalStoryIR | dict[str, Any],
    reported_percentages: list[tuple[float, int, int]] | None = None,
) -> dict[str, Any]:
    """
    Screens a ClinicalStoryIR and optional reported percentages for integrity red flags
    (retraction, GRIM percentage impossibility, preclinical-only scope, or paywalled industry funding).
    """
    ir = clinical_ir.model_dump(mode="json") if isinstance(clinical_ir, ClinicalStoryIR) else dict(clinical_ir)
    flags: list[dict[str, str]] = []
    grim_checks: list[dict[str, Any]] = []

    retraction = (ir.get("retraction") or {}).get("status", "unknown")
    if retraction in ("retracted", "expression_of_concern"):
        flags.append(
            {
                "severity": "block",
                "code": "RETRACTION_ALERT",
                "message": f"Primary source status is '{retraction}'. Do not distribute for clinical education.",
            }
        )
    elif retraction == "corrected":
        flags.append(
            {
                "severity": "caution",
                "code": "CORRECTED_PAPER",
                "message": "Primary paper has a published correction; confirm outcome figures against erratum.",
            }
        )

    for pct, n, dec in reported_percentages or []:
        g = check_grim_percentage_plausibility(pct, n, decimals=dec)
        grim_checks.append(g)
        if not g["plausible"]:
            flags.append(
                {
                    "severity": "block",
                    "code": "GRIM_PERCENTAGE_MISMATCH",
                    "message": (
                        f"Reported {pct:.{dec}f}% is mathematically impossible for integer sample N={n} "
                        f"(nearest valid integer k={g['nearest_integer_k']} -> {g['nearest_pct']}%)."
                    ),
                }
            )

    sample_n = int(ir.get("sample_size_total") or 0)
    study_design = str(ir.get("study_design") or "")
    if sample_n == 0 or study_design == "preclinical_animal_or_cell":
        flags.append(
            {
                "severity": "caution",
                "code": "PRECLINICAL_NO_HUMAN_DATA",
                "message": "Preclinical animal/cell evidence only (0 human patients); headline claims require caution.",
            }
        )

    funding = ir.get("funding_and_coi") or {}
    if ir.get("evidence_completeness") == "abstract_only" and bool(funding.get("industry_sponsored_flag")):
        flags.append(
            {
                "severity": "caution",
                "code": "PAYWALLED_INDUSTRY_SPONSORED",
                "message": "Abstract-only summary from an industry-funded study; full harms tables were unavailable.",
            }
        )

    if any(f["severity"] == "block" for f in flags):
        tier = "block"
    elif flags:
        tier = "caution"
    else:
        tier = "pass"

    return {
        "integrity_tier": tier,
        "safe_to_publish": tier != "block",
        "flags": flags,
        "grim_checks": grim_checks,
    }
