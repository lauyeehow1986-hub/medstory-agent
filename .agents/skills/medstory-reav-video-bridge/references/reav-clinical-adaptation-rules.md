# `reav` + HyperFrames Clinical Video-Abstract Adaptation & Safety Rules (v3)

## 1. Medical Video-Abstract Pacing, Audio & Caption Benchmarks
| Parameter | General Marketing Reel (`reav` baseline) | Clinical Video-Abstract Adaptation (`medstory-agent` v3) |
|---|---|---|
| **Opening Hook** | 1.5–3.0s rapid pattern interrupt | ≤ 3.0s clear clinical question or 5-second core finding (no sensational fear-mongering) |
| **Explanation Shot Hold** | 1.5–2.5s fast cuts | 3.5–6.0s holds on statistical/mechanism beats so viewers avoid cognitive overload (CTML) |
| **Narration Pacing** | 160–190 WPM | 130–155 WPM (`Clinician Mode`, Edge TTS `+0%`) / 115–135 WPM (`Patient Mode`, Edge TTS `-10%`) |
| **Audio Loudness** | `-14 LUFS` (±1 LU) | `-14 LUFS` integrated (±1 LU), background music ducked `-18 dB` under voiceover via FFmpeg `sidechaincompress` |
| **Typography & Captions** | Stylized kinetic titles | WCAG 2.2 AA contrast (≥ 4.5:1), WebVTT closed captions (≤ 42 chars/line, ≤ 2 lines/cue, ≤ 20 chars/sec), Okabe-Ito tokens |
| **Visual Renderer** | Cloud video / manual NLE | **Tier-1 Default**: Local HyperFrames HTML-to-MP4 (`npx hyperframes render`, zero text hallucination); **Tier-2 Optional**: Omni + Lyria 3 |
| **Provenance & Disclosure** | Creator discretion | Mandatory closing slate + metadata noting AI-assisted conceptual visuals (ICMJE/COPE/C2PA/SynthID) |

## 2. Tier-1 Local vs. Tier-2 Cloud Video Routing
- **Tier-1 Local (Default — $0, Zero-PHI)**: `storyboard.json` → HyperFrames HTML/SVG/GSAP (`Okabe-Ito` + `SAM 2`/`VTracer` cutouts) → Edge TTS (with clinical pronunciation glossary) → `faster-whisper` word-level WebVTT → `audit_whisper_captions_against_storyboard` → FFmpeg `-14 LUFS` mux → `reav verify.py`.
- **Tier-2 Cloud (Optional, Requires Explicit Pre-Spend Consent)**: Use Nano Banana 3 keyframes + Omni transitions + Lyria 3 30s instrumental ONLY for non-embargoed, Zero-PHI manuscripts where organic/3D b-roll is explicitly requested.

## 3. Hard Isolation & Copyright Rules
1. Add `reav_workspace/`, `hyperframes_build/`, `*.mp4`, `*.mov`, `*.wav`, and `reference_frames/` to `.gitignore` so copyrighted reference assets and rendered binaries never enter `lauyeehow1986-hub/medstory-agent`.
2. **Ban 1:1 viral-Reel cloning**: Never invoke HyperFrames `/reverse-any-video` to recreate third-party copyrighted clinical videos frame-by-frame; extract only structural pacing/loudness benchmarks via `reav`.
3. Require explicit human clinician sign-off on `clinical_teardown.md`, `PREVIEW SETTINGS` (including Muted+Captions mode), and `audit_whisper_captions_against_storyboard` before final export.
4. Keep both `lavish-axi` studio and `npx hyperframes preview` strictly bound to `127.0.0.1` loopback.
