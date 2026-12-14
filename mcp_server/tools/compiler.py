from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from mcp_server.schemas.clinical_ir import ClinicalStoryIR
from mcp_server.schemas.storyboard import LocalizedStoryboardBundle
from mcp_server.tools.clinic_handout import generate_clinic_handout
from mcp_server.tools.clinician_review import verify_clinician_signoff
from mcp_server.tools.pictograms import get_pictogram_catalog
from mcp_server.tools.video_bridge import export_remotion_video_spec

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def _build_service_worker(
    cache_name: str,
    files_to_cache: list[str],
    runtime_video_urls: list[str] | None = None,
) -> str:
    entries = json.dumps(files_to_cache, indent=2)
    video_entries = json.dumps(runtime_video_urls or [], indent=2)
    return (
        f'const CACHE_NAME = "{cache_name}";\n'
        f"const PRECACHE_URLS = {entries};\n"
        f"const RUNTIME_VIDEO_URLS = {video_entries};\n\n"
        "function isRuntimeVideoUrl(reqUrl) {\n"
        "  try {\n"
        "    const u = new URL(reqUrl);\n"
        "    return RUNTIME_VIDEO_URLS.some((rel) => {\n"
        '      const clean = rel.replace(/^\\.\\//, "");\n'
        '      return u.pathname.endsWith("/" + clean) || u.pathname.endsWith(clean);\n'
        "    });\n"
        "  } catch (_e) {\n"
        "    return false;\n"
        "  }\n"
        "}\n\n"
        "async function buildRangeResponse(cached, rangeHeader) {\n"
        "  const buf = await cached.arrayBuffer();\n"
        "  const total = buf.byteLength;\n"
        '  const match = /^bytes=(\\d*)-(\\d*)$/i.exec((rangeHeader || "").trim());\n'
        "  if (!match) {\n"
        '    return new Response(buf, { status: 200, headers: { "Content-Type": cached.headers.get("Content-Type") || "application/octet-stream", "Accept-Ranges": "bytes", "Content-Length": String(total) } });\n'
        "  }\n"
        "  let start = match[1] ? parseInt(match[1], 10) : 0;\n"
        "  let end = match[2] ? parseInt(match[2], 10) : total - 1;\n"
        "  if (!match[1] && match[2]) {\n"
        "    start = Math.max(0, total - parseInt(match[2], 10));\n"
        "    end = total - 1;\n"
        "  }\n"
        "  end = Math.min(end, total - 1);\n"
        "  if (Number.isNaN(start) || Number.isNaN(end) || start < 0 || start >= total || start > end) {\n"
        '    return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${total}` } });\n'
        "  }\n"
        "  const sliced = buf.slice(start, end + 1);\n"
        "  return new Response(sliced, {\n"
        "    status: 206,\n"
        '    statusText: "Partial Content",\n'
        "    headers: {\n"
        '      "Content-Type": cached.headers.get("Content-Type") || "application/octet-stream",\n'
        '      "Accept-Ranges": "bytes",\n'
        '      "Content-Range": `bytes ${start}-${end}/${total}`,\n'
        '      "Content-Length": String(sliced.byteLength),\n'
        "    },\n"
        "  });\n"
        "}\n\n"
        'self.addEventListener("install", (event) => {\n'
        "  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS)));\n"
        "  self.skipWaiting();\n"
        "});\n\n"
        'self.addEventListener("activate", (event) => {\n'
        "  event.waitUntil(\n"
        "    caches.keys().then((keys) =>\n"
        "      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))\n"
        "    )\n"
        "  );\n"
        "  self.clients.claim();\n"
        "});\n\n"
        'self.addEventListener("fetch", (event) => {\n'
        '  if (event.request.method !== "GET") return;\n'
        '  const rangeHeader = event.request.headers.get("range");\n'
        "  event.respondWith(\n"
        "    caches.match(event.request, { ignoreSearch: true }).then((cached) => {\n"
        "      if (cached) {\n"
        "        return rangeHeader ? buildRangeResponse(cached, rangeHeader) : cached;\n"
        "      }\n"
        "      return fetch(event.request).then((resp) => {\n"
        "        if (resp && resp.status === 200 && !rangeHeader && isRuntimeVideoUrl(event.request.url)) {\n"
        "          const clone = resp.clone();\n"
        "          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone)).catch(() => {});\n"
        "        }\n"
        "        return resp;\n"
        "      });\n"
        "    })\n"
        "  );\n"
        "});\n"
    )


