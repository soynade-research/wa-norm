"""Tests for wa_norm.common shared utilities."""

from wa_norm.common import (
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


def test_cp1252_and_typography() -> None:
    assert fix_cp1252_c1("Don\x92t stop\x97now\x85") == "Don't stop-now..."
    assert collapse_whitespace(clean_typography("«Bonjour» \u00a0—\u200b ‘test’")) == '"Bonjour" - \'test\''


def test_strip_corpus_artifacts() -> None:
    assert unpack_tuple_wrapper("('E jamaanu',)") == "E jamaanu"
    assert unpack_tuple_wrapper("plain text") == "plain text"
    assert collapse_whitespace(strip_corpus_artifacts("('«*Ruuhu [tag] <noise>»',)")) == '"Ruuhu "'
    assert collapse_whitespace("  a   b\n\n\n c  ", preserve_newlines=True) == "a b\n\nc"
    assert collapse_whitespace("  a   b\n c  ", preserve_newlines=False) == "a b c"


def test_strip_combining_tones_preserves_tilde_and_diaeresis() -> None:
    # Bambara tones stripped, African base letters preserved
    assert strip_combining_tones("Paul fílɛ, à bɛ bɔ́") == "Paul filɛ, a bɛ bɔ"
    # Critically: ñ (U+00F1) and ë (U+00EB) MUST NOT be stripped to n / e!
    assert strip_combining_tones("Ñaama tëgg ñépp ɓiɗɗo") == "Ñaama tëgg ñepp ɓiɗɗo"
    # Optional aggressive mode strips all Mn
    assert strip_combining_tones("ñë", keep_tilde_and_diaeresis=False) == "ne"
    assert strip_combining_tones("") == ""


def test_script_detection() -> None:
    assert detect_script("Pulaar e Soninke") == "latin"
    assert detect_script("𞤆𞤵𞤤𞤢𞥄𞤪") == "adlam"
    assert is_adlam("𞤆𞤵𞤤𞤢𞥄𞤪")
    assert detect_script("ߊ߬ ߦߋ߫ ߘߐ߬ߣߐ߲߯ߦߊ ߞߍ߫ ߟߊ߫") == "nko"
    assert is_nko("ߊ߬ ߦߋ߫")
    assert detect_script("السلام عليكم ورحمة الله") == "arabic"
    assert is_arabic("السلام عليكم ورحمة الله", min_ratio=0.8)
    assert arabic_char_ratio("السلام عليكم") == 1.0
    assert arabic_char_ratio("12345") == 0.0
    assert not is_arabic("")
    assert detect_script("Soninke السلام عليكم") == "mixed"
    assert detect_script("12345 !!!") == "other"
    assert detect_script("") == "other"
