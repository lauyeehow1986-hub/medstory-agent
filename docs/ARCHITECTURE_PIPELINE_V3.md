# End-to-End Architecture v3: Clinical Text → Wireframe Animatic → Interactive Web Artifact & Local HyperFrames / `reav` Video Bridge

```text
[Clinical Manuscript / EQUATOR Claims (Untrusted Evidence)]
        │  medstory_doctor + validate_clinical_claims + run_blind_clinical_audit
        ▼
[Zero-Cost Wireframe Animatic & Single-Source Teardown]
   ├── generate_wireframe_animatic_and_teardown → timing check + clinical_teardown.md
   └── Clinician sign-off BEFORE spending cloud generation credits
        │
        ▼
[Nano Banana 3 Conceptual Schematic Plates]
   ├── Text-free base plate + camera-locked state edits (Okabe-Ito palette)
   ├── verify_visual_finish (whitespace, Okabe-Ito drift, clutter, resolution, OCR check)
   └── Dual-layer provenance preserved (C2PA Content Credentials + SynthID)
        │
        ▼
[SAM 2 Segmentation & Optional VTracer SVG Vectorization]
        │
        ├──► Interactive Web Central Illustration & 3 Clinical Minigames (GitHub Pages)
        │       • Tri-Modal UX (WCAG 1.4.13 Hover + Tap + Keyboard + Stepper)
        │       • Epistemic Badges (MEASURED / SEEN / INFERRED / UNKNOWN)
        │       • Screen-Reader List View + prefers-reduced-motion
        │
        └──► Optional Local Video-Abstract Bridge (`medstory-reav-video-bridge` v3)
                ├── Tier-1 Free Local Renderer (DEFAULT — $0, Zero-PHI):
                │     • build_hyperframes_video_bundle (HTML/SVG/GSAP → frame-exact MP4)
                │     • build_local_voiceover_and_webvtt_plan (Edge TTS + clinical glossary + faster-whisper)
                │     • audit_whisper_captions_against_storyboard (numeric grounding + WCAG cue check)
                │     • PREVIEW SETTINGS Studio on 127.0.0.1 (Clinician/Patient, Sans/Serif, Muted+Captions, 9:16/16:9)
                │     • FFmpeg -14 LUFS loudness + -18 dB music ducking + reav verify.py / compare.py
                │
                └── Tier-2 Optional Cloud Motion (Explicit Pre-Spend Consent Only):
                      • build_reav_video_abstract_recipe (Nano Banana 3 + Omni + Lyria 3)
                      • Strict isolation: 127.0.0.1 loopback, zero copyrighted assets in Git repo,
                        NO /reverse-any-video 1:1 viral cloning
```
