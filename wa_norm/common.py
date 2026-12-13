"""Shared West African text hygiene, Unicode normalization, script detection & CS guards."""

from __future__ import annotations

import ast
import re
import unicodedata
from typing import Literal

ScriptName = Literal["latin", "adlam", "nko", "arabic", "mixed", "other"]

# Windows-1252 C1 control characters empirically observed in open West African datasets (e.g., ENG_MAN)
_CP1252_C1_MAP = str.maketrans(
    {
        "\x85": "...",
        "\x91": "'",
        "\x92": "'",
        "\x93": '"',
        "\x94": '"',
        "\x95": "-",
        "\x96": "-",
        "\x97": "-",
    }
)

_TYPOGRAPHY_MAP = str.maketrans(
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

_BRACKET_TAG_RE = re.compile(r"\[[^\]]{1,80}\]|<[^>]{1,60}>")
_GLOSSARY_STAR_RE = re.compile(r"(?<!\w)\*(?=[A-Za-zÀ-ÖØ-öø-ÿɓɗƴƥŋñɲɛɔƁƊƳƤŊÑƝƐƆ])")
_MULTI_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")

# Unicode tone diacritics (combining Mn): grave, acute, circumflex, macron, breve, caron, double-acute/grave
_TONE_MARKS = frozenset(
    {
        "\u0300",  # COMBINING GRAVE ACCENT
        "\u0301",  # COMBINING ACUTE ACCENT
        "\u0302",  # COMBINING CIRCUMFLEX ACCENT
        "\u0304",  # COMBINING MACRON
        "\u0306",  # COMBINING BREVE
        "\u030c",  # COMBINING CARON
        "\u030b",  # COMBINING DOUBLE ACUTE
        "\u030f",  # COMBINING DOUBLE GRAVE
    }
)

_ADLAM_RE = re.compile(r"[\U0001E900-\U0001E95F]")
_NKO_RE = re.compile(r"[\u07C0-\u07FF]")
_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_LATIN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿɓɗƴƥŋñɲɛɔƁƊƳƤŊÑƝƐƆ]")

