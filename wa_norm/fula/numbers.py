"""Pan-Fula spoken-word number Text Normalization (TN) and deterministic Inverse Text Normalization (ITN).

Supports cardinals, compound numbers (0 to 999,999,999,999), decimals, percentages, and
digit-by-digit phone/ID sequences across major Fula dialect varieties:
  - ``pulaar`` (Fuuta Tooro / Maasina / Liptako): ``teemedere/teemeɗɗe``, ``ujunere/ujunaaje``, ``noogaas``, ``e``
  - ``pular`` (Fuuta Jaloo): ``teemedere/teemeɗɗe``, ``wuluure/wuluuje``, ``noogaas``, ``e``
  - ``eastern`` (Adamawa / Nigeria): ``hemre/keme``, ``dubuure/dubuuje``, ``noogas``, ``bee``

Fula numerals are base-5 additive (6..9 = 5 + 1..4) and head-initial for scale multipliers
(e.g., ``cappanɗe tati`` = 30, ``teemeɗɗe nayi`` = 400, ``ujunaaje ɗiɗi e noogaas e jeegom`` = 2026).
"""

from __future__ import annotations

import re
from typing import Literal

FulaNumberDialect = Literal["pulaar", "pular", "eastern"]

_UNITS_CANONICAL: tuple[str, ...] = (
    "meere",
    "go'o",
    "ɗiɗi",
    "tati",
    "nayi",
    "joyi",
    "jeegom",
    "jeeɗiɗi",
    "jeetati",
    "jeenayi",
)

_UNITS_EASTERN: tuple[str, ...] = (
    "meere",
    "go'o",
    "ɗiɗi",
    "tati",
    "nayi",
    "jowi",
    "joweego",
    "joweeɗiɗi",
    "joweetati",
    "joweenayi",
)

_DIALECT_LEXICON: dict[str, dict[str, str | tuple[str, ...]]] = {
    "pulaar": {
        "units": _UNITS_CANONICAL,
        "ten": "sappo",
        "twenty": "noogaas",
        "tens_pl": "cappanɗe",
        "hundred_sg": "teemedere",
        "hundred_pl": "teemeɗɗe",
        "thousand_sg": "ujunere",
        "thousand_pl": "ujunaaje",
        "million_sg": "miliyoŋ",
        "million_pl": "miliyoŋaaji",
        "billion_sg": "miliyaar",
        "billion_pl": "miliyaaraaji",
        "conj": "e",
        "point": "toɓɓere",
        "percent": "e nder teemedere",
    },
    "pular": {
        "units": _UNITS_CANONICAL,
        "ten": "sappo",
        "twenty": "noogaas",
        "tens_pl": "cappanɗe",
        "hundred_sg": "teemedere",
        "hundred_pl": "teemeɗɗe",
        "thousand_sg": "wuluure",
        "thousand_pl": "wuluuje",
        "million_sg": "miliyoŋ",
        "million_pl": "miliyoŋaaji",
        "billion_sg": "miliyaar",
        "billion_pl": "miliyaaraaji",
        "conj": "e",
        "point": "toɓɓere",
        "percent": "e nder teemedere",
    },
    "eastern": {
        "units": _UNITS_EASTERN,
        "ten": "sappo",
        "twenty": "noogas",
        "tens_pl": "cappanɗe",
        "hundred_sg": "hemre",
        "hundred_pl": "keme",
        "thousand_sg": "dubuure",
        "thousand_pl": "dubuuje",
        "million_sg": "miliyon",
        "million_pl": "miliyonji",
        "billion_sg": "miliyaar",
        "billion_pl": "miliyaarji",
        "conj": "bee",
        "point": "toɓɓere",
        "percent": "nder hemre",
    },
}

# ---- Inverse lexicon (all dialect spellings -> numeric value & grammatical role) ----

