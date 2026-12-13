"""wa_norm.fula: Canonical UNESCO Pan-Fula normalizer, lossless Adlam bridge, IPA G2P & auditor."""

from .adlam import adlam_to_latin, is_adlam, latin_to_adlam
from .audit import AuditReport, inspect_corpus, inspect_splits, inspect_text
from .ipa import to_ipa
from .normalizer import (
    NormConfig,
    normalize,
    normalize_for_asr_eval,
    unpack_tuple_wrapper,
)

__all__ = [
    "NormConfig",
    "normalize",
    "normalize_for_asr_eval",
    "unpack_tuple_wrapper",
    "latin_to_adlam",
    "adlam_to_latin",
    "is_adlam",
    "to_ipa",
    "AuditReport",
    "inspect_text",
    "inspect_corpus",
    "inspect_splits",
]
