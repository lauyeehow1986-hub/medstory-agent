---
name: medstory-motion-storyboard
description: Builds engaging, dyslexia-safe, clinical-grade Storyboard-First Dual-Output patient explainers combining a learner-paced Kinetic Storyboard (12-16 PanelBeats) inside the Zero-CDN PWA with a secondary shared-DOM/SVG Playwright seekToMs + FFmpeg MP4 export for WhatsApp and clinic waiting rooms.
license: Apache-2.0
---

# Storyboard-First Dual-Output (`PanelBeat`) Architecture Rules

Use this skill alongside `medstory-orchestrator` and `medstory-a11y-multimodal` whenever designing, decomposing, localizing, or rendering MedStory visual storyboards and shareable explainer videos.

## 1. Core Consensus Architecture (No Static Slide Decks & No Fixed-Speed Conveyors)
- **Primary PWA Experience:** Always surface **one** unified, learner-paced **Interactive Kinetic Storyboard Stage** (`#guided-video-stage`) above `#story-section` — never stack a separate MP4 player on top of an identical slideshow.
- **12–16 `PanelBeat` Decomposition:** Break the 5 `DualTrackAct` sections into 2–4 `PanelBeat`s each (`2–4s` calm visual state transitions settling into persistent resting states so dyslexic and L2 readers never lose context from working memory).
- **Zero-Duplicate Shareable MP4 Drawer:** Demote the 9:16 (or 16:9 clinic TV) MP4 into a secondary `<details id="video-mp4-drawer">` (*"Watch, Download, or Share Video"*), compiled via `node scripts/render_storyboard_video.mjs` (`window.__medstorySeek(p)` + hybrid transition capture + FFmpeg `loudnorm` / CRF 26–28 + `-movflags +faststart`) from the **exact same** `ClinicalStoryIR`-bound SVG primitives.
- **Lean SW Precache:** Keep `PRECACHE_URLS` in `sw.js` `<300 KB` (HTML/CSS/JS/JSON/handouts + `.vtt` tracks). Serve `.mp4` assets via `RUNTIME_VIDEO_URLS` (on-demand caching + `206 Partial Content` Range slicing).

## 2. Cognitive Science & Accessibility Rules (Drawing on `remotion-dev/skills` & CTML)
- **Anti-Redundancy (Mayer):** Never show full prose paragraphs alongside identical verbatim captions. Show one focal SVG visual frame + short on-canvas spatial anchor labels (`≤5` words / `≤14` CJK chars) + user-toggleable clause-level captions.
- **Script-Scaled Timed Text (Netflix Guide):**
  - English / Malay / Arabic: `≤42 chars/line` at `≤20 CPS` (minimum `2.5s` per beat).
  - Simplified Chinese (`zh-Hans`) / Japanese: `≤16 chars/line` (`32` display units) at `≤9 CPS` (`_char_units`). Split longer explanations across multiple beats rather than speeding up captions.
- **Arabic RTL & Bidirectional Safety:** Mirror horizontal diagram progression (`direction="rtl"`), keep cursive ligatures intact with **clause-level** highlights (never word-splitting), wrap clinical numbers/units in `<bdi>` strictly LTR, and never mirror play/forward timeline arrows.
- **Dyslexia & Vestibular Safety (WCAG 2.2 SC 2.3.1 / 2.3.3):** Provide clean sans-serif fonts (`Atkinson Hyperlegible`, `Lexend`, `Noto Sans / SC / Arabic`), `<3` flashes/sec, no spinning/flying kinetic typography, persistent prior-step context (`opacity >= 0.35`), and both `--profile=gentle` and `--profile=reduced` MP4 exports.

## 3. Clinical Safety & Generative Media Guardrails
- **Deterministic Visual Binding:** Every node count, lab unit, percentage, cohort stat, and STOP/CONTINUE polarity in `PanelBeat.spatial_label` and `PanelBeat.spoken_line` MUST live inside `PatientStoryboardJSON` and pass `verify_backtranslation_safety`.
- **No Unverified Generative AI Medical Visuals:** Strictly ban `invideo`, `kling-ai`, `minimax` T2V, and `gemini-omni-flash-api` for clinical mechanisms, organs, or risk charts (prevents anatomical hallucinations and overtrust paradox). Static non-anatomical metaphor backdrops (`gemini-nano-banana-3 --task svg_layering`) are permitted **only** behind explicit clinician review and deterministic SVG text overlays.
- **Audio/TTS Providers:** Default to local zero-key `kokoro` (`en`/`zh-Hans`) + deterministic WebVTT boundaries; optionally enhance `ms` and `ar` narration with `gemini-3.8-flash-tts` or `minimax-multimodal` (`speech-02-hd`).

## 4. MCP Tool & Resource Wiring
- **Authoritative Spec Resource:** Read `medstory://schemas/panel-beat-spec` to fetch exact visual kinds (`mechanism_step`, `cohort_spotlight`, `icon_array_compare`, `harms_grade_meter`, `action_panel`), spatial label budgets, CPS caps, and RTL rules.
- **Structured `PanelBeat` Fields:** Populate `acts[i].beats` with `beat_id`, `visual_kind`, `spatial_label` (`≤5` words / `≤14` CJK chars), `spoken_line`, `highlight_index`, and optional `usp_pictogram_id`.
- **Dual-Output Export & Render:** Call `export_remotion_video_spec(clinical_ir, storyboard, output_dir, audio_manifest=..., motion_profile="gentle", aspect_ratio="16:9", render_mp4=True)` (or `motion_profile="reduced"` / `aspect_ratio="9:16"`). Setting `render_mp4=True` invokes `scripts/render_storyboard_video.mjs` deterministically inside MCP and produces animated `.mp4` + 12-cue `.vtt` tracks without external SaaS APIs.
- **Bundle & Verification:** Pass `video_files` and `video_vtt_files` into `compile_medstory_bundle(..., offline_mode=True)`, then confirm `verify_wcag_and_fidelity_gate` (`has_kinetic_storyboard`, `has_secondary_video_drawer`, `has_lazy_sw_video_cache`) and `npm run test:a11y` pass with 0 violations.
