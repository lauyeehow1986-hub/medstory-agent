from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp_server.schemas.clinical_ir import ClinicalStoryIR
from mcp_server.schemas.storyboard import PatientStoryboardJSON

_ACT_TO_VISUAL_KIND: dict[str, str] = {
    "mechanism_diagram": "mechanism_step",
    "cohort_card": "cohort_spotlight",
    "icon_array_100": "icon_array_compare",
    "harms_grade_meter": "harms_grade_meter",
    "action_checklist": "action_panel",
}


def _script_min_duration_sec(text: str, locale: str) -> float:
    clean = " ".join((text or "").split())
    if not clean:
        return 2.5
    loc = (locale or "en").lower()
    if loc.startswith(("zh", "ja")):
        return round(max(2.5, len(clean) / 8.5), 2)
    return round(max(2.5, len(clean) / 16.0), 2)


def _synthesize_act_beats(
    act: Any,
    clinical_ir: ClinicalStoryIR,
    locale: str,
) -> list[dict[str, Any]]:
    if getattr(act, "beats", None):
        out: list[dict[str, Any]] = []
        for b in act.beats:
            dur = _script_min_duration_sec(b.spoken_line, locale)
            out.append(
                {
                    "beat_id": b.beat_id,
                    "visual_kind": b.visual_kind,
                    "spatial_label": b.spatial_label,
                    "spoken_line": b.spoken_line,
                    "highlight_index": b.highlight_index,
                    "usp_pictogram_id": b.usp_pictogram_id or act.usp_pictogram_id,
                    "duration_seconds": dur,
                }
            )
        return out

    vkind = _ACT_TO_VISUAL_KIND.get(act.visual_type, "action_panel")
    out = []
    if vkind == "mechanism_step" and clinical_ir.mechanism_diagram and clinical_ir.mechanism_diagram.nodes:
        nodes = clinical_ir.mechanism_diagram.nodes
        bullets = act.easy_read_bullets or act.plain_paragraphs
        for n_idx, node in enumerate(nodes):
            spoken = bullets[n_idx] if n_idx < len(bullets) else f"{node.title}: {node.detail}"
            out.append(
                {
                    "beat_id": f"{act.act_key}-b{n_idx + 1}",
                    "visual_kind": "mechanism_step",
                    "spatial_label": node.title,
                    "spoken_line": spoken,
                    "highlight_index": n_idx,
                    "usp_pictogram_id": act.usp_pictogram_id,
                    "duration_seconds": _script_min_duration_sec(spoken, locale),
                }
            )
        return out

    bullets = act.easy_read_bullets or act.plain_paragraphs
    for b_idx, line in enumerate(bullets[:3]):
        out.append(
            {
                "beat_id": f"{act.act_key}-b{b_idx + 1}",
                "visual_kind": vkind,
                "spatial_label": act.heading_easy_read,
                "spoken_line": line,
                "highlight_index": b_idx,
                "usp_pictogram_id": act.usp_pictogram_id,
                "duration_seconds": _script_min_duration_sec(line, locale),
            }
        )
    return out


def export_remotion_video_spec(
    clinical_ir: ClinicalStoryIR,
    storyboard: PatientStoryboardJSON,
    output_dir: str,
    audio_manifest: dict[str, Any] | None = None,
    fps: int = 30,
) -> dict[str, Any]:
    """
    Exports a typed `remotion-props.json` (1080x1920 9:16 vertical + shared 12-beat spec @ 30fps)
    aligned to WebVTT cues with burnt-in high-contrast WCAG 2.2 AA captions, 100-person risk stats,
    and reduced-motion-safe cut transitions for clinic waiting rooms or WhatsApp sharing.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    tracks = (audio_manifest or {}).get("tracks", {}) if isinstance(audio_manifest, dict) else {}
    preferred_track = tracks.get("easy_read") or tracks.get("plain") or {}
    cues: list[dict[str, Any]] = preferred_track.get("cues", []) if isinstance(preferred_track, dict) else []

    # Build 5 vertical scenes + script-paced PanelBeats across all acts
    scenes: list[dict[str, Any]] = []
    all_beats: list[dict[str, Any]] = []
    cursor_frame = 0
    arr = clinical_ir.primary_outcome.icon_array_100
    unit_badge = (
        clinical_ir.primary_outcome.measurements_converted[0].display_si_first
        if clinical_ir.primary_outcome.measurements_converted
        else ""
    )

    for idx, act in enumerate(storyboard.acts):
        act_beats = _synthesize_act_beats(act, clinical_ir, storyboard.locale)
        act_cues = [
            c
            for c in cues
            if str(c.get("cue_id", "")).startswith((f"easy-act{idx}-", f"plain-act{idx}-"))
        ]
        if act_cues:
            dur_sec = max(6.0, float(act_cues[-1]["end"]) - float(act_cues[0]["start"]) + 1.0)
        else:
            dur_sec = max(6.0, sum(b["duration_seconds"] for b in act_beats))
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
        for b in act_beats:
            all_beats.append({**b, "act_index": idx, "act_key": act.act_key})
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
        "audio_file": preferred_track.get("audio_file") if isinstance(preferred_track, dict) else None,
        "vtt_file": preferred_track.get("vtt_file") if isinstance(preferred_track, dict) else None,
        "scenes": scenes,
        "beats": all_beats,
    }

    spec_path = out / "remotion-props.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "spec_path": str(spec_path.resolve()),
        "duration_seconds": round(spec["duration_in_frames"] / fps, 1),
        "scene_count": len(scenes),
        "beat_count": len(all_beats),
        "render_command": (
            f"node scripts/render_storyboard_video.mjs {spec_path.resolve()} {out.resolve()} "
            "--profile=gentle --aspect=9:16"
        ),
    }
