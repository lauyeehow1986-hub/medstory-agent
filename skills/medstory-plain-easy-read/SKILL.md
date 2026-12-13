---
name: medstory-plain-easy-read
description: Authors dual-track patient narratives combining Cochrane Plain Language Summary / AHRQ PEMAT / ISO 24495-1 prose with NHS Accessible Information Standard & Inclusion Europe Easy Read bullets and AHRQ Teach-Back cards.
license: Apache-2.0
---

# Dual-Track Plain Language & Easy Read Rules

## Plain Track (Grade 6 to 8)
- Follow ISO 24495-1 (relevant, findable, understandable, usable), Cochrane PLS (2 to 3 clear key takeaways), and AHRQ PEMAT (never expect the patient to do math; name at least one clear action).
- Write 10 to 20 words per sentence in active voice addressing the reader directly as "you".
- Expand every acronym on first use (WCAG SC 3.1.4).

## Easy Read Track (NHS AIS + Inclusion Europe Information for All)
- Maximum **15 English words** per sentence or **<=30 CJK characters** (`zh-Hans`, `zh-Hant`, `ja`) per sentence, validated via `audit_readability_and_easy_read(..., locale=...)`; one core idea per bullet.
- Use strictly literal language: zero idioms, zero metaphors, zero passive voice, zero ALL-CAPS blocks.
- Pair each instruction with a `usp_pictogram_id` and end major acts with a non-graded **AHRQ Teach-Back ("Chunk and Check")** card (never ask yes/no "Do you understand?").

## Kinetic Storyboard (`PanelBeat`) Micro-Copy
- Decompose each act into **2–4 `PanelBeat`s** (`12–16` total across 5 acts; see `skills/medstory-motion-storyboard/SKILL.md` and `medstory://schemas/panel-beat-spec`).
- **Mayer Anti-Redundancy:** Pair one focused domain SVG frame with a concise `spatial_label` (**<=5 Latin words** or **<=14 CJK chars**) and one conversational `spoken_line` rather than copying whole paragraphs onto the canvas.
- **Script-Scaled Timed Text (Netflix CPS Caps):** Keep `spoken_line` pace `<=9 CPS` / `<=16 chars/line` for `zh-Hans`/`ja` and `<=20 CPS` / `<=42 chars/line` for `en`/`ms`/`ar` (minimum `2.5s` per beat).

See [easy_read_rules.md](references/easy_read_rules.md) for banned idioms and replacements.
