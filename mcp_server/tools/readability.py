from __future__ import annotations

import re
from typing import Any

# English clinical idioms proven to cause fatal mistranslations (Khoong et al., JAMA Intern Med 2019)
BANNED_CLINICAL_IDIOMS_EN: dict[str, str] = {
    r"\bhold\s+(?:the\s+|your\s+)?[a-z\s]{0,25}(?:medicine|medication|pill|drug|tablet)": (
        "Replace 'hold [medicine]' with 'temporarily stop taking [medicine]'"
    ),
    r"\bpass\s+out\b": "Replace 'pass out' with 'faint or lose consciousness'",
    r"\b(?:the\s+)?ED\b": "Replace 'ED' with 'emergency room'",
    r"\bBID\b": "Replace 'BID' with 'twice a day'",
    r"\bQID\b": "Replace 'QID' with 'four times a day'",
    r"\bPRN\b": "Replace 'PRN' with 'as needed'",
    r"\bnegative\s+(?:test|result)\b": "Replace 'negative test' with 'test showed no disease'",
    r"\bpositive\s+(?:test|result)\b": "Replace 'positive test' with 'test found the condition'",
}

# Locale-specific clinical mistranslation & jargon traps (C-PEMAT-P / multilingual ED audits)
LOCALE_BANNED_PATTERNS: dict[str, dict[str, str]] = {
    "zh": {
        r"教育部": "Mistranslated 'ED' as '教育部' (education department); use '急诊室' (emergency room).",
        r"保持服用.*暂停|继续服用.*停药": "Contradictory stop/continue wording in Chinese instruction.",
        r"\b(?:BID|QID|PRN|ED)\b": "Unexpanded English clinical abbreviation inside Chinese patient text.",
    },
    "ms": {
        r"\b(?:BID|QID|PRN|ED)\b": "Unexpanded clinical abbreviation in Malay text; write full Malay phrase.",
        r"jabatan\s+pendidikan": "Mistranslated 'ED' as 'jabatan pendidikan'; use 'jabatan kecemasan'.",
    },
    "ta": {
        r"\b(?:BID|QID|PRN|ED)\b": "Unexpanded clinical abbreviation in Tamil text; write full Tamil phrase.",
        r"கல்வித்\s*துறை": "Mistranslated 'ED' as 'கல்வித் துறை' (education department); use 'அவசர சிகிச்சைப் பிரிவு' (emergency room).",
    },
    "es": {
        r"si\s+pasa\s+afuera": "Mistranslated 'pass out' as 'si pasa afuera'; use 'si se desmaya'.",
        r"\b(?:BID|QID|PRN|ED)\b": "Unexpanded English abbreviation in Spanish text; use plain Spanish.",
    },
    "ar": {
        r"\b(?:BID|QID|PRN|ED)\b": "Unexpanded English abbreviation in Arabic text; write full Arabic phrase.",
    },
}

PASSIVE_VOICE_RE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+\w+(?:ed|en)\b", re.IGNORECASE)
ALL_CAPS_WORD_RE = re.compile(r"\b[A-Z]{4,}\b")
ALLOWED_ACRONYMS = {"WHO", "NHS", "FDA", "LDL", "HDL", "BMI", "ECG", "MRI", "HIV", "DNA", "RNA", "CPR", "COPD"}
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff]")


def _fallback_fk_grade(text: str) -> float:
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    words = re.findall(r"[A-Za-z]+", text)
    if not sentences or not words:
        return 0.0
    syllables = sum(max(1, len(re.findall(r"[aeiouy]+", w.lower()))) for w in words)
    return round(0.39 * (len(words) / len(sentences)) + 11.8 * (syllables / len(words)) - 15.59, 2)


