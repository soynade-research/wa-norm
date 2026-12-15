"""Canonical UNESCO Bamako/Niamey Pan-Fula orthography normalizer and ASR eval normalizer.

Design principles (empirically grounded across 8+ Fula dialects: Fuuta Tooro, Fuuta Jaloo,
Maasina, Liptako/Burkina, Borgu, Niger, Caka, Bororro, Nigeria, Adamawa):

  1. ALWAYS normalize keyboard/encoding noise:
     - NFC Unicode normalization & zero-width/non-breaking whitespace cleanup
     - Guinea Pular ASCII digraphs: bh -> ɓ, dh -> ɗ, yh -> ƴ (loanword-safe)
     - Eastern apostrophe-hooked implosives: 'b -> ɓ, 'd -> ɗ, 'y -> ƴ (glottal-stop & French/English safe)
     - Palatal nasal unification: ɲ / ny(+vowel) -> configurable canonical ('ñ' default, or 'ɲ' / 'ny')
     - Mobile keyboard lookalike typo: Croatian đ/Đ -> ɗ/Ɗ (empirically observed in WaxalNLP Fula)
     - Optional corpus noise cleanup: unpack Python 1-tuples ('...',), strip [tags]/<tags>,
       strip Bible glossary asterisks (*Ruuhu -> Ruuhu), normalize quotes/dashes.

  2. NEVER erase true phonemic or dialectal distinctions in canonical normalize():
     - NEVER blindly map ng -> ŋ (pre-nasalized /ᵑɡ/ vs velar nasal /ŋ/ are distinct phonemes!)
     - Preserve phonemic vowel length (aa, ee, ii, oo, uu) and consonant gemination (ll, nn, tt, ɓɓ, ɗɗ)
     - Preserve intervocalic glottal stops (wi'i, ko'e, ɓe'e, ca'e, bi'eteeɗo)
     - Preserve dialect morphology & phonology (himo vs oɗo vs o ɗon, alaa vs walaa, jonta vs jooni, sh vs s).
"""

from __future__ import annotations

import ast
import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

from wa_norm.common import FRENCH_CS_WORDS

PalatalNasal = Literal["ñ", "ɲ", "ny"]

# Words where 'dh', 'bh', or 'ny+vowel' belong to French/English/Arabic/proper loanwords
# and should NOT be converted into Fula implosives/palatals.
_DH_BH_EXCEPTIONS = frozenset(
    {
        "adhere",
        "adhered",
        "adherence",
        "adherent",
        "adherents",
        "adherer",
        "adhérer",
        "adhérent",
        "adhérents",
        "adhésion",
        "adhesion",
        "adhesive",
        "buddha",
        "buddhism",
        "buddhist",
        "bouddha",
        "bouddhisme",
        "gandhi",
        "riyadh",
        "ramadhan",
        "madhhab",
        "dhikr",
        "dhimmi",
        "subhead",
        "subheadings",
        "abhor",
        "abhorrent",
    }
)

_NY_EXCEPTIONS = frozenset(
    {
        "kenya",
        "kenyan",
        "kenyans",
        "kenyatta",
        "canyon",
        "canyons",
        "banyan",
        "lanyard",
        "nyasa",
        "nyasaland",
        "tanzanya",
        "kanye",
        "sonya",
        "tonya",
        "tanya",
        "anya",
        "enya",
        "nyala",
    }
)

