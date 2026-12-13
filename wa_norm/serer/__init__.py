"""wa_norm.serer: Canonical Seereer-Siin orthography normalizer, ASR eval normalizer & Broad IPA G2P.

Grounded in official Senegalese Seereer orthography and public speech corpora (e.g., OpenSLR SLR151):
  - Preserves all 4 Serer implosives (`ɓ, ɗ, ƴ, ƥ` — including voiceless bilabial implosive `ƥ` U+01A5),
    palatal nasal `ñ`, velar nasal `ŋ`, uvulars `q, x`, and contrastive vowel length (`aa, ee, ii, oo, uu`).
  - Fixes keyboard lookalikes (`đ/ð -> ɗ`, `ɲ -> ñ`) without erasing French code-switching tokens.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from wa_norm.common import (
    collapse_whitespace,
    is_arabic,
    strip_corpus_artifacts,
)

_LOOKALIKE_MAP = str.maketrans({"đ": "ɗ", "Đ": "Ɗ", "ð": "ɗ", "Ð": "Ɗ", "ɲ": "ñ", "Ɲ": "Ñ"})
_IMPLOSIVE_FOLD_MAP = str.maketrans({"ɓ": "b", "ɗ": "d", "ƴ": "y", "ƥ": "p", "Ɓ": "B", "Ɗ": "D", "Ƴ": "Y", "Ƥ": "P"})
_EVAL_PUNCT_RE = re.compile(r"[^\w\sɓɗƴƥŋñéèà']")
_MULTI_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_WORD_RE = re.compile(r"([a-zɓɗƴƥŋñ']+)")

_SERER_PRENASAL_IPA = {"mb": "ᵐb", "nd": "ⁿd", "nj": "ᶮɟ", "ng": "ᵑɡ"}
_SERER_SINGLE_IPA = {
    "a": "a",
    "e": "e",
    "i": "i",
    "o": "o",
    "u": "u",
    "b": "b",
    "ɓ": "ɓ",
    "c": "c",
    "d": "d",
    "ɗ": "ɗ",
    "f": "f",
    "g": "ɡ",
    "h": "h",
    "j": "ɟ",
    "k": "k",
    "l": "l",
    "m": "m",
    "n": "n",
    "ñ": "ɲ",
    "ŋ": "ŋ",
    "p": "p",
    "ƥ": "ƥ",
    "q": "q",
    "r": "r",
    "s": "s",
    "t": "t",
    "v": "v",
    "w": "w",
    "x": "χ",
    "y": "j",
    "ƴ": "ʄ",
    "z": "z",
}


@dataclass(frozen=True)
class SererNormConfig:
    """Configuration for Serer (Seereer-Siin) text normalization."""

    fix_keyboard_lookalikes: bool = True  # đ/ð -> ɗ, ɲ -> ñ
    clean_corpus: bool = True
    preserve_newlines: bool = False


def normalize(text: str, config: SererNormConfig | None = None, **kwargs: object) -> str:
    """Normalize Serer text into canonical Senegalese Seereer orthography."""
    if not text:
        return ""
    cfg = config if config is not None else SererNormConfig(**kwargs)  # type: ignore[arg-type]
    if is_arabic(text, min_ratio=0.5):
        return collapse_whitespace(unicodedata.normalize("NFKC", text), preserve_newlines=cfg.preserve_newlines)
    s = strip_corpus_artifacts(text) if cfg.clean_corpus else unicodedata.normalize("NFC", text)
    if cfg.fix_keyboard_lookalikes:
        s = s.translate(_LOOKALIKE_MAP)
    return collapse_whitespace(s, preserve_newlines=cfg.preserve_newlines)


def normalize_for_asr_eval(
    text: str,
    *,
    preserve_implosives: bool = True,
) -> str:
    """Reproducible ASR evaluation normalizer for Serer WER/CER."""
    s = normalize(text, SererNormConfig(clean_corpus=True)).lower()
    if is_arabic(s, min_ratio=0.5):
        return s
    if not preserve_implosives:
        s = s.translate(_IMPLOSIVE_FOLD_MAP)
    s = s.replace("-", " ")
    s = _EVAL_PUNCT_RE.sub(" ", s)
    s = re.sub(r"(?<!\w)'|'(?!\w)", " ", s)
    return _MULTI_SPACE_RE.sub(" ", s).strip()


def _word_to_ipa(word: str) -> str:
    out: list[str] = []
    n = len(word)
    i = 0
    while i < n:
        if i + 1 < n and word[i : i + 2] in _SERER_PRENASAL_IPA:
            out.append(_SERER_PRENASAL_IPA[word[i : i + 2]])
            i += 2
            continue
        ch = word[i]
        if ch in _SERER_SINGLE_IPA and i + 1 < n and word[i + 1] == ch:
            out.append(_SERER_SINGLE_IPA[ch] + "ː")
            i += 2
            continue
        out.append(_SERER_SINGLE_IPA.get(ch, ch))
        i += 1
    return "".join(out)


def to_ipa(text: str, *, normalize_first: bool = True) -> str:
    """Convert Serer text into Broad Seereer IPA."""
    if not text:
        return ""
    s = normalize(text) if normalize_first else unicodedata.normalize("NFC", text)
    s = s.lower()
    parts = _WORD_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _word_to_ipa(parts[idx])
    return "".join(parts)


__all__ = ["SererNormConfig", "normalize", "normalize_for_asr_eval", "to_ipa"]
