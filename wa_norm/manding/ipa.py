"""Broad Pan-Manding Grapheme-to-Phoneme (G2P) converter (Latin or N'Ko -> Broad IPA)."""

from __future__ import annotations

import re

from wa_norm.manding.normalizer import MandingNormConfig, MandingVariant, normalize

_VOWELS = frozenset("aeiɛuoɔ")
_NASAL_VOWEL_IPA = {
    "a": "ã",
    "e": "ẽ",
    "ɛ": "ɛ̃",
    "i": "ĩ",
    "o": "õ",
    "ɔ": "ɔ̃",
    "u": "ũ",
}
_DIGRAPH_IPA = {
    "gb": "ɡ͡b",
    "kp": "k͡p",
    "sh": "ʃ",
    "kh": "x",
    "rr": "rː",
}
_SINGLE_IPA = {
    "a": "a",
    "e": "e",
    "ɛ": "ɛ",
    "i": "i",
    "o": "o",
    "ɔ": "ɔ",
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
    "ɲ": "ɲ",
    "ñ": "ɲ",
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
    "z": "z",
}
_WORD_RE = re.compile(r"([a-zɛɔɲñŋ']+)")


def _word_to_ipa(word: str, *, nasalize_coda_n: bool = True) -> str:
    out: list[str] = []
    n = len(word)
    i = 0
    while i < n:
        ch = word[i]
        if ch == "'":
            i += 1
            continue

        # Digraphs (gb, kp, sh, rr)
        if i + 1 < n and word[i : i + 2] in _DIGRAPH_IPA:
            out.append(_DIGRAPH_IPA[word[i : i + 2]])
            i += 2
            continue

        # Vowels: long + nasalization
        if ch in _VOWELS:
            is_long = (i + 1 < n) and (word[i + 1] == ch)
            i += 2 if is_long else 1
            # Eastern Manding vowel+n before consonant or end-of-word -> nasal vowel
            if nasalize_coda_n and i < n and word[i] == "n":
                nxt_is_vowel = (i + 1 < n) and (word[i + 1] in _VOWELS)
                if not nxt_is_vowel:
                    out.append(_NASAL_VOWEL_IPA[ch] + ("ː" if is_long else ""))
                    i += 1
                    continue
            out.append(_SINGLE_IPA[ch] + ("ː" if is_long else ""))
            continue

        # Geminate consonants
        if ch in _SINGLE_IPA and i + 1 < n and word[i + 1] == ch:
            out.append(_SINGLE_IPA[ch] + "ː")
            i += 2
            continue

        out.append(_SINGLE_IPA.get(ch, ch))
        i += 1
    return "".join(out)


def to_ipa(
    text: str,
    *,
    variant: MandingVariant = "eastern",
    normalize_first: bool = True,
) -> str:
    """Convert Pan-Manding Latin or N'Ko text into Broad Manding IPA."""
    if not text:
        return ""
    s = normalize(text, MandingNormConfig(variant=variant, clean_corpus=True)) if normalize_first else text
    s = s.lower()
    # Western Mandinka retains explicit velar nasal coda ŋ; Eastern nasalizes post-vocalic n
    nasalize_n = variant == "eastern"
    parts = _WORD_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _word_to_ipa(parts[idx], nasalize_coda_n=nasalize_n)
    return "".join(parts)


__all__ = ["to_ipa"]
