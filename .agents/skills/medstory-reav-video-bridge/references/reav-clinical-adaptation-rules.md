# `reav` Clinical Video-Abstract Adaptation & Safety Rules

## 1. Medical Video-Abstract Pacing & Audio Benchmarks
| Parameter | General Marketing Reel (`reav` baseline) | Clinical Video-Abstract Adaptation (`medstory-agent`) |
|---|---|---|
| **Opening Hook** | 1.5–3.0s rapid pattern interrupt | ≤ 3.0s clear clinical question or 5-second core finding (no sensational fear-mongering) |
| **Explanation Shot Hold** | 1.5–2.5s fast cuts | 3.5–6.0s holds on statistical/mechanism beats so viewers avoid cognitive overload (CTML) |
| **Narration Pacing** | 160–190 WPM | 130–155 WPM (Clinician Mode) / 115–135 WPM (Patient Plain-Language Mode) |
| **Audio Loudness** | `-14 LUFS` (±1 LU) | `-14 LUFS` integrated (±1 LU), background Lyria 3 music ducked `-18 dB` under voiceover |
| **Typography & Captions** | Stylized kinetic titles | WCAG 2.2 AA contrast (≥ 4.5:1), WebVTT closed captions, Okabe-Ito color tokens |
| **Provenance & Disclosure** | Creator discretion | Mandatory closing slate + metadata noting AI-assisted conceptual visuals (ICMJE/COPE/C2PA/SynthID) |

## 2. Hard Isolation Rules
1. Add `reav_workspace/`, `*.mp4`, `*.mov`, and `reference_frames/` to `.gitignore` so copyrighted reference assets never enter `lauyeehow1986-hub/medstory-agent`.
2. Require explicit human sign-off on `clinical_teardown.md` before rendering final Omni video clips.
3. Keep `lavish-axi` studio strictly on `127.0.0.1` loopback.
