---
name: medstory-a11y-multimodal
description: Enforces WCAG 2.2 AA/AAA, SC 1.4.12 dyslexia text spacing, BDA glare-free typography, Chartability POUR-CAF non-color chart encoding, Web Audio data sonification, W3C COGA, and synchronized WebVTT cuechange read-aloud cues.
license: Apache-2.0
---

# Accessibility & Multimodal Verification Rules

- **WCAG 2.2 SC 1.4.10 Reflow & SC 1.4.12 (Dyslexia Spacing):** Verify zero horizontal overflow (`scrollWidth <= clientWidth`) at both `390x844` (with Wide Dyslexia Spacing + Easy Read + High-Contrast Dark across LTR and RTL locales) and `320x568` across `index.html` and every `handout*.html`, with zero clipped/overlapping text when line-height >= 1.5x, paragraph spacing >= 2.0x, letter spacing >= 0.12em, and word spacing >= 0.16em.
- **High-Contrast Dark & SC 1.4.11 Contrast:** Verify all contrast themes (`cream`, `pastel-blue`, `high-contrast`), SVG badges, and MCID gauges pass WCAG 2.2 AA (`4.5:1` text / `3:1` UI graphics) with CSP-safe `handout.js` (zero inline `onclick=`).
- **Chartability POUR-CAF:** Every D3 100-person icon array MUST pair color with distinct SVG geometry (square, diamond, triangle, circle), single tab-stop + Arrow-key grid probing, an expandable text/table summary, and optional Web Audio sonification.
- **Synchronized Audio & Kinetic Storyboards:** Load `skills/medstory-motion-storyboard/SKILL.md`. Export WebVTT (`.vtt`) + `audio_manifests` wired into `compile_medstory_bundle` so both the learner-paced Interactive Kinetic Storyboard and the secondary shareable MP4 drawer (`scripts/render_storyboard_video.mjs`, cached on-demand via `sw.js` with `206` Range support) obey script-scaled caption caps, clause-level Arabic ligature preservation, and `prefers-reduced-motion` (WCAG 2.3.3).
- **Automated Gate:** Always run `verify_wcag_and_fidelity_gate(...)` and `.github/workflows/ci.yml` Playwright `@axe-core/playwright` checks before publishing.

See [chartability_checks.md](references/chartability_checks.md) for the visual audit checklist.
