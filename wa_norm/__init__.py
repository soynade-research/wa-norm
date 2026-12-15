"""wa_norm: Unified West African orthography normalization, script transliteration & Broad-IPA G2P.

Zero external runtime dependencies (pure Python 3.10+ stdlib). Apache-2.0.

Supported language families & ISO 639-3 aliases:
  - Fula (`ful`, `ff`, `fuc`, `fuf`, `ffm`, `fuv`, `fub`, `fue`, `fuh`, `fuq`, `fula`, `pulaar`, `pular`, `fulfulde`)
    -> UNESCO Pan-Fula, lossless Latin <-> Adlam (`U+1E900-U+1E95F`), Broad-IPA, keyboard-bias auditor.
  - Manding (`bam`, `bm`, `dyu`, `emk`, `nqo`, `mnk`, `mlq`, `jad`, `manding`, `bambara`, `dyula`, `mandinka`, `maninka`, `diakhanke`, `jahanka`)
    -> Pan-Manding (Eastern 7-vowel + Western 5-vowel presets), bidirectional N'Ko <-> Latin (`U+07C0-U+07FF`), Broad-IPA.
  - Soninke (`snk`, `soninke`, `sarakole`)
    -> Official phonetic Soninke (`x, u, ñ, ŋ, j, c, q, e`) bridging French-orthography (`kh, ou, gn, dj, é, gu`) with 2-level French CS & Arabic guards, Broad-IPA.
  - Wolof (`wol`, `wo`, `wolof`) -> Canonical CLAD Senegalese orthography & Broad-IPA.
  - Serer (`srr`, `serer`, `seereer`) -> Canonical Seereer-Siin (`ɓ, ɗ, ƴ, ƥ, ñ, ŋ, q, x`) & Broad-IPA.
"""

from __future__ import annotations

from . import fula, itn as itn_module, manding, serer, soninke, wolof
from .common import (
    FRENCH_CS_WORDS,
    ScriptName,
    arabic_char_ratio,
    clean_typography,
    collapse_whitespace,
    detect_script,
    fix_cp1252_c1,
    is_adlam,
    is_arabic,
    is_nko,
    strip_combining_tones,
    strip_corpus_artifacts,
    unpack_tuple_wrapper,
)
from .fula import adlam_to_latin, latin_to_adlam
from .itn import inverse_normalize_numbers, itn, normalize_numbers, tn
from .manding import latin_to_nko, nko_to_latin

__version__ = "0.3.0"

_FULA_CODES = frozenset(
    {"ful", "ff", "fuc", "fuf", "ffm", "fuv", "fub", "fue", "fuh", "fuq", "fula", "pulaar", "pular", "fulfulde"}
)
_MANDING_EAST_CODES = frozenset({"bam", "bm", "bambara", "dyu", "dyula", "dioula", "emk", "maninka", "nqo", "nko", "manding"})
_MANDING_WEST_CODES = frozenset({"mnk", "mandinka", "mlq", "jad", "jahanka", "diakhanke", "jaxanke"})
_SONINKE_CODES = frozenset({"snk", "soninke", "sooninke", "sarakole"})
_WOLOF_CODES = frozenset({"wol", "wo", "wolof"})
_SERER_CODES = frozenset({"srr", "serer", "seereer"})


def _canonical_lang_key(lang: str) -> str:
    """Normalize BCP-47 / ISO 639-3 script tags (e.g. 'snk_Latn', 'mnk-GM', 'FUC') to lowercase base code."""
    key = lang.strip().lower().replace("-", "_")
    if "_" in key:
        key = key.split("_", 1)[0]
    return key


def normalize(text: str, lang: str, **kwargs: object) -> str:
    """Unified canonical orthography normalizer across supported West African languages."""
    key = _canonical_lang_key(lang)
    if key in _FULA_CODES:
        return fula.normalize(text, **kwargs)
    if key in _MANDING_EAST_CODES:
        kwargs.setdefault("variant", "eastern")
        return manding.normalize(text, **kwargs)
    if key in _MANDING_WEST_CODES:
        kwargs.setdefault("variant", "western")
        return manding.normalize(text, **kwargs)
    if key in _SONINKE_CODES:
        return soninke.normalize(text, **kwargs)
    if key in _WOLOF_CODES:
        return wolof.normalize(text, **kwargs)
    if key in _SERER_CODES:
        return serer.normalize(text, **kwargs)
    raise ValueError(
        f"Unsupported language code {lang!r}. Supported families: fula, manding (bam/dyu/mnk/mlq/emk/jad/nqo), "
        "soninke (snk), wolof (wol), serer (srr)."
    )


