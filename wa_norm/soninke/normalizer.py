"""Canonical phonetic Soninke (Sooninke) orthography normalizer and ASR eval normalizer.

Harmonizes the two widespread Latin-script conventions used in Soninke text and speech corpora:
  - Official Mali/Senegal/Mauritania phonetic orthography (DNAFLA / national alphabets):
      `x` (/χ/), `u` (/u/), `ñ` or `ɲ` (/ɲ/), `ŋ` (/ŋ/), `j` (/d͡ʒ/), `c` (/t͡ʃ/), `q` (/q/), plain `e` (/e/).
  - French-influenced Soninke orthography (informal web, diaspora, and multilingual ASR outputs):
      `kh` -> `x`, `ou` -> `u`, `gn(+V)` -> `ñ`, `dj` / `di(+V)` -> `j`, `tch` / `thi(+V)` -> `c`,
      `gu(+e/i)` -> `g`, `é/è` -> `e`.

Includes a two-level French Code-Switch & Arabic-script guard so authentic French code-switching
and Arabic-script passages are NEVER mangled.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

from wa_norm.common import (
    FRENCH_CS_WORDS,
    collapse_whitespace,
    is_arabic,
    strip_combining_tones,
    strip_corpus_artifacts,
)

SoninkePalatal = Literal["ñ", "ɲ"]

# Additional French/loanword exceptions specifically protecting `ou`, `gn`, `gu+e/i`, `di+V`, `thi+V`, `é`
_SONINKE_FR_EXTRA: frozenset[str] = frozenset(
    {
        "audio",
        "aigu",
        "aiguille",
        "bague",
        "bouche",
        "bouger",
        "boulevard",
        "bout",
        "boutique",
        "campagne",
        "cardio",
        "catalogue",
        "catholique",
        "collègue",
        "collègues",
        "coup",
        "coupe",
        "courant",
        "courir",
        "court",
        "coût",
        "délégué",
        "diabète",
        "diable",
        "diagnostic",
        "dialogue",
        "diamant",
        "douleur",
        "doute",
        "doux",
        "douze",
        "écouter",
        "espagnol",
        "fatigue",
        "figure",
        "fondamentale",
        "fondamenti",
        "fou",
        "foule",
        "gagner",
        "goutte",
        "guide",
        "guider",
        "guichet",
        "idiome",
        "jouer",
        "joueur",
        "joueurs",
        "langues",
        "ligue",
        "longue",
        "lourd",
        "magnifique",
        "mathématique",
        "montagne",
        "mouvement",
        "nouvelle",
        "ouvrir",
        "période",
        "poursuite",
        "pousser",
        "prouver",
        "rouge",
        "rouler",
        "seigneur",
        "signal",
        "signe",
        "soigner",
        "souci",
        "souffrir",
        "souhaiter",
        "soulever",
        "soumettre",
        "soupçon",
        "sourire",
        "sous",
        "soutenir",
        "souvenir",
        "souvent",
        "sympathie",
        "témoigner",
        "thé",
        "théorie",
        "toucher",
        "tourner",
        "trous",
        "vague",
        "vouloir",
    }
)

_PROTECTED_FR = FRENCH_CS_WORDS | _SONINKE_FR_EXTRA
_FRENCH_SUFFIX_RE = re.compile(
    r"(?:tion|tions|ment|ments|ique|iques|eur|eurs|euse|euses|oire|oires|aire|aires|age|ages|ance|ances|ence|ences|ité|ités)$",
    re.IGNORECASE,
)

_WORD_SPLIT_RE = re.compile(r"([A-Za-zÀ-ÖØ-öø-ÿñɲŋÑƝŊ']+)")
_EVAL_PUNCT_RE = re.compile(r"[^\w\sñɲŋ']")
_MULTI_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_LONG_VOWEL_FOLD_RE = re.compile(r"([aeiou])\1+", re.IGNORECASE)
_GEMINATE_FOLD_RE = re.compile(r"([bcdfghjklmnpqrstvwxyzñɲŋ])\1+", re.IGNORECASE)


@dataclass(frozen=True)
class SoninkeNormConfig:
    """Configuration for Soninke text normalization."""

    palatal_nasal: SoninkePalatal = "ñ"  # 'ñ' (Senegal/Mauritania/Bloom) or 'ɲ' (Mali DNAFLA)
    convert_french_ortho: bool = True  # kh->x, ou->u, gn+V->ñ, dj->j, tch->c, gu+e/i->g, é/è->e
    convert_french_di_vowel: bool = True  # dia/die/dio/diu -> ja/je/jo/ju (French-ortho /dʒ/)
    convert_french_thi_vowel: bool = True  # thia/thie/thio -> ca/ce/co (French-ortho /tʃ/)
    protect_french_cs: bool = True  # protect French CS tokens & predominantly-French utterances
    clean_corpus: bool = True
    preserve_newlines: bool = False


def _is_french_word(word: str) -> bool:
    low = word.lower()
    if low in _PROTECTED_FR:
        return True
    # Protect French elisions like l'équipe, d'accord, qu'il, c'est (avoid Soninke d'in, g'in, n'in!)
    if "'" in low:
        prefix, _, rest = low.partition("'")
        if prefix in ("l", "c", "qu", "j", "s") and len(rest) >= 2:
            return True
        if prefix == "d" and (rest in _PROTECTED_FR or low in _PROTECTED_FR):
            return True
    if len(low) >= 6 and _FRENCH_SUFFIX_RE.search(low):
        # Guard against native Soninke words ending in -age/-ance (rare, e.g., saage)
        if not re.search(r"(?:kh|ŋ|ñ|ɲ|aa|ee|oo|uu)", low):
            return True
    return False


def _is_predominantly_french_utterance(words: list[str]) -> bool:
    """Detect pure/predominantly French utterances so Soninke digraph rewrites are skipped."""
    alpha_words = [w for w in words if len(w) >= 2 and any(ch.isalpha() for ch in w)]
    if len(alpha_words) < 4:
        return False
    fr_hits = sum(1 for w in alpha_words if _is_french_word(w))
    return fr_hits >= 3 and (fr_hits / len(alpha_words)) >= 0.45


def _case_like(src: str, lower_dst: str) -> str:
    if src.isupper() and len(src) > 1:
        return lower_dst.upper()
    if src and src[0].isupper():
        return lower_dst.capitalize()
    return lower_dst


def _normalize_soninke_word(word: str, cfg: SoninkeNormConfig) -> str:
    pal_lo = cfg.palatal_nasal
    pal_hi = "Ñ" if pal_lo == "ñ" else "Ɲ"

    # Always unify ñ / ɲ (even inside mixed Mayoiga / Bloom rows)
    out_chars: list[str] = []
    for ch in word:
        if ch in ("ñ", "ɲ"):
            out_chars.append(pal_lo)
        elif ch in ("Ñ", "Ɲ"):
            out_chars.append(pal_hi)
        else:
            out_chars.append(ch)
    word = "".join(out_chars)

    if not cfg.convert_french_ortho:
        return word

    if cfg.protect_french_cs and _is_french_word(word):
        return word

    # 1. Strip French acute/grave/circumflex accents on vowels (é/è/ê -> e, à/â -> a, ô -> o, ù/û -> u)
    #    while preserving ñ/Ñ!
    word = strip_combining_tones(word, keep_tilde_and_diaeresis=True)

    # 2. Voiceless uvular/velar fricative: kh -> x (e.g. khana -> xana, mokho -> moxo, yakharé -> yaxare)
    word = re.sub(r"kh", lambda m: _case_like(m.group(0), "x"), word, flags=re.IGNORECASE)

    # 3. High back vowel: ou -> u (e.g. noundi -> nundi, tounkanou -> tunkanu, bogou -> bogu)
    word = re.sub(r"ou", lambda m: _case_like(m.group(0), "u"), word, flags=re.IGNORECASE)

    # 4. Palatal nasal: gn + vowel -> ñ/ɲ (e.g. gnakhalinto -> ñaxalinto, gnani -> ñani, mougnini -> muñini)
    word = re.sub(
        r"([gG])[nN](?=[aeiouAEIOU])",
        lambda m: pal_hi if m.group(1).isupper() else pal_lo,
        word,
    )

    # 5. Voiced palatal affricate: dj -> j (e.g. djéni -> jeni, djimédi -> jimedi)
    word = re.sub(r"dj", lambda m: _case_like(m.group(0), "j"), word, flags=re.IGNORECASE)

    # 6. French-orthography di + vowel -> j + vowel (e.g. diatégui -> jategi, diamou -> jamu, diopé -> jope)
    #    Strictly requires a following vowel so Soninke postposition `di` and `di + consonant` stay intact!
    if cfg.convert_french_di_vowel:
        word = re.sub(
            r"([dD])[iI](?=[aeouAEOU])",
            lambda m: "J" if m.group(1).isupper() else "j",
            word,
        )

    # 7. Voiceless palatal affricate: tch -> c, thi + vowel -> c + vowel (e.g. sinthié -> since, thiéli -> celi)
    word = re.sub(r"tch", lambda m: _case_like(m.group(0), "c"), word, flags=re.IGNORECASE)
    if cfg.convert_french_thi_vowel:
        word = re.sub(
            r"([tT])[hH][iI](?=[aeouAEOU])",
            lambda m: "C" if m.group(1).isupper() else "c",
            word,
        )

    # 8. French hard-g spelling before front vowels: gu + (e|i) -> g + (e|i)
    #    (e.g. léguéré -> legere, guéssé -> gesse, déguémé -> degeme, diatégui -> jategi, guilinki -> gilinki)
    word = re.sub(
        r"([gG])[uU](?=[eiEI])",
        lambda m: "G" if m.group(1).isupper() else "g",
        word,
    )

    return word


def normalize(text: str, config: SoninkeNormConfig | None = None, **kwargs: object) -> str:
    """Normalize Soninke text into canonical official phonetic Soninke orthography (`x, u, ñ, ŋ, j, c, q, e`)."""
    if not text:
        return ""
    cfg = config if config is not None else SoninkeNormConfig(**kwargs)  # type: ignore[arg-type]

    # Protect pure Arabic-script passages
    if is_arabic(text, min_ratio=0.5):
        return collapse_whitespace(unicodedata.normalize("NFKC", text), preserve_newlines=cfg.preserve_newlines)

    s = strip_corpus_artifacts(text) if cfg.clean_corpus else unicodedata.normalize("NFC", text)
    parts = _WORD_SPLIT_RE.split(s)
    words = [parts[idx] for idx in range(1, len(parts), 2)]

    # Utterance-level French guard (prevents rewriting pure French segments)
    skip_fr_ortho = cfg.protect_french_cs and _is_predominantly_french_utterance(words)
    eff_cfg = (
        SoninkeNormConfig(
            palatal_nasal=cfg.palatal_nasal,
            convert_french_ortho=False,
            convert_french_di_vowel=False,
            convert_french_thi_vowel=False,
            protect_french_cs=cfg.protect_french_cs,
            clean_corpus=cfg.clean_corpus,
            preserve_newlines=cfg.preserve_newlines,
        )
        if skip_fr_ortho
        else cfg
    )

    for idx in range(1, len(parts), 2):
        parts[idx] = _normalize_soninke_word(parts[idx], eff_cfg)

    return collapse_whitespace("".join(parts), preserve_newlines=cfg.preserve_newlines)


def normalize_for_asr_eval(
    text: str,
    *,
    palatal_nasal: SoninkePalatal = "ñ",
    convert_french_ortho: bool = True,
    fold_vowel_length: bool = False,
    fold_geminates: bool = False,
) -> str:
    """Reproducible ASR evaluation normalizer for fair Soninke WER/CER across French & phonetic conventions."""
    cfg = SoninkeNormConfig(
        palatal_nasal=palatal_nasal,
        convert_french_ortho=convert_french_ortho,
        clean_corpus=True,
    )
    s = normalize(text, cfg).lower()
    if is_arabic(s, min_ratio=0.5):
        return s
    if fold_vowel_length:
        s = _LONG_VOWEL_FOLD_RE.sub(r"\1", s)
    if fold_geminates:
        s = _GEMINATE_FOLD_RE.sub(r"\1", s)
    s = s.replace("-", " ")
    s = _EVAL_PUNCT_RE.sub(" ", s)
    s = re.sub(r"(?<!\w)'|'(?!\w)", " ", s)
    return _MULTI_SPACE_RE.sub(" ", s).strip()


__all__ = ["SoninkePalatal", "SoninkeNormConfig", "normalize", "normalize_for_asr_eval"]