_UNIT_WORDS: dict[str, int] = {
    "meere": 0,
    "bolum": 0,
    "sero": 0,
    "zero": 0,
    "go'o": 1,
    "goo": 1,
    "gooto": 1,
    "gootel": 1,
    "gootol": 1,
    "gootum": 1,
    "ɗiɗi": 2,
    "didi": 2,
    "ɗiɗo": 2,
    "tati": 3,
    "tato": 3,
    "nayi": 4,
    "nay": 4,
    "nayo": 4,
    "joyi": 5,
    "joy": 5,
    "jowi": 5,
    "jowo": 5,
    "jeegom": 6,
    "jeego": 6,
    "jeegoo": 6,
    "jeego'o": 6,
    "joweego": 6,
    "joweegoo": 6,
    "joweego'o": 6,
    "jeeɗiɗi": 7,
    "jeedidi": 7,
    "joweeɗiɗi": 7,
    "joweedidi": 7,
    "jeetati": 8,
    "joweetati": 8,
    "jeenayi": 9,
    "jeenay": 9,
    "joweenayi": 9,
    "joweenay": 9,
}

_DIRECT_TENS: dict[str, int] = {
    "sappo": 10,
    "sapo": 10,
    "noogaas": 20,
    "noogas": 20,
    "noogaay": 20,
    "noogay": 20,
    "laso": 20,
}

_TENS_HEADS: frozenset[str] = frozenset({"cappanɗe", "cappande", "capande", "capanɗe"})

_HUNDRED_SG: frozenset[str] = frozenset({"teemedere", "teemerre", "temedere", "temerre", "hemre", "heemre"})
_HUNDRED_PL: frozenset[str] = frozenset({"teemeɗɗe", "teemedde", "temeɗɗe", "temedde", "keme", "keeme"})

# Large scales: word -> (scale_value, is_singular_default_one)
_SCALE_WORDS: dict[str, tuple[int, bool]] = {
    "ujunere": (1_000, True),
    "ujuneere": (1_000, True),
    "ujunaaje": (1_000, False),
    "ujunaaji": (1_000, False),
    "ujunaje": (1_000, False),
    "wuluure": (1_000, True),
    "wulure": (1_000, True),
    "wuluuje": (1_000, False),
    "wuluje": (1_000, False),
    "dubuure": (1_000, True),
    "dubure": (1_000, True),
    "dubu": (1_000, False),
    "dubuuje": (1_000, False),
    "dubuje": (1_000, False),
    "miliyoŋ": (1_000_000, True),
    "miliyon": (1_000_000, True),
    "miliyoŋaaji": (1_000_000, False),
    "miliyoŋji": (1_000_000, False),
    "miliyonji": (1_000_000, False),
    "miliyaar": (1_000_000_000, True),
    "miliyar": (1_000_000_000, True),
    "miliyaaraaji": (1_000_000_000, False),
    "miliyaarji": (1_000_000_000, False),
    "miliyarji": (1_000_000_000, False),
}

_CONJ_WORDS: frozenset[str] = frozenset({"e", "bee"})
_POINT_WORDS: frozenset[str] = frozenset({"toɓɓere", "tobbere", "wirgil", "virgule"})

_ALL_NUM_HEAD_WORDS: frozenset[str] = (
    frozenset(_UNIT_WORDS)
    | frozenset(_DIRECT_TENS)
    | _TENS_HEADS
    | _HUNDRED_SG
    | _HUNDRED_PL
    | frozenset(_SCALE_WORDS)
)

# Regexes for TN (Arabic numerals -> spoken Fula words)
# Matches phone/grouped digit sequences (e.g., +221 77 123 45 67, 77-123-45-67),
# thousands-grouped integers (15,000 / 15 000), decimals (3.5), percentages (50%), or plain integers.
_PHONE_GROUPED_RE = re.compile(
    r"(?<![A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ\d])"
    r"(?:\+\d{1,3}[\s.-]?)?"
    r"(?:\d{2,4}[\s.-]){2,}\d{2,4}"
    r"(?![A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ\d])"
)
_SPACE_THOUSANDS_RE = re.compile(
    r"(?<![A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ\d+])"
    r"\d{1,3}(?: \d{3})+"
    r"(?![A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ\d])"
)
_NUMERIC_TOKEN_RE = re.compile(
    r"(?<![A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ\d])"
    r"(?P<num>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)"
    r"(?P<pct>\s*%)?"
    r"(?![A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ\d])"
)


