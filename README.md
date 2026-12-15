# `wa-norm`

Unified West African text normalization library for speech and NLP pipelines. Provides canonical orthography normalization, reproducible ASR evaluation normalization, spoken-word number TN/ITN, bidirectional Adlam (`𞤀𞤣𞤤𞤢𞤥`) and N'Ko (`ߒߞߏ`) transliteration, Broad-IPA G2P, and corpus orthography auditing.

Pure Python 3.10+ standard library with zero external runtime dependencies. Licensed under Apache-2.0.

## Highlights

- **Pan-Fula orthography and Adlam bridge:** Unifies keyboard and regional ASCII conventions into UNESCO Pan-Fula, repairs French-influenced `gui/gue` and `ngg` spellings without corrupting French loanwords, and supports lossless Latin <-> Adlam transliteration.
- **Spoken-word number TN and deterministic ITN:** Converts Arabic numerals, percentages, decimals, and long phone/ID digit runs into spoken Fula words across Pulaar, Pular, and Eastern Fulfulde, and deterministically formats spoken numbers back into digits during post-processing.
- **Manding and N'Ko support:** Covers Eastern 7-vowel (Bambara, Dyula, Maninka) and Western 5-vowel (Mandinka, Diakhanke) orthographies plus bidirectional N'Ko <-> Latin with *gbakurunen* vowel restoration and *dagbasinna* clusters.
- **Soninke, Wolof, and Serer:** Harmonizes French-influenced and official phonetic Soninke with French and Arabic code-switch guards, alongside canonical CLAD Wolof and Seereer-Siin normalizers and Broad-IPA G2P.

## Quick Start

```python
import wa_norm

# 1. Unified orthography normalizer (accepts ISO 639-3, 2-letter, or BCP-47 tags)
wa_norm.normalize("Bhiddo on no nyama, o jogui e banggue!", lang="fuc_Latn")
# -> "Ɓiddo on no ñama, o jogi e bannge!"

wa_norm.normalize("À bɛ́ k'à fɔ́, nyɛ ɲini!", lang="bam_Latn")
# -> "A bɛ k'a fɔ, ɲɛ ɲini!"

wa_norm.normalize("d'accord o guéri agence donc o khana noundi i diatégui", lang="snk")
# -> "d'accord o geri agence donc o xana nundi i jategi"

# 2. Spoken-word number TN (for ASR/TTS) and deterministic ITN (for post-processing)
wa_norm.tn("Hitaande 2026, 50% e nooto 186418815.", lang="ful")
# -> "Hitaande ujunaaje ɗiɗi e noogaas e jeegom, cappanɗe joyi e nder teemedere e nooto go'o jeetati jeegom nayi go'o jeetati jeetati go'o joyi."

wa_norm.itn("Hitaande ujunaaje ɗiɗi e noogaas e jeegom", lang="ful")
# -> "Hitaande 2026"

# 3. Lossless Latin <-> Adlam (Fula) and bidirectional N'Ko <-> Latin (Manding)
adlam = wa_norm.transliterate("Pulaar e Fulfulde ko ɗemngal gootal.", "latin", "adlam")
wa_norm.transliterate(adlam, "adlam", "latin")
# -> "Pulaar e Fulfulde ko ɗemngal gootal."

wa_norm.nko_to_latin("ߞߓߊ ߘߟߊߡߌ߬ߘߊ߬ ߥߙߍ߬ߥߙߍ ߓߑߟߊ")
# -> "kaba dalamida wɛrɛwɛrɛ bla"

# 4. Reproducible ASR evaluation normalizer & Broad-IPA G2P
wa_norm.normalize_for_asr_eval("Ali ñangta, a mang diyaa!", lang="mnk")
# -> "ali ñaŋta a maŋ diyaa"

wa_norm.to_ipa("Ɓiɗɗo on no ñama", lang="ful")
# -> "ɓiɗːo on no ɲama"
```

## Supported Languages

| Family / Module | Language Codes (`lang=`) | Key Features |
|---|---|---|
| **Fula** (`wa_norm.fula`) | `ful`, `ff`, `fuc`, `fuf`, `ffm`, `fuv`, `fub`, `fue`, `fuh`, `fuq` | UNESCO Pan-Fula (`bh/dh/yh`, `'b/'d/'y`, `ñ/ɲ/ny`, `đ -> ɗ`, guarded `gui/gue -> gi/ge` & `ngg -> nng`), spoken-word number TN/ITN, lossless Latin <-> Adlam, Broad-IPA, bias auditor |
| **Manding** (`wa_norm.manding`) | `bam`, `bm`, `dyu`, `emk`, `nqo`, `mnk`, `mlq`, `jad` | Tone-stripped 7-vowel and 5-vowel presets, caron and CP-1252 repairs, bidirectional N'Ko <-> Latin, Broad-IPA |
| **Soninke** (`wa_norm.soninke`) | `snk`, `soninke` | Official phonetic orthography bridging French spellings with French and Arabic code-switch guards, Broad-IPA |
| **Wolof** (`wa_norm.wolof`) | `wol`, `wo` | Canonical CLAD orthography, ASR eval normalizer, Broad-IPA |
| **Serer** (`wa_norm.serer`) | `srr`, `serer` | Canonical Seereer-Siin (`ɓ, ɗ, ƴ, ƥ, ñ, ŋ, q, x`), ASR eval normalizer, Broad-IPA |

## CLI Usage

```bash
wa-norm normalize -l ful "O jogui e banggue ngoo"
wa-norm tn -l ful "Hitaande 2026"
wa-norm itn -l ful "Hitaande ujunaaje ɗiɗi e noogaas e jeegom"
wa-norm eval-norm -l mnk "Ali ñangta, a mang diyaa!"
wa-norm to-ipa -l bam "gbɛlɛn baara kɛ"
wa-norm to-adlam "Miɗo weltii no feewi."
wa-norm from-nko "ߊ߬ ߦߋ߫ ߓߊ߯ߙߊ ߞߍ߫ ߟߊ߫"
wa-norm detect-script "السلام عليكم"
```

## Installation & Testing

```bash
pip install -e ".[dev]"
pytest --cov=wa_norm --cov-report=term-missing
```

## License

Released under the [Apache-2.0 License](LICENSE) by Soynade Research.
