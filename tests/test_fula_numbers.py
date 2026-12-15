"""Unit tests for Pan-Fula spoken-word number TN and deterministic ITN."""

import pytest

import wa_norm
from wa_norm.cli import main as cli_main
from wa_norm.fula.numbers import (
    digits_to_words,
    inverse_normalize_numbers,
    normalize_numbers,
    number_to_words,
    words_to_number,
)


def test_number_to_words_across_dialects():
    assert number_to_words(0) == "meere"
    assert number_to_words(1) == "go'o"
    assert number_to_words(6) == "jeegom"
    assert number_to_words(15) == "sappo e joyi"
    assert number_to_words(20) == "noogaas"
    assert number_to_words(34) == "cappanɗe tati e nayi"
    assert number_to_words(100) == "teemedere"
    assert number_to_words(250) == "teemeɗɗe ɗiɗi e cappanɗe joyi"
    assert number_to_words(1000) == "ujunere"
    assert number_to_words(2026) == "ujunaaje ɗiɗi e noogaas e jeegom"
    assert number_to_words(15000) == "ujunaaje sappo e joyi"
    assert number_to_words(1_500_000) == "miliyoŋ e ujunaaje teemeɗɗe joyi"
    # Pular (Fuuta Jaloo)
    assert number_to_words(1000, dialect="pular") == "wuluure"
    assert number_to_words(2026, dialect="pular") == "wuluuje ɗiɗi e noogaas e jeegom"
    # Eastern Fulfulde (Adamawa / Nigeria)
    assert number_to_words(100, dialect="eastern") == "hemre"
    assert number_to_words(305, dialect="eastern") == "keme tati bee jowi"
    assert number_to_words(2026, dialect="eastern") == "dubuuje ɗiɗi bee noogas bee joweego"


@pytest.mark.parametrize("dialect", ["pulaar", "pular", "eastern"])
def test_roundtrip_tn_itn_wide_range(dialect):
    samples = [
        0, 1, 2, 5, 6, 7, 8, 9, 10, 11, 15, 19, 20, 21, 29, 30, 42, 55, 78, 99,
        100, 101, 115, 120, 200, 205, 340, 512, 999,
        1000, 1001, 1009, 1020, 1984, 2000, 2005, 2026, 9999,
        10000, 10005, 10105, 15000, 15005, 15020, 25430, 125304, 999999,
        1_000_000, 1_500_000, 3_020_007, 1_000_000_000, 2_500_000_000,
    ]
    for n in samples:
        spoken = number_to_words(n, dialect=dialect)
        parsed = words_to_number(spoken)
        assert parsed == n, f"[{dialect}] {n} -> {spoken!r} -> {parsed!r}"


def test_normalize_numbers_and_inverse_itn_in_sentences():
    # Cardinals, years, percentages, decimals, phone/ID digit runs
    assert normalize_numbers("Hitaande 2026, 15,000 yimɓe e 50% njaɓii.") == (
        "Hitaande ujunaaje ɗiɗi e noogaas e jeegom, ujunaaje sappo e joyi yimɓe e cappanɗe joyi e nder teemedere njaɓii."
    )
    assert inverse_normalize_numbers(
        "Hitaande ujunaaje ɗiɗi e noogaas e jeegom, ujunaaje sappo e joyi yimɓe e cappanɗe joyi e nder teemedere njaɓii."
    ) == "Hitaande 2026, 15000 yimɓe e 50% njaɓii."

    # Long numeric IDs / phone numbers are read digit by digit and reconstructed deterministically
    spoken_id = normalize_numbers("Nooto 186418815 walla +221 77 123 45 67.")
    assert spoken_id == (
        "Nooto go'o jeetati jeegom nayi go'o jeetati jeetati go'o joyi "
        "walla ɗiɗi ɗiɗi go'o jeeɗiɗi jeeɗiɗi go'o ɗiɗi tati nayi joyi jeegom jeeɗiɗi."
    )
    assert inverse_normalize_numbers(spoken_id) == "Nooto 186418815 walla 221771234567."

    # Decimals
    dec_tn = normalize_numbers("Ñalnde 3.5 kilo.")
    assert dec_tn == "Ñalnde tati toɓɓere joyi kilo."
    assert inverse_normalize_numbers(dec_tn) == "Ñalnde 3.5 kilo."

    # Standalone small prose numbers preserved by default, converted when opted in
    assert inverse_normalize_numbers("Yimɓe ɗiɗi ngari.") == "Yimɓe ɗiɗi ngari."
    assert inverse_normalize_numbers("Yimɓe ɗiɗi ngari.", convert_single_digits=True) == "Yimɓe 2 ngari."

    # Alphanumeric identifiers stay untouched
    assert normalize_numbers("Reso 4G e MP3") == "Reso 4G e MP3"

    # Space-grouped thousands (e.g. "15 000") are read as cardinals, not phone digits
    assert normalize_numbers("Mbuuɗu 15 000") == "Mbuuɗu ujunaaje sappo e joyi"


def test_top_level_tn_itn_and_cli(capsys):
    assert wa_norm.tn("2026", lang="fuf") == "wuluuje ɗiɗi e noogaas e jeegom"
    assert wa_norm.itn("wuluuje ɗiɗi e noogaas e jeegom", lang="ful") == "2026"
    assert wa_norm.tn("305", lang="fub") == "keme tati bee jowi"
    assert wa_norm.itn("keme tati bee jowi", lang="ful") == "305"

    assert cli_main(["tn", "-l", "ful", "Hitaande 2026"]) == 0
    assert capsys.readouterr().out.strip() == "Hitaande ujunaaje ɗiɗi e noogaas e jeegom"
    assert cli_main(["itn", "-l", "ful", "Hitaande ujunaaje ɗiɗi e noogaas e jeegom"]) == 0
    assert capsys.readouterr().out.strip() == "Hitaande 2026"


def test_digits_to_words_and_validation():
    assert digits_to_words("0123456789") == "meere go'o ɗiɗi tati nayi joyi jeegom jeeɗiɗi jeetati jeenayi"
    assert words_to_number("") is None
    assert words_to_number("pulaar wuro") is None
    with pytest.raises(ValueError):
        number_to_words(-1)
    with pytest.raises(ValueError):
        wa_norm.tn("10", lang="unknown")
    with pytest.raises(ValueError):
        wa_norm.itn("sappo", lang="unknown")