def _sub1000_to_words(n: int, lex: dict[str, str | tuple[str, ...]]) -> str:
    """Convert 1 <= n <= 999 to Fula words."""
    units: tuple[str, ...] = lex["units"]  # type: ignore[assignment]
    conj: str = lex["conj"]  # type: ignore[assignment]
    parts: list[str] = []

    hundreds, rem = divmod(n, 100)
    if hundreds == 1:
        parts.append(str(lex["hundred_sg"]))
    elif hundreds > 1:
        parts.append(f"{lex['hundred_pl']} {units[hundreds]}")

    tens, ones = divmod(rem, 10)
    if tens == 1:
        parts.append(str(lex["ten"]))
    elif tens == 2:
        parts.append(str(lex["twenty"]))
    elif tens > 2:
        parts.append(f"{lex['tens_pl']} {units[tens]}")

    if ones > 0:
        parts.append(units[ones])

    return f" {conj} ".join(parts)


def number_to_words(n: int, *, dialect: FulaNumberDialect = "pulaar") -> str:
    """Convert a non-negative integer (0 to 999,999,999,999) into spoken Fula words.

    Args:
        n: Non-negative integer.
        dialect: Dialect numeral lexicon (``'pulaar'``, ``'pular'``, or ``'eastern'``).
    """
    if n < 0 or n >= 1_000_000_000_000:
        raise ValueError(f"Supported range is 0..999_999_999_999, got {n}.")
    if dialect not in _DIALECT_LEXICON:
        raise ValueError(f"Unsupported Fula number dialect {dialect!r}. Expected 'pulaar', 'pular', or 'eastern'.")

    lex = _DIALECT_LEXICON[dialect]
    units: tuple[str, ...] = lex["units"]  # type: ignore[assignment]
    conj: str = lex["conj"]  # type: ignore[assignment]

    if n == 0:
        return units[0]

    parts: list[str] = []
    scale_defs = (
        (1_000_000_000, str(lex["billion_sg"]), str(lex["billion_pl"])),
        (1_000_000, str(lex["million_sg"]), str(lex["million_pl"])),
        (1_000, str(lex["thousand_sg"]), str(lex["thousand_pl"])),
    )

    rem = n
    prev_was_ambiguous_tens_scale = False
    for scale_val, sg_word, pl_word in scale_defs:
        q, rem = divmod(rem, scale_val)
        if q == 0:
            continue
        if q == 1:
            parts.append(sg_word)
            prev_was_ambiguous_tens_scale = False
        else:
            q_words = _sub1000_to_words(q, lex)
            parts.append(f"{pl_word} {q_words}")
            # Guard: e.g. 10,005 ("ujunaaje sappo, e joyi") vs 15,000 ("ujunaaje sappo e joyi")
            prev_was_ambiguous_tens_scale = (q % 10 == 0) and (rem > 0) and (rem < 10)

    if rem > 0:
        rem_words = _sub1000_to_words(rem, lex)
        if prev_was_ambiguous_tens_scale and parts:
            parts[-1] = parts[-1] + ","
        parts.append(rem_words)

    out = parts[0]
    for p in parts[1:]:
        if out.endswith(","):
            out = f"{out} {conj} {p}"
        else:
            out = f"{out} {conj} {p}"
    return out


def digits_to_words(digit_str: str, *, dialect: FulaNumberDialect = "pulaar") -> str:
    """Spell a numeric string (such as a phone number or ID) digit by digit in Fula."""
    if dialect not in _DIALECT_LEXICON:
        raise ValueError(f"Unsupported Fula number dialect {dialect!r}.")
    units: tuple[str, ...] = _DIALECT_LEXICON[dialect]["units"]  # type: ignore[assignment]
    spoken: list[str] = []
    for ch in digit_str:
        if "0" <= ch <= "9":
            spoken.append(units[int(ch)])
    return " ".join(spoken)


