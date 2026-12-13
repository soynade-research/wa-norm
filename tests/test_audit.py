"""Unit tests for Fula orthography convention detection and keyboard-bias auditing."""

from wa_norm.fula import inspect_corpus, inspect_splits, inspect_text, latin_to_adlam


def test_convention_detection():
    assert inspect_text("Miɗo weltii no feewi ñande hannde.").detected_convention == "unesco_latin"
    assert inspect_text("Bhiddo on no dhana yhiiwa.").detected_convention == "guinea_digraphs"
    assert inspect_text("Mi 'don wi'a 'biddo 'yeeso.").detected_convention == "eastern_apostrophe"
    assert inspect_text(latin_to_adlam("Pulaar e Fulfulde.")).detected_convention == "adlam"


def test_split_keyboard_bias_detection():
    rep = inspect_splits(
        {
            "adamawa": ['“O nyaami ɓiɗɗo”', '“Mi ɗon nyaama”'],
            "maacina": ['«O ɲaami ɓiɗɗo»', '«Mi ɗon ɲaama»'],
            "pulaar": ['«O ñaami ɓiɗɗo»', '«Miɗo ñaama»'],
        }
    )
    warnings = " ".join(rep["bias_warnings"])
    assert "PALATAL KEYBOARD BIAS" in warnings
    assert "QUOTATION TYPOGRAPHY BIAS" in warnings


def test_hygiene_warnings():
    rep = inspect_corpus(
        [
            "('E jamaanu *Ruuhu [tag] ɓe đo nyama',)",
            "ويحصر نبي الله عيسى",
        ]
    )
    joined = " | ".join(rep.warnings)
    assert "tuple_wrapper" in joined
    assert "lookalike" in joined
    assert "annotation tags" in joined
    assert "glossary asterisks" in joined
    assert "Arabic script" in joined
