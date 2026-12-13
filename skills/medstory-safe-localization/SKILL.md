---
name: medstory-safe-localization
description: Safely localizes patient medical stories into non-English languages (including CJK and RTL scripts) using simplify-before-translate rules, SNOMED CT/ICD-11 ontology locking, unit localization, and a mandatory Back-Translation Polarity Safety Gate.
license: Apache-2.0
---

# Concept-First Safe Clinical Localization

1. **Simplify Before Translating:** Verify zero banned idioms remain in `source_en` via `audit_readability_and_easy_read`.
2. **Ontology Lock:** Preserve `[[TERM:...]]` tokens during translation, then hydrate with verified SNOMED CT / ICD-11 / MedlinePlus terms.
3. **Script, 6-Locale UI Chrome, RTL Storyboards & Units:** Set BCP 47 `locale` (`en`, `zh-Hans`, `ms`, `ar`, `ta`, `es`), set `direction="rtl"` for Arabic/Urdu/Hebrew/Persian (`ar`, `ur`, `he`, `fa`) including mirrored RTL mechanism SVG diagrams (`build_mechanism_diagram(..., role_badges=..., direction="rtl")`), wrap numbers and clinical units inside `<bdi>` in RTL storyboards so digits stay strictly LTR, highlight Arabic storyboard captions at **clause level** (never word-splitting across cursive ligatures), populate `localized_ir` so every visible card, ARIA attribute, and per-locale `handout_{locale}.html` renders cleanly in the target script with `translate="no"` on numeric pills, and set `preferred_unit_system="si"` (`mmol/L`, `µmol/L`) for Singapore, UK, Canada, Australia, EU, and Asia (`"us"` for US readers).
4. **Blind Back-Translation Safety Gate (Acts + `PanelBeat`s):** Translate the localized storyboard (including every `PanelBeat.spatial_label` and `PanelBeat.spoken_line`) back to English in a clean pass without looking at the original English, then call `verify_backtranslation_safety(...)`. Any polarity flip (`STOP` <-> `CONTINUE`) or numeric mismatch in acts or `PanelBeat`s blocks publishing.

See [fatal_mistranslations.md](references/fatal_mistranslations.md) for real hospital error case studies.