def normalize_numbers(
    text: str,
    *,
    dialect: FulaNumberDialect = "pulaar",
    spell_long_as_digits: int = 7,
) -> str:
    """Convert Arabic numerals in Fula text into spoken Fula words (Text Normalization / TN).

    - Plain integers and comma-grouped thousands become spoken Fula cardinals (e.g. ``2026`` ->
      ``ujunaaje ɗiɗi e noogaas e jeegom``).
    - Phone/ID sequences (grouped digit runs like ``77 123 45 67`` or plain integers with at least
      ``spell_long_as_digits`` digits, e.g. ``186418815``) are read digit by digit to avoid
      complex multi-million spoken errors in ASR training and TTS.
    - Percentages (``50%``) and decimals (``3.5``) are spoken naturally.
    - Alphanumeric identifiers (e.g. ``4G``, ``MP3``, ``v2``) are left untouched.
    """
    if not text or not any(ch.isdigit() for ch in text):
        return text
    if dialect not in _DIALECT_LEXICON:
        raise ValueError(f"Unsupported Fula number dialect {dialect!r}.")

    lex = _DIALECT_LEXICON[dialect]
    point_word = str(lex["point"])
    percent_phrase = str(lex["percent"])

    def _repl_phone(m: re.Match[str]) -> str:
        raw = m.group(0)
        # Distinguish thousands-grouped quantities like "15 000" or "1 500 000" from phone numbers
        parts = re.split(r"[\s.-]+", raw.lstrip("+"))
        if (
            not raw.startswith("+")
            and " " in raw
            and "-" not in raw
            and "." not in raw
            and len(parts) >= 2
            and 1 <= len(parts[0]) <= 3
            and all(len(p) == 3 for p in parts[1:])
        ):
            val = int("".join(parts))
            if val < 1_000_000_000_000:
                return number_to_words(val, dialect=dialect)
        return digits_to_words(raw, dialect=dialect)

    s = _PHONE_GROUPED_RE.sub(_repl_phone, text)

    def _repl_space_thousands(m: re.Match[str]) -> str:
        val = int(m.group(0).replace(" ", ""))
        if val < 1_000_000_000_000:
            return number_to_words(val, dialect=dialect)
        return digits_to_words(m.group(0), dialect=dialect)

    s = _SPACE_THOUSANDS_RE.sub(_repl_space_thousands, s)

    def _repl_num(m: re.Match[str]) -> str:
        raw_num = m.group("num")
        has_pct = bool(m.group("pct"))
        has_comma = "," in raw_num
        clean_num = raw_num.replace(",", "")

        if "." in clean_num:
            int_part, frac_part = clean_num.split(".", 1)
            int_val = int(int_part)
            if int_val >= 1_000_000_000_000:
                return m.group(0)
            spoken = f"{number_to_words(int_val, dialect=dialect)} {point_word} {digits_to_words(frac_part, dialect=dialect)}"
        else:
            # Long unformatted digit strings (IDs, phone numbers, codes) -> digit-by-digit
            if (not has_comma) and (len(clean_num) >= spell_long_as_digits or (len(clean_num) > 1 and clean_num.startswith("0"))):
                spoken = digits_to_words(clean_num, dialect=dialect)
            else:
                val = int(clean_num)
                if val >= 1_000_000_000_000:
                    return digits_to_words(clean_num, dialect=dialect)
                spoken = number_to_words(val, dialect=dialect)

        if has_pct:
            return f"{spoken} {percent_phrase}"
        return spoken

    return _NUMERIC_TOKEN_RE.sub(_repl_num, s)


# ---- Deterministic Fula ITN Parser ----


def _clean_itn_token(tok: str) -> str:
    return tok.lower().replace("’", "'").replace("ʼ", "'").strip()


