"""Unit tests for lossless bidirectional UNESCO Pan-Fula Latin <-> Adlam transliteration."""

import pytest

from wa_norm.cli import main as cli_main
from wa_norm.fula import adlam_to_latin, is_adlam, latin_to_adlam

PAN_FULA_ROUNDTRIP_SENTENCES = [
    # Fuuta Tooro (Pulaar)
    "Miɗo weltii no feewi e ɗemngal Pulaar hannde.",
    "Ñande 8 e lewru siilto, yimɓe ɓee keɓii kabaaru.",
    # Fuuta Jaloo (Pular)
    "Himo yaha ka suudu fii janngugol jonta.",
    "Ɓiɗɗo on no ñama ñaamri welndi.",
    # Maasina (Mali)
    "Miccito-ɗon duuɓi tati, jemma e ñalooma, mi ŋoottaali.",
    # Liptako (Burkina)
    "Onon, oɗon mbi'a: Faa hannden lebbi nay de tayri wara.",
    # Adamawa / Borgu / Bororro / Caka (Eastern Fulfulde)
    "Njaŋkine ko'e mooɗon yeeso Jawmiraawo, nden kam o ɓaŋgtan on.",
    "Amma mo golle mum yiite ñaami, dullan riiba mum.",
    "Yimɓe ɓe'e ɓe kuwanooɓe Allah Mawɗo!",
    # Pre-nasalized clusters, implosives, glottal stops, geminates, long vowels, loanwords
    "Ngol mbabba ndii njoorndi ŋaari ƴiiƴam wi'i ko'e shaari vaala zamaanu.",
    # ALL-CAPS headlines & Titlecase long-vowel names
    "YEESU MO NASARATU, LAAMIIƊO YAHUDUUƁE! Aamadu e YERO DOORO JALLO.",
]


@pytest.mark.parametrize("sentence", PAN_FULA_ROUNDTRIP_SENTENCES)
def test_lossless_latin_adlam_roundtrip(sentence):
    adlam = latin_to_adlam(sentence)
    assert is_adlam(adlam)
    recovered = adlam_to_latin(adlam)
    assert recovered == sentence


def test_adlam_official_unicode_markers():
    # Alif lengthener U+1E944 on 'aa', vowel lengthener U+1E945 on 'ee/oo'
    ad = latin_to_adlam("Pulaar feewi")
    assert "\U0001E944" in ad  # 𞥄 for aa
    assert "\U0001E945" in ad  # 𞥅 for ee
    # Gemination mark U+1E946 on 'ɗɗ'
    assert "\U0001E946" in latin_to_adlam("ɓiɗɗo")
    # Hamza U+1E947 on glottal stop
    assert "\U0001E947" in latin_to_adlam("wi'i")
    # Pre-nasalization mark U+1E94B on mb/nd/nj/ng onsets
    for word in ("mbabba", "ndiyam", "njaŋkine", "ngol"):
        enc = latin_to_adlam(word)
        assert "\U0001E94B" in enc
        assert adlam_to_latin(enc) == word


def test_adlam_digits_punctuation_and_palatal_options():
    enc = latin_to_adlam("2026 ñande", convert_digits=True)
    assert "\U0001E952\U0001E950\U0001E952\U0001E956" in enc
    assert adlam_to_latin(enc) == "2026 ñande"
    assert adlam_to_latin(enc, palatal_nasal="ɲ") == "2026 ɲande"
    assert adlam_to_latin(enc, palatal_nasal="ny") == "2026 nyande"
    # Initial Adlam question mark stripped cleanly
    assert adlam_to_latin("\U0001E95F" + latin_to_adlam("No mbadda?")) == "No mbadda?"
    assert latin_to_adlam("") == ""
    assert adlam_to_latin("") == ""
    assert not is_adlam("Pulaar")


def test_adlam_cli_roundtrip(capsys):
    assert cli_main(["to-adlam", "Pulaar"]) == 0
    ad = capsys.readouterr().out.strip()
    assert is_adlam(ad)
    assert cli_main(["from-adlam", ad]) == 0
    assert capsys.readouterr().out.strip() == "Pulaar"
