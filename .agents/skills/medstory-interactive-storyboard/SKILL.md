---
name: medstory-interactive-storyboard
description: Convert text-free Nano Banana 3 Central Illustrations into wireframe timing animatics, peer-review teardowns, WCAG 2.2 AA tri-modal interactive storyboards (hover/tap/keyboard + GSAP/Rive), and 3 active-recall clinical minigames via SAM 2 segmentation and VTracer SVG cutouts.
---

# MedStory Interactive Storyboard & Minigame Skill (v2)

## 5-Stage Production Pipeline
1. **Stage 0 — Zero-Cost Wireframe Animatic & Markdown Teardown (`generate_wireframe_animatic_and_teardown`)**:
   - Build and time-check the SVG wireframe animatic from `storyboard.json` first (overview hold ≥ 5.0s, beat holds scaled to word count at ~150 WPM).
   - Export a deterministic single-source `clinical_teardown.md` alongside the interactive web surface for peer reviewers.
2. **Stage 1 — Interactive-Ready Nano Banana 3 Plates + `verify_visual_finish`**:
   - Generate text-free base plate + 2–4 camera-locked state frames, then verify whitespace, palette fidelity, and zero text leakage before frontend integration.
3. **Stage 2 — Object Segmentation & Optional Vectorization**:
   - **SAM 2**: Extract zero-shot polygon hotspots + transparent PNG cutouts per organ/pathway zone.
   - **VTracer**: Optionally vectorize flat editorial cutouts (`--hierarchical cutout --simplify`) to crisp SVG paths.
4. **Stage 3 — Tri-Modal Storyboard Walkthrough (NEVER Hover-Only)**:
   - Desktop hover/focus popover compliant with WCAG 1.4.13 (Dismissible via `Esc`, Hoverable, Persistent).
   - Mobile tap + Keyboard `Tab`/`Enter`/`Space` + Guided Stepper (`Prev / Next / Play / Wireframe Animatic`).
   - Display epistemic evidence badges (`MEASURED`, `SEEN`, `INFERRED`, `UNKNOWN`) on every beat.
   - Wrap GSAP/SVG `viewBox` transitions or Rive State Machines in `@media (prefers-reduced-motion: reduce)`.
   - Provide a **Screen-Reader List View** toggle (`role="graphics-document"` fallback).
5. **Stage 4 — 3 Active-Recall Clinical Minigames (`generate_minigame_blueprint`)**:
   - *Pathway Sequencer* (React/SVG causal ordering), *Parameter Sandbox* (clinical sliders swapping Nano Banana 3 frames via SVG/Rive/PixiJS v8), and *Red-Flag Spotter* (patient-mode warning-sign detection at Grade ≤ 6.5).

## References
- `references/accessibility-wcag22-okabe-ito.md`
- `references/storyboard-schema.json`