def audit_readability_and_easy_read(
    plain_blocks: list[str],
    easy_read_blocks: list[str],
    max_plain_fk_grade: float = 8.0,
    max_easy_read_words_per_sentence: int = 15,
    locale: str = "en",
    max_cjk_easy_read_chars_per_sentence: int = 30,
) -> dict[str, Any]:
    """
    Locale-aware readability and Easy Read auditor:
      - English ('en'): Flesch-Kincaid & SMOG via textstat + WCAG 3.1.5 + English idiom/passive/ALL-CAPS checks.
      - CJK ('zh-Hans', 'zh-Hant', 'ja'): CJK sentence character-length caps (C-PEMAT-P chunking) + clinical trap regexes.
      - Multilingual ('ms', 'ta', 'es', 'ar'): Word-count cap + locale-specific clinical mistranslation trap checks.
    """
    primary_lang = locale.strip().lower().split("-")[0]
    plain_text = " ".join(plain_blocks).strip()
    plain_violations: list[str] = []
    easy_violations: list[str] = []
    fk_grade: float | None = None
    smog_index: float | None = None

    if primary_lang == "en":
        try:
            import textstat
            fk_grade = round(float(textstat.flesch_kincaid_grade(plain_text)), 2) if plain_text else 0.0
            smog_index = round(float(textstat.smog_index(plain_text)), 2) if plain_text else 0.0
        except (ImportError, LookupError, OSError, ValueError, RuntimeError):
            fk_grade = _fallback_fk_grade(plain_text)
            smog_index = fk_grade

        if fk_grade > max_plain_fk_grade:
            plain_violations.append(
                f"Plain track Flesch-Kincaid Grade is {fk_grade} (exceeds WCAG 3.1.5 / Cochrane target <= {max_plain_fk_grade})."
            )

        for idx, block in enumerate(plain_blocks):
            for pattern, advice in BANNED_CLINICAL_IDIOMS_EN.items():
                if re.search(pattern, block, re.IGNORECASE):
                    plain_violations.append(f"Plain block {idx + 1}: {advice}")

        for idx, bullet in enumerate(easy_read_blocks):
            sentences = [s.strip() for s in re.split(r"[.!?]+", bullet) if s.strip()]
            for s in sentences:
                word_count = len(re.findall(r"[A-Za-z0-9'-]+", s))
                if word_count > max_easy_read_words_per_sentence:
                    easy_violations.append(
                        f"Easy Read item {idx + 1} has {word_count} words (max {max_easy_read_words_per_sentence}): '{s}'"
                    )
            for pattern, advice in BANNED_CLINICAL_IDIOMS_EN.items():
                if re.search(pattern, bullet, re.IGNORECASE):
                    easy_violations.append(f"Easy Read item {idx + 1}: {advice}")
            if PASSIVE_VOICE_RE.search(bullet):
                easy_violations.append(f"Easy Read item {idx + 1} uses passive voice; rewrite in active voice: '{bullet}'")
            caps = [w for w in ALL_CAPS_WORD_RE.findall(bullet) if w not in ALLOWED_ACRONYMS]
            if caps:
                easy_violations.append(f"Easy Read item {idx + 1} uses ALL-CAPS words {caps} (violates BDA/Inclusion Europe).")

    elif primary_lang in ("zh", "ja"):
        locale_patterns = LOCALE_BANNED_PATTERNS.get(primary_lang, {})
        for idx, block in enumerate(plain_blocks):
            for pat, msg in locale_patterns.items():
                if re.search(pat, block, re.IGNORECASE):
                    plain_violations.append(f"Plain block {idx + 1} ({locale}): {msg}")

        for idx, bullet in enumerate(easy_read_blocks):
            sentences = [s.strip() for s in re.split(r"[。！？!?]+", bullet) if s.strip()]
            for s in sentences:
                cjk_len = len(CJK_CHAR_RE.findall(s))
                if cjk_len > max_cjk_easy_read_chars_per_sentence:
                    easy_violations.append(
                        f"Easy Read item {idx + 1} ({locale}) has {cjk_len} CJK chars (max {max_cjk_easy_read_chars_per_sentence}): '{s}'"
                    )
            for pat, msg in locale_patterns.items():
                if re.search(pat, bullet, re.IGNORECASE):
                    easy_violations.append(f"Easy Read item {idx + 1} ({locale}): {msg}")

    else:
        locale_patterns = LOCALE_BANNED_PATTERNS.get(primary_lang, {})
        for idx, block in enumerate(plain_blocks):
            for pat, msg in locale_patterns.items():
                if re.search(pat, block, re.IGNORECASE):
                    plain_violations.append(f"Plain block {idx + 1} ({locale}): {msg}")

        for idx, bullet in enumerate(easy_read_blocks):
            sentences = [s.strip() for s in re.split(r"[.!?؟]+", bullet) if s.strip()]
            for s in sentences:
                tokens = [t for t in s.split() if t.strip()]
                if len(tokens) > max_easy_read_words_per_sentence:
                    easy_violations.append(
                        f"Easy Read item {idx + 1} ({locale}) has {len(tokens)} words (max {max_easy_read_words_per_sentence}): '{s}'"
                    )
            for pat, msg in locale_patterns.items():
                if re.search(pat, bullet, re.IGNORECASE):
                    easy_violations.append(f"Easy Read item {idx + 1} ({locale}): {msg}")

    return {
        "locale": locale,
        "passed": (len(plain_violations) == 0 and len(easy_violations) == 0),
        "flesch_kincaid_grade": fk_grade,
        "smog_index": smog_index,
        "plain_violations": plain_violations,
        "easy_read_violations": easy_violations,
    }
