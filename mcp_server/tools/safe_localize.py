from __future__ import annotations

import re

from mcp_server.schemas.storyboard import (
    ActionPolarity,
    BackTranslationAudit,
    BackTranslationViolation,
    PatientStoryboardJSON,
)

NUMBER_TOKEN_RE = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?")

STOP_AVOID_RE = re.compile(
    r"\b(?:stop\s+taking|do\s+not\s+take|don't\s+take|never\s+take|avoid|temporarily\s+stop|pause\s+taking|hold\s+(?:the\s+|your\s+)?(?:kidney\s+|blood\s+|heart\s+)?(?:medicine|medication|pill|drug))\b",
    re.IGNORECASE,
)
CONTINUE_START_RE = re.compile(
    r"\b(?:keep\s+taking|continue\s+taking|keep\s+the\s+medication|take\s+this\s+medicine|start\s+taking|stay\s+on)\b",
    re.IGNORECASE,
)
URGENT_CARE_RE = re.compile(
    r"\b(?:emergency|call\s+911|call\s+995|call\s+999|seek\s+immediate|go\s+to\s+the\s+hospital|urgent\s+care)\b",
    re.IGNORECASE,
)

RTL_LOCALES = {"ar", "he", "fa", "ur", "ps", "sd", "yi"}


def infer_text_direction(locale: str) -> str:
    primary = locale.strip().lower().split("-")[0]
    return "rtl" if primary in RTL_LOCALES else "ltr"


def detect_instruction_polarity(text: str) -> ActionPolarity | None:
    """Classifies clinical action polarity deterministically to catch STOP <-> CONTINUE reversals."""
    has_stop = bool(STOP_AVOID_RE.search(text))
    has_continue = bool(CONTINUE_START_RE.search(text))
    has_urgent = bool(URGENT_CARE_RE.search(text))

    if has_stop and not has_continue:
        return "STOP_OR_AVOID"
    if has_continue and not has_stop:
        return "CONTINUE_OR_START"
    if has_urgent:
        return "SEEK_URGENT_CARE"
    return None


def _extract_numeric_multiset(storyboard: PatientStoryboardJSON) -> list[str]:
    chunks: list[str] = [storyboard.title_plain, storyboard.title_easy_read]
    chunks.extend(storyboard.key_takeaways)
    for act in storyboard.acts:
        chunks.extend(act.plain_paragraphs)
        chunks.extend(act.easy_read_bullets)
        for beat in act.beats:
            chunks.append(beat.spatial_label)
            chunks.append(beat.spoken_line)
    for item in storyboard.patient_actions:
        chunks.append(item.plain_text)
        chunks.append(item.easy_read_text)
    nums: list[str] = []
    for c in chunks:
        for m in NUMBER_TOKEN_RE.findall(c):
            normalized = m.rstrip("0").rstrip(".") if "." in m else m
            nums.append(normalized)
    return sorted(nums)


def verify_backtranslation_safety(
    source_en: PatientStoryboardJSON,
    backtranslated_en: PatientStoryboardJSON,
    locale: str,
) -> BackTranslationAudit:
    """
    Clinical Back-Translation Safety Gate (WHO / ISPOR inspired, Khoong et al. JAMA Intern Med 2019).
    Blocks any localized story where:
      1. Any clinical number (risk frequency, dosage, mmol/L, mg/dL, follow-up window) is altered or dropped.
      2. Any patient action flips clinical polarity (e.g., 'Stop/Hold medicine' -> 'Keep taking medicine').
      3. An 'emergency room' instruction degrades into nonsense (e.g., 'education department').
    """
    violations: list[BackTranslationViolation] = []

    src_nums = _extract_numeric_multiset(source_en)
    bt_nums = _extract_numeric_multiset(backtranslated_en)
    numeric_ok = src_nums == bt_nums
    if not numeric_ok:
        violations.append(
            BackTranslationViolation(
                code="NUMERIC_PARITY_MISMATCH",
                severity="critical",
                field_path="storyboard.*",
                message=(
                    f"Numeric checksum mismatch after back-translation for '{locale}'. "
                    f"Source numbers={src_nums} vs Back-translated={bt_nums}."
                ),
            )
        )

    polarity_ok = True
    bt_actions = {a.action_id: a for a in backtranslated_en.patient_actions}
    for src_act in source_en.patient_actions:
        bt_act = bt_actions.get(src_act.action_id)
        if bt_act is None:
            polarity_ok = False
            violations.append(
                BackTranslationViolation(
                    code="MISSING_PATIENT_ACTION",
                    severity="critical",
                    field_path=f"patient_actions[{src_act.action_id}]",
                    message=f"Patient action '{src_act.action_id}' disappeared in back-translation.",
                    source_excerpt=src_act.plain_text,
                )
            )
            continue

        for track_name, src_txt, bt_txt in [
            ("plain_text", src_act.plain_text, bt_act.plain_text),
            ("easy_read_text", src_act.easy_read_text, bt_act.easy_read_text),
        ]:
            detected_bt = detect_instruction_polarity(bt_txt)
            if src_act.polarity == "STOP_OR_AVOID" and detected_bt == "CONTINUE_OR_START":
                polarity_ok = False
                violations.append(
                    BackTranslationViolation(
                        code="LIFE_THREATENING_POLARITY_FLIP",
                        severity="critical",
                        field_path=f"patient_actions[{src_act.action_id}].{track_name}",
                        message=(
                            "CRITICAL: STOP/AVOID clinical instruction flipped to CONTINUE/TAKE in back-translation."
                        ),
                        source_excerpt=src_txt,
                        backtranslated_excerpt=bt_txt,
                    )
                )
            elif src_act.polarity == "CONTINUE_OR_START" and detected_bt == "STOP_OR_AVOID":
                polarity_ok = False
                violations.append(
                    BackTranslationViolation(
                        code="LIFE_THREATENING_POLARITY_FLIP",
                        severity="critical",
                        field_path=f"patient_actions[{src_act.action_id}].{track_name}",
                        message=(
                            "CRITICAL: CONTINUE/START clinical instruction flipped to STOP/AVOID in back-translation."
                        ),
                        source_excerpt=src_txt,
                        backtranslated_excerpt=bt_txt,
                    )
                )

            if "education department" in bt_txt.lower():
                polarity_ok = False
                violations.append(
                    BackTranslationViolation(
                        code="ABBREVIATION_MISTRANSLATION",
                        severity="critical",
                        field_path=f"patient_actions[{src_act.action_id}].{track_name}",
                        message="Back-translation contains 'education department' (likely mistranslated 'ED').",
                        source_excerpt=src_txt,
                        backtranslated_excerpt=bt_txt,
                    )
                )

    passed = len([v for v in violations if v.severity == "critical"]) == 0
    return BackTranslationAudit(
        locale=locale,
        passed=passed,
        human_review_required=not passed,
        numeric_parity_ok=numeric_ok,
        polarity_invariance_ok=polarity_ok,
        violations=violations,
    )


def hydrate_ontology_tokens(text: str, token_map: dict[str, str]) -> str:
    """Deterministically replaces [[TERM:...]] lock tokens with verified target-language terms."""
    out = text
    for token, localized_term in token_map.items():
        out = out.replace(token, localized_term)
    return out
