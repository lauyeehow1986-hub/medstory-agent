from __future__ import annotations

# Standardized clinical pictogram SVGs following USP / FIP visual grammar:
#   - Circle with diagonal slash = DO NOT / WARNING
#   - Equilateral triangle = PRECAUTION / WATCH FOR
#   - Rounded rectangle = GENERAL ACTION / HOW TO TAKE
# High-contrast, clean geometry (zero decorative clutter per Houts et al. 2006 & PMC10194347).

CLINICAL_PICTOGRAMS: dict[str, dict[str, str]] = {
    "take_daily": {
        "category": "instruction",
        "label": "Take medicine as scheduled",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<rect x="4" y="4" width="56" height="56" rx="10" fill="var(--ms-surface)" stroke="var(--ms-accent)" stroke-width="3.5"/>'
            '<rect x="18" y="24" width="28" height="16" rx="8" fill="var(--ms-accent)" stroke="var(--ms-stroke-strong)" stroke-width="2"/>'
            '<line x1="32" y1="24" x2="32" y2="40" stroke="var(--ms-surface)" stroke-width="2.5"/>'
            '<circle cx="48" cy="16" r="5" fill="var(--ms-prevented)"/>'
            '</svg>'
        ),
    },
    "take_with_water": {
        "category": "instruction",
        "label": "Drink a full glass of water",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<rect x="4" y="4" width="56" height="56" rx="10" fill="var(--ms-surface)" stroke="var(--ms-accent)" stroke-width="3.5"/>'
            '<polygon points="20,16 44,16 40,50 24,50" fill="none" stroke="var(--ms-stroke-strong)" stroke-width="3"/>'
            '<polygon points="22,30 42,30 40,48 24,48" fill="var(--ms-accent)" opacity="0.75"/>'
            '</svg>'
        ),
    },
    "take_before_food": {
        "category": "instruction",
        "label": "Take 1 hour before food",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<rect x="4" y="4" width="56" height="56" rx="10" fill="var(--ms-surface)" stroke="var(--ms-accent)" stroke-width="3.5"/>'
            '<circle cx="24" cy="32" r="12" fill="none" stroke="var(--ms-stroke-strong)" stroke-width="3"/>'
            '<line x1="24" y1="32" x2="24" y2="24" stroke="var(--ms-stroke-strong)" stroke-width="2.5"/>'
            '<line x1="24" y1="32" x2="30" y2="32" stroke="var(--ms-stroke-strong)" stroke-width="2.5"/>'
            '<circle cx="46" cy="32" r="8" fill="none" stroke="var(--ms-accent)" stroke-width="3"/>'
            '</svg>'
        ),
    },
    "talk_to_doctor": {
        "category": "instruction",
        "label": "Talk with your doctor or pharmacist",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<rect x="4" y="4" width="56" height="56" rx="10" fill="var(--ms-surface)" stroke="var(--ms-accent)" stroke-width="3.5"/>'
            '<circle cx="24" cy="24" r="7" fill="var(--ms-accent)"/>'
            '<path d="M13,48 C13,38 35,38 35,48" fill="var(--ms-accent)"/>'
            '<rect x="36" y="16" width="16" height="14" rx="4" fill="var(--ms-prevented)"/>'
            '<line x1="44" y1="19" x2="44" y2="27" stroke="#ffffff" stroke-width="2.5"/>'
            '<line x1="40" y1="23" x2="48" y2="23" stroke="#ffffff" stroke-width="2.5"/>'
            '</svg>'
        ),
    },
    "watch_dehydration": {
        "category": "precaution",
        "label": "Precaution: watch for dehydration or dizziness",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<polygon points="32,6 60,56 4,56" fill="var(--ms-surface)" stroke="var(--ms-adverse)" stroke-width="4"/>'
            '<path d="M32,21 C26,31 24,36 24,41 C24,46 27.5,49 32,49 C36.5,49 40,46 40,41 C40,36 38,31 32,21 Z" fill="var(--ms-adverse)"/>'
            '</svg>'
        ),
    },
    "side_effect_caution": {
        "category": "precaution",
        "label": "Precaution: watch for side effects",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<polygon points="32,6 60,56 4,56" fill="var(--ms-surface)" stroke="var(--ms-adverse)" stroke-width="4"/>'
            '<line x1="32" y1="24" x2="32" y2="40" stroke="var(--ms-stroke-strong)" stroke-width="4.5" stroke-linecap="round"/>'
            '<circle cx="32" cy="48" r="3" fill="var(--ms-stroke-strong)"/>'
            '</svg>'
        ),
    },
    "check_blood_sugar": {
        "category": "precaution",
        "label": "Precaution: check blood sugar or lab levels",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<polygon points="32,6 60,56 4,56" fill="var(--ms-surface)" stroke="var(--ms-adverse)" stroke-width="4"/>'
            '<rect x="24" y="28" width="16" height="20" rx="3" fill="var(--ms-accent)"/>'
            '<rect x="27" y="31" width="10" height="7" fill="var(--ms-surface)"/>'
            '</svg>'
        ),
    },
    "do_not_stop_abruptly": {
        "category": "do_not",
        "label": "Do not stop medicine suddenly without medical advice",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<circle cx="32" cy="32" r="26" fill="var(--ms-surface)" stroke="var(--ms-still-occurs)" stroke-width="4.5"/>'
            '<rect x="20" y="26" width="24" height="12" rx="6" fill="var(--ms-stroke-strong)"/>'
            '<line x1="14" y1="14" x2="50" y2="50" stroke="var(--ms-still-occurs)" stroke-width="5"/>'
            '</svg>'
        ),
    },
    "do_not_drive": {
        "category": "do_not",
        "label": "Do not drive if drowsy or dizzy",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<circle cx="32" cy="32" r="26" fill="var(--ms-surface)" stroke="var(--ms-still-occurs)" stroke-width="4.5"/>'
            '<rect x="18" y="30" width="28" height="11" rx="3" fill="var(--ms-stroke-strong)"/>'
            '<circle cx="24" cy="43" r="3.5" fill="var(--ms-stroke-strong)"/>'
            '<circle cx="40" cy="43" r="3.5" fill="var(--ms-stroke-strong)"/>'
            '<line x1="14" y1="14" x2="50" y2="50" stroke="var(--ms-still-occurs)" stroke-width="5"/>'
            '</svg>'
        ),
    },
    "seek_urgent_care": {
        "category": "urgent",
        "label": "Get urgent medical help right away",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<rect x="4" y="4" width="56" height="56" rx="10" fill="var(--ms-still-occurs)" stroke="var(--ms-stroke-strong)" stroke-width="3"/>'
            '<line x1="32" y1="16" x2="32" y2="48" stroke="#ffffff" stroke-width="8" stroke-linecap="round"/>'
            '<line x1="16" y1="32" x2="48" y2="32" stroke="#ffffff" stroke-width="8" stroke-linecap="round"/>'
            '</svg>'
        ),
    },
    "general_instruction": {
        "category": "instruction",
        "label": "Key health step",
        "svg": (
            '<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
            '<rect x="4" y="4" width="56" height="56" rx="10" fill="var(--ms-surface)" stroke="var(--ms-accent)" stroke-width="3.5"/>'
            '<polyline points="18,33 28,43 46,21" fill="none" stroke="var(--ms-prevented)" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '</svg>'
        ),
    },
}


def get_pictogram_catalog() -> dict[str, dict[str, str]]:
    """Returns the full catalog of standardized USP-grammar clinical SVG pictograms."""
    return CLINICAL_PICTOGRAMS


def get_pictogram_svg(pictogram_id: str | None) -> str:
    key = (pictogram_id or "general_instruction").strip().lower()
    entry = CLINICAL_PICTOGRAMS.get(key) or CLINICAL_PICTOGRAMS["general_instruction"]
    return entry["svg"]
