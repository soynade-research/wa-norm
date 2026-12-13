"""Unit tests for Broad Pan-Fula IPA G2P converter."""

from wa_norm.fula import latin_to_adlam, to_ipa


def test_ipa_core_phonology():
    assert to_ipa("ɓiɗɗo") == "ɓiɗːo"
    assert to_ipa("ƴiiƴam") == "ʄiːʄam"
    assert to_ipa("ŋaari ngol") == "ŋaːri ᵑɡol"
    assert to_ipa("mbabba ndiyam njoorndi") == "ᵐbabːa ⁿdijam ᶮd͡ʒoːrⁿdi"
    assert to_ipa("wi'i ko'e") == "wiʔi koʔe"
    assert to_ipa("nyaami ɲalooma ñande") == "ɲaːmi ɲaloːma ɲaⁿde"
    assert to_ipa("caka jonta shaari") == "t͡ʃaka d͡ʒonta ʃaːri"


def test_ipa_accepts_adlam_and_digraphs():
    assert to_ipa("Bhiddo") == "ɓidːo"
    ad = latin_to_adlam("Ɓiɗɗo on no ñama ŋaari ngol.")
    assert to_ipa(ad) == to_ipa("Ɓiɗɗo on no ñama ŋaari ngol.")
    assert to_ipa("") == ""