# French, English, and proper-noun allowlist protecting authentic `gui`/`gue` tokens from
# French-orthography Fula hard-g simplification (`gui/gue` -> `gi/ge`, e.g., `jogui` -> `jogi`).
_FRENCH_GU_EXCEPTIONS = FRENCH_CS_WORDS | frozenset(
    {
        "aigu",
        "aiguille",
        "aiguilles",
        "algue",
        "algues",
        "alléguer",
        "ambigu",
        "ambiguïté",
        "bague",
        "bagues",
        "bilingue",
        "bilingues",
        "blague",
        "blagues",
        "catalogue",
        "catalogues",
        "colleague",
        "colleagues",
        "collègue",
        "collègues",
        "collegue",
        "collegues",
        "delegue",
        "delegues",
        "délégué",
        "délégués",
        "dengue",
        "dialogue",
        "dialoguer",
        "dialogues",
        "digue",
        "digues",
        "distingue",
        "distingué",
        "distinguer",
        "drogue",
        "drogué",
        "drogues",
        "exigu",
        "fatigue",
        "fatigué",
        "fatiguée",
        "fatiguer",
        "fatigues",
        "figue",
        "figues",
        "figure",
        "figurer",
        "guadeloupe",
        "guatemala",
        "guêpe",
        "guerilla",
        "guérilla",
        "guérir",
        "guérison",
        "guérisseur",
        "guerre",
        "guerres",
        "guerrier",
        "guerriers",
        "guerrilla",
        "guess",
        "guest",
        "guests",
        "guetter",
        "gueule",
        "guichet",
        "guichets",
        "guidage",
        "guide",
        "guidé",
        "guidée",
        "guider",
        "guides",
        "guild",
        "guillaume",
        "guillemet",
        "guillemets",
        "guillotine",
        "guilt",
        "guilty",
        "guinea",
        "guinee",
        "guinée",
        "guineen",
        "guinéen",
        "guineenne",
        "guinéenne",
        "guineennes",
        "guinéennes",
        "guineens",
        "guinéens",
        "guirlande",
        "guise",
        "guitar",
        "guitare",
        "guitares",
        "guyane",
        "harangue",
        "haranguer",
        "intrigue",
        "intrigues",
        "langue",
        "langues",
        "league",
        "léguer",
        "ligue",
        "ligues",
        "linguiste",
        "linguistique",
        "longue",
        "longuement",
        "longues",
        "longueur",
        "mangue",
        "mangues",
        "marguerite",
        "merengue",
        "meringue",
        "morgue",
        "morgues",
        "mosque",
        "multilingue",
        "narguer",
        "naviguer",
        "orgueil",
        "orgueilleux",
        "pirogue",
        "pirogues",
        "plague",
        "portugais",
        "portugaise",
        "portugaises",
        "prodigue",
        "prodiguer",
        "rigueur",
        "rigoureux",
        "rogue",
        "sanguin",
        "sanguine",
        "seringue",
        "seringues",
        "tongue",
        "vague",
        "vagues",
        "vigueur",
    }
)

_FRENCH_ACCENT_CHARS = frozenset("éèêçôîûàùœ")
_DOT_LEADER_RE = re.compile(r"\.{4,}")
_NGG_RE = re.compile(r"(?i)(n)gg(?=[aeiouɓɗƴ])")
_GUI_GUE_RE = re.compile(r"(?i)(g)u(?=[ie])")

_BRACKET_TAG_RE = re.compile(r"\[[^\]]{1,80}\]|<[^>]{1,60}>")
_GLOSSARY_STAR_RE = re.compile(r"(?<!\w)\*(?=[A-Za-zɓɗƴŋñɲƁƊƳŊÑƝ])")
_QUOTE_MAP = str.maketrans(
    {
        "«": '"',
        "»": '"',
        "‹": '"',
        "›": '"',
        "“": '"',
        "”": '"',
        "„": '"',
        "‟": '"',
        "’": "'",
        "‘": "'",
        "ʼ": "'",
        "`": "'",
        "´": "'",
        "—": "-",
        "–": "-",
        "‑": "-",
        "−": "-",
        "\u00a0": " ",
        "\u202f": " ",
        "\u2009": " ",
        "\u200b": "",
        "\ufeff": "",
    }
)

# Mobile keyboard lookalikes empirically found in Fula datasets (e.g., WaxalNLP Fula)
_LOOKALIKE_MAP = str.maketrans(
    {
        "đ": "ɗ",
        "Đ": "Ɗ",
        "ð": "ɗ",
        "Ð": "Ɗ",
    }
)

# Token splitter preserving punctuation/whitespace delimiters (including French/European Latin letters)
_WORD_SPLIT_RE = re.compile(r"([A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ'ʼ]+)")
_APOS_IMPLOSIVE_START_RE = re.compile(r"^'([bdyBDY])(?=[aeiouAEIOUɓɗƴƁƊƳ])")
_APOS_IMPLOSIVE_MID_RE = re.compile(r"(?<=[aeiouAEIOU])'([bdyBDY])(?=[aeiouAEIOU])")
_TRAILING_APOS_IMPLOSIVE_RE = re.compile(r"([bdyBDY])'(?=[aeiouAEIOU])")
_MULTI_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")

