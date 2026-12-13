"""Bidirectional N'Ko (U+07C0-U+07FF) <-> Pan-Manding Latin transliterator.

Follows the official Unicode N'Ko standard (Solomana Kante's 1949 orthography) and is empirically
verified against real N'Ko corpora (`google/smol` `en_nqo` smolsent, gatitos, smoldoc):
  - Full 7-vowel system: ߊ(a), ߋ(e), ߌ(i), ߍ(ɛ), ߎ(u), ߏ(o), ߐ(ɔ)
  - Syllabic nasal: ߒ(n)
  - Cluster joiner (dagbasinna): ߑ (e.g. ߓߑߟ -> bl)
  - All 18 native consonants + woloso nasalized letters (ߠ -> n, ߧ -> ɲ)
  - Foreign/extended consonants via U+07F3 double-dot above (ߜ߳ -> g, ߖ߳ -> z, ߝ߳ -> v, ߛ߳ -> sh, ߞ߳ -> q)
  - Combining tone + vowel-length marks: short tones (߫, ߬, ߭) vs long tones (߮, ߯, ߰, ߱ -> aa, ee, ii, ɛɛ, uu, oo, ɔɔ)
  - Combining nasalization mark (߲ -> post-vocalic n / ŋ) in any combining order (ߊ߲߯ or ߊ߲߯)
  - Tone elision apostrophes (ߴ, ߵ -> '), N'Ko digits (߀-߉ -> 0-9), and punctuation (߸ -> ',', ߹ -> '!', ؟ -> '?').
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from wa_norm.common import is_nko

PalatalStyle = Literal["ɲ", "ñ", "ny"]

# Unicode N'Ko code points
NKO_DIGIT_ZERO = 0x07C0
NKO_DAGBASINNA = "\u07D1"  # ߑ (vowel-elision consonant cluster joiner)
NKO_SYLLABIC_N = "\u07D2"  # ߒ
NKO_SHORT_HIGH = "\u07EB"  # ߫
NKO_SHORT_LOW = "\u07EC"  # ߬
NKO_SHORT_RISING = "\u07ED"  # ߭
NKO_LONG_DESC = "\u07EE"  # ߮
NKO_LONG_HIGH = "\u07EF"  # ߯
NKO_LONG_LOW = "\u07F0"  # ߰
NKO_LONG_RISING = "\u07F1"  # ߱
NKO_NASAL = "\u07F2"  # ߲
NKO_DOUBLE_DOT = "\u07F3"  # ߳ (foreign/extended sound modifier)
NKO_HIGH_APOS = "\u07F4"  # ߴ
NKO_LOW_APOS = "\u07F5"  # ߵ
NKO_COMMA = "\u07F8"  # ߸
NKO_EXCL = "\u07F9"  # ߹
NKO_LAJANYALAN = "\u07FA"  # ߺ (decorative extender)
NKO_DANTAYALAN = "\u07FD"  # ߽ (abbreviation mark)

_NKO_COMBINING = frozenset(
    {
        NKO_SHORT_HIGH,
        NKO_SHORT_LOW,
        NKO_SHORT_RISING,
        NKO_LONG_DESC,
        NKO_LONG_HIGH,
        NKO_LONG_LOW,
        NKO_LONG_RISING,
        NKO_NASAL,
        NKO_DOUBLE_DOT,
    }
)
_NKO_LONG_TONES = frozenset({NKO_LONG_DESC, NKO_LONG_HIGH, NKO_LONG_LOW, NKO_LONG_RISING})

_NKO_VOWELS: dict[str, str] = {
    "\u07CA": "a",  # ߊ
    "\u07CB": "e",  # ߋ
    "\u07CC": "i",  # ߌ
    "\u07CD": "ɛ",  # ߍ
    "\u07CE": "u",  # ߎ
    "\u07CF": "o",  # ߏ
    "\u07D0": "ɔ",  # ߐ
}

_NKO_CONSONANTS: dict[str, str] = {
    "\u07D3": "b",  # ߓ
    "\u07D4": "p",  # ߔ
    "\u07D5": "t",  # ߕ
    "\u07D6": "j",  # ߖ
    "\u07D7": "c",  # ߗ
    "\u07D8": "d",  # ߘ
    "\u07D9": "r",  # ߙ
    "\u07DA": "rr",  # ߚ
    "\u07DB": "s",  # ߛ
    "\u07DC": "gb",  # ߜ
    "\u07DD": "f",  # ߝ
    "\u07DE": "k",  # ߞ
    "\u07DF": "l",  # ߟ
    "\u07E0": "n",  # ߠ (na woloso: nasalized l -> n)
    "\u07E1": "m",  # ߡ
    "\u07E2": "ɲ",  # ߢ
    "\u07E3": "n",  # ߣ
    "\u07E4": "h",  # ߤ
    "\u07E5": "w",  # ߥ
    "\u07E6": "y",  # ߦ
    "\u07E7": "ɲ",  # ߧ (nya woloso: nasalized y -> ɲ)
}

# Foreign / extended sounds formed with base letter + U+07F3 (߳)
_NKO_DOUBLE_DOT_MAP: dict[str, str] = {
    "\u07DC": "g",  # ߜ߳ -> g
    "\u07D6": "z",  # ߖ߳ -> z
    "\u07DD": "v",  # ߝ߳ -> v
    "\u07DB": "sh",  # ߛ߳ -> sh
    "\u07DE": "q",  # ߞ߳ -> q
    "\u07D5": "th",  # ߕ߳ -> th
    "\u07D8": "dh",  # ߘ߳ -> dh
    "\u07D9": "gh",  # ߙ߳ -> gh
    "\u07D3": "ɓ",  # ߓ߳ -> ɓ
    "\u07CE": "u",  # ߎ߳ -> French u
    "\u07CB": "e",  # ߋ߳ -> French eu
}

_NKO_TONE_TO_DIACRITIC: dict[str, str] = {
    NKO_SHORT_HIGH: "\u0301",  # acute
    NKO_LONG_HIGH: "\u0301",
    NKO_SHORT_LOW: "\u0300",  # grave
    NKO_LONG_LOW: "\u0300",
    NKO_SHORT_RISING: "\u030C",  # caron
    NKO_LONG_RISING: "\u030C",
    NKO_LONG_DESC: "\u0302",  # circumflex
}

# Reverse maps (Manding Latin -> N'Ko)
_LATIN_VOWEL_TO_NKO: dict[str, str] = {v: k for k, v in _NKO_VOWELS.items()}
_LATIN_CONSONANT_TO_NKO: dict[str, str] = {
    "b": "\u07D3",
    "p": "\u07D4",
    "t": "\u07D5",
    "j": "\u07D6",
    "c": "\u07D7",
    "d": "\u07D8",
    "r": "\u07D9",
    "s": "\u07DB",
    "f": "\u07DD",
    "k": "\u07DE",
    "l": "\u07DF",
    "m": "\u07E1",
    "ɲ": "\u07E2",
    "ñ": "\u07E2",
    "n": "\u07E3",
    "h": "\u07E4",
    "w": "\u07E5",
    "y": "\u07E6",
    # Foreign / extended Latin letters via double-dot
    "g": "\u07DC" + NKO_DOUBLE_DOT,
    "z": "\u07D6" + NKO_DOUBLE_DOT,
    "v": "\u07DD" + NKO_DOUBLE_DOT,
    "q": "\u07DE" + NKO_DOUBLE_DOT,
    "ŋ": "\u07E3",  # map velar nasal to n (or nasalized vowel coda)
    "x": "\u07DE" + NKO_DOUBLE_DOT,
}
_LATIN_DIGRAPH_TO_NKO: dict[str, str] = {
    "gb": "\u07DC",
    "gw": "\u07DC",
    "rr": "\u07DA",
    "ny": "\u07E2",
    "sh": "\u07DB" + NKO_DOUBLE_DOT,
}

_LATIN_VOWELS_SET = frozenset("aeiɛuoɔ")
_LATIN_WORD_RE = re.compile(r"([A-Za-zɛɔɲñŋƐƆƝÑŊ']+)")
_PUNCT_MAP_FROM_NKO = {
    NKO_COMMA: ",",
    NKO_EXCL: "!",
    "\u061F": "?",  # Arabic/N'Ko question mark
    "\u061B": ";",  # Arabic/N'Ko semicolon
    NKO_DANTAYALAN: ".",
}


def nko_to_latin(
    text: str,
    *,
    palatal: PalatalStyle = "ɲ",
    preserve_tones: bool = False,
    nasal_coda: Literal["n", "ŋ"] = "n",
    expand_gbakurunen: bool = True,
) -> str:
    """Convert Unicode N'Ko (U+07C0-U+07FF) text into Pan-Manding Latin orthography.

    Properly handles:
      - N'Ko long-tone marks (߮/߯/߰/߱) -> doubled Latin vowels (`aa, ee, ii, ɛɛ, uu, oo, ɔɔ`)
      - N'Ko nasalization mark (߲) -> post-vocalic `n` (or `ŋ`) in any combining order
      - Official N'Ko *gbakurunen* vowel-elision rule (`C1 + C2 + V` without `ߑ` -> `C1 + V + C2 + V`,
        e.g. `ߞߓߊ -> kaba`, `ߥߙߍ߬ߥߙߍ -> wɛrɛwɛrɛ`, `ߘߟߊߡߌ߬ߘߊ߬ -> dalamida`), while respecting
        `ߑ` (*dagbasinna*) for true clusters (`ߓߑߟߊ -> bla`).
    """
    if not text:
        return ""

    s = unicodedata.normalize("NFC", text)
    # Tokenize N'Ko letters + their attached combining marks so we can cleanly apply gbakurunen lookahead
    tokens: list[tuple[str, str, list[str]]] = []  # (kind, char, marks)
    n = len(s)
    i = 0
    while i < n:
        ch = s[i]
        cp = ord(ch)
        if NKO_DIGIT_ZERO <= cp <= NKO_DIGIT_ZERO + 9:
            tokens.append(("digit", str(cp - NKO_DIGIT_ZERO), []))
            i += 1
            continue
        if ch in _PUNCT_MAP_FROM_NKO:
            tokens.append(("raw", _PUNCT_MAP_FROM_NKO[ch], []))
            i += 1
            continue
        if ch in (NKO_HIGH_APOS, NKO_LOW_APOS):
            tokens.append(("raw", "'", []))
            i += 1
            continue
        if ch == NKO_DAGBASINNA:
            tokens.append(("dagbasinna", "", []))
            i += 1
            continue
        if ch == NKO_LAJANYALAN:
            i += 1
            continue

        j = i + 1
        marks: list[str] = []
        while j < n and s[j] in _NKO_COMBINING:
            marks.append(s[j])
            j += 1

        if ch == NKO_SYLLABIC_N:
            tokens.append(("syllabic_n", ch, marks))
        elif ch in _NKO_VOWELS:
            tokens.append(("vowel", ch, marks))
        elif ch in _NKO_CONSONANTS:
            tokens.append(("consonant", ch, marks))
        elif ch not in _NKO_COMBINING:
            tokens.append(("raw", ch, []))
        i = j

    out: list[str] = []
    m = len(tokens)
    for idx, (kind, ch, marks) in enumerate(tokens):
        if kind in ("digit", "raw"):
            out.append(ch)
            continue
        if kind == "dagbasinna":
            continue
        if kind == "syllabic_n":
            out.append("n")
            continue
        if kind == "vowel":
            base = _NKO_VOWELS[ch]
            is_long = any(mk in _NKO_LONG_TONES for mk in marks)
            is_nasal = NKO_NASAL in marks
            if NKO_DOUBLE_DOT in marks and ch in _NKO_DOUBLE_DOT_MAP:
                base = _NKO_DOUBLE_DOT_MAP[ch]

            tone_diac = ""
            if preserve_tones:
                for mk in marks:
                    if mk in _NKO_TONE_TO_DIACRITIC:
                        tone_diac = _NKO_TONE_TO_DIACRITIC[mk]
                        break

            first = unicodedata.normalize("NFC", base + tone_diac) if tone_diac else base
            emitted = (first + base) if is_long else first
            if is_nasal:
                emitted += nasal_coda
            out.append(emitted)
            continue

        # Consonant
        if NKO_DOUBLE_DOT in marks and ch in _NKO_DOUBLE_DOT_MAP:
            lat = _NKO_DOUBLE_DOT_MAP[ch]
        else:
            lat = _NKO_CONSONANTS[ch]
        if lat == "ɲ" and palatal != "ɲ":
            lat = palatal
        out.append(lat)

        # Official N'Ko gbakurunen rule: C1 + C2 + V (no intervening ߑ dagbasinna) echoes V's base vowel after C1
        if (
            expand_gbakurunen
            and idx + 2 < m
            and tokens[idx + 1][0] == "consonant"
            and tokens[idx + 2][0] == "vowel"
        ):
            v_ch, v_marks = tokens[idx + 2][1], tokens[idx + 2][2]
            echo_v = _NKO_DOUBLE_DOT_MAP[v_ch] if (NKO_DOUBLE_DOT in v_marks and v_ch in _NKO_DOUBLE_DOT_MAP) else _NKO_VOWELS[v_ch]
            out.append(echo_v)

    res = "".join(out)
    # Clean spacing around punctuation produced by RTL->LTR comma/question conventions
    res = re.sub(r"\s+([,!?;.])", r"\1", res)
    return re.sub(r"[ \t]+", " ", res).strip()


def _encode_latin_word_to_nko(word: str, *, use_long_mark: bool = True) -> str:
    """Convert a single lowercase Pan-Manding Latin word into Unicode N'Ko."""
    w = word.lower()
    if w == "n":
        return NKO_SYLLABIC_N

    out: list[str] = []
    n = len(w)
    i = 0
    while i < n:
        ch = w[i]

        # Contraction / elision apostrophe -> N'Ko high tone apostrophe
        if ch == "'":
            out.append(NKO_HIGH_APOS)
            i += 1
            continue

        # Digraph consonants (gb, rr, ny, sh)
        if i + 1 < n and w[i : i + 2] in _LATIN_DIGRAPH_TO_NKO:
            # Protect word-final English -ny (only map ny before vowel)
            pair = w[i : i + 2]
            if pair != "ny" or (i + 2 < n and w[i + 2] in _LATIN_VOWELS_SET):
                out.append(_LATIN_DIGRAPH_TO_NKO[pair])
                i += 2
                continue

        # Vowels (with long-vowel and post-vocalic nasalization detection)
        if ch in _LATIN_VOWEL_TO_NKO:
            v_nko = _LATIN_VOWEL_TO_NKO[ch]
            is_long = False
            if i + 1 < n and w[i + 1] == ch:
                is_long = True
                i += 2
            else:
                i += 1

            # Post-vocalic nasal coda (n / ŋ) before consonant or end-of-word -> ߲
            # Do NOT absorb 'n' when followed by a vowel (onset of next syllable: e.g., 'sana' -> sa-na)
            # or when followed by 'y' + vowel ('ny' onset).
            is_nasal = False
            if i < n and w[i] in ("n", "ŋ"):
                nxt_is_vowel = (i + 1 < n) and (w[i + 1] in _LATIN_VOWELS_SET)
                nxt_is_ny_vowel = (
                    w[i] == "n"
                    and i + 2 < n
                    and w[i + 1] == "y"
                    and w[i + 2] in _LATIN_VOWELS_SET
                )
                if not nxt_is_vowel and not nxt_is_ny_vowel:
                    is_nasal = True
                    i += 1

            token = v_nko
            if is_long:
                token += NKO_LONG_HIGH if use_long_mark else v_nko
            if is_nasal:
                token += NKO_NASAL
            out.append(token)
            continue

        # Single consonant
        if ch in _LATIN_CONSONANT_TO_NKO:
            out.append(_LATIN_CONSONANT_TO_NKO[ch])
            # Insert dagbasinna (ߑ) between two distinct consonants in an onset cluster (e.g., bl, kl, fr)
            # when followed by a vowel and first is not nasal 'm'/'n'
            if (
                ch not in ("m", "n", "ŋ")
                and i + 2 < n
                and w[i + 1] in ("l", "r")
                and w[i + 1] != ch
                and w[i + 2] in _LATIN_VOWELS_SET
            ):
                out.append(NKO_DAGBASINNA)
            i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def latin_to_nko(
    text: str,
    *,
    use_long_mark: bool = True,
    convert_digits: bool = False,
    convert_punctuation: bool = True,
) -> str:
    """Convert Pan-Manding Latin (Bambara/Dyula/Maninka/Mandinka) into Unicode N'Ko (U+07C0-U+07FF)."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", text)
    # Strip Latin tone marks before encoding while preserving ɛ, ɔ, ɲ, ñ, ŋ
    from wa_norm.common import strip_combining_tones

    s = strip_combining_tones(s, keep_tilde_and_diaeresis=True)

    parts = _LATIN_WORD_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _encode_latin_word_to_nko(parts[idx], use_long_mark=use_long_mark)
    res = "".join(parts)

    if convert_digits:
        res = "".join(chr(NKO_DIGIT_ZERO + int(c)) if "0" <= c <= "9" else c for c in res)
    if convert_punctuation:
        res = res.replace(",", NKO_COMMA).replace("!", NKO_EXCL).replace("?", "\u061F")
    return res


__all__ = ["is_nko", "nko_to_latin", "latin_to_nko"]
