"""Tests for wa_norm.soninke (French-orthography -> official phonetic Soninke, FR CS & Arabic guards, IPA)."""

from wa_norm.soninke import (
    SoninkeNormConfig,
    normalize,
    normalize_for_asr_eval,
    to_ipa,
)


def test_soninke_french_to_phonetic_core_rules() -> None:
    # French-orthography Soninke (kh, ou, gn, dj, di+V, gu+e/i, é) -> official phonetic Soninke
    fr_ortho = "baba koni do ganda i di khana noundi i diatégui noundi i tounkanou a sou ani fabé tabakhou ŋa a sou makha"
    assert normalize(fr_ortho) == "baba koni do ganda i di xana nundi i jategi nundi i tunkanu a su ani fabe tabaxu ŋa a su maxa"

    # Palatal nasal gn+V and ou -> u
    assert normalize("ya khan nen gnen sounŋa dou koyini") == "ya xan nen ñen sunŋa du koyini"

    # Mixed kh, dj, gu+e, é, ou
    assert normalize("Khassané, djimédi léguéré, sounkhasso, nakhan khasso.") == (
        "Xassane, jimedi legere, sunxasso, naxan xasso."
    )

    # Voiceless palatal affricate: thi+V -> c+V, tch -> c
    assert normalize("sinthié thiéli tcha") == "since celi ca"


def test_soninke_palatal_unification_and_elisions() -> None:
    # Unifies ñ / ɲ while preserving Soninke vowel elisions (d'in, g'in)
    src = "In wo ke dongomane d'in lemmun, g'in ɲa ñama."
    assert normalize(src, palatal_nasal="ñ") == "In wo ke dongomane d'in lemmun, g'in ña ñama."
    assert normalize(src, palatal_nasal="ɲ") == "In wo ke dongomane d'in lemmun, g'in ɲa ɲama."


def test_soninke_two_level_french_and_arabic_guards() -> None:
    # 1. Word-level French code-switching inside a Soninke utterance
    cs_sent = "d'accord ewa o hedde ké kouna o guéri agence donc pour o khana"
    norm_cs = normalize(cs_sent)
    assert "d'accord" in norm_cs
    assert "agence" in norm_cs
    assert "donc" in norm_cs
    assert "pour" in norm_cs
    assert "ke kuna" in norm_cs
    assert "geri" in norm_cs
    assert "xana" in norm_cs

    # 2. Utterance-level French guard (predominantly French sentence stays untouched)
    fr_sent = "nous allons discuter aujourd'hui pour tout préparer avec notre équipe mais toujours ensemble"
    assert normalize(fr_sent) == fr_sent

    # 3. Arabic-script guard
    ar_sent = "السلام عليكم ورحمة الله وبركاته"
    assert normalize(ar_sent) == ar_sent
    assert normalize_for_asr_eval(ar_sent) == ar_sent


def test_soninke_eval_norm_and_ipa() -> None:
    assert normalize_for_asr_eval("Khassané, sounkhasso!", fold_geminates=True) == "xasane sunxaso"
    assert normalize_for_asr_eval("Yaxannen yeeson", fold_vowel_length=True) == "yaxannen yeson"
    assert normalize("", SoninkeNormConfig()) == ""
    assert to_ipa("xana ñama ŋaara jategi celi") == "χana ɲama ŋaːra d͡ʒateɡi t͡ʃeli"
    assert to_ipa("") == ""
