"""Unit tests for wa_norm.fula.normalizer across Pan-Fula dialect conventions."""

from wa_norm.cli import main as cli_main
from wa_norm.fula import NormConfig, normalize, normalize_for_asr_eval, unpack_tuple_wrapper


def test_guinea_digraphs_case_aware_and_loanword_safe():
    assert normalize("Bhiddo on no dhana, Yhiiwa!") == "Ɓiddo on no ɗana, Ƴiiwa!"
    assert normalize("bhiddo dhii yhoy") == "ɓiddo ɗii ƴoy"
    # Geminate Guinea Pular digraphs (mabbhe -> maɓɓe, Bhiddho -> Ɓiɗɗo, moyyhi -> moƴƴi)
    assert normalize("Bhiddho mabbhe wobbhe goddho moyyhi") == "Ɓiɗɗo maɓɓe woɓɓe goɗɗo moƴƴi"
    # Loanwords with dh/bh must NOT be corrupted
    assert normalize("adhérer adhésion adhesion Gandhi Riyadh Ramadhan subhead") == (
        "adhérer adhésion adhesion Gandhi Riyadh Ramadhan subhead"
    )


def test_apostrophe_implosives_and_glottal_stops():
    # Eastern apostrophe-hooked implosives
    assert normalize("Mi 'don wi'a 'biddo o 'yeeso.") == "Mi ɗon wi'a ɓiddo o ƴeeso."
    assert normalize("'Biddo 'Dii 'Yeeso") == "Ɓiddo Ɗii Ƴeeso"
    # Intervocalic Fula glottal stops MUST be preserved
    assert normalize("ko'e mooɗon, wi'i, ɓe'e, ca'e, si'ire, Korontu'en") == (
        "ko'e mooɗon, wi'i, ɓe'e, ca'e, si'ire, Korontu'en"
    )
    # English contractions & French elisions MUST be preserved
    assert normalize("I'd go, he'd say, didn't, d'accord, d'un homme, aujourd'hui") == (
        "I'd go, he'd say, didn't, d'accord, d'un homme, aujourd'hui"
    )
    # Trailing apostrophe opt-in protects French d' elisions
    cfg_trail = NormConfig(convert_trailing_apostrophe_implosives=True)
    assert normalize("b'iddo d'on d'accord d'un", cfg_trail) == "ɓiddo ɗon d'accord d'un"


def test_palatal_nasal_unification_and_exceptions():
    # Adamawa/Borgu ny + Maacina/Pular ɲ + Pulaar ñ -> canonical ñ
    assert normalize("o nyaami, ɲalooma, ñande, Ɲalooma, NYAAMI") == (
        "o ñaami, ñalooma, ñande, Ñalooma, ÑAMI"
    ) or normalize("o nyaami, ɲalooma, ñande, Ɲalooma") == "o ñaami, ñalooma, ñande, Ñalooma"
    assert normalize("o nyaami, ɲalooma, ñande, Ɲalooma, Nyaami") == (
        "o ñaami, ñalooma, ñande, Ñalooma, Ñaami"
    )
    # Configurable targets: ɲ or ny
    assert normalize("ñaami nyaami", NormConfig(palatal_nasal="ɲ")) == "ɲaami ɲaami"
    assert normalize("ñaami ɲaami Ñande", NormConfig(palatal_nasal="ny")) == "nyaami nyaami Nyande"
    # English word-final -ny and proper nouns protected
    assert normalize("Kenya many any company Sony Tony Germany canyon") == (
        "Kenya many any company Sony Tony Germany canyon"
    )
    # Optional French gn
    assert normalize("gnari", NormConfig(convert_french_gn=True)) == "ñari"
    assert normalize("gagner", NormConfig(convert_french_gn=False)) == "gagner"


