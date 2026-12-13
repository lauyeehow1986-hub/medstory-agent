from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from mcp_server.schemas.storyboard import PatientStoryboardJSON

logger = logging.getLogger(__name__)


def _fmt_vtt_ts(seconds: float) -> str:
    ms = round((seconds - int(seconds)) * 1000)
    total_sec = int(seconds)
    h = total_sec // 3600
    m = (total_sec % 3600) // 60
    s = total_sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def _estimate_duration_sec(text: str, words_per_min: float = 135.0) -> float:
    words = max(1, len(re.findall(r"\S+", text)))
    return round(max(1.2, (words / words_per_min) * 60.0), 3)


def _extract_cue_texts(storyboard: PatientStoryboardJSON, track: str) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    title = storyboard.title_plain if track == "plain" else storyboard.title_easy_read
    items.append((f"{track}-title", title))
    for act_idx, act in enumerate(storyboard.acts):
        heading = act.heading_plain if track == "plain" else act.heading_easy_read
        items.append((f"{track}-act{act_idx}-h", heading))
        blocks = act.plain_paragraphs if track == "plain" else act.easy_read_bullets
        for item_idx, text in enumerate(blocks):
            items.append((f"{track}-act{act_idx}-p{item_idx}", text))
    return items


def build_synced_cues(storyboard: PatientStoryboardJSON, track: str = "plain") -> list[dict[str, Any]]:
    """Builds deterministic sentence-level cues linking WebVTT timestamps to exact DOM IDs."""
    cues: list[dict[str, Any]] = []
    t = 0.0
    for cue_id, text in _extract_cue_texts(storyboard, track):
        dur = _estimate_duration_sec(text)
        cues.append({"cue_id": cue_id, "start": t, "end": round(t + dur, 3), "text": text})
        t = round(t + dur + 0.30, 3)
    return cues


def render_webvtt(cues: list[dict[str, Any]]) -> str:
    lines = ["WEBVTT", ""]
    for c in cues:
        lines.append(c["cue_id"])
        lines.append(f"{_fmt_vtt_ts(c['start'])} --> {_fmt_vtt_ts(c['end'])}")
        lines.append(c["text"])
        lines.append("")
    return "\n".join(lines)


def _try_kokoro_synthesis(
    cue_items: list[tuple[str, str]],
    wav_path: Path,
    locale: str,
) -> tuple[bool, list[dict[str, Any]]]:
    """
    Attempts real local Kokoro-82M synthesis if `[audio]` extras are installed,
    computing millisecond-exact WebVTT boundaries from synthesized audio arrays.
    """
    try:
        import numpy as np  # type: ignore
        import soundfile as sf  # type: ignore
        from kokoro import KPipeline  # type: ignore
    except ImportError:
        return False, []

    lang_code = "z" if locale.lower().startswith("zh") else "a"
    voice = "zf_xiaobei" if lang_code == "z" else "af_heart"
    sr = 24000
    pause = np.zeros(int(sr * 0.25), dtype=np.float32)

    try:
        pipeline = KPipeline(lang_code=lang_code)
        chunks: list[Any] = []
        cues: list[dict[str, Any]] = []
        cursor = 0.0
        for cue_id, text in cue_items:
            seg_audio = [audio for _, _, audio in pipeline(text, voice=voice)]
            if not seg_audio:
                continue
            joined = np.concatenate(seg_audio).astype(np.float32)
            dur = len(joined) / sr
            cues.append({"cue_id": cue_id, "start": round(cursor, 3), "end": round(cursor + dur, 3), "text": text})
            chunks.append(joined)
            chunks.append(pause)
            cursor += dur + 0.25
        if chunks:
            sf.write(str(wav_path), np.concatenate(chunks), sr)
            return True, cues
    except (OSError, RuntimeError, ValueError) as exc:
        logger.debug("Kokoro synthesis unavailable, falling back to Web Speech API: %s", exc)
        return False, []
    return False, []


def synthesize_synced_audio(
    storyboard: PatientStoryboardJSON,
    output_dir: str,
    engine: str = "webspeech",
) -> dict[str, Any]:
    """
    Exports WebVTT (.vtt) captions + SMIL-inspired cue manifest JSON for synchronized read-aloud highlighting.
    Uses Kokoro-82M for exact WAV + millisecond WebVTT alignment when engine='kokoro' and weights are installed;
    otherwise seamlessly configures browser Web Speech API (SpeechSynthesis) fallback.
    """
    out = Path(output_dir) / "audio"
    out.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "locale": storyboard.locale,
        "engine_requested": engine,
        "engine_active": "webspeech",
        "tracks": {},
    }

    for track in ("plain", "easy_read"):
        cue_items = _extract_cue_texts(storyboard, track)
        wav_path = out / f"{storyboard.locale}_{track}.wav"
        audio_rel: str | None = None

        if engine == "kokoro":
            ok, kokoro_cues = _try_kokoro_synthesis(cue_items, wav_path, storyboard.locale)
            if ok:
                cues = kokoro_cues
                audio_rel = f"audio/{wav_path.name}"
                manifest["engine_active"] = "kokoro"
            else:
                cues = build_synced_cues(storyboard, track=track)
        else:
            cues = build_synced_cues(storyboard, track=track)

        vtt_path = out / f"{storyboard.locale}_{track}.vtt"
        vtt_path.write_text(render_webvtt(cues), encoding="utf-8")
        manifest["tracks"][track] = {
            "vtt_file": f"audio/{vtt_path.name}",
            "audio_file": audio_rel,
            "cue_count": len(cues),
            "cues": cues,
        }

    manifest_path = out / f"{storyboard.locale}_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
