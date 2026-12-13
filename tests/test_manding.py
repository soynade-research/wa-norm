"""Tests for wa_norm.manding (Pan-Manding normalizer, N'Ko <-> Latin, Broad IPA)."""

from wa_norm.manding import (
    MandingNormConfig,
    is_nko,
    latin_to_nko,
    nko_to_latin,
    normalize,
    normalize_for_asr_eval,
    to_ipa,
)


def test_bambara_eastern_normalization() -> None:
    assert normalize("Paul fílɛ, à bɛ bɔ́ k'a fɔ!") == "Paul filɛ, a bɛ bɔ k'a fɔ!"
    assert normalize("A bɛ nyɛ ɲini, ñɔgɔn fɛ.") == "A bɛ ɲɛ ɲini, ɲɔgɔn fɛ."
    # Loanword protection (Kenya, many)
    assert normalize("Kenya ka bɔ many") == "Kenya ka bɔ many"
    assert normalize_for_asr_eval("À bɛ́ k'à fɔ́: «I ni ce!»") == "a bɛ k'a fɔ i ni ce"
    assert normalize_for_asr_eval("A bɛ bɔ", fold_open_vowels=True) == "a be bo"


def test_mandinka_western_normalization_and_real_corpus_bugs() -> None:
    # Real ENG_MAN bugs: Windows-1252 \x92, ny -> ñ, optional -ng -> -ŋ
    assert normalize(" Don\x92t be discouraged ", variant="western") == "Don't be discouraged"
    assert normalize("nye i je le", variant="western") == "ñe i je le"
    # Real Meta Omnilingual mlq_Latn caron typo: Ň -> Ñ (not stripped to N!)
    assert normalize("Ňeolu be wo kono, maŋ ňaamaatoo", variant="western") == "Ñeolu be wo kono, maŋ ñaamaatoo"
    # Eval-norm automatically unifies ENG_MAN 'mang'/'ñangta' with omnilingual 'maŋ'/'ñaŋta'
    assert normalize_for_asr_eval("Ali ñangta, a mang diyaa", variant="western") == "ali ñaŋta a maŋ diyaa"
    assert normalize_for_asr_eval("Ali ñaŋta, a maŋ diyaa", variant="western") == "ali ñaŋta a maŋ diyaa"


def test_nko_to_latin_real_smol_samples() -> None:
    # Real sentence from google/smol smolsent/en_nqo.jsonl
    nko_sent = "ߊ߬ ߦߋ߫ ߘߐ߬ߣߐ߲߯ߦߊ ߞߍ߫ ߟߊ߫ ߒ ߧߋ߫ ߒ ߠߊ߫ ߥߙߍ߬ߥߙߍ ߟߋ߬ ߛߌߟߊ ߝߍ߬ ߊ߬ ߣߌ߫ ߞߊ߬"
    assert is_nko(nko_sent)
    assert nko_to_latin(nko_sent) == "a ye dɔnɔɔnya kɛ la n ɲe n na wɛrɛwɛrɛ le sila fɛ a ni ka"

    # Elision apostrophe (ߟߴߊ߬ -> l'a), punctuation (߸ -> ,), digits (߂߀߂߆ -> 2026)
    assert nko_to_latin("ߟߴߊ߬ ߸ ߂߀߂߆ ߹") == "l'a, 2026!"
    # Foreign double-dot letters: ߜ߳ -> g, ߖ߳ -> z, ߝ߳ -> v, ߛ߳ -> sh, ߞ߳ -> q
    assert nko_to_latin("ߜ߳ߊ ߖ߳ߊ ߝ߳ߊ ߛ߳ߊ ߞ߳ߊ") == "ga za va sha qa"
    # Dagbasinna cluster joiner (ߓߑߟ -> bl) vs gbakurunen echo-vowel (ߞߓߊ -> kaba, ߘߟߊߡߌ߬ߘߊ߬ -> dalamida)
    assert nko_to_latin("ߓߑߟߊ") == "bla"
    assert nko_to_latin("ߞߓߊ ߘߟߊߡߌ߬ߘߊ߬ ߓߟߐߟߐ") == "kaba dalamida bɔlɔlɔ"
    # Tone preservation mode
    toned = nko_to_latin("ߊ߬ ߞߊ߫", preserve_tones=True)
    assert "à" in toned and "ká" in toned


def test_latin_nko_roundtrip() -> None:
    samples = [
        "a ye baara kɛ ka ɲɛ",
        "n bɛ taa bamako",
        "k'a fɔ a ye, i ni ce!",
        "kan bɛɛ ka di",
        "gbɛlɛn bɛ yen",
        "bla sira fɛ",
        "ga za va sha qa",
    ]
    for s in samples:
        nko = latin_to_nko(s)
        assert is_nko(nko), f"Expected N'Ko output for {s!r}, got {nko!r}"
        rt = nko_to_latin(nko)
        assert rt == s, f"Round-trip mismatch: {s!r} -> {nko!r} -> {rt!r}"


def test_manding_auto_transliterate_and_ipa() -> None:
    assert normalize("ߊ߬ ߦߋ߫ ߓߊ߯ߙߊ ߞߍ߫ ߟߊ߫", variant="eastern") == "a ye baara kɛ la"
    assert normalize("السلام عليكم", variant="eastern") == "السلام عليكم"
    assert normalize("", variant="eastern") == ""
    assert to_ipa("gbɛlɛn baara kɛ ɲɛ", variant="eastern") == "ɡ͡bɛlɛ̃ baːra kɛ ɲɛ"
    assert to_ipa("niŋ maŋ ñaama", variant="western") == "niŋ maŋ ɲaːma"
    assert to_ipa("") == ""
    assert MandingNormConfig(variant="western").resolved_palatal() == "ñ"