# High-frequency French code-switching & regional proper-noun lexicon observed across
# Senegalese/Malian/Mauritanian/Guinean/Ivorian broadcast audio (Soninke, Wolof, Serer, Fula, Bambara).
# Used to protect authentic French CS tokens from African-orthography digraph rewrites (e.g. ou->u, kh->x, gn->ñ).
FRENCH_CS_WORDS: frozenset[str] = frozenset(
    {
        # Function words, connectors, discourse markers
        "accord",
        "d'accord",
        "alors",
        "après",
        "apres",
        "aussi",
        "autre",
        "autres",
        "avant",
        "avec",
        "beaucoup",
        "bien",
        "bonjour",
        "bonsoir",
        "c'est",
        "c'était",
        "cela",
        "cette",
        "chaque",
        "chez",
        "chose",
        "choses",
        "comme",
        "comment",
        "contre",
        "d'abord",
        "d'ailleurs",
        "d'autres",
        "dans",
        "depuis",
        "deux",
        "donc",
        "encore",
        "enfin",
        "ensuite",
        "entre",
        "est",
        "était",
        "être",
        "etre",
        "faire",
        "fait",
        "faut",
        "fois",
        "jamais",
        "jour",
        "jours",
        "jusque",
        "juste",
        "l'autre",
        "l'équipe",
        "l'état",
        "l'homme",
        "leur",
        "leurs",
        "maintenant",
        "mais",
        "même",
        "meme",
        "merci",
        "moins",
        "nous",
        "où",
        "oui",
        "par",
        "parce",
        "parceque",
        "pardon",
        "partout",
        "pas",
        "pendant",
        "petit",
        "petite",
        "peu",
        "peut",
        "plus",
        "plusieurs",
        "pour",
        "pourquoi",
        "pouvoir",
        "premier",
        "première",
        "presque",
        "puis",
        "qu'est",
        "qu'il",
        "qu'on",
        "quand",
        "que",
        "quel",
        "quelle",
        "quelque",
        "quelques",
        "qui",
        "rien",
        "sans",
        "sauf",
        "selon",
        "seulement",
        "surtout",
        "toujours",
        "tous",
        "tout",
        "toute",
        "toutes",
        "très",
        "tres",
        "trop",
        "une",
        "vers",
        "voilà",
        "voila",
        "vont",
        "votre",
        "vous",
        "vrai",
        "vraiment",
        # Broadcast, civic, sports, daily code-switch nouns & verbs
        "action",
        "afrique",
        "agence",
        "aller",
        "année",
        "argent",
        "association",
        "attendant",
        "attention",
        "aujourd'hui",
        "autorité",
        "autorités",
        "bamako",
        "banque",
        "besoin",
        "bureau",
        "caméra",
        "candidat",
        "centre",
        "chance",
        "chatouiller",
        "chef",
        "client",
        "collège",
        "comité",
        "commerce",
        "communauté",
        "commune",
        "compte",
        "condition",
        "conditions",
        "conférence",
        "conseil",
        "contact",
        "contrat",
        "courage",
        "cours",
        "crise",
        "culture",
        "dakar",
        "date",
        "débat",
        "décision",
        "demande",
        "département",
        "député",
        "développement",
        "diaspora",
        "difficile",
        "dimanche",
        "direct",
        "directeur",
        "direction",
        "discours",
        "discussion",
        "docteur",
        "document",
        "dossier",
        "droit",
        "droits",
        "école",
        "ecole",
        "économie",
        "éducation",
        "education",
        "effet",
        "effort",
        "élection",
        "élections",
        "élément",
        "element",
        "émission",
        "emploi",
        "enfant",
        "enfants",
        "ensemble",
        "entreprise",
        "équipe",
        "equipe",
        "erreur",
        "essayer",
        "état",
        "etat",
        "étude",
        "études",
        "europe",
        "exemple",
        "exercice",
        "expérience",
        "expliquer",
        "famille",
        "femme",
        "femmes",
        "fête",
        "fin",
        "finance",
        "fonction",
        "fondamentale",
        "football",
        "force",
        "formation",
        "frais",
        "france",
        "français",
        "frère",
        "gambie",
        "général",
        "génération",
        "gens",
        "gestion",
        "gouvernement",
        "groupe",
        "guerre",
        "guinée",
        "habitude",
        "heure",
        "heures",
        "histoire",
        "homme",
        "hommes",
        "hôpital",
        "hôtel",
        "idée",
        "image",
        "important",
        "importante",
        "information",
        "informations",
        "initiative",
        "instant",
        "institution",
        "intérêt",
        "international",
        "internet",
        "intervention",
        "invité",
        "jeune",
        "jeunes",
        "jeunesse",
        "journal",
        "journaliste",
        "journée",
        "juge",
        "justice",
        "kayes",
        "kilomètre",
        "langue",
        "lettre",
        "liberté",
        "ligne",
        "liste",
        "livre",
        "loi",
        "lycée",
        "madame",
        "maire",
        "mairie",
        "maison",
        "maladie",
        "mali",
        "marché",
        "mariage",
        "match",
        "matin",
        "mauritanie",
        "médecin",
        "média",
        "médias",
        "membre",
        "membres",
        "message",
        "métier",
        "micro",
        "milieu",
        "militaire",
        "milliard",
        "million",
        "millions",
        "ministère",
        "ministre",
        "minute",
        "minutes",
        "mission",
        "mode",
        "mois",
        "moment",
        "monde",
        "monsieur",
        "moyen",
        "moyens",
        "musique",
        "nation",
        "national",
        "nationale",
        "niveau",
        "nombre",
        "normal",
        "nouveau",
        "nouvelle",
        "nouvelles",
        "numéro",
        "objectif",
        "occasion",
        "officiel",
        "opération",
        "opinion",
        "ordre",
        "organisation",
        "origine",
        "paix",
        "parent",
        "parents",
        "paris",
        "parler",
        "parti",
        "participer",
        "partie",
        "passer",
        "pasteur",
        "patience",
        "patron",
        "pays",
        "penser",
        "période",
        "personne",
        "personnes",
        "peuple",
        "photo",
        "place",
        "plan",
        "point",
        "police",
        "politique",
        "population",
        "position",
        "possible",
        "poste",
        "poser",
        "pouvoir",
        "pratique",
        "préfet",
        "préparer",
        "présence",
        "présent",
        "présenter",
        "président",
        "presse",
        "principe",
        "prix",
        "problème",
        "problèmes",
        "procès",
        "produit",
        "professeur",
        "programme",
        "projet",
        "projets",
        "proposition",
        "protection",
        "province",
        "public",
        "publique",
        "qualité",
        "quartier",
        "question",
        "questions",
        "radio",
        "raison",
        "rapport",
        "réalité",
        "recherche",
        "région",
        "règle",
        "relation",
        "religion",
        "rencontre",
        "répondre",
        "repondre",
        "réponse",
        "république",
        "réseau",
        "respect",
        "responsabilité",
        "responsable",
        "résultat",
        "retour",
        "réunion",
        "risque",
        "rôle",
        "route",
        "santé",
        "savoir",
        "science",
        "secteur",
        "sécurité",
        "semaine",
        "sénégal",
        "senegal",
        "sens",
        "service",
        "services",
        "session",
        "siècle",
        "situation",
        "social",
        "sociale",
        "société",
        "soir",
        "soirée",
        "solution",
        "somme",
        "source",
        "soutien",
        "spécial",
        "sport",
        "stade",
        "studio",
        "sujet",
        "suite",
        "système",
        "table",
        "télé",
        "téléphone",
        "télévision",
        "temps",
        "terrain",
        "terre",
        "territoire",
        "test",
        "texte",
        "thème",
        "titre",
        "total",
        "tour",
        "tournoi",
        "tradition",
        "transport",
        "travail",
        "travailler",
        "tribunal",
        "trouver",
        "type",
        "union",
        "unité",
        "université",
        "urgence",
        "valeur",
        "vérité",
        "version",
        "victoire",
        "vidéo",
        "vie",
        "village",
        "ville",
        "violence",
        "visite",
        "voiture",
        "voix",
        "vote",
        "voyage",
        "zone",
    }
)


