"""Unified Text Normalization (TN) and deterministic Inverse Text Normalization (ITN) for spoken numbers.

Enables ASR and speech-language pipelines to train and decode numbers reliably as spoken words
(TN) and deterministically format them back into digits (ITN) at post-processing time.
"""

from __future__ import annotations

from .fula import numbers as fula_numbers

_FULA_CODES = frozenset(
    {"ful", "ff", "fuc", "fuf", "ffm", "fuv", "fub", "fue", "fuh", "fuq", "fula", "pulaar", "pular", "fulfulde"}
)


def _canonical_lang_key(lang: str) -> str:
    key = lang.strip().lower().replace("-", "_")
    if "_" in key:
        key = key.split("_", 1)[0]
    return key


def _default_fula_dialect(key: str) -> fula_numbers.FulaNumberDialect:
    if key in ("fuf", "pular"):
        return "pular"
    if key in ("fub", "fuv", "fulfulde"):
        return "eastern"
    return "pulaar"


def normalize_numbers(text: str, lang: str = "ful", **kwargs: object) -> str:
    """Convert Arabic numerals in ``text`` into spoken words (Text Normalization / TN)."""
    key = _canonical_lang_key(lang)
    if key in _FULA_CODES:
        kwargs.setdefault("dialect", _default_fula_dialect(key))
        return fula_numbers.normalize_numbers(text, **kwargs)  # type: ignore[arg-type]
    raise ValueError(
        f"Number TN is currently implemented for Fula ({', '.join(sorted(_FULA_CODES))}); got {lang!r}."
    )


def inverse_normalize_numbers(text: str, lang: str = "ful", **kwargs: object) -> str:
    """Deterministically convert spoken number phrases in ``text`` back into digits (ITN)."""
    key = _canonical_lang_key(lang)
    if key in _FULA_CODES:
        return fula_numbers.inverse_normalize_numbers(text, **kwargs)  # type: ignore[arg-type]
    raise ValueError(
        f"Number ITN is currently implemented for Fula ({', '.join(sorted(_FULA_CODES))}); got {lang!r}."
    )


# Concise aliases
tn = normalize_numbers
itn = inverse_normalize_numbers

__all__ = ["normalize_numbers", "inverse_normalize_numbers", "tn", "itn"]
