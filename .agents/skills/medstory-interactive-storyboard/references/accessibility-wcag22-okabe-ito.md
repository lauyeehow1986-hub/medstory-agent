# Accessibility (WCAG 2.2 AA), Color Universal Design & Touch Parity Reference

## 1. Okabe–Ito Colorblind-Safe Palette (Nature Methods Standard)
Always pair color with redundant shape/pattern + live text label (WCAG 1.4.1).

| Token | Hex | Recommended Clinical Semantic Role |
|---|---|---|
| `--oi-orange` | `#E69F00` | Warning / Elevated Risk / Caution |
| `--oi-skyblue` | `#56B4E9` | Comparator / Baseline / Supportive Info |
| `--oi-green` | `#009E73` | Protective / Positive Clinical Outcome |
| `--oi-yellow` | `#F0E442` | Accent Fill (pair strictly with `#000000` ink!) |
| `--oi-blue` | `#0072B2` | Primary Mechanism / Intervention Arm |
| `--oi-vermillion` | `#D55E00` | Red Flag / Adverse Event / Urgent Action |
| `--oi-purple` | `#CC79A7` | Subgroup / Active-Recall Minigame Accent |
| `--oi-black` | `#000000` | High-contrast labels, outlines, primary ink |

## 2. WCAG 2.2 AA Mandatory Rules
- **1.4.3 Contrast**: ≥ 4.5:1 normal text; ≥ 3.0:1 large text / UI borders (1.4.11).
- **1.4.5 Images of Text**: Keep all labels/numbers as live HTML/SVG text overlays, never rasterized AI text.
- **1.4.13 Hover/Focus**: Popovers must be **Dismissible (`Esc`)**, **Hoverable**, and **Persistent**.
- **2.5.8 Target Size**: ≥ 24 × 24 CSS px minimum (≥ 44 × 44 px recommended for mobile touch).
- **Reduced Motion**: Honor `@media (prefers-reduced-motion: reduce)` with instant state swaps.
- **ARIA Semantics**: `role="graphics-document"` with `aria-labelledby`/`aria-describedby` + a **Screen-Reader List View** toggle.
