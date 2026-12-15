"""wa_norm.fula: Canonical UNESCO Pan-Fula normalizer, lossless Adlam bridge, number TN/ITN, IPA G2P & auditor."""

from .adlam import adlam_to_latin, is_adlam, latin_to_adlam
from .audit import AuditReport, inspect_corpus, inspect_splits, inspect_text
from .ipa import to_ipa
from .normalizer import (
    NormConfig,
    normalize,
    normalize_for_asr_eval,
    unpack_tuple_wrapper,
)
from .numbers import (
    FulaNumberDialect,
    digits_to_words,
    inverse_normalize_numbers,
    normalize_numbers,
    number_to_words,
    words_to_number,
)

__all__ = [
    "NormConfig",
    "normalize",
    "normalize_for_asr_eval",
    "unpack_tuple_wrapper",
    "FulaNumberDialect",
    "number_to_words",
    "digits_to_words",
    "normalize_numbers",
    "words_to_number",
    "inverse_normalize_numbers",
    "latin_to_adlam",
    "adlam_to_latin",
    "is_adlam",
    "to_ipa",
    "AuditReport",
    "inspect_text",
    "inspect_corpus",
    "inspect_splits",
]
