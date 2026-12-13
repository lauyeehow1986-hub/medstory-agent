from __future__ import annotations

import html

from mcp_server.schemas.clinical_ir import MechanismDiagramSpec, MechanismNode

ROLE_COLORS = {
    "problem": ("var(--ms-still-occurs)", "Problem"),
    "intervention": ("var(--ms-accent)", "Action"),
    "body_response": ("var(--ms-adverse)", "Body Step"),
    "patient_outcome": ("var(--ms-prevented)", "Outcome"),
}


def _wrap_lines(text: str, max_chars: int = 24, max_lines: int = 3) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines or [text[:max_chars]]


def build_mechanism_diagram(
    title: str,
    accessible_description: str,
    nodes: list[MechanismNode],
    role_badges: dict[str, str] | None = None,
) -> MechanismDiagramSpec:
    """
    Deterministically compiles 3-5 everyday biological steps into BOTH:
      1. Accessible Mermaid flowchart markup (using accTitle & accDescr per Mermaid a11y spec).
      2. A zero-CDN WCAG 2.2 AA/AAA inline SVG (<title>, <desc>, role='img', aria-labelledby).
    """
    if not (3 <= len(nodes) <= 5):
        raise ValueError("Mechanism diagram must contain between 3 and 5 nodes (cognitive load guardrail).")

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

    # 2. Deterministic Responsive Inline SVG (horizontal chain; stacks cleanly via viewBox)
    box_w = 210
    box_h = 122
    gap = 46
    pad_x = 18
    pad_y = 24
    total_w = pad_x * 2 + len(nodes) * box_w + (len(nodes) - 1) * gap
    total_h = box_h + pad_y * 2

    title_id = "mech-svg-title"
    desc_id = "mech-svg-desc"
    parts = [
        (
            f'<svg class="mechanism-svg" viewBox="0 0 {total_w} {total_h}" role="img" '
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
        x = pad_x + idx * (box_w + gap)
        y = pad_y
        accent, default_badge = ROLE_COLORS.get(n.stage_role, ("var(--ms-accent)", "Step"))
        badge = (role_badges or {}).get(n.stage_role, default_badge)
        parts.append(
            f'<g class="mech-node">'
            f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="12" '
            f'fill="var(--ms-surface)" stroke="{accent}" stroke-width="3.5"/>'
            f'<rect x="{x}" y="{y}" width="{box_w}" height="28" rx="10" fill="{accent}"/>'
            f'<text x="{x + 12}" y="{y + 19}" fill="#ffffff" font-size="13" font-weight="700">'
            f'{idx + 1}. {html.escape(badge)}</text>'
            f'<text x="{x + 12}" y="{y + 50}" fill="var(--ms-fg)" font-size="15" font-weight="700">'
            f'{html.escape(n.title[:26])}</text>'
        )
        detail_lines = _wrap_lines(n.detail, max_chars=26, max_lines=3)
        for l_idx, line in enumerate(detail_lines):
            parts.append(
                f'<text x="{x + 12}" y="{y + 72 + l_idx * 17}" fill="var(--ms-muted)" font-size="13">'
                f"{html.escape(line)}</text>"
            )
        parts.append("</g>")

        if idx < len(nodes) - 1:
            ax1 = x + box_w + 4
            ax2 = x + box_w + gap - 6
            ay = y + box_h // 2
            parts.append(
                f'<line x1="{ax1}" y1="{ay}" x2="{ax2}" y2="{ay}" '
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
