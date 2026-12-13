"""Pan-Manding canonical normalizer and ASR evaluation normalizer.

Covers the full Manding continuum:
  - Eastern Manding (`variant="eastern"`): Bambara (`bam`), Dyula (`dyu`), Eastern Maninka (`emk`)
    -> preserves 7-vowel Latin (`a, e, ɛ, i, o, ɔ, u`), canonical `ɲ`, `ŋ`, internal contractions (`k'a, b'a, y'u`).
  - Western Manding (`variant="western"`): Gambian/Senegalese Mandinka (`mnk`), Western Maninkakan (`mlq`),
    Diakhanke / Jahanka (`jad`)
    -> preserves 5-vowel long/short Latin (`aa/ee/ii/oo/uu`), canonical `ñ`, `ŋ`, fixes empirically observed
       caron typos (`ň/Ň -> ñ/Ñ` from Meta Omnilingual `mlq_Latn`), `ny+vowel -> ñ` (from `ENG_MAN`),
       and Windows-1252 control quotes (`\x92 -> '`).
  - Automatically transliterates Unicode N'Ko (`U+07C0-U+07FF`) to Latin when `transliterate_nko=True`.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

from wa_norm.common import (
    collapse_whitespace,
    is_arabic,
    is_nko,
    strip_combining_tones,
    strip_corpus_artifacts,
)
from wa_norm.manding.nko import nko_to_latin

MandingVariant = Literal["eastern", "western"]
PalatalTarget = Literal["ɲ", "ñ", "ny"]

_NY_EXCEPTIONS = frozenset(
    {
        "kenya",
        "kenyan",
        "canyon",
        "banyan",
        "lanyard",
        "tanzanya",
        "sonya",
        "tanya",
        "anya",
        "enya",
    }
)

_CARON_TYPO_MAP = str.maketrans({"ň": "ñ", "Ň": "Ñ"})
_WORD_SPLIT_RE = re.compile(r"([A-Za-zÀ-ÖØ-öø-ÿɛɔɲñňŋƐƆƝÑŇŊ']+)")
_EVAL_PUNCT_RE = re.compile(r"[^\w\sɛɔɲñŋ']")
_MULTI_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_MANDINKA_FINAL_NG_RE = re.compile(r"([aeiou])ng\b", re.IGNORECASE)
_MANDINKA_PRECONS_NG_RE = re.compile(r"([aeiou])ng(?=[bcdfghjklmnpqrstvwxyzñɲ])", re.IGNORECASE)


@dataclass(frozen=True)
class MandingNormConfig:
    """Configuration for Pan-Manding text normalization."""

    variant: MandingVariant = "eastern"
    palatal_nasal: PalatalTarget | None = None  # defaults to 'ɲ' for eastern, 'ñ' for western
    strip_tones: bool = True
    convert_ny_digraph: bool = True  # ny(+vowel) -> canonical palatal
    fix_caron_typos: bool = True  # ň/Ň -> canonical palatal (seen in omnilingual mlq_Latn)
    transliterate_nko: bool = True  # auto-convert N'Ko script to canonical Latin
    unify_mandinka_ng: bool = False  # optional: fold -ng -> -ŋ (e.g. mang -> maŋ, ñangta -> ñanta/ñaŋta)
    clean_corpus: bool = True
    preserve_newlines: bool = False

    def resolved_palatal(self) -> PalatalTarget:
        if self.palatal_nasal is not None:
            return self.palatal_nasal
        return "ɲ" if self.variant == "eastern" else "ñ"


def _normalize_manding_word(word: str, target_palatal: PalatalTarget, cfg: MandingNormConfig) -> str:
    low = word.lower()
    is_all_upper = word.isupper() and len(word) > 1

    def _dst(is_upper_first: bool) -> str:
        if target_palatal == "ɲ":
            return "Ɲ" if is_upper_first else "ɲ"
        if target_palatal == "ñ":
            return "Ñ" if is_upper_first else "ñ"
        if is_all_upper:
            return "NY"
        return "Ny" if is_upper_first else "ny"

    if cfg.fix_caron_typos:
        word = word.translate(_CARON_TYPO_MAP)

    # Unify existing ñ / ɲ
    out: list[str] = []
    for ch in word:
        if ch in ("ñ", "ɲ"):
            out.append(_dst(False))
        elif ch in ("Ñ", "Ɲ"):
            out.append(_dst(True))
        else:
            out.append(ch)
    word = "".join(out)

    # Unify ny + vowel (e.g. Mandinka "nye i je le" -> "ñe i je le", Bambara "nyɛ" -> "ɲɛ")
    if cfg.convert_ny_digraph and target_palatal != "ny" and low not in _NY_EXCEPTIONS:
        word = re.sub(
            r"([nN])[yY](?=[aeiouɛɔAEIOUƐƆ])",
            lambda m: _dst(m.group(1).isupper()),
            word,
        )

    # Optional Mandinka ng -> ŋ coda unification (e.g. ENG_MAN "mang", "ñangta" -> "maŋ", "ñaŋta")
    if cfg.unify_mandinka_ng:
        word = _MANDINKA_FINAL_NG_RE.sub(r"\1ŋ", word)
        word = _MANDINKA_PRECONS_NG_RE.sub(r"\1ŋ", word)

    return word


def normalize(text: str, config: MandingNormConfig | None = None, **kwargs: object) -> str:
    """Normalize Pan-Manding text (Bambara, Dyula, Mandinka, Maninkakan, Diakhanke, or N'Ko)."""
    if not text:
        return ""
    cfg = config if config is not None else MandingNormConfig(**kwargs)  # type: ignore[arg-type]

    # Protect pure Arabic-script recitations from Latin normalization
    if is_arabic(text, min_ratio=0.5):
        return collapse_whitespace(unicodedata.normalize("NFKC", text), preserve_newlines=cfg.preserve_newlines)

    s = strip_corpus_artifacts(text) if cfg.clean_corpus else unicodedata.normalize("NFC", text)
    target_palatal = cfg.resolved_palatal()

    # Auto-transliterate N'Ko script to canonical Latin when enabled
    if cfg.transliterate_nko and is_nko(s):
        nasal_coda: Literal["n", "ŋ"] = "ŋ" if cfg.variant == "western" else "n"
        s = nko_to_latin(s, palatal=target_palatal, preserve_tones=not cfg.strip_tones, nasal_coda=nasal_coda)

    # Fix caron typo BEFORE tone stripping so ň isn't stripped to plain 'n'
    if cfg.fix_caron_typos:
        s = s.translate(_CARON_TYPO_MAP)

    if cfg.strip_tones:
        s = strip_combining_tones(s, keep_tilde_and_diaeresis=True)

    parts = _WORD_SPLIT_RE.split(s)
    for idx in range(1, len(parts), 2):
        parts[idx] = _normalize_manding_word(parts[idx], target_palatal, cfg)
    s = "".join(parts)

    return collapse_whitespace(s, preserve_newlines=cfg.preserve_newlines)


def normalize_for_asr_eval(
    text: str,
    *,
    variant: MandingVariant = "eastern",
    palatal_nasal: PalatalTarget | None = None,
    unify_mandinka_ng: bool | None = None,
    fold_open_vowels: bool = False,
) -> str:
    """Reproducible ASR evaluation normalizer for Manding WER/CER benchmarking.

    - Strips combining tone diacritics while preserving `ɛ, ɔ, ɲ/ñ, ŋ` and contractions (`k'a, b'a, y'u`).
    - For ``variant="western"`` (Mandinka/mlq), defaults ``unify_mandinka_ng=True`` so `mang`/`maŋ`
      score identically across corpora.
    - If ``fold_open_vowels=True``, folds `ɛ -> e` and `ɔ -> o` for cross-orthography relaxed WER.
    """
    use_ng = (variant == "western") if unify_mandinka_ng is None else unify_mandinka_ng
    cfg = MandingNormConfig(
        variant=variant,
        palatal_nasal=palatal_nasal,
        strip_tones=True,
        unify_mandinka_ng=use_ng,
        clean_corpus=True,
    )
    s = normalize(text, cfg).lower()
    if is_arabic(s, min_ratio=0.5):
        return s
    if fold_open_vowels:
        s = s.replace("ɛ", "e").replace("ɔ", "o")
    s = s.replace("-", " ")
    s = _EVAL_PUNCT_RE.sub(" ", s)
    s = re.sub(r"(?<!\w)'|'(?!\w)", " ", s)
    return _MULTI_SPACE_RE.sub(" ", s).strip()


__all__ = ["MandingVariant", "MandingNormConfig", "normalize", "normalize_for_asr_eval"]
