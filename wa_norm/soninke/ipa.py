"""Broad Soninke Grapheme-to-Phoneme (G2P) converter (Phonetic or French-ortho Soninke -> Broad IPA)."""

from __future__ import annotations

import re

from wa_norm.soninke.normalizer import SoninkeNormConfig, normalize

_SINGLE_IPA = {
    "a": "a",
    "e": "e",
    "i": "i",
    "o": "o",
    "u": "u",
    "b": "b",
    "c": "t͡ʃ",
    "d": "d",
    "f": "f",
    "g": "ɡ",
    "h": "h",
    "j": "d͡ʒ",
    "k": "k",
    "l": "l",
    "m": "m",
    "n": "n",
    "ñ": "ɲ",
    "ɲ": "ɲ",
    "ŋ": "ŋ",
    "p": "p",
    "q": "q",
    "r": "r",
    "s": "s",
    "t": "t",
    "v": "v",
    "w": "w",
    "x": "χ",
    "y": "j",
    "z": "z",
}
_WORD_RE = re.compile(r"([a-zñɲŋ']+)")


def _word_to_ipa(word: str) -> str:
    out: list[str] = []
    n = len(word)
    i = 0
    while i < n:
        ch = word[i]
        if ch == "'":
            i += 1
            continue
        if ch in _SINGLE_IPA and i + 1 < n and word[i + 1] == ch:
            out.append(_SINGLE_IPA[ch] + "ː")
            i += 2
            continue
        out.append(_SINGLE_IPA.get(ch, ch))
        i += 1
    return "".join(out)


def to_ipa(text: str, *, normalize_first: bool = True) -> str:
    """Convert Soninke text (phonetic or French-influenced orthography) into Broad Soninke IPA."""
    if not text:
        return ""
    s = normalize(text, SoninkeNormConfig(clean_corpus=True)) if normalize_first else text
    s = s.lower()
    parts = _WORD_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _word_to_ipa(parts[idx])
    return "".join(parts)


__all__ = ["to_ipa"]