def normalize_for_asr_eval(text: str, lang: str, **kwargs: object) -> str:
    """Unified reproducible ASR WER/CER evaluation normalizer across supported West African languages."""
    key = _canonical_lang_key(lang)
    if key in _FULA_CODES:
        return fula.normalize_for_asr_eval(text, **kwargs)  # type: ignore[arg-type]
    if key in _MANDING_EAST_CODES:
        kwargs.setdefault("variant", "eastern")
        return manding.normalize_for_asr_eval(text, **kwargs)  # type: ignore[arg-type]
    if key in _MANDING_WEST_CODES:
        kwargs.setdefault("variant", "western")
        return manding.normalize_for_asr_eval(text, **kwargs)  # type: ignore[arg-type]
    if key in _SONINKE_CODES:
        return soninke.normalize_for_asr_eval(text, **kwargs)  # type: ignore[arg-type]
    if key in _WOLOF_CODES:
        return wolof.normalize_for_asr_eval(text, **kwargs)  # type: ignore[arg-type]
    if key in _SERER_CODES:
        return serer.normalize_for_asr_eval(text, **kwargs)  # type: ignore[arg-type]
    raise ValueError(f"Unsupported language code {lang!r}.")


def to_ipa(text: str, lang: str, **kwargs: object) -> str:
    """Unified Broad-IPA G2P converter across Fula, Manding, Soninke, Wolof, and Serer."""
    key = _canonical_lang_key(lang)
    if key in _FULA_CODES:
        return fula.to_ipa(text, **kwargs)  # type: ignore[arg-type]
    if key in _MANDING_EAST_CODES:
        kwargs.setdefault("variant", "eastern")
        return manding.to_ipa(text, **kwargs)  # type: ignore[arg-type]
    if key in _MANDING_WEST_CODES:
        kwargs.setdefault("variant", "western")
        return manding.to_ipa(text, **kwargs)  # type: ignore[arg-type]
    if key in _SONINKE_CODES:
        return soninke.to_ipa(text, **kwargs)  # type: ignore[arg-type]
    if key in _WOLOF_CODES:
        return wolof.to_ipa(text, **kwargs)  # type: ignore[arg-type]
    if key in _SERER_CODES:
        return serer.to_ipa(text, **kwargs)  # type: ignore[arg-type]
    raise ValueError(f"Unsupported language code {lang!r}.")


def transliterate(text: str, src_script: str, tgt_script: str, **kwargs: object) -> str:
    """Unified script transliterator supporting `latin <-> adlam` and `latin <-> nko`."""
    src = src_script.strip().lower()
    tgt = tgt_script.strip().lower()
    if src == tgt:
        return text
    if src in ("latin", "latn") and tgt in ("adlam", "adlm"):
        return latin_to_adlam(text, **kwargs)  # type: ignore[arg-type]
    if src in ("adlam", "adlm") and tgt in ("latin", "latn"):
        return adlam_to_latin(text, **kwargs)  # type: ignore[arg-type]
    if src in ("latin", "latn") and tgt in ("nko", "nkoo", "nqo"):
        return latin_to_nko(text, **kwargs)  # type: ignore[arg-type]
    if src in ("nko", "nkoo", "nqo") and tgt in ("latin", "latn"):
        return nko_to_latin(text, **kwargs)  # type: ignore[arg-type]
    raise ValueError(
        f"Unsupported transliteration pair {src_script!r} -> {tgt_script!r}. "
        "Supported pairs: latin <-> adlam, latin <-> nko."
    )


__all__ = [
    "__version__",
    "fula",
    "itn_module",
    "manding",
    "soninke",
    "wolof",
    "serer",
    "ScriptName",
    "FRENCH_CS_WORDS",
    "normalize",
    "normalize_for_asr_eval",
    "normalize_numbers",
    "inverse_normalize_numbers",
    "tn",
    "itn",
    "to_ipa",
    "transliterate",
    "latin_to_adlam",
    "adlam_to_latin",
    "latin_to_nko",
    "nko_to_latin",
    "detect_script",
    "is_adlam",
    "is_nko",
    "is_arabic",
    "arabic_char_ratio",
    "strip_combining_tones",
    "strip_corpus_artifacts",
    "clean_typography",
    "fix_cp1252_c1",
    "collapse_whitespace",
    "unpack_tuple_wrapper",
]