# French elisions that must NEVER be touched even if convert_trailing_apostrophe=True
_FRENCH_ELISION_D_PREFIXES = (
    "d'un",
    "d'une",
    "d'accord",
    "d'abord",
    "d'autre",
    "d'avoir",
    "d'être",
    "d'etre",
    "d'eau",
    "d'ici",
    "d'où",
    "d'ou",
    "d'elle",
    "d'eux",
    "d'ailleurs",
    "d'après",
    "d'apres",
    "d'état",
    "d'etat",
    "d'homme",
    "d'habitude",
    "d'argent",
    "d'afrique",
    "d'école",
    "d'ecole",
    "d'enfant",
    "aujourd'hui",
)

# Eval-mode regexes
_EVAL_PUNCT_KEEP_GLOTTAL_RE = re.compile(r"[^\w\sɓɗƴŋñɲ']")
_EVAL_PUNCT_ALL_RE = re.compile(r"[^\w\sɓɗƴŋñɲ]")
_IMPLOSIVE_FOLD_MAP = str.maketrans({"ɓ": "b", "ɗ": "d", "ƴ": "y", "Ɓ": "B", "Ɗ": "D", "Ƴ": "Y"})
_LONG_VOWEL_FOLD_RE = re.compile(r"([aeiou])\1+", re.IGNORECASE)
_ENG_CLUSTER_FOLD_RE = re.compile(r"ŋ([gk])", re.IGNORECASE)


@dataclass(frozen=True)
class NormConfig:
    """Configuration for Pan-Fula text normalization."""

    palatal_nasal: PalatalNasal = "ñ"
    convert_digraphs: bool = True  # bh -> ɓ, dh -> ɗ, yh -> ƴ
    convert_apostrophe_implosives: bool = True  # 'b -> ɓ, 'd -> ɗ, 'y -> ƴ
    convert_trailing_apostrophe_implosives: bool = False  # b'/d'/y' (off by default to protect FR d')
    convert_ny_digraph: bool = True  # ny(+vowel) -> canonical palatal nasal
    convert_french_gn: bool = False  # gn(+vowel) -> palatal nasal (off by default for FR CS safety)
    fix_french_gu: bool = True  # French-guarded gui/gue -> gi/ge (e.g. jogui -> jogi, bannge)
    fix_ngg_gemination: bool = True  # non-standard ngg+V -> canonical nng+V (e.g. banggue -> bannge)
    fix_keyboard_lookalikes: bool = True  # đ/Đ -> ɗ/Ɗ
    clean_corpus: bool = True  # unpack tuples, strip [tags]/<tags>, strip *glossary, unify quotes/spaces
    preserve_newlines: bool = False


def unpack_tuple_wrapper(text: str) -> str:
    """Unpack stringified Python 1-tuples such as \"('E jamaanu...',)\" sometimes found in raw corpora."""
    stripped = text.strip()
    if stripped.startswith("(") and stripped.endswith(")") and "," in stripped:
        try:
            val = ast.literal_eval(stripped)
            if isinstance(val, tuple) and len(val) >= 1 and isinstance(val[0], str):
                return val[0]
        except (ValueError, SyntaxError):
            pass
    return text


def _replace_digraph_case_aware(word: str, src: str, lower_dst: str, upper_dst: str) -> str:
    """Replace 2-char ASCII digraph `src` (lowercase) while preserving title/upper case."""
    pattern = re.compile(re.escape(src), re.IGNORECASE)

    def _sub(match: re.Match[str]) -> str:
        tok = match.group(0)
        return upper_dst if tok[0].isupper() else lower_dst

    return pattern.sub(_sub, word)


def _replace_palatal_token(word: str, target: PalatalNasal, convert_ny: bool, convert_gn: bool) -> str:
    low = word.lower()
    is_all_upper = word.isupper() and len(word) > 1

    def _dst(is_upper_first: bool) -> str:
        if target == "ñ":
            return "Ñ" if is_upper_first else "ñ"
        if target == "ɲ":
            return "Ɲ" if is_upper_first else "ɲ"
        # target == "ny"
        if is_all_upper:
            return "NY"
        return "Ny" if is_upper_first else "ny"

    # 1. Existing Unicode palatal nasals ñ / ɲ
    out = []
    for ch in word:
        if ch in ("ñ", "ɲ"):
            out.append(_dst(False))
        elif ch in ("Ñ", "Ɲ"):
            out.append(_dst(True))
        else:
            out.append(ch)
    word = "".join(out)

    # 2. Digraph ny + vowel (e.g. nyaami, nyalooma) — protects English word-final -ny (many/any/company)
    if convert_ny and target != "ny" and low not in _NY_EXCEPTIONS:
        word = re.sub(
            r"([nN])[yY](?=[aeiouAEIOU])",
            lambda m: _dst(m.group(1).isupper()),
            word,
        )

    # 3. Optional French-style gn + vowel (disabled by default to protect French code-switching)
    if convert_gn and target != "ny":
        word = re.sub(
            r"([gG])[nN](?=[aeiouAEIOU])",
            lambda m: _dst(m.group(1).isupper()),
            word,
        )

    return word


