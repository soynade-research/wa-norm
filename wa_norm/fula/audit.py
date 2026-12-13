"""Orthography convention detector and cross-split annotator-keyboard bias auditor."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from .adlam import is_adlam

_MARKERS: dict[str, re.Pattern[str]] = {
    "unesco_implosives": re.compile(r"[ɓɗƴƁƊƳ]"),
    "unesco_eng": re.compile(r"[ŋŊ]"),
    "palatal_ñ": re.compile(r"[ñÑ]"),
    "palatal_ɲ": re.compile(r"[ɲƝ]"),
    "palatal_ny": re.compile(r"[nN][yY](?=[aeiouAEIOU])"),
    "guinea_digraphs": re.compile(r"(?:bh|dh|yh)", re.IGNORECASE),
    "apostrophe_implosives": re.compile(r"(?:^|[\saeiouAEIOU])['’ʼ][bdyBDY](?=[aeiouAEIOU])"),
    "lookalike_croatian_d": re.compile(r"[đĐðÐ]"),
    "long_vowels": re.compile(r"(aa|ee|ii|oo|uu)", re.IGNORECASE),
    "geminates": re.compile(r"(bb|dd|ff|gg|jj|kk|ll|mm|nn|pp|rr|ss|tt|ww|yy|ɓɓ|ɗɗ|ƴƴ)", re.IGNORECASE),
    "arabic_script": re.compile(r"[\u0600-\u06FF]"),
    "adlam_script": re.compile(r"[\U0001E900-\U0001E95F]"),
    "tuple_wrapper": re.compile(r"^\s*\(\s*['\"]"),
    "bracket_tags": re.compile(r"\[[^\]]{1,80}\]|<[^>]{1,60}>"),
    "glossary_asterisks": re.compile(r"(?<!\w)\*[A-Za-zɓɗƴŋñɲƁƊƳŊÑƝ]"),
    "guillemets": re.compile(r"[«»‹›]"),
    "curly_quotes": re.compile(r"[“”„‟]"),
}


@dataclass
class AuditReport:
    """Summary of orthography conventions and potential corpus hygiene issues."""

    num_rows: int
    non_empty_rows: int
    detected_convention: str
    palatal_style: str
    marker_row_pct: dict[str, float] = field(default_factory=dict)
    nfd_combining_pct: float = 0.0
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "num_rows": self.num_rows,
            "non_empty_rows": self.non_empty_rows,
            "detected_convention": self.detected_convention,
            "palatal_style": self.palatal_style,
            "marker_row_pct": self.marker_row_pct,
            "nfd_combining_pct": self.nfd_combining_pct,
            "warnings": self.warnings,
        }


def inspect_corpus(texts: Iterable[str]) -> AuditReport:
    """Audit a collection of Fula strings for orthography convention and hygiene issues."""
    rows = list(texts)
    non_empty = [t for t in rows if isinstance(t, str) and t.strip()]
    denom = max(len(non_empty), 1)

    hits: Counter[str] = Counter()
    nfd_rows = 0
    for t in non_empty:
        if any(unicodedata.category(ch) == "Mn" for ch in t):
            nfd_rows += 1
        for k, pat in _MARKERS.items():
            if pat.search(t):
                hits[k] += 1

    pct = {k: round(100.0 * hits[k] / denom, 2) for k in _MARKERS if hits[k] > 0}
    nfd_pct = round(100.0 * nfd_rows / denom, 2)

    # Detect dominant palatal nasal style
    p_tilde = pct.get("palatal_ñ", 0.0)
    p_ipa = pct.get("palatal_ɲ", 0.0)
    p_ny = pct.get("palatal_ny", 0.0)
    active_palatals = [name for name, val in (("ñ", p_tilde), ("ɲ", p_ipa), ("ny", p_ny)) if val >= 1.0]
    if len(active_palatals) > 1:
        palatal_style = "mixed(" + "+".join(active_palatals) + ")"
    elif len(active_palatals) == 1:
        palatal_style = active_palatals[0]
    else:
        palatal_style = "none_detected"

    # Detect dominant script/orthography convention
    if pct.get("adlam_script", 0.0) >= 50.0:
        convention = "adlam"
    elif pct.get("guinea_digraphs", 0.0) >= 10.0 and pct.get("unesco_implosives", 0.0) < 20.0:
        convention = "guinea_digraphs"
    elif pct.get("apostrophe_implosives", 0.0) >= 10.0 and pct.get("unesco_implosives", 0.0) < 20.0:
        convention = "eastern_apostrophe"
    elif pct.get("unesco_implosives", 0.0) >= 10.0:
        if pct.get("guinea_digraphs", 0.0) >= 5.0 or pct.get("apostrophe_implosives", 0.0) >= 5.0:
            convention = "mixed_unesco_and_ascii"
        elif palatal_style == "ɲ":
            convention = "unesco_latin_ipa_ɲ"
        elif palatal_style == "ny":
            convention = "unesco_latin_eastern_ny"
        else:
            convention = "unesco_latin"
    else:
        convention = "ascii_or_non_fula"

    warnings: list[str] = []
    if pct.get("tuple_wrapper", 0.0) > 0:
        warnings.append(f"tuple_wrapper detected in {pct['tuple_wrapper']}% of rows (enable clean_corpus=True)")
    if pct.get("lookalike_croatian_d", 0.0) > 0:
        warnings.append(f"keyboard lookalike đ/ð detected in {pct['lookalike_croatian_d']}% of rows (fix_keyboard_lookalikes=True)")
    if pct.get("bracket_tags", 0.0) >= 1.0:
        warnings.append(f"annotation tags [..]/<..> in {pct['bracket_tags']}% of rows")
    if pct.get("glossary_asterisks", 0.0) >= 0.5:
        warnings.append(f"glossary asterisks (*Word) in {pct['glossary_asterisks']}% of rows")
    if pct.get("arabic_script", 0.0) >= 1.0:
        warnings.append(f"Arabic script detected in {pct['arabic_script']}% of rows")
    if nfd_pct >= 1.0:
        warnings.append(f"NFD combining marks in {nfd_pct}% of rows")

    return AuditReport(
        num_rows=len(rows),
        non_empty_rows=len(non_empty),
        detected_convention=convention,
        palatal_style=palatal_style,
        marker_row_pct=pct,
        nfd_combining_pct=nfd_pct,
        warnings=warnings,
    )


def inspect_text(text: str) -> AuditReport:
    """Inspect a single Fula string for script and orthography markers."""
    rep = inspect_corpus([text])
    if is_adlam(text):
        rep.detected_convention = "adlam"
    return rep


def inspect_splits(splits: Mapping[str, Iterable[str]]) -> dict[str, Any]:
    """Compare orthography conventions across dialect/dataset splits to catch keyboard bias."""
    per_split = {name: inspect_corpus(texts) for name, texts in splits.items()}
    palatal_styles = {name: rep.palatal_style for name, rep in per_split.items()}
    quote_styles = {
        name: (
            "guillemets"
            if rep.marker_row_pct.get("guillemets", 0.0) > rep.marker_row_pct.get("curly_quotes", 0.0)
            else ("curly_quotes" if rep.marker_row_pct.get("curly_quotes", 0.0) > 0 else "ascii_or_none")
        )
        for name, rep in per_split.items()
    }

    bias_warnings: list[str] = []
    if len(set(palatal_styles.values()) - {"none_detected"}) > 1:
        bias_warnings.append(
            f"PALATAL KEYBOARD BIAS across splits: {palatal_styles} — normalize before training Dialect ID!"
        )
    if len(set(quote_styles.values()) - {"ascii_or_none"}) > 1:
        bias_warnings.append(
            f"QUOTATION TYPOGRAPHY BIAS across splits: {quote_styles} — clean typography before training Dialect ID!"
        )

    return {
        "splits": {name: rep.to_dict() for name, rep in per_split.items()},
        "bias_warnings": bias_warnings,
    }
