"""Broad Pan-Fula Grapheme-to-Phoneme (G2P) converter (UNESCO Pan-Fula -> Broad IPA).

Fula orthography is ~95% phonemic across all major dialects (Fuuta Tooro, Fuuta Jaloo,
Maasina, Liptako, Borgu, Niger, Nigeria, Adamawa). This deterministic converter maps
canonical UNESCO Pan-Fula Latin (or Adlam, automatically transliterated first) into
broad phonemic IPA preserving:
  - Implosives: ɓ, ɗ, ƴ -> ɓ, ɗ, ʄ
  - Pre-nasalized stops: mb -> ᵐb, nd -> ⁿd, nj -> ᶮd͡ʒ, ng -> ᵑɡ
  - Palatal & velar nasals: ñ/ɲ -> ɲ, ŋ -> ŋ
  - Affricates: c -> t͡ʃ, j -> d͡ʒ
  - Intervocalic glottal stop: ' -> ʔ
  - Contrastive vowel length (aa -> aː) and consonant gemination (ll -> lː).
"""

from __future__ import annotations

import re

from .adlam import adlam_to_latin, is_adlam
from .normalizer import NormConfig, normalize

_VOWELS = frozenset("aeiou")
_PRENASAL_IPA: dict[str, str] = {
    "mb": "ᵐb",
    "nd": "ⁿd",
    "nj": "ᶮd͡ʒ",
    "ng": "ᵑɡ",
}
_DIGRAPH_IPA: dict[str, str] = {
    "sh": "ʃ",
    "gb": "ɡ͡b",
    "kp": "k͡p",
}
_SINGLE_IPA: dict[str, str] = {
    "a": "a",
    "e": "e",
    "i": "i",
    "o": "o",
    "u": "u",
    "b": "b",
    "ɓ": "ɓ",
    "c": "t͡ʃ",
    "d": "d",
    "ɗ": "ɗ",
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
    "x": "x",
    "y": "j",
    "ƴ": "ʄ",
    "z": "z",
    "'": "ʔ",
}
_WORD_RE = re.compile(r"([a-zɓɗƴŋñɲ']+)")


def _word_to_ipa(word: str) -> str:
    out: list[str] = []
    n = len(word)
    i = 0
    while i < n:
        ch = word[i]

        # Pre-nasalized onset clusters before vowel (mb, nd, nj, ng)
        if i + 1 < n and word[i : i + 2] in _PRENASAL_IPA:
            next_is_vowel = (i + 2 < n) and (word[i + 2] in _VOWELS)
            if next_is_vowel:
                out.append(_PRENASAL_IPA[word[i : i + 2]])
                i += 2
                continue

        # Loanword digraphs (sh, gb, kp)
        if i + 1 < n and word[i : i + 2] in _DIGRAPH_IPA:
            out.append(_DIGRAPH_IPA[word[i : i + 2]])
            i += 2
            continue

        # Long vowels & geminate consonants (aa -> aː, ll -> lː, ɗɗ -> ɗː)
        if ch in _SINGLE_IPA and ch != "'" and i + 1 < n and word[i + 1] == ch:
            out.append(_SINGLE_IPA[ch] + "ː")
            i += 2
            continue

        out.append(_SINGLE_IPA.get(ch, ch))
        i += 1
    return "".join(out)


def to_ipa(text: str, *, normalize_first: bool = True) -> str:
    """Convert Fula text (any Latin convention or Adlam) into Broad Pan-Fula IPA."""
    if not text:
        return ""

    s = adlam_to_latin(text) if is_adlam(text) else text
    if normalize_first:
        s = normalize(s, NormConfig(palatal_nasal="ñ", clean_corpus=True))
    s = s.lower()

    parts = _WORD_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _word_to_ipa(parts[idx])
    return "".join(parts)
