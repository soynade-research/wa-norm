"""Lossless bidirectional UNESCO Pan-Fula Latin <-> Adlam (U+1E900-U+1E95F) transliterator.

Follows the official Unicode 12.0+ Adlam standard:
  - Full capital (U+1E900-U+1E921) and lowercase (U+1E922-U+1E943) letter pairs
  - Pre-nasalized stops via U+1E94B ADLAM NASALIZATION MARK:
      mb -> 𞤲𞥋𞤦, nd -> 𞤲𞥋𞤣, nj -> 𞤲𞥋𞤶, ng -> 𞤲𞥋𞤺
    (adlam_to_latin also cleanly decodes legacy/informal 𞤥𞤦 / 𞤲𞤦)
  - Vowel length via U+1E944 ADLAM ALIF LENGTHENER (aa -> 𞤢𞥄) and
    U+1E945 ADLAM VOWEL LENGTHENER (ee/ii/oo/uu -> 𞤫𞥅/𞤭𞥅/𞤮𞥅/𞤵𞥅)
  - Consonant gemination via U+1E946 ADLAM GEMINATION MARK (ll -> 𞤤𞥆, ɓɓ -> 𞤩𞥆, etc.)
  - Intervocalic glottal stop via U+1E947 ADLAM HAMZA (wi'i -> 𞤱𞤭𞥇𞤭)
  - Native Adlam loanword letters: v (𞤾), x (𞤿), gb (𞥀), z (𞥁), kp (𞥂), sh (𞥃), q (𞤹)
  - Optional Adlam digits (𞥐-𞥙) and initial question/exclamation punctuation (𞥟, 𞥞).
"""

from __future__ import annotations

import re
import unicodedata

from .normalizer import NormConfig, normalize

# Unicode Adlam combining/modifier code points
ALIF_LENGTHENER = "\U0001E944"  # 𞥄 (for Alif / a)
VOWEL_LENGTHENER = "\U0001E945"  # 𞥅 (for e, i, o, u)
GEMINATION_MARK = "\U0001E946"  # 𞥆
HAMZA = "\U0001E947"  # 𞥇 (glottal stop)
NASALIZATION_MARK = "\U0001E94B"  # 𞥋 (between nun and b/d/j/g for mb/nd/nj/ng)

# Lowercase single-letter UNESCO Latin -> Adlam small letter
_LATIN_TO_ADLAM_LOWER: dict[str, str] = {
    "a": "\U0001E922",  # 𞤢
    "d": "\U0001E923",  # 𞤣
    "l": "\U0001E924",  # 𞤤
    "m": "\U0001E925",  # 𞤥
    "b": "\U0001E926",  # 𞤦
    "s": "\U0001E927",  # 𞤧
    "p": "\U0001E928",  # 𞤨
    "ɓ": "\U0001E929",  # 𞤩
    "r": "\U0001E92A",  # 𞤪
    "e": "\U0001E92B",  # 𞤫
    "f": "\U0001E92C",  # 𞤬
    "i": "\U0001E92D",  # 𞤭
    "o": "\U0001E92E",  # 𞤮
    "ɗ": "\U0001E92F",  # 𞤯
    "ƴ": "\U0001E930",  # 𞤰
    "w": "\U0001E931",  # 𞤱
    "n": "\U0001E932",  # 𞤲
    "k": "\U0001E933",  # 𞤳
    "y": "\U0001E934",  # 𞤴
    "u": "\U0001E935",  # 𞤵
    "j": "\U0001E936",  # 𞤶
    "c": "\U0001E937",  # 𞤷
    "h": "\U0001E938",  # 𞤸
    "q": "\U0001E939",  # 𞤹
    "g": "\U0001E93A",  # 𞤺
    "ñ": "\U0001E93B",  # 𞤻
    "ɲ": "\U0001E93B",  # 𞤻 (alias)
    "t": "\U0001E93C",  # 𞤼
    "ŋ": "\U0001E93D",  # 𞤽
    "v": "\U0001E93E",  # 𞤾
    "x": "\U0001E93F",  # 𞤿
    "z": "\U0001E941",  # 𞥁
}

# Uppercase single-letter UNESCO Latin -> Adlam capital letter (offset -0x22 from small)
_LATIN_TO_ADLAM_UPPER: dict[str, str] = {
    k.upper(): chr(ord(v) - 0x22) for k, v in _LATIN_TO_ADLAM_LOWER.items() if k != "ɲ"
}
_LATIN_TO_ADLAM_UPPER["Ɲ"] = "\U0001E919"  # 𞤙

# Loanword digraphs with dedicated Adlam letters
_LATIN_DIGRAPH_TO_ADLAM_LOWER: dict[str, str] = {
    "gb": "\U0001E940",  # 𞥀 GBE
    "kp": "\U0001E942",  # 𞥂 KPO
    "sh": "\U0001E943",  # 𞥃 SHA
}
_LATIN_DIGRAPH_TO_ADLAM_UPPER: dict[str, str] = {
    k: chr(ord(v) - 0x22) for k, v in _LATIN_DIGRAPH_TO_ADLAM_LOWER.items()
}

