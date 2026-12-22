---
name: medstory-central-illustration
description: Design, validate, and quantitatively verify publication-grade clinical Central Illustrations and Graphical Abstracts using Fuster-Mann 5 Rules, journal specs, EQUATOR checklists with epistemic evidence tagging, text-free Nano Banana 3 prompts, and numbers-before-pictures visual-finish verification.
---

# MedStory Central Illustration Skill (v2)

## Mandatory Workflow
1. **EQUATOR + Epistemic Claim Extraction**:
   - Extract structured claims into `references/equator-checklists-schema.json` and validate via `validate_clinical_claims`.
   - Tag every claim with its epistemic tier: `measured_stat` (verbatim manuscript statistic/CI), `seen_figure` (read from an original chart), `inferred_synthesis` (conceptual summary), or `unknown` (missing comparator/uncertainty).
2. **Fuster–Mann 5 Rules & Journal Preset Gate**:
   - Call `check_journal_central_illustration_spec` before laying out any canvas.
   - Enforce 1 primary message, 1–3 visual zones, ≤ 45 total overlay words, and a 5-second comprehension test.
   - Block graphical abstract generation for journals that reject them (e.g., *Nature Scientific Reports*).
3. **Wireframe Animatic First (Zero-Cost Validation)**:
   - Before generating paid raster assets, call `generate_wireframe_animatic_and_teardown` to verify visual pacing and export a plain-text `clinical_teardown.md` for clinician review.
4. **Nano Banana 3 Interactive-Ready Prompts & Strict Primary-Data Ban**:
   - Call `build_nanobanana3_prompt_pack` to generate strictly **text-free** conceptual schematic base plates (`text-to-image`) and camera-locked state edits (`image+text-to-image`) using Okabe-Ito colorblind-safe colors.
   - NEVER generate or alter micrographs, histology, radiographs, CT/MRI/echo frames, blots, or raw spectra.
5. **Numbers-Before-Pictures Visual-Finish Gate (`verify_visual_finish`)**:
   - Run `verify_visual_finish` on every generated Nano Banana 3 PNG before wiring it into the web app. Confirm minimum resolution, clean whitespace ratio, Okabe-Ito palette alignment, clutter ceiling, and zero garbled AI text leakage.

## References
- `references/journal-specs-and-ai-policy.md`
- `references/equator-checklists-schema.json`
