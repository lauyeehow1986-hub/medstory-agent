from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from mcp_server.schemas.clinical_ir import ClinicalStoryIR
from mcp_server.schemas.storyboard import LocalizedStoryboardBundle
from mcp_server.tools.qr_svg import generate_qr_svg

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def build_static_icon_array_svg(
    ctrl_per_100: int,
    tx_per_100: int,
    adverse_per_100: int = 0,
) -> str:
    """Builds a print-safe, color-blind-safe 4-shape 100-person SVG array for the A4 clinic handout."""
    prevented = max(0, ctrl_per_100 - tx_per_100)
    still = max(0, min(100, tx_per_100))
    adverse = min(max(0, adverse_per_100), max(0, 100 - still - prevented))
    cell = 22
    pad = 8
    size = cell * 10 + pad * 2
    shapes: list[str] = []
    for i in range(100):
        r, c = divmod(i, 10)
        cx = pad + c * cell + cell // 2
        cy = pad + r * cell + cell // 2
        if i < still:
            shapes.append(f'<rect x="{cx - 6}" y="{cy - 6}" width="12" height="12" fill="#a62639" stroke="#181c20" stroke-width="1"/>')
        elif i < still + prevented:
            shapes.append(f'<polygon points="{cx},{cy - 7} {cx + 7},{cy} {cx},{cy + 7} {cx - 7},{cy}" fill="#0b6e4f" stroke="#181c20" stroke-width="1"/>')
        elif i < still + prevented + adverse:
            shapes.append(f'<polygon points="{cx},{cy - 7} {cx + 7},{cy + 6} {cx - 7},{cy + 6}" fill="#b45309" stroke="#181c20" stroke-width="1"/>')
        else:
            shapes.append(f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="#dbe4ee" stroke="#404852" stroke-width="1"/>')

    caption = (
        f"100-person outcome grid: {still} squares (still occurs), {prevented} diamonds (prevented), "
        f"{adverse} triangles (extra side effect), {max(0, 100 - still - prevented - adverse)} circles (no event)."
    )
    return (
        f'<svg viewBox="0 0 {size} {size}" width="220" height="220" role="img" '
        f'aria-label="{caption}" xmlns="http://www.w3.org/2000/svg">'
        f"<title>{caption}</title>"
        + "".join(shapes)
        + "</svg>"
    )


def generate_clinic_handout(
    clinical_ir: ClinicalStoryIR,
    bundle: LocalizedStoryboardBundle,
    output_dir: str,
    public_story_url: str | None = None,
) -> dict[str, Any]:
    """Generates a printable A4 clinic one-pager (`handout.html`) with a scannable ISO/IEC 18004 QR code SVG."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    target_url = public_story_url or clinical_ir.source_url
    qr_svg = generate_qr_svg(
        url=target_url,
        label="Scan to open the interactive multilingual patient story",
        pixel_size=128,
    )
    arr = clinical_ir.primary_outcome.icon_array_100
    static_svg = build_static_icon_array_svg(
        ctrl_per_100=arr.control_events_per_denom,
        tx_per_100=arr.treatment_events_per_denom,
        adverse_per_100=arr.adverse_events_per_denom,
    )

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml", "j2"]),
    )
    tpl = env.get_template("handout.html.j2")
    rendered = tpl.render(
        clinical_ir=clinical_ir,
        storyboard=bundle.storyboard,
        direction=bundle.direction,
        qr_svg=qr_svg,
        static_icon_array_svg=static_svg,
        public_url=target_url,
    )
    handout_path = out / "handout.html"
    handout_path.write_text(rendered, encoding="utf-8")
    return {
        "handout_path": str(handout_path.resolve()),
        "qr_target_url": target_url,
        "qr_svg": qr_svg,
    }
