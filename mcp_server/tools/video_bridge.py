from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp_server.schemas.clinical_ir import ClinicalStoryIR
from mcp_server.schemas.storyboard import PatientStoryboardJSON


def export_remotion_video_spec(
    clinical_ir: ClinicalStoryIR,
    storyboard: PatientStoryboardJSON,
    output_dir: str,
    audio_manifest: dict[str, Any] | None = None,
    fps: int = 30,
) -> dict[str, Any]:
    """
    Exports a typed `remotion-props.json` (1080x1920 9:16 vertical video @ 30fps)
    aligned to WebVTT cues with burnt-in high-contrast WCAG 2.2 AA captions, 100-person risk stats,
    and reduced-motion-safe cut transitions for clinic waiting rooms or WhatsApp sharing.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    cues: list[dict[str, Any]] = []
    if audio_manifest and "tracks" in audio_manifest and "plain" in audio_manifest["tracks"]:
        cues = audio_manifest["tracks"]["plain"].get("cues", [])

    # Build 5 vertical scenes (each ~10-12 seconds, total ~55-60 seconds)
    scenes: list[dict[str, Any]] = []
    cursor_frame = 0
    arr = clinical_ir.primary_outcome.icon_array_100
    unit_badge = (
        clinical_ir.primary_outcome.measurements_converted[0].display_si_first
        if clinical_ir.primary_outcome.measurements_converted
        else ""
    )

    for idx, act in enumerate(storyboard.acts):
        # Match cue duration if available, else default 11 seconds (330 frames @ 30fps)
        act_cues = [c for c in cues if str(c.get("cue_id", "")).startswith(f"plain-act{idx}-")]
        if act_cues:
            dur_sec = max(6.0, float(act_cues[-1]["end"]) - float(act_cues[0]["start"]) + 1.0)
        else:
            dur_sec = 11.0
        duration_frames = round(dur_sec * fps)
        caption_text = act.easy_read_bullets[0] if act.easy_read_bullets else act.plain_paragraphs[0]
        scenes.append(
            {
                "scene_index": idx,
                "act_key": act.act_key,
                "heading": act.heading_easy_read,
                "caption": caption_text,
                "start_frame": cursor_frame,
                "duration_frames": duration_frames,
                "visual_type": act.visual_type,
                "highlight_stat": (
                    f"{arr.treatment_events_per_denom} vs {arr.control_events_per_denom} in 100"
                    if act.visual_type == "icon_array_100"
                    else unit_badge
                ),
            }
        )
        cursor_frame += duration_frames

    spec = {
        "composition_id": "MedStoryVertical",
        "width": 1080,
        "height": 1920,
        "fps": fps,
        "duration_in_frames": max(fps * 15, cursor_frame),
        "locale": storyboard.locale,
        "direction": storyboard.direction,
        "title": storyboard.title_easy_read,
        "grade_certainty": clinical_ir.grade_certainty,
        "review_status": clinical_ir.review_status,
        "icon_array_100": arr.model_dump(mode="json"),
        "disclaimer": clinical_ir.medical_disclaimer,
        "source_url": clinical_ir.source_url,
        "audio_file": (
            audio_manifest["tracks"]["plain"].get("audio_file")
            if audio_manifest and "tracks" in audio_manifest and "plain" in audio_manifest["tracks"]
            else None
        ),
        "vtt_file": (
            audio_manifest["tracks"]["plain"].get("vtt_file")
            if audio_manifest and "tracks" in audio_manifest and "plain" in audio_manifest["tracks"]
            else None
        ),
        "scenes": scenes,
    }

    spec_path = out / "remotion-props.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "spec_path": str(spec_path.resolve()),
        "duration_seconds": round(spec["duration_in_frames"] / fps, 1),
        "scene_count": len(scenes),
        "render_command": (
            f"npx --prefix packages/remotion-video remotion render "
            f"packages/remotion-video/src/index.ts MedStoryVertical out/medstory_{storyboard.locale}.mp4 "
            f"--props={spec_path.resolve()}"
        ),
    }