def unpack_tuple_wrapper(text: str) -> str:
    """Unpack stringified Python 1-tuples such as \"('E jamaanu...',)\" sometimes found in scraped corpora."""
    stripped = text.strip()
    if stripped.startswith("(") and stripped.endswith(")") and "," in stripped:
        try:
            val = ast.literal_eval(stripped)
            if isinstance(val, tuple) and len(val) >= 1 and isinstance(val[0], str):
                return val[0]
        except (ValueError, SyntaxError):
            pass
    return text


def fix_cp1252_c1(text: str) -> str:
    """Repair stray Windows-1252 C1 control characters (e.g. \\x92 -> ', \\x93/\\x94 -> \")."""
    return text.translate(_CP1252_C1_MAP)


def clean_typography(text: str) -> str:
    """Normalize curly quotes, guillemets, dashes, NBSP, and strip zero-width/BOM markers."""
    return fix_cp1252_c1(text).translate(_TYPOGRAPHY_MAP)


def strip_corpus_artifacts(text: str) -> str:
    """Unpack tuple wrappers, unify typography, and strip [tags]/<tags> and *glossary stars."""
    s = unpack_tuple_wrapper(text)
    s = unicodedata.normalize("NFC", s)
    s = clean_typography(s)
    s = _BRACKET_TAG_RE.sub(" ", s)
    s = _GLOSSARY_STAR_RE.sub("", s)
    return s


def collapse_whitespace(text: str, *, preserve_newlines: bool = False) -> str:
    """Collapse repeated horizontal whitespace and optionally preserve paragraph newlines."""
    if preserve_newlines:
        lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in text.splitlines()]
        return _MULTI_NEWLINE_RE.sub("\n\n", "\n".join(lines)).strip()
    return _MULTI_SPACE_RE.sub(" ", text.replace("\n", " ")).strip()


def strip_combining_tones(text: str, *, keep_tilde_and_diaeresis: bool = True) -> str:
    """Strip Unicode tone diacritics while preserving African base letters (ɛ, ɔ, ɲ, ŋ, ɓ, ɗ, ƴ, ƥ).

    When ``keep_tilde_and_diaeresis=True`` (default), precomposed ``ñ`` (U+00F1) and ``ë`` (U+00EB)
    are strictly preserved — preventing silent corruption of Mandinka, Soninke, Wolof, Fula, and Serer.
    """
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFD", text)
    if keep_tilde_and_diaeresis:
        stripped = "".join(ch for ch in decomposed if ch not in _TONE_MARKS)
    else:
        stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", stripped)


def is_adlam(text: str) -> bool:
    """Return True if text contains any character in the Unicode Adlam block (U+1E900-U+1E95F)."""
    return bool(_ADLAM_RE.search(text))


def is_nko(text: str) -> bool:
    """Return True if text contains any character in the Unicode N'Ko block (U+07C0-U+07FF)."""
    return bool(_NKO_RE.search(text))


def is_arabic(text: str, *, min_ratio: float = 0.0) -> bool:
    """Return True if text contains Arabic-script characters (optionally above a letter-ratio threshold)."""
    if not text:
        return False
    if min_ratio <= 0.0:
        return bool(_ARABIC_RE.search(text))
    return arabic_char_ratio(text) >= min_ratio


def arabic_char_ratio(text: str) -> float:
    """Fraction of alphabetic characters in ``text`` belonging to Arabic script (0.0 to 1.0)."""
    if not text:
        return 0.0
    total_alpha = sum(1 for ch in text if ch.isalpha())
    if total_alpha == 0:
        return 0.0
    ar_alpha = sum(1 for ch in text if _ARABIC_RE.match(ch) and ch.isalpha())
    return ar_alpha / total_alpha


def detect_script(text: str) -> ScriptName:
    """Detect the dominant writing script in ``text``: latin, adlam, nko, arabic, mixed, or other."""
    if not text:
        return "other"
    counts = {
        "latin": len(_LATIN_RE.findall(text)),
        "adlam": len(_ADLAM_RE.findall(text)),
        "nko": len(_NKO_RE.findall(text)),
        "arabic": len(_ARABIC_RE.findall(text)),
    }
    total = sum(counts.values())
    if total == 0:
        return "other"
    active = [(name, cnt) for name, cnt in counts.items() if cnt > 0]
    active.sort(key=lambda x: -x[1])
    top_name, top_cnt = active[0]
    if len(active) == 1 or (top_cnt / total) >= 0.85:
        return top_name  # type: ignore[return-value]
    return "mixed"
