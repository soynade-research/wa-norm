"""wa_norm.wolof: Canonical Wolof orthography normalizer, ASR eval normalizer & Broad IPA G2P.

Preserves official CLAD/Senegalese Wolof orthography:
  - Central vowel `ë` (/ə/), palatal nasal `ñ` (/ɲ/), velar nasal `ŋ` (/ŋ/), uvular `x` (/χ/), `q` (/qː/)
  - Contrastive vowel accents (`é, è, à, ó`) and length (`aa, ee, ii, oo, uu`), geminates (`bb, dd, kk, ll, mm, nn, pp, tt`)
  - Authentic Wolof-French code-switching tokens.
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

_EVAL_PUNCT_RE = re.compile(r"[^\w\sëñŋéèàó']")
_MULTI_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_WORD_RE = re.compile(r"([a-zëñŋéèàó']+)")

_WOLOF_PRENASAL_IPA = {"mb": "ᵐb", "nd": "ⁿd", "nj": "ᶮd͡ʒ", "ng": "ᵑɡ", "mp": "ᵐp", "nt": "ⁿt", "nc": "ᶮc", "nk": "ᵑk", "nq": "ɴq"}
_WOLOF_SINGLE_IPA = {
    "a": "a",
    "à": "aː",
    "e": "ɛ",
    "é": "e",
    "è": "ɛ",
    "ë": "ə",
    "i": "i",
    "o": "ɔ",
    "ó": "o",
    "u": "u",
    "b": "b",
    "c": "c",
    "d": "d",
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
    "q": "qː",
    "r": "r",
    "s": "s",
    "t": "t",
    "v": "v",
    "w": "w",
    "x": "χ",
    "y": "j",
    "z": "z",
}


@dataclass(frozen=True)
class WolofNormConfig:
    """Configuration for Wolof text normalization."""

    unify_palatal_ipa: bool = True  # ɲ -> ñ
    clean_corpus: bool = True
    preserve_newlines: bool = False


def normalize(text: str, config: WolofNormConfig | None = None, **kwargs: object) -> str:
    """Normalize Wolof text into canonical CLAD Senegalese orthography."""
    if not text:
        return ""
    cfg = config if config is not None else WolofNormConfig(**kwargs)  # type: ignore[arg-type]
    if is_arabic(text, min_ratio=0.5):
        return collapse_whitespace(unicodedata.normalize("NFKC", text), preserve_newlines=cfg.preserve_newlines)
    s = strip_corpus_artifacts(text) if cfg.clean_corpus else unicodedata.normalize("NFC", text)
    if cfg.unify_palatal_ipa:
        s = s.replace("ɲ", "ñ").replace("Ɲ", "Ñ")
    return collapse_whitespace(s, preserve_newlines=cfg.preserve_newlines)


def normalize_for_asr_eval(
    text: str,
    *,
    fold_vowel_accents: bool = False,
) -> str:
    """Reproducible ASR evaluation normalizer for Wolof WER/CER."""
    s = normalize(text, WolofNormConfig(clean_corpus=True)).lower()
    if is_arabic(s, min_ratio=0.5):
        return s
    if fold_vowel_accents:
        s = s.replace("é", "e").replace("è", "e").replace("à", "a").replace("ó", "o")
    s = s.replace("-", " ")
    s = _EVAL_PUNCT_RE.sub(" ", s)
    s = re.sub(r"(?<!\w)'|'(?!\w)", " ", s)
    return _MULTI_SPACE_RE.sub(" ", s).strip()


def _word_to_ipa(word: str) -> str:
    out: list[str] = []
    n = len(word)
    i = 0
    while i < n:
        if i + 1 < n and word[i : i + 2] in _WOLOF_PRENASAL_IPA:
            out.append(_WOLOF_PRENASAL_IPA[word[i : i + 2]])
            i += 2
            continue
        ch = word[i]
        if ch in _WOLOF_SINGLE_IPA and i + 1 < n and word[i + 1] == ch:
            base = _WOLOF_SINGLE_IPA[ch].rstrip("ː")
            out.append(base + "ː")
            i += 2
            continue
        out.append(_WOLOF_SINGLE_IPA.get(ch, ch))
        i += 1
    return "".join(out)


def to_ipa(text: str, *, normalize_first: bool = True) -> str:
    """Convert Wolof text into Broad Wolof IPA."""
    if not text:
        return ""
    s = normalize(text) if normalize_first else unicodedata.normalize("NFC", text)
    s = s.lower()
    parts = _WORD_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _word_to_ipa(parts[idx])
    return "".join(parts)


__all__ = ["WolofNormConfig", "normalize", "normalize_for_asr_eval", "to_ipa"]
