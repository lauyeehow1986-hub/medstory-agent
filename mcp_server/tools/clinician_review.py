from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from mcp_server.schemas.clinical_ir import ClinicalStoryIR, ClinicianSignOff
from mcp_server.schemas.storyboard import LocalizedStoryboardBundle
from mcp_server.tools.forensic_bridge import screen_paper_forensic_integrity

REQUIRED_CHECKLIST_KEYS: tuple[str, ...] = (
    "absolute_risk_numbers_verified",
    "harms_and_exclusions_verified",
    "grade_certainty_verified",
    "backtranslation_safety_verified",
    "patient_actions_safe",
)


def _as_ir_dict(clinical_ir: ClinicalStoryIR | dict[str, Any]) -> dict[str, Any]:
    if isinstance(clinical_ir, ClinicalStoryIR):
        return clinical_ir.model_dump(mode="json")
    return dict(clinical_ir)


def _as_bundles_map(
    bundles: list[LocalizedStoryboardBundle] | dict[str, Any] | list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if isinstance(bundles, dict):
        for loc, b in bundles.items():
            out[str(loc)] = b.model_dump(mode="json") if hasattr(b, "model_dump") else dict(b)
    else:
        for b in bundles:
            bd = b.model_dump(mode="json") if hasattr(b, "model_dump") else dict(b)
            out[str(bd.get("locale", ""))] = bd
    return out


def compute_clinical_content_sha256(
    clinical_ir: ClinicalStoryIR | dict[str, Any],
    bundles: list[LocalizedStoryboardBundle] | dict[str, Any] | list[dict[str, Any]],
) -> str:
    """Computes a deterministic SHA-256 fingerprint over clinical facts, outcomes, acts, and PanelBeats."""
    ir = _as_ir_dict(clinical_ir)
    bmap = _as_bundles_map(bundles)

    ir_digest_part = {
        "source_url": ir.get("source_url"),
        "pmid": ir.get("pmid"),
        "doi": ir.get("doi"),
        "study_design": ir.get("study_design"),
        "evidence_completeness": ir.get("evidence_completeness"),
        "sample_size_total": ir.get("sample_size_total"),
        "followup_window": ir.get("followup_window"),
        "primary_outcome": ir.get("primary_outcome"),
        "continuous_outcomes": ir.get("continuous_outcomes", []),
        "secondary_outcomes": ir.get("secondary_outcomes", []),
        "key_harms": ir.get("key_harms", []),
        "grade_certainty": ir.get("grade_certainty"),
        "retraction": ir.get("retraction"),
        "news_hype_delta": ir.get("news_hype_delta"),
        "medical_disclaimer": ir.get("medical_disclaimer"),
    }

    bundles_digest_part: dict[str, Any] = {}
    for loc in sorted(bmap):
        sb = bmap[loc].get("storyboard", {}) or {}
        acts_part = []
        for a in sb.get("acts", []) or []:
            beats_part = [
                {
                    "beat_id": bt.get("beat_id"),
                    "spatial_label": bt.get("spatial_label"),
                    "spoken_line": bt.get("spoken_line"),
                }
                for bt in (a.get("beats") or [])
            ]
            acts_part.append(
                {
                    "act_key": a.get("act_key"),
                    "plain_paragraphs": a.get("plain_paragraphs", []),
                    "easy_read_bullets": a.get("easy_read_bullets", []),
                    "beats": beats_part,
                }
            )
        actions_part = [
            {
                "action_id": act_item.get("action_id"),
                "polarity": act_item.get("polarity"),
                "plain_text": act_item.get("plain_text"),
                "easy_read_text": act_item.get("easy_read_text"),
            }
            for act_item in (sb.get("patient_actions") or [])
        ]
        bundles_digest_part[loc] = {
            "title_plain": sb.get("title_plain"),
            "title_easy_read": sb.get("title_easy_read"),
            "key_takeaways": sb.get("key_takeaways", []),
            "acts": acts_part,
            "patient_actions": actions_part,
            "doctor_questions": sb.get("doctor_questions", []),
        }

    canonical = json.dumps(
        {"clinical_ir": ir_digest_part, "bundles": bundles_digest_part},
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_clinician_signoff(
    clinical_ir: ClinicalStoryIR | dict[str, Any],
    bundles: list[LocalizedStoryboardBundle] | dict[str, Any] | list[dict[str, Any]],
) -> dict[str, Any]:
    """Verifies review_status against deterministic content_sha256 and required safety checklist."""
    ir = _as_ir_dict(clinical_ir)
    declared_status = str(ir.get("review_status") or "ai_draft")
    signoff = ir.get("clinician_signoff")
    expected_sha256 = compute_clinical_content_sha256(ir, bundles)

    if declared_status == "ai_draft" and not signoff:
        return {
            "declared_review_status": declared_status,
            "effective_review_status": "ai_draft",
            "signoff_present": False,
            "integrity_valid": True,
            "tampered": False,
            "content_sha256": expected_sha256,
            "signed_sha256": None,
            "reviewer_summary": None,
            "reason": "Unreviewed AI draft (expected initial state).",
        }

    if not isinstance(signoff, dict):
        return {
            "declared_review_status": declared_status,
            "effective_review_status": "ai_draft",
            "signoff_present": False,
            "integrity_valid": False,
            "tampered": True,
            "content_sha256": expected_sha256,
            "signed_sha256": None,
            "reviewer_summary": None,
            "reason": f"Declared review_status '{declared_status}' lacks a ClinicianSignOff attestation; downgraded to ai_draft.",
        }

    signed_sha256 = str(signoff.get("content_sha256") or "")
    approved_status = str(signoff.get("approved_status") or "clinician_reviewed")
    reviewer_summary = {
        "reviewer_name": signoff.get("reviewer_name", ""),
        "credentials": signoff.get("credentials", ""),
        "institution": signoff.get("institution", ""),
        "reviewed_at_utc": signoff.get("reviewed_at_utc", ""),
        "approved_status": approved_status,
    }

    if signed_sha256 != expected_sha256:
        return {
            "declared_review_status": declared_status,
            "effective_review_status": "ai_draft",
            "signoff_present": True,
            "integrity_valid": False,
            "tampered": True,
            "content_sha256": expected_sha256,
            "signed_sha256": signed_sha256,
            "reviewer_summary": reviewer_summary,
            "reason": "Content modified after clinician sign-off (SHA-256 mismatch); downgraded to ai_draft.",
        }

    checklist = signoff.get("checklist_items") or {}
    if approved_status == "approved_for_patient_use":
        missing_checks = [k for k in REQUIRED_CHECKLIST_KEYS if checklist.get(k) is not True]
        if missing_checks:
            return {
                "declared_review_status": declared_status,
                "effective_review_status": "ai_draft",
                "signoff_present": True,
                "integrity_valid": False,
                "tampered": True,
                "content_sha256": expected_sha256,
                "signed_sha256": signed_sha256,
                "reviewer_summary": reviewer_summary,
                "reason": f"approved_for_patient_use missing checklist confirmations: {missing_checks}; downgraded to ai_draft.",
            }

    return {
        "declared_review_status": declared_status,
        "effective_review_status": approved_status,
        "signoff_present": True,
        "integrity_valid": True,
        "tampered": False,
        "content_sha256": expected_sha256,
        "signed_sha256": signed_sha256,
        "reviewer_summary": reviewer_summary,
        "reason": "Clinician sign-off SHA-256 verified.",
    }


def inspect_bundle_for_review(bundle_dir: str) -> dict[str, Any]:
    """Produces a concise 1-page clinician verification dossier from a compiled MedStory bundle."""
    out = Path(bundle_dir)
    data_path = out / "story-data.json"
    if not data_path.exists():
        raise FileNotFoundError(f"Missing story-data.json in {bundle_dir}")

    payload = json.loads(data_path.read_text(encoding="utf-8"))
    ir = payload["clinical_ir"]
    bundles = payload["bundles"]
    po = ir["primary_outcome"]
    arr = po["icon_array_100"]
    governance = verify_clinician_signoff(ir, bundles)
    forensic_prescreen = screen_paper_forensic_integrity(ir)

    locale_audits = {
        loc: {
            "passed": bool((b.get("audit") or {}).get("passed")),
            "numeric_parity_ok": bool((b.get("audit") or {}).get("numeric_parity_ok")),
            "polarity_invariance_ok": bool((b.get("audit") or {}).get("polarity_invariance_ok")),
            "beat_count": sum(len(a.get("beats") or []) for a in (b.get("storyboard") or {}).get("acts", [])),
        }
        for loc, b in bundles.items()
    }

    return {
        "bundle_dir": str(out.resolve()),
        "title": ir.get("title"),
        "source_url": ir.get("source_url"),
        "pmid": ir.get("pmid"),
        "doi": ir.get("doi"),
        "study_design": ir.get("study_design"),
        "evidence_completeness": ir.get("evidence_completeness"),
        "sample_size_total": ir.get("sample_size_total"),
        "followup_window": ir.get("followup_window"),
        "absolute_risk_summary": {
            "outcome_name": po.get("outcome_name"),
            "control_per_100": arr.get("control_events_per_denom"),
            "treatment_per_100": arr.get("treatment_events_per_denom"),
            "events_prevented_per_100": arr.get("events_prevented_per_denom"),
            "nnt_or_nnh": po.get("nnt_or_nnh"),
        },
        "continuous_outcomes": [
            {
                "metric_name": c.get("metric_name"),
                "mean_difference": c.get("mean_difference"),
                "mcid_threshold": c.get("mcid_threshold"),
                "exceeds_mcid": c.get("exceeds_mcid"),
            }
            for c in ir.get("continuous_outcomes", [])
        ],
        "key_harms": ir.get("key_harms", []),
        "grade_certainty": ir.get("grade_certainty"),
        "retraction_status": (ir.get("retraction") or {}).get("status"),
        "funding_summary": (ir.get("funding_and_coi") or {}).get("plain_funding_summary"),
        "news_hype_delta": ir.get("news_hype_delta"),
        "locale_audits": locale_audits,
        "forensic_prescreen": forensic_prescreen,
        "governance": governance,
    }


def sign_bundle(
    bundle_dir: str,
    reviewer_name: str,
    credentials: str,
    institution: str = "",
    status: Literal["clinician_reviewed", "approved_for_patient_use"] = "clinician_reviewed",
    notes: str = "",
    checklist_items: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Attaches a SHA-256 tamper-evident ClinicianSignOff to a bundle and recompiles HTML/handouts."""
    from mcp_server.tools.compiler import compile_medstory_bundle

    out = Path(bundle_dir)
    data_path = out / "story-data.json"
    if not data_path.exists():
        raise FileNotFoundError(f"Missing story-data.json in {bundle_dir}")

    payload = json.loads(data_path.read_text(encoding="utf-8"))
    ir = ClinicalStoryIR.model_validate(payload["clinical_ir"])
    bundles = [LocalizedStoryboardBundle.model_validate(b) for b in payload["bundles"].values()]
    for b in bundles:
        if not b.audit.passed:
            raise ValueError(f"Cannot sign bundle: locale '{b.locale}' failed safety audit.")

    checklist = {k: True for k in REQUIRED_CHECKLIST_KEYS}
    if checklist_items:
        checklist.update(checklist_items)

    digest = compute_clinical_content_sha256(ir, bundles)
    signoff = ClinicianSignOff(
        reviewer_name=reviewer_name.strip(),
        credentials=credentials.strip(),
        institution=institution.strip(),
        reviewed_at_utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        approved_status=status,
        checklist_items=checklist,
        content_sha256=digest,
        notes=notes.strip(),
    )
    ir = ir.model_copy(update={"review_status": status, "clinician_signoff": signoff})

    compile_medstory_bundle(
        clinical_ir=ir,
        localized_bundles=bundles,
        output_dir=str(out),
        audio_manifests=payload.get("audio_manifests") or None,
        offline_mode=bool(payload.get("offline_mode", True)),
        public_story_url=payload.get("public_story_url"),
        video_files=payload.get("video_files") or None,
        video_vtt_files=payload.get("video_vtt_files") or None,
    )
    return verify_clinician_signoff(ir, bundles)


def cli_main() -> None:
    parser = argparse.ArgumentParser(description="MedStory Clinician Governance & Tamper-Evident Sign-Off CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Print 1-page clinician verification summary for a bundle")
    p_inspect.add_argument("bundle_dir", help="Path to compiled MedStory bundle directory")
    p_inspect.add_argument("--json", action="store_true", help="Emit JSON output")

    p_verify = sub.add_parser("verify", help="Verify ClinicianSignOff SHA-256 integrity of a bundle")
    p_verify.add_argument("bundle_dir", help="Path to compiled MedStory bundle directory")
    p_verify.add_argument("--json", action="store_true", help="Emit JSON output")

    p_sign = sub.add_parser("sign", help="Sign off a verified bundle as clinician_reviewed or approved_for_patient_use")
    p_sign.add_argument("bundle_dir", help="Path to compiled MedStory bundle directory")
    p_sign.add_argument("--reviewer", required=True, help="Clinician full name")
    p_sign.add_argument("--credentials", required=True, help="Professional credentials (e.g. 'MBBS, MRCP')")
    p_sign.add_argument("--institution", default="", help="Clinic or hospital name")
    p_sign.add_argument(
        "--status",
        choices=["clinician_reviewed", "approved_for_patient_use"],
        default="clinician_reviewed",
        help="Target review status",
    )
    p_sign.add_argument("--notes", default="", help="Optional review notes")

    args = parser.parse_args()

    if args.command == "inspect":
        dossier = inspect_bundle_for_review(args.bundle_dir)
        if args.json:
            print(json.dumps(dossier, ensure_ascii=False, indent=2))
        else:
            gov = dossier["governance"]
            ar = dossier["absolute_risk_summary"]
            print("=== MedStory Clinician Review Dossier ===")
            print(f"Title: {dossier['title']}")
            print(f"Source: {dossier['source_url']} (PMID={dossier['pmid']}, DOI={dossier['doi']})")
            print(
                f"Design: {dossier['study_design']} | Access: {dossier['evidence_completeness']} | "
                f"N={dossier['sample_size_total']} | Follow-up: {dossier['followup_window']}"
            )
            print(
                f"Outcome ({ar['outcome_name']}): ctrl={ar['control_per_100']}/100, "
                f"tx={ar['treatment_per_100']}/100, prevented={ar['events_prevented_per_100']}/100, "
                f"NNT={ar['nnt_or_nnh']}"
            )
            print(f"GRADE: {dossier['grade_certainty']} | Retraction: {dossier['retraction_status']}")
            print(f"Harms: {dossier['key_harms']}")
            print(f"Funding: {dossier['funding_summary']}")
            print(f"Locales: {list(dossier['locale_audits'].keys())}")
            fp = dossier["forensic_prescreen"]
            print(f"Forensic Pre-Screen: tier={fp['integrity_tier']} | flags={len(fp['flags'])}")
            print(
                f"Governance: status={gov['effective_review_status']} | "
                f"integrity_valid={gov['integrity_valid']} | sha256={gov['content_sha256'][:12]}"
            )
        sys.exit(0)

    if args.command == "verify":
        data = json.loads((Path(args.bundle_dir) / "story-data.json").read_text(encoding="utf-8"))
        gov = verify_clinician_signoff(data["clinical_ir"], data["bundles"])
        if args.json:
            print(json.dumps(gov, ensure_ascii=False, indent=2))
        else:
            print(
                f"Review status: {gov['effective_review_status']} | "
                f"integrity_valid={gov['integrity_valid']} | tampered={gov['tampered']} | "
                f"sha256={gov['content_sha256'][:12]} ({gov['reason']})"
            )
        sys.exit(0 if gov["integrity_valid"] else 1)

    if args.command == "sign":
        gov = sign_bundle(
            bundle_dir=args.bundle_dir,
            reviewer_name=args.reviewer,
            credentials=args.credentials,
            institution=args.institution,
            status=args.status,
            notes=args.notes,
        )
        print(json.dumps(gov, ensure_ascii=False, indent=2))
        sys.exit(0 if gov["integrity_valid"] else 1)


if __name__ == "__main__":
    cli_main()