def _parse_sub1000(tokens: list[str], start: int, *, stop_at_comma: bool = True) -> tuple[int, int, int] | None:
    """Parse a single Fula sub-1000 numeral starting at ``tokens[start]``.

    Returns ``(value, next_index, lowest_rank_consumed)`` where ranks are:
      3 = hundreds, 2 = tens, 1 = units.
    Enforces strict descending rank (hundreds -> tens -> units) so head-initial scale
    multipliers cleanly terminate before a remainder of equal or higher rank!
    """
    n = len(tokens)
    if start >= n:
        return None

    i = start
    total = 0
    prev_rank = 4  # higher than hundreds (3)
    consumed_any = False

    while i < n:
        tok = tokens[i]
        if tok == ",":
            if stop_at_comma:
                break
            break

        # Connector between sub-1000 components
        if consumed_any:
            if tok in _CONJ_WORDS:
                if i + 1 >= n:
                    break
                nxt = tokens[i + 1]
                # Stop if next token is a large scale or comma
                if nxt in _SCALE_WORDS or nxt == ",":
                    break
                # Peek next rank; only consume `e`/`bee` if next rank < prev_rank!
                nxt_rank = _peek_sub1000_rank(tokens, i + 1)
                if nxt_rank is None or nxt_rank >= prev_rank:
                    break
                i += 1
                tok = tokens[i]
            else:
                # Allow juxtaposition only when descending rank (e.g., "teemedere noogaas")
                nxt_rank = _peek_sub1000_rank(tokens, i)
                if nxt_rank is None or nxt_rank >= prev_rank:
                    break

        # Hundreds (rank 3)
        if tok in _HUNDRED_SG and prev_rank > 3:
            total += 100
            prev_rank = 3
            consumed_any = True
            i += 1
            # Optional explicit "go'o" right after singular hundred
            if i < n and tokens[i] in ("go'o", "goo") and (i + 1 >= n or tokens[i + 1] not in _UNIT_WORDS):
                i += 1
            continue

        if tok in _HUNDRED_PL and prev_rank > 3:
            if i + 1 < n and tokens[i + 1] in _UNIT_WORDS and 1 <= _UNIT_WORDS[tokens[i + 1]] <= 9:
                total += 100 * _UNIT_WORDS[tokens[i + 1]]
                prev_rank = 3
                consumed_any = True
                i += 2
                continue
            break

        # Tens (rank 2)
        if tok in _DIRECT_TENS and prev_rank > 2:
            total += _DIRECT_TENS[tok]
            prev_rank = 2
            consumed_any = True
            i += 1
            continue

        if tok in _TENS_HEADS and prev_rank > 2:
            if i + 1 < n and tokens[i + 1] in _UNIT_WORDS and 2 <= _UNIT_WORDS[tokens[i + 1]] <= 9:
                total += 10 * _UNIT_WORDS[tokens[i + 1]]
                prev_rank = 2
                consumed_any = True
                i += 2
                continue
            break

        # Units (rank 1)
        if tok in _UNIT_WORDS and prev_rank > 1:
            uval = _UNIT_WORDS[tok]
            if uval == 0 and consumed_any:
                break
            total += uval
            prev_rank = 1
            consumed_any = True
            i += 1
            if uval == 0:
                break
            continue

        break

    if not consumed_any:
        return None
    return total, i, prev_rank


def _peek_sub1000_rank(tokens: list[str], idx: int) -> int | None:
    if idx >= len(tokens):
        return None
    tok = tokens[idx]
    if tok in _HUNDRED_SG:
        return 3
    if tok in _HUNDRED_PL and idx + 1 < len(tokens) and tokens[idx + 1] in _UNIT_WORDS and 1 <= _UNIT_WORDS[tokens[idx + 1]] <= 9:
        return 3
    if tok in _DIRECT_TENS:
        return 2
    if tok in _TENS_HEADS and idx + 1 < len(tokens) and tokens[idx + 1] in _UNIT_WORDS and 2 <= _UNIT_WORDS[tokens[idx + 1]] <= 9:
        return 2
    if tok in _UNIT_WORDS:
        return 1
    return None