# Pre-nasalized clusters (syllable-onset / morpheme-level standard)
_PRENASAL_SECOND: dict[str, tuple[str, str]] = {
    "mb": ("b", "\U0001E926"),  # 𞤦
    "nd": ("d", "\U0001E923"),  # 𞤣
    "nj": ("j", "\U0001E936"),  # 𞤶
    "ng": ("g", "\U0001E93A"),  # 𞤺
}

# Reverse maps (Adlam -> UNESCO Latin)
_ADLAM_TO_LATIN_LOWER: dict[str, str] = {
    v: k for k, v in _LATIN_TO_ADLAM_LOWER.items() if k != "ɲ"
}
_ADLAM_TO_LATIN_LOWER.update({v: k for k, v in _LATIN_DIGRAPH_TO_ADLAM_LOWER.items()})
_ADLAM_TO_LATIN_UPPER: dict[str, str] = {
    chr(ord(k) - 0x22): (v.capitalize() if len(v) > 1 else v.upper())
    for k, v in _ADLAM_TO_LATIN_LOWER.items()
}

_VOWELS = frozenset("aeiou")
_GEMINABLE_CONSONANTS = frozenset("bdlmpsɓrfɗƴwnkyjchgñtŋvxzq")
_ADLAM_DIGIT_ZERO = 0x1E950
_ADLAM_BLOCK_RE = re.compile(r"[\U0001E900-\U0001E95F]")
_WORD_RE = re.compile(r"([A-Za-zɓɗƴŋñɲƁƊƳŊÑƝ']+)")


def is_adlam(text: str) -> bool:
    """Return True if text contains any character in the Unicode Adlam block (U+1E900-U+1E95F)."""
    return bool(_ADLAM_BLOCK_RE.search(text))


def _encode_word_to_adlam(
    word: str,
    *,
    use_diacritics: bool = True,
    use_prenasal_mark: bool = True,
) -> str:
    out: list[str] = []
    n = len(word)
    i = 0
    while i < n:
        ch = word[i]
        low = ch.lower()
        is_up = ch.isupper()

        # Glottal stop apostrophe -> Adlam Hamza
        if ch == "'":
            out.append(HAMZA)
            i += 1
            continue

        # Pre-nasalized clusters: mb, nd, nj, ng (when followed by a vowel, standard Fula onset)
        if use_prenasal_mark and i + 1 < n:
            pair = word[i : i + 2].lower()
            next_is_vowel = (i + 2 < n) and (word[i + 2].lower() in _VOWELS)
            if pair in _PRENASAL_SECOND and next_is_vowel:
                nun = "\U0001E910" if is_up else "\U0001E932"  # 𞤐 / 𞤲
                _, second_small = _PRENASAL_SECOND[pair]
                second_char = chr(ord(second_small) - 0x22) if word[i + 1].isupper() else second_small
                out.append(nun + NASALIZATION_MARK + second_char)
                i += 2
                continue

        # Loanword digraphs: gb, kp, sh
        if i + 1 < n:
            pair = word[i : i + 2].lower()
            if pair in _LATIN_DIGRAPH_TO_ADLAM_LOWER:
                mapped = _LATIN_DIGRAPH_TO_ADLAM_UPPER[pair] if is_up else _LATIN_DIGRAPH_TO_ADLAM_LOWER[pair]
                # Geminated digraph (rare)
                out.append(mapped)
                i += 2
                continue

        # Long vowels: aa -> 𞤢𞥄, ee/ii/oo/uu -> V + 𞥅
        if use_diacritics and low in _VOWELS and i + 1 < n and word[i + 1].lower() == low:
            base = _LATIN_TO_ADLAM_UPPER[ch] if is_up else _LATIN_TO_ADLAM_LOWER[low]
            lengthener = ALIF_LENGTHENER if low == "a" else VOWEL_LENGTHENER
            out.append(base + lengthener)
            i += 2
            continue

        # Geminate consonants: ll -> 𞤤𞥆, ɓɓ -> 𞤩𞥆, etc.
        if (
            use_diacritics
            and low in _GEMINABLE_CONSONANTS
            and i + 1 < n
            and word[i + 1].lower() == low
        ):
            base = _LATIN_TO_ADLAM_UPPER[ch] if is_up else _LATIN_TO_ADLAM_LOWER[low]
            out.append(base + GEMINATION_MARK)
            i += 2
            continue

        # Standard single letter
        if is_up and ch in _LATIN_TO_ADLAM_UPPER:
            out.append(_LATIN_TO_ADLAM_UPPER[ch])
        elif low in _LATIN_TO_ADLAM_LOWER:
            out.append(_LATIN_TO_ADLAM_LOWER[low])
        else:
            # Pass through non-Fula Latin letters (e.g. French accented é/è/ç) unchanged
            out.append(ch)
        i += 1

    return "".join(out)