def _is_predominantly_french_utterance(words: list[str]) -> bool:
    """Detect predominantly French code-switch utterances so Fula `gui/gue` rewrites are skipped."""
    alpha_words = [w.lower() for w in words if len(w) >= 2 and any(ch.isalpha() for ch in w)]
    if len(alpha_words) < 4:
        return False
    fr_hits = sum(
        1 for w in alpha_words if w in _FRENCH_GU_EXCEPTIONS or any(c in _FRENCH_ACCENT_CHARS for c in w)
    )
    return fr_hits >= 3 and (fr_hits / len(alpha_words)) >= 0.45


def _normalize_word(word: str, cfg: NormConfig, *, skip_french_gu: bool = False) -> str:
    low = word.lower()

    # 1. Apostrophe-hooked implosives ('b -> ɓ, 'd -> ɗ, 'y -> ƴ)
    if cfg.convert_apostrophe_implosives and "'" in word:
        impl_map = {"b": "ɓ", "B": "Ɓ", "d": "ɗ", "D": "Ɗ", "y": "ƴ", "Y": "Ƴ"}
        word = _APOS_IMPLOSIVE_START_RE.sub(lambda m: impl_map[m.group(1)], word)
        word = _APOS_IMPLOSIVE_MID_RE.sub(lambda m: impl_map[m.group(1)], word)

    if cfg.convert_trailing_apostrophe_implosives and "'" in word:
        if not any(low.startswith(p) for p in _FRENCH_ELISION_D_PREFIXES):
            impl_map = {"b": "ɓ", "B": "Ɓ", "d": "ɗ", "D": "Ɗ", "y": "ƴ", "Y": "Ƴ"}
            word = _TRAILING_APOS_IMPLOSIVE_RE.sub(lambda m: impl_map[m.group(1)], word)

    # 2. Guinea Pular ASCII digraphs (geminate bbh/ddh/yyh FIRST -> ɓɓ/ɗɗ/ƴƴ, then bh/dh/yh -> ɓ/ɗ/ƴ)
    if cfg.convert_digraphs and low not in _DH_BH_EXCEPTIONS:
        if "bbh" in low:
            word = _replace_digraph_case_aware(word, "bbh", "ɓɓ", "ƁƁ")
        if "ddh" in low:
            word = _replace_digraph_case_aware(word, "ddh", "ɗɗ", "ƊƊ")
        if "yyh" in low:
            word = _replace_digraph_case_aware(word, "yyh", "ƴƴ", "ƳƳ")
        low = word.lower()
        if "bh" in low:
            word = _replace_digraph_case_aware(word, "bh", "ɓ", "Ɓ")
        if "dh" in low:
            word = _replace_digraph_case_aware(word, "dh", "ɗ", "Ɗ")
        if "yh" in low:
            word = _replace_digraph_case_aware(word, "yh", "ƴ", "Ƴ")

    # 3. Non-standard prenasalized gemination `ngg+V -> nng+V` & French-guarded `gui/gue -> gi/ge`
    #    Apply `ngg` first so e.g. `banggue` -> `banngue` -> `bannge`.
    low = word.lower()
    is_protected_fr = (
        skip_french_gu
        or low in _FRENCH_GU_EXCEPTIONS
        or any(ch in _FRENCH_ACCENT_CHARS for ch in low)
    )
    if not is_protected_fr:
        if cfg.fix_ngg_gemination and "ngg" in low:
            def _sub_ngg(m: re.Match[str]) -> str:
                tok = m.group(0)
                if tok.isupper():
                    return "NNG"
                return "Nng" if tok[0].isupper() else "nng"

            word = _NGG_RE.sub(_sub_ngg, word)
            low = word.lower()

        if cfg.fix_french_gu and ("gui" in low or "gue" in low):
            word = _GUI_GUE_RE.sub(lambda m: m.group(1), word)

    # 4. Palatal nasal unification (ñ / ɲ / ny+vowel)
    word = _replace_palatal_token(word, cfg.palatal_nasal, cfg.convert_ny_digraph, cfg.convert_french_gn)
    return word


