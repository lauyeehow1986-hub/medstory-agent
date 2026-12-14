from __future__ import annotations

import html
import re

from mcp_server.schemas.clinical_ir import MechanismDiagramSpec, MechanismNode

ROLE_COLORS = {
    "problem": ("var(--ms-still-occurs)", "Problem"),
    "intervention": ("var(--ms-accent)", "Action"),
    "body_response": ("var(--ms-adverse)", "Body Step"),
    "patient_outcome": ("var(--ms-prevented)", "Outcome"),
}

_RTL_RE = re.compile(r"[\u0590-\u08FF]")
_LEADING_NUM_RE = re.compile(r"^\s*\d+[.、]\s*")


def _char_units(ch: str) -> int:
    code = ord(ch)
    if (code >= 0x2E80 and not (0xFB50 <= code <= 0xFEFF)) or (0x0900 <= code <= 0x0DFF):
        return 2
    return 1


def _display_units(text: str) -> int:
    return sum(_char_units(ch) for ch in text)


def _truncate_units(text: str, max_units: int = 22) -> str:
    acc: list[str] = []
    used = 0
    for ch in text:
        u = _char_units(ch)
        if used + u > max_units:
            break
        acc.append(ch)
        used += u
    return "".join(acc)


def _wrap_lines(text: str, max_units: int = 24, max_lines: int = 3) -> list[str]:
    clean = " ".join(text.split())
    if not clean:
        return []
    lines: list[str] = []
    cur = ""
    for token in clean.split(" "):
        cand = f"{cur} {token}".strip()
        if _display_units(cand) <= max_units:
            cur = cand
            continue
        if _display_units(token) > max_units:
            if cur:
                lines.append(cur)
                cur = ""
                if len(lines) >= max_lines:
                    break
            buf = ""
            for ch in token:
                if _display_units(buf + ch) <= max_units:
                    buf += ch
                else:
                    if buf:
                        lines.append(buf)
                    buf = ch
                    if len(lines) >= max_lines:
                        buf = ""
                        break
            cur = buf
        else:
            if cur:
                lines.append(cur)
            cur = token
        if len(lines) >= max_lines:
            cur = ""
            break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines[:max_lines] or [_truncate_units(clean, max_units)]


def build_mechanism_diagram(
    title: str,
    accessible_description: str,
    nodes: list[MechanismNode],
    role_badges: dict[str, str] | None = None,
    direction: str | None = None,
) -> MechanismDiagramSpec:
    """
    Deterministically compiles 3-5 everyday biological steps into BOTH:
      1. Accessible Mermaid flowchart markup (using accTitle & accDescr per Mermaid a11y spec).
      2. A zero-CDN WCAG 2.2 AA/AAA inline SVG (<title>, <desc>, role='img', aria-labelledby).
    """
    if not (3 <= len(nodes) <= 5):
        raise ValueError("Mechanism diagram must contain between 3 and 5 nodes (cognitive load guardrail).")

    if direction in ("ltr", "rtl"):
        is_rtl = direction == "rtl"
    else:
        sample = " ".join([title, accessible_description, *(n.title + " " + n.detail for n in nodes)])
        is_rtl = bool(_RTL_RE.search(sample))
    svg_dir = "rtl" if is_rtl else "ltr"

    # 1. Accessible Mermaid flowchart
    safe_title_m = title.replace("\n", " ").strip()
    safe_desc_m = accessible_description.replace("\n", " ").strip()
    m_lines = [
        "flowchart LR",
        f"    accTitle: {safe_title_m}",
        f"    accDescr: {safe_desc_m}",
    ]
    for idx, n in enumerate(nodes):
        label = f"{n.title}: {n.detail}".replace('"', "'")
        m_lines.append(f'    N{idx}["{label}"]')
    for idx in range(len(nodes) - 1):
        m_lines.append(f"    N{idx} --> N{idx + 1}")
    mermaid_code = "\n".join(m_lines)

    # 2. Deterministic Responsive Inline SVG (supports LTR & Arabic/Hebrew RTL cleanly)
    box_w = 248
    box_h = 136
    gap = 40
    pad_x = 18
    pad_y = 24
    total_w = pad_x * 2 + len(nodes) * box_w + (len(nodes) - 1) * gap
    total_h = box_h + pad_y * 2

    title_id = "mech-svg-title"
    desc_id = "mech-svg-desc"
    parts = [
        (
            f'<svg class="mechanism-svg" viewBox="0 0 {total_w} {total_h}" direction="{svg_dir}" role="img" '
            f'aria-labelledby="{title_id} {desc_id}" xmlns="http://www.w3.org/2000/svg">'
        ),
        f"<title id=\"{title_id}\">{html.escape(title)}</title>",
        f"<desc id=\"{desc_id}\">{html.escape(accessible_description)}</desc>",
        (
            "<defs>"
            '<marker id="ms-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="var(--ms-stroke-strong)"/>'
            "</marker>"
            "</defs>"
        ),
    ]

    for idx, n in enumerate(nodes):
        x = (
            total_w - pad_x - (idx + 1) * box_w - idx * gap
            if is_rtl
            else pad_x + idx * (box_w + gap)
        )
        y = pad_y
        text_x = x + box_w - 12 if is_rtl else x + 12
        accent, default_badge = ROLE_COLORS.get(n.stage_role, ("var(--ms-accent)", "Step"))
        raw_badge = (role_badges or {}).get(n.stage_role, default_badge)
        badge = _LEADING_NUM_RE.sub("", raw_badge).strip() or default_badge
        parts.append(
            f'<g class="mech-node" data-node-index="{idx}" data-node-id="{html.escape(n.node_id)}">'
            f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="12" '
            f'fill="var(--ms-surface)" stroke="{accent}" stroke-width="3.5"/>'
            f'<rect x="{x}" y="{y}" width="{box_w}" height="28" rx="10" fill="{accent}"/>'
            f'<text x="{text_x}" y="{y + 19}" text-anchor="start" fill="var(--ms-accent-fg)" font-size="13" font-weight="700">'
            f'{idx + 1}. {html.escape(badge)}</text>'
            f'<text x="{text_x}" y="{y + 50}" text-anchor="start" fill="var(--ms-fg)" font-size="15" font-weight="700">'
            f'{html.escape(_truncate_units(n.title, 20))}</text>'
        )
        detail_lines = _wrap_lines(n.detail, max_units=22, max_lines=3)
        for l_idx, line in enumerate(detail_lines):
            parts.append(
                f'<text x="{text_x}" y="{y + 72 + l_idx * 18}" text-anchor="start" fill="var(--ms-muted)" font-size="13">'
                f"{html.escape(line)}</text>"
            )
        parts.append("</g>")

        if idx < len(nodes) - 1:
            if is_rtl:
                ax1 = x - 4
                ax2 = x - gap + 6
            else:
                ax1 = x + box_w + 4
                ax2 = x + box_w + gap - 6
            ay = y + box_h // 2
            parts.append(
                f'<line class="mech-edge" data-edge-index="{idx}" x1="{ax1}" y1="{ay}" x2="{ax2}" y2="{ay}" '
                f'stroke="var(--ms-stroke-strong)" stroke-width="3" marker-end="url(#ms-arrow)"/>'
            )

    parts.append("</svg>")
    inline_svg = "".join(parts)

    return MechanismDiagramSpec(
        title=title,
        accessible_description=accessible_description,
        nodes=nodes,
        mermaid_code=mermaid_code,
        inline_svg=inline_svg,
    )
