"""Tests for wa_norm.wolof, wa_norm.serer, top-level router, and CLI."""

import pytest

import wa_norm
from wa_norm.cli import main as wa_cli_main


def test_wolof_module() -> None:
    assert wa_norm.wolof.normalize("Ñu tëgg ɲépp ci «Dakar»") == 'Ñu tëgg ñépp ci "Dakar"'
    assert wa_norm.wolof.normalize_for_asr_eval("Ñu tëgg ñépp!", fold_vowel_accents=True) == "ñu tëgg ñepp"
    assert wa_norm.wolof.normalize_for_asr_eval("Ñu tëgg ñépp!", fold_vowel_accents=False) == "ñu tëgg ñépp"
    assert wa_norm.wolof.to_ipa("ñu tëgg xam") == "ɲu təɡː χam"
    assert wa_norm.wolof.normalize("") == ""
    assert wa_norm.wolof.to_ipa("") == ""


def test_serer_module() -> None:
    # Seereer-Siin sentence with all 4 implosives (ɓ, ɗ, ƴ, ƥ) + French CS
    src = "Roog o roog xaƴa ñakat, laƥ ta ɗoma pour o jegatin moyen de 10000."
    assert wa_norm.serer.normalize(src) == src
    assert wa_norm.serer.normalize("đo ɲa") == "ɗo ña"
    assert wa_norm.serer.normalize_for_asr_eval("laƥ ɗoma ɓasi xaƴa", preserve_implosives=False) == "lap doma basi xaya"
    assert wa_norm.serer.to_ipa("xaƴa laƥ ɗoma") == "χaʄa laƥ ɗoma"
    assert wa_norm.serer.normalize("") == ""
    assert wa_norm.serer.to_ipa("") == ""


def test_unified_router_and_bcp47_tags() -> None:
    # Accepts ISO 639-3, 2-letter, and BCP-47 script tags (`*_Latn`)
    assert wa_norm.normalize("Bhiddo on no nyama", lang="fuc_Latn") == "Ɓiddo on no ñama"
    assert wa_norm.normalize("À bɛ́ k'à fɔ́", lang="bam_Latn") == "A bɛ k'a fɔ"
    assert wa_norm.normalize("Ňeolu maŋ", lang="mlq_Latn") == "Ñeolu maŋ"
    assert wa_norm.normalize("khana noundi", lang="snk_Latn") == "xana nundi"
    assert wa_norm.normalize("Ñu tëgg", lang="wol_Latn") == "Ñu tëgg"
    assert wa_norm.normalize("xaƴa laƥ", lang="srr_Latn") == "xaƴa laƥ"

    assert wa_norm.normalize_for_asr_eval("Khana!", lang="snk") == "xana"
    assert wa_norm.normalize_for_asr_eval("À bɛ́!", lang="bm") == "a bɛ"
    assert wa_norm.normalize_for_asr_eval("Ali ñangta", lang="mnk") == "ali ñaŋta"
    assert wa_norm.normalize_for_asr_eval("Bhiddo!", lang="ff") == "ɓiddo"
    assert wa_norm.normalize_for_asr_eval("Tëgg!", lang="wo") == "tëgg"
    assert wa_norm.normalize_for_asr_eval("Laƥ!", lang="srr") == "laƥ"

    assert wa_norm.to_ipa("khana", lang="snk") == "χana"
    assert wa_norm.to_ipa("baara", lang="bam") == "baːra"
    assert wa_norm.to_ipa("maŋ", lang="mnk") == "maŋ"
    assert wa_norm.to_ipa("ɓiɗɗo", lang="ful") == "ɓiɗːo"
    assert wa_norm.to_ipa("tëgg", lang="wol") == "təɡː"
    assert wa_norm.to_ipa("laƥ", lang="srr") == "laƥ"

    # Unified transliterate()
    adlam = wa_norm.transliterate("Pulaar", "latin", "adlam")
    assert wa_norm.transliterate(adlam, "adlam", "latin") == "Pulaar"
    nko = wa_norm.transliterate("baara", "latin", "nko")
    assert wa_norm.transliterate(nko, "nko", "latin") == "baara"
    assert wa_norm.transliterate("same", "latin", "latin") == "same"

    with pytest.raises(ValueError):
        wa_norm.normalize("test", lang="unknown_xyz")
    with pytest.raises(ValueError):
        wa_norm.normalize_for_asr_eval("test", lang="unknown_xyz")
    with pytest.raises(ValueError):
        wa_norm.to_ipa("test", lang="unknown_xyz")
    with pytest.raises(ValueError):
        wa_norm.transliterate("test", "latin", "cyrillic")


def test_cli(capsys: pytest.CaptureFixture[str]) -> None:
    assert wa_cli_main(["normalize", "-l", "snk", "khana noundi"]) == 0
    assert capsys.readouterr().out.strip() == "xana nundi"

    assert wa_cli_main(["eval-norm", "-l", "mnk", "Ali ñangta!"]) == 0
    assert capsys.readouterr().out.strip() == "ali ñaŋta"

    assert wa_cli_main(["to-ipa", "-l", "snk", "xana"]) == 0
    assert capsys.readouterr().out.strip() == "χana"

    assert wa_cli_main(["to-nko", "baara"]) == 0
    nko_out = capsys.readouterr().out.strip()
    assert wa_cli_main(["from-nko", nko_out]) == 0
    assert capsys.readouterr().out.strip() == "baara"

    assert wa_cli_main(["to-adlam", "Pulaar"]) == 0
    adlam_out = capsys.readouterr().out.strip()
    assert wa_cli_main(["from-adlam", adlam_out]) == 0
    assert capsys.readouterr().out.strip() == "Pulaar"

    assert wa_cli_main(["detect-script", "السلام عليكم"]) == 0
    assert capsys.readouterr().out.strip() == "arabic"