def _parse_cardinal(tokens: list[str], start: int) -> tuple[int, int] | None:
    """Parse a full Fula cardinal (0..999,999,999,999) starting at ``tokens[start]``."""
    n = len(tokens)
    if start >= n:
        return None

    i = start
    total = 0
    prev_scale = 10**15
    consumed_any = False

    while i < n:
        # Handle optional comma + connector between major scale chunks
        save_i = i
        if consumed_any:
            if i < n and tokens[i] == ",":
                i += 1
            if i < n and tokens[i] in _CONJ_WORDS:
                i += 1
            elif save_i == i:
                # Only allow juxtaposing a strictly smaller scale word without connector
                if i >= n or tokens[i] not in _SCALE_WORDS:
                    break

        if i >= n:
            i = save_i
            break

        tok = tokens[i]

        # Large scale chunk (billion / million / thousand)
        if tok in _SCALE_WORDS:
            scale_val, is_sg = _SCALE_WORDS[tok]
            if scale_val >= prev_scale:
                i = save_i
                break
            i += 1
            if is_sg:
                # Singular scale (ujunere / wuluure / dubuure / miliyoŋ / miliyaar)
                # Usually 1 * scale, optionally followed directly (without `e`) by a multiplier
                # (e.g. "miliyoŋ go'o" = 1M, "miliyoŋ ɗiɗi" = 2M).
                if i < n and tokens[i] not in _CONJ_WORDS and tokens[i] != ",":
                    sub = _parse_sub1000(tokens, i)
                    if sub is not None and sub[0] >= 1:
                        mult, i, _ = sub
                    else:
                        mult = 1
                else:
                    mult = 1
            else:
                sub = _parse_sub1000(tokens, i)
                if sub is None or sub[0] < 1:
                    if not consumed_any:
                        return None
                    i = save_i
                    break
                mult, i, _ = sub

            total += mult * scale_val
            prev_scale = scale_val
            consumed_any = True
            continue

        # Sub-1000 remainder (scale = 1)
        if prev_scale > 1:
            sub = _parse_sub1000(tokens, i)
            if sub is not None:
                val, i, _ = sub
                total += val
                prev_scale = 1
                consumed_any = True
                continue

        i = save_i
        break

    if not consumed_any:
        return None
    return total, i


def words_to_number(phrase: str) -> int | None:
    """Deterministically parse a spoken Fula cardinal phrase into an integer, or ``None`` if invalid."""
    if not phrase or not phrase.strip():
        return None
    raw_tokens = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ'ʼ]+|,", phrase)
    tokens = [_clean_itn_token(t) for t in raw_tokens if t.strip()]
    if not tokens:
        return None
    parsed = _parse_cardinal(tokens, 0)
    if parsed is None:
        return None
    val, end_idx = parsed
    if end_idx != len(tokens):
        return None
    return val


# Tokenizer for ITN over running prose: preserves whitespace and punctuation around words
_ITN_TOKEN_RE = re.compile(r"([A-Za-zÀ-ÖØ-öø-ÿɓɗƴŋñɲƁƊƳŊÑƝ'ʼ]+|,|[.!?;:()\"-]+|\s+)")


