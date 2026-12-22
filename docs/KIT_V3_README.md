# MedStory-Agent v3 — Antigravity IDE (Neon High) Upgrade Kit (`reav` + Local HyperFrames / Edge TTS / Whisper)

Complete drop-in v3 kit containing **4 Agent Skills**, a **17-Tool FastMCP Server**, a **6-Wave Copy-Paste Master Prompt for Google Antigravity IDE Orchestrator (Neon High)**, a **WCAG 2.2 Interactive Central Illustration & Minigame Prototype**, a **Local HyperFrames Clinical Preview Studio (`PREVIEW SETTINGS`)**, an **Auto-Generated Peer-Reviewer Teardown**, and a **GitHub Pages Serverless Proxy**.

## What's New in v3 (Upgrading v2 with Zero-Cost Local Video Authoring)
1. **Tier-1 Free Local HTML-to-MP4 Engine (`build_hyperframes_video_bundle`)**: Bridges HeyGen's open-source **HyperFrames** (`npx skills add heygen-com/hyperframes`) directly to `storyboard.json` so Okabe-Ito HTML/SVG/GSAP scenes, WCAG ≥ 4.5:1 stat overlays, and epistemic badges render frame-exact MP4s locally with zero AI-hallucinated raster text and Zero-PHI cloud exposure.
2. **Local Voiceover + Pronunciation Glossary + WebVTT Plan (`build_local_voiceover_and_webvtt_plan`)**: Synthesizes audience-calibrated narration via **Edge TTS** (`115–135 WPM` Patient Mode / `130–155 WPM` Clinician Mode) with a clinical abbreviation/symbol pronunciation normalizer (`SGLT2i`, `HFrEF`, `P < 0.001`, `95% CI`) plus local **`faster-whisper`** word-level WebVTT alignment and FFmpeg `-14 LUFS` / `-18 dB` ducking commands.
3. **Whisper Clinical Caption Safety Gate (`audit_whisper_captions_against_storyboard`)**: Audits Whisper transcripts/WebVTT before burning captions into MP4—catching hallucinated dosages, p-values, or sample sizes, scanning for prompt-injection payloads, and checking WCAG caption line length (≤ 42 chars/line, ≤ 2 lines/cue).
4. **Clinician `PREVIEW SETTINGS` Studio (`templates/hyperframes_clinical_preview.html`)**: Loopback-only (`127.0.0.1`) live preview bar toggling **Clinician/Patient Mode**, **Sans/Serif Typography**, **Audio vs. Muted+Captions**, **9:16 vs. 16:9**, and **`prefers-reduced-motion`** before final render.
5. **Upgraded Preflight `medstory_doctor` & `build_reav_video_abstract_recipe` (v3)**: Checks `edge_tts`, `faster_whisper`, `npx`, `ffmpeg`, `ffprobe` safely offline without printing secrets, and routes `hyperframes_local` as the default Tier-1 renderer while preserving optional Tier-2 Omni + Lyria 3 support and banning 1:1 viral-Reel frame cloning.

## Preserved from v2
- Safe offline `medstory_doctor` & `audit_static_repo_security`
- Epistemic Evidence Tagging (`measured_stat`, `seen_figure`, `inferred_synthesis`, `unknown`) + `run_blind_clinical_audit`
- Quantitative Visual-Finish Gate (`verify_visual_finish`) for Nano Banana 3 plates
- Zero-cost SVG Wireframe Animatic + single-source `clinical_teardown.md` (`generate_wireframe_animatic_and_teardown`)
- Tri-Modal WCAG 2.2 AA Interactive Storyboard + 3 Active-Recall Clinical Minigames

## Quickstart
```bash
pip install -r mcp_server/requirements.txt
# Optional zero-cost local video/audio stack:
# pip install edge-tts faster-whisper
# npx skills add heygen-com/hyperframes
# npx skills add lauyeehow1986-hub/reav -g

python -m unittest discover -s mcp_server/tests -v
```
Register `antigravity.mcp.json` in Google Antigravity IDE, keep `.agents/skills/` in your workspace root, and paste `MASTER_PROMPT_ANTIGRAVITY_NEON_HIGH_V3.md` into **Orchestrator (Neon High)**.