def compile_medstory_bundle(
    clinical_ir: ClinicalStoryIR,
    localized_bundles: list[LocalizedStoryboardBundle],
    output_dir: str,
    audio_manifests: dict[str, Any] | None = None,
    offline_mode: bool = True,
    public_story_url: str | None = None,
    video_files: dict[str, str] | None = None,
    video_vtt_files: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Compiles a zero-backend static HTML/CSS/JS interactive patient story bundle (v0.6):
      - offline_mode=True (default): 100% Zero-CDN air-gapped CSP, native IntersectionObserver + SVG fallback.
      - Emits Offline PWA (`manifest.webmanifest` + `sw.js`).
      - Emits printable A4 Clinic Handout (`handout.html`) with scannable ISO/IEC 18004 QR code SVG.
      - Emits Remotion 9:16 vertical video props (`remotion-props.json`).
      - Refuses to compile any localized bundle that failed the Back-Translation Safety Gate.
    """
    if not localized_bundles:
        raise ValueError("At least one LocalizedStoryboardBundle is required.")

    for b in localized_bundles:
        if not b.audit.passed:
            raise ValueError(
                f"Blocked compilation: locale '{b.locale}' failed the Back-Translation Safety Gate "
                f"({len(b.audit.violations)} violation(s))."
            )

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    governance = verify_clinician_signoff(clinical_ir, localized_bundles)
    effective_ir = (
        clinical_ir.model_copy(update={"review_status": "ai_draft", "clinician_signoff": None})
        if governance["tampered"]
        else clinical_ir
    )

    default_bundle = localized_bundles[0]
    handout_info = generate_clinic_handout(
        clinical_ir=effective_ir,
        bundle=default_bundle,
        output_dir=str(out),
        public_story_url=public_story_url,
        filename="handout.html",
    )
    handout_files: dict[str, str] = {default_bundle.locale: "handout.html"}
    extra_handout_names: list[str] = []
    for extra_bundle in localized_bundles[1:]:
        extra_name = f"handout_{extra_bundle.locale}.html"
        generate_clinic_handout(
            clinical_ir=effective_ir,
            bundle=extra_bundle,
            output_dir=str(out),
            public_story_url=public_story_url,
            filename=extra_name,
        )
        handout_files[extra_bundle.locale] = extra_name
        extra_handout_names.append(extra_name)

    video_info = export_remotion_video_spec(
        clinical_ir=effective_ir,
        storyboard=default_bundle.storyboard,
        output_dir=str(out),
        audio_manifest=(audio_manifests or {}).get(default_bundle.locale),
    )

    payload = {
        "default_locale": default_bundle.locale,
        "offline_mode": offline_mode,
        "public_story_url": handout_info["qr_target_url"],
        "clinical_ir": effective_ir.model_dump(mode="json"),
        "governance": governance,
        "bundles": {b.locale: b.model_dump(mode="json") for b in localized_bundles},
        "audio_manifests": audio_manifests or {},
        "handout_files": handout_files,
        "video_files": video_files or {},
        "video_vtt_files": video_vtt_files or {},
        "pictograms": get_pictogram_catalog(),
    }

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml", "j2"]),
    )
    template = env.get_template("index.html.j2")
    rendered_html = template.render(
        default_locale=default_bundle.locale,
        default_direction=default_bundle.direction,
        locales=[b.locale for b in localized_bundles],
        clinical_ir=effective_ir,
        governance=governance,
        offline_mode=offline_mode,
        clinic_qr_svg=handout_info["qr_svg"],
        public_story_url=handout_info["qr_target_url"],
        payload_json=json.dumps(payload, ensure_ascii=False),
    )

    (out / "index.html").write_text(rendered_html, encoding="utf-8")
    shutil.copy2(TEMPLATES_DIR / "styles.css", out / "styles.css")
    shutil.copy2(TEMPLATES_DIR / "app.js", out / "app.js")
    (out / "story-data.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Offline PWA Web App Manifest + Cache-First Service Worker
    pwa_manifest = {
        "name": f"{default_bundle.storyboard.title_plain} — MedStory",
        "short_name": "MedStory",
        "start_url": "./index.html",
        "display": "standalone",
        "background_color": "#fbf8f1",
        "theme_color": "#0b4f8c",
        "description": "Accessible offline medical publication patient story.",
    }
    (out / "manifest.webmanifest").write_text(json.dumps(pwa_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    cache_files = ["./index.html", "./styles.css", "./app.js", "./story-data.json", "./handout.html", "./handout.js", "./manifest.webmanifest"]
    runtime_videos: list[str] = []
    for extra_name in extra_handout_names:
        cache_files.append(f"./{extra_name}")
    for v_rel in (video_files or {}).values():
        if v_rel and not v_rel.startswith(("http://", "https://")):
            norm = v_rel if v_rel.startswith("./") else f"./{v_rel.lstrip('/')}"
            if norm.lower().endswith((".mp4", ".webm")):
                if norm not in runtime_videos:
                    runtime_videos.append(norm)
            elif norm not in cache_files:
                cache_files.append(norm)
    for vtt_rel in (video_vtt_files or {}).values():
        if vtt_rel and not vtt_rel.startswith(("http://", "https://")):
            norm = vtt_rel if vtt_rel.startswith("./") else f"./{vtt_rel.lstrip('/')}"
            if norm not in cache_files:
                cache_files.append(norm)
    for loc_m in (audio_manifests or {}).values():
        for tinfo in loc_m.get("tracks", {}).values():
            if tinfo.get("vtt_file"):
                cache_files.append(f"./{tinfo['vtt_file']}")
            if tinfo.get("audio_file"):
                cache_files.append(f"./{tinfo['audio_file']}")
    sw_code = _build_service_worker(
        f"medstory-{default_bundle.storyboard.story_id}-v09",
        cache_files,
        runtime_video_urls=runtime_videos,
    )
    (out / "sw.js").write_text(sw_code, encoding="utf-8")

    return {
        "bundle_dir": str(out.resolve()),
        "offline_mode": offline_mode,
        "files_written": [
            "index.html",
            "styles.css",
            "app.js",
            "story-data.json",
            "handout.html",
            "handout.js",
            *extra_handout_names,
            "manifest.webmanifest",
            "sw.js",
            "remotion-props.json",
        ],
        "handout_files": handout_files,
        "video_files": video_files or {},
        "video_vtt_files": video_vtt_files or {},
        "locales_included": [b.locale for b in localized_bundles],
        "audio_locales_wired": sorted((audio_manifests or {}).keys()),
        "has_mechanism_svg": bool(clinical_ir.mechanism_diagram and clinical_ir.mechanism_diagram.inline_svg),
        "time_horizons_count": len(clinical_ir.primary_outcome.time_horizons),
        "secondary_outcomes_count": len(clinical_ir.secondary_outcomes),
        "higher_evidence_count": len(clinical_ir.higher_level_evidence),
        "governance": governance,
        "handout_path": handout_info["handout_path"],
        "video_spec_path": video_info["spec_path"],
    }