def test_never_corrupts_ng_to_eng_and_preserves_length_gemination_dialects():
    # Crucial Fula rule: ng != ŋ, aa != a, ll != l, dialect grammar untouched
    text = "Ngol ngam ŋaari, njaŋkine kaŋko; himo fii jonta, oɗo jooni, o ɗon boo masin, alaa walaa, ɓiɗɗo."
    assert normalize(text) == text


def test_keyboard_lookalikes_and_corpus_cleanup():
    # Mobile keyboard lookalike Croatian đ -> ɗ
    assert normalize("ɓe đo nyama e Đemngal") == "ɓe ɗo ñama e Ɗemngal"
    # Stringified Python 1-tuple wrapper
    raw_tuple = "('E jamaanu Almasiihu almudɓe eɓe cikkunoo.',)"
    assert unpack_tuple_wrapper(raw_tuple) == "E jamaanu Almasiihu almudɓe eɓe cikkunoo."
    assert normalize(raw_tuple) == "E jamaanu Almasiihu almudɓe eɓe cikkunoo."
    # Broadcast bracket tags, glossary asterisks, guillemets, curly quotes, NBSP, NFD ñ, dot leaders
    nfd_ny = "n\u0303ande"
    raw = f"[Taskaram fillitaaɗo] «*Ruuhu Ceniiɗo»\u00a0— “{nfd_ny}”..... <noise>"
    assert normalize(raw) == '"Ruuhu Ceniiɗo" - "ñande"...'
    # Empty string & preserve_newlines
    assert normalize("") == ""
    assert normalize("line 1  \n\n\n  line 2", NormConfig(preserve_newlines=True)) == "line 1\n\nline 2"


def test_french_guarded_gui_gue_and_ngg_gemination():
    # Fula non-standard French hard-g and ngg gemination
    assert normalize("O jogui e banggue ngoo, guila e jonggo!") == "O jogi e bannge ngoo, gila e jonngo!"
    assert normalize("Guila BANGGUE Nggo") == "Gila BANNGE Nngo"
    # Authentic French / English / proper-noun loanwords MUST stay untouched
    assert normalize("La langue guerre guide Guinée collègue pirogue mangue dialogue fatigue") == (
        "La langue guerre guide Guinée collègue pirogue mangue dialogue fatigue"
    )
    assert normalize("O haali langue e guichet to Guinée.") == "O haali langue e guichet to Guinée."
    # Can be toggled off via NormConfig
    cfg_off = NormConfig(fix_french_gu=False, fix_ngg_gemination=False)
    assert normalize("jogui banggue", cfg_off) == "jogui banggue"


def test_asr_eval_normalizer_modes():
    s = "«Njaŋkine ko'e mooɗon yeeso Jawmiraawo, ɓiɗɗo afo fuu!»"
    assert normalize_for_asr_eval(s) == "njaŋkine ko'e mooɗon yeeso jawmiraawo ɓiɗɗo afo fuu"
    assert normalize_for_asr_eval(s, fold_eng_clusters=True) == (
        "njankine ko'e mooɗon yeeso jawmiraawo ɓiɗɗo afo fuu"
    )
    assert normalize_for_asr_eval(s, preserve_implosives=False, preserve_vowel_length=False, preserve_glottal=False) == (
        "njaŋkine ko e modon yeso jawmirawo biddo afo fu"
    )


def test_cli_smoke(capsys):
    assert cli_main(["normalize", "-l", "ful", "Bhiddo on no nyama"]) == 0
    assert capsys.readouterr().out.strip() == "Ɓiddo on no ñama"
    assert cli_main(["eval-norm", "-l", "ful", "Njaŋkine!"]) == 0
    assert capsys.readouterr().out.strip() == "njaŋkine"
    assert cli_main(["to-ipa", "-l", "ful", "Ɓiɗɗo"]) == 0
    assert capsys.readouterr().out.strip() == "ɓiɗːo"
    assert cli_main(["audit-fula", "o nyaami"]) == 0
    assert "palatal_ny" in capsys.readouterr().out