def normalize(text: str, config: NormConfig | None = None, **kwargs: object) -> str:
    """Normalize raw Fula text into canonical UNESCO Pan-Fula Latin orthography.

    Preserves phonemic vowel length (aa/ee/ii/oo/uu), gemination (ll/nn/tt/ɓɓ/ɗɗ),
    pre-nasalized ng vs velar nasal ŋ, intervocalic glottal stops (wi'i, ko'e),
    and all regional dialect morphology.
    """
    if not text:
        return ""

    cfg = config if config is not None else NormConfig(**kwargs)  # type: ignore[arg-type]
    s = text

    if cfg.clean_corpus:
        s = unpack_tuple_wrapper(s)

    # Always normalize Unicode composition first (handles NFD ñ, é, etc.)
    s = unicodedata.normalize("NFC", s)

    if cfg.clean_corpus:
        s = s.translate(_QUOTE_MAP)
        s = _DOT_LEADER_RE.sub("...", s)
        s = _BRACKET_TAG_RE.sub(" ", s)
        s = _GLOSSARY_STAR_RE.sub("", s)

    if cfg.fix_keyboard_lookalikes:
        s = s.translate(_LOOKALIKE_MAP)

    # Apply word-level orthographic unification while keeping punctuation intact
    parts = _WORD_SPLIT_RE.split(s)
    words = [parts[idx] for idx in range(1, len(parts), 2)]
    skip_fr_gu = _is_predominantly_french_utterance(words)
    for idx in range(1, len(parts), 2):
        parts[idx] = _normalize_word(parts[idx], cfg, skip_french_gu=skip_fr_gu)
    s = "".join(parts)

    # Whitespace cleanup
    if cfg.preserve_newlines:
        lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in s.splitlines()]
        s = _MULTI_NEWLINE_RE.sub("\n\n", "\n".join(lines)).strip()
    else:
        s = _MULTI_SPACE_RE.sub(" ", s.replace("\n", " ")).strip()

    return s


def normalize_for_asr_eval(
    text: str,
    *,
    palatal_nasal: PalatalNasal = "ñ",
    preserve_implosives: bool = True,
    preserve_vowel_length: bool = True,
    preserve_glottal: bool = True,
    fold_eng_clusters: bool = False,
) -> str:
    """Reproducible ASR evaluation normalizer for fair Fula WER/CER benchmarking.

    Args:
        text: Raw hypothesis or reference string.
        palatal_nasal: Canonical palatal nasal ('ñ', 'ɲ', or 'ny').
        preserve_implosives: If False, folds ɓ/ɗ/ƴ -> b/d/y for relaxed ASCII WER.
        preserve_vowel_length: If False, collapses aa/ee/ii/oo/uu -> a/e/i/o/u.
        preserve_glottal: If True, retains word-internal glottal stops (wi'i, ko'e).
        fold_eng_clusters: If True, maps Eastern ŋg/ŋk -> ng/nk for cross-dialect eval.
    """
    s = normalize(text, NormConfig(palatal_nasal=palatal_nasal, clean_corpus=True))
    s = s.lower()

    if fold_eng_clusters:
        s = _ENG_CLUSTER_FOLD_RE.sub(r"n\1", s)

    if not preserve_implosives:
        s = s.translate(_IMPLOSIVE_FOLD_MAP)

    if not preserve_vowel_length:
        s = _LONG_VOWEL_FOLD_RE.sub(r"\1", s)

    # Replace hyphens/punctuation with space so hyphenated compounds don't fuse words
    s = s.replace("-", " ")
    if preserve_glottal:
        s = _EVAL_PUNCT_KEEP_GLOTTAL_RE.sub(" ", s)
        # Drop stray leading/trailing apostrophes not between letters
        s = re.sub(r"(?<!\w)'|'(?!\w)", " ", s)
    else:
        s = _EVAL_PUNCT_ALL_RE.sub(" ", s)

    return _MULTI_SPACE_RE.sub(" ", s).strip()