def latin_to_adlam(
    text: str,
    *,
    normalize_first: bool = True,
    use_diacritics: bool = True,
    use_prenasal_mark: bool = True,
    convert_digits: bool = False,
) -> str:
    """Convert UNESCO Pan-Fula Latin text into standard Unicode Adlam (U+1E900-U+1E95F).

    Args:
        text: Input Fula Latin string.
        normalize_first: If True, runs canonical UNESCO `normalize()` before transliterating.
        use_diacritics: Emit official Adlam vowel lengtheners (𞥄/𞥅) and gemination (𞥆).
        use_prenasal_mark: Emit official U+1E94B nasalization mark for mb/nd/nj/ng onsets.
        convert_digits: If True, also maps ASCII 0-9 -> Adlam digits 𞥐-𞥙.
    """
    if not text:
        return ""

    s = normalize(text, NormConfig(palatal_nasal="ñ", clean_corpus=True)) if normalize_first else unicodedata.normalize("NFC", text)

    parts = _WORD_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _encode_word_to_adlam(
            parts[idx],
            use_diacritics=use_diacritics,
            use_prenasal_mark=use_prenasal_mark,
        )
    res = "".join(parts)

    if convert_digits:
        res = "".join(chr(_ADLAM_DIGIT_ZERO + int(c)) if "0" <= c <= "9" else c for c in res)

    return res


def adlam_to_latin(
    text: str,
    *,
    palatal_nasal: str = "ñ",
) -> str:
    """Convert Unicode Adlam (U+1E900-U+1E95F) text losslessly into UNESCO Pan-Fula Latin.

    Handles both Unicode 12.0+ nasalization marks (𞤲𞥋𞤦 -> mb, 𞤲𞥋𞤣 -> nd, 𞤲𞥋𞤶 -> nj, 𞤲𞥋𞤺 -> ng),
    vowel lengtheners (𞥄, 𞥅), gemination (𞥆), hamza (𞥇 -> '), Adlam digits (𞥐-𞥙),
    and initial exclamation/question marks (𞥞, 𞥟).
    """
    if not text:
        return ""

    s = unicodedata.normalize("NFC", text)
    out: list[str] = []
    n = len(s)
    i = 0

    while i < n:
        ch = s[i]

        # Adlam digits 𞥐-𞥙 -> ASCII 0-9
        cp = ord(ch)
        if _ADLAM_DIGIT_ZERO <= cp <= _ADLAM_DIGIT_ZERO + 9:
            out.append(str(cp - _ADLAM_DIGIT_ZERO))
            i += 1
            continue

        # Initial Adlam punctuation (strip mirrored initial marks; standard ?/! remain)
        if ch in ("\U0001E95E", "\U0001E95F"):
            i += 1
            continue

        # Pre-nasalized cluster: 𞤐/𞤲 + 𞥋 + consonant (b/d/j/g)
        if ch in ("\U0001E910", "\U0001E932") and i + 2 < n and s[i + 1] == NASALIZATION_MARK:
            nxt = s[i + 2]
            nxt_lat = _ADLAM_TO_LATIN_UPPER.get(nxt) or _ADLAM_TO_LATIN_LOWER.get(nxt) or nxt
            nasal_letter = "m" if nxt_lat.lower() == "b" else "n"
            if ch == "\U0001E910":  # capital nun
                nasal_letter = nasal_letter.upper()
            out.append(nasal_letter + nxt_lat)
            i += 3
            continue

        # Stray nasalization mark
        if ch == NASALIZATION_MARK:
            i += 1
            continue

        # Hamza -> glottal stop apostrophe
        if ch == HAMZA:
            out.append("'")
            i += 1
            continue

        # Vowel lengthener or gemination mark applied to previous letter
        if ch in (ALIF_LENGTHENER, VOWEL_LENGTHENER, GEMINATION_MARK):
            if out:
                prev = out[-1]
                # Preserve ALL-CAPS words (e.g. YEESU, MIIN, JALLO) vs Titlecase (e.g. Aamadu):
                # emit uppercase if prev is uppercase AND either neighbor letter in the word is uppercase.
                prev_is_upper = len(prev) == 1 and prev.isupper()
                prev_neighbor_upper = len(out) >= 2 and len(out[-2]) == 1 and out[-2].isupper()
                next_neighbor_upper = (i + 1 < n) and (s[i + 1] in _ADLAM_TO_LATIN_UPPER)
                if prev_is_upper and (prev_neighbor_upper or next_neighbor_upper):
                    out.append(prev.upper())
                else:
                    out.append(prev.lower() if len(prev) == 1 else prev[-1].lower())
            i += 1
            continue

        # Standard Adlam letter
        if ch in _ADLAM_TO_LATIN_UPPER:
            lat = _ADLAM_TO_LATIN_UPPER[ch]
            if lat == "Ñ" and palatal_nasal == "ɲ":
                lat = "Ɲ"
            elif lat == "Ñ" and palatal_nasal == "ny":
                lat = "Ny"
            out.append(lat)
        elif ch in _ADLAM_TO_LATIN_LOWER:
            lat = _ADLAM_TO_LATIN_LOWER[ch]
            if lat == "ñ" and palatal_nasal in ("ɲ", "ny"):
                lat = palatal_nasal
            out.append(lat)
        else:
            out.append(ch)
        i += 1

    return "".join(out)