def inverse_normalize_numbers(
    text: str,
    *,
    convert_single_digits: bool = False,
    min_digit_sequence: int = 4,
) -> str:
    """Deterministically convert spoken Fula numbers back into Arabic digits (ITN).

    - Converts compound cardinals (>= 10, e.g. ``ujunaaje ɗiɗi e noogaas e jeegom`` -> ``2026``),
      decimals (``tati toɓɓere joyi`` -> ``3.5``), and percentages
      (``cappanɗe joyi e nder teemedere`` -> ``50%``).
    - Converts spoken digit-by-digit runs of length >= ``min_digit_sequence`` into compact digit
      strings (e.g. ``go'o jeetati jeegom nayi go'o jeetati jeetati go'o joyi`` -> ``186418815``).
    - By default (``convert_single_digits=False``), standalone prose digits 0..9 (like ``go'o``,
      ``ɗiɗi``) stay as words unless part of a decimal, percentage, or digit sequence.
    """
    if not text:
        return ""

    raw_pieces = _ITN_TOKEN_RE.findall(text)
    if not raw_pieces:
        return text

    # Build a flat list of non-whitespace items with their indices into raw_pieces
    word_indices: list[int] = []
    word_norms: list[str] = []
    for idx, piece in enumerate(raw_pieces):
        if piece.isspace():
            continue
        word_indices.append(idx)
        word_norms.append(_clean_itn_token(piece))

    out_pieces: list[str] = []
    p_cursor = 0  # index into raw_pieces
    w_i = 0  # index into word_norms
    n_w = len(word_norms)

    while w_i < n_w:
        tok = word_norms[w_i]
        if tok not in _ALL_NUM_HEAD_WORDS:
            w_i += 1
            continue

        # 1. Check for spoken digit-by-digit sequence (e.g., phone/ID: >= min_digit_sequence consecutive 0..9 words)
        if tok in _UNIT_WORDS:
            run_end = w_i
            while run_end < n_w and word_norms[run_end] in _UNIT_WORDS:
                # Ensure tokens are separated only by whitespace (not punctuation like commas/periods)
                if run_end > w_i:
                    gap = raw_pieces[word_indices[run_end - 1] + 1 : word_indices[run_end]]
                    if not all(g.isspace() for g in gap):
                        break
                run_end += 1
            if (run_end - w_i) >= min_digit_sequence:
                digits_str = "".join(str(_UNIT_WORDS[word_norms[k]]) for k in range(w_i, run_end))
                start_p = word_indices[w_i]
                end_p = word_indices[run_end - 1] + 1
                out_pieces.extend(raw_pieces[p_cursor:start_p])
                out_pieces.append(digits_str)
                p_cursor = end_p
                w_i = run_end
                continue

        # 2. Try parsing a full Fula cardinal starting at w_i
        # Restrict token slice so we don't cross hard sentence punctuation (., !, ?, :, ;)
        slice_end = w_i
        while slice_end < n_w:
            t_cur = word_norms[slice_end]
            if slice_end > w_i and t_cur not in _ALL_NUM_HEAD_WORDS and t_cur not in _CONJ_WORDS and t_cur != ",":
                break
            slice_end += 1

        parsed = _parse_cardinal(word_norms[w_i:slice_end], 0)
        if parsed is None:
            w_i += 1
            continue

        val, rel_end = parsed
        abs_end = w_i + rel_end
        formatted = str(val)
        is_decimal = False
        is_percent = False

        # Check decimal continuation: "<cardinal> toɓɓere <digits>"
        if abs_end + 1 < n_w and word_norms[abs_end] in _POINT_WORDS and word_norms[abs_end + 1] in _UNIT_WORDS:
            frac_start = abs_end + 1
            frac_end = frac_start
            while frac_end < n_w and word_norms[frac_end] in _UNIT_WORDS:
                if frac_end > frac_start:
                    gap = raw_pieces[word_indices[frac_end - 1] + 1 : word_indices[frac_end]]
                    if not all(g.isspace() for g in gap):
                        break
                frac_end += 1
            frac_digits = "".join(str(_UNIT_WORDS[word_norms[k]]) for k in range(frac_start, frac_end))
            formatted = f"{val}.{frac_digits}"
            abs_end = frac_end
            is_decimal = True

        # Check percentage suffix: "e nder teemedere" or "nder hemre"
        if (
            abs_end + 2 < n_w
            and word_norms[abs_end] in _CONJ_WORDS
            and word_norms[abs_end + 1] == "nder"
            and word_norms[abs_end + 2] in _HUNDRED_SG
        ):
            formatted = f"{formatted}%"
            abs_end += 3
            is_percent = True
        elif (
            abs_end + 1 < n_w
            and word_norms[abs_end] == "nder"
            and word_norms[abs_end + 1] in _HUNDRED_SG
        ):
            formatted = f"{formatted}%"
            abs_end += 2
            is_percent = True

        # Decide whether to emit digits or leave standalone single-digit prose words intact
        if not convert_single_digits and not is_decimal and not is_percent and val < 10:
            w_i = abs_end
            continue

        start_p = word_indices[w_i]
        end_p = word_indices[abs_end - 1] + 1
        out_pieces.extend(raw_pieces[p_cursor:start_p])
        out_pieces.append(formatted)
        p_cursor = end_p
        w_i = abs_end

    out_pieces.extend(raw_pieces[p_cursor:])
    return "".join(out_pieces)


__all__ = [
    "FulaNumberDialect",
    "number_to_words",
    "digits_to_words",
    "normalize_numbers",
    "words_to_number",
    "inverse_normalize_numbers",
]
