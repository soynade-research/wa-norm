"""Unified command-line interface for wa-norm."""

from __future__ import annotations

import argparse
import json
import sys

from . import (
    adlam_to_latin,
    detect_script,
    fula,
    inverse_normalize_numbers,
    latin_to_adlam,
    latin_to_nko,
    nko_to_latin,
    normalize,
    normalize_for_asr_eval,
    normalize_numbers,
    to_ipa,
)


def _read_lines(text_arg: str | None) -> list[str]:
    if text_arg is not None:
        return [text_arg]
    return [line.rstrip("\n") for line in sys.stdin]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="wa-norm",
        description="Unified West African orthography normalizer, Adlam/N'Ko transliterator & Broad-IPA G2P.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_norm = sub.add_parser("normalize", help="Normalize West African text into canonical orthography.")
    p_norm.add_argument("--lang", "-l", required=True, help="Language code (ful, bam, dyu, mnk, mlq, snk, wol, srr, ...)")
    p_norm.add_argument("text", nargs="?", default=None)

    p_eval = sub.add_parser("eval-norm", help="Normalize text for reproducible ASR WER/CER evaluation.")
    p_eval.add_argument("--lang", "-l", required=True)
    p_eval.add_argument("text", nargs="?", default=None)

    p_ipa = sub.add_parser("to-ipa", help="Convert text to Broad West African IPA.")
    p_ipa.add_argument("--lang", "-l", required=True)
    p_ipa.add_argument("text", nargs="?", default=None)

    p_to_adlam = sub.add_parser("to-adlam", help="Transliterate Fula Latin to Adlam.")
    p_to_adlam.add_argument("text", nargs="?", default=None)
    p_to_adlam.add_argument("--digits", action="store_true")

    p_from_adlam = sub.add_parser("from-adlam", help="Transliterate Adlam to Fula Latin.")
    p_from_adlam.add_argument("text", nargs="?", default=None)
    p_from_adlam.add_argument("--palatal", choices=["ñ", "ɲ", "ny"], default="ñ")

    p_to_nko = sub.add_parser("to-nko", help="Transliterate Manding Latin to N'Ko.")
    p_to_nko.add_argument("text", nargs="?", default=None)
    p_to_nko.add_argument("--digits", action="store_true")

    p_from_nko = sub.add_parser("from-nko", help="Transliterate N'Ko to Manding Latin.")
    p_from_nko.add_argument("text", nargs="?", default=None)
    p_from_nko.add_argument("--palatal", choices=["ɲ", "ñ", "ny"], default="ɲ")
    p_from_nko.add_argument("--tones", action="store_true")

    p_script = sub.add_parser("detect-script", help="Detect dominant script (latin, adlam, nko, arabic, mixed).")
    p_script.add_argument("text", nargs="?", default=None)

    p_audit = sub.add_parser("audit-fula", help="Audit lines for Fula orthography conventions & keyboard bias.")
    p_audit.add_argument("text", nargs="?", default=None)

    p_tn = sub.add_parser("tn", help="Normalize Arabic digits into spoken words (Text Normalization).")
    p_tn.add_argument("--lang", "-l", default="ful", help="Language code (currently Fula: ful, fuc, fuf, fub, ...)")
    p_tn.add_argument("text", nargs="?", default=None)

    p_itn = sub.add_parser("itn", help="Convert spoken number words back into digits (Inverse Text Normalization).")
    p_itn.add_argument("--lang", "-l", default="ful", help="Language code (currently Fula: ful, fuc, fuf, fub, ...)")
    p_itn.add_argument("--single-digits", action="store_true", help="Also convert standalone 0..9 number words.")
    p_itn.add_argument("text", nargs="?", default=None)

    args = parser.parse_args(argv)
    lines = _read_lines(args.text)

    if args.cmd == "normalize":
        for line in lines:
            print(normalize(line, lang=args.lang))
    elif args.cmd == "eval-norm":
        for line in lines:
            print(normalize_for_asr_eval(line, lang=args.lang))
    elif args.cmd == "to-ipa":
        for line in lines:
            print(to_ipa(line, lang=args.lang))
    elif args.cmd == "to-adlam":
        for line in lines:
            print(latin_to_adlam(line, convert_digits=args.digits))
    elif args.cmd == "from-adlam":
        for line in lines:
            print(adlam_to_latin(line, palatal_nasal=args.palatal))
    elif args.cmd == "to-nko":
        for line in lines:
            print(latin_to_nko(line, convert_digits=args.digits))
    elif args.cmd == "from-nko":
        for line in lines:
            print(nko_to_latin(line, palatal=args.palatal, preserve_tones=args.tones))
    elif args.cmd == "detect-script":
        for line in lines:
            print(detect_script(line))
    elif args.cmd == "audit-fula":
        print(json.dumps(fula.inspect_corpus(lines).to_dict(), indent=2, ensure_ascii=False))
    elif args.cmd == "tn":
        for line in lines:
            print(normalize_numbers(line, lang=args.lang))
    elif args.cmd == "itn":
        for line in lines:
            print(inverse_normalize_numbers(line, lang=args.lang, convert_single_digits=args.single_digits))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
