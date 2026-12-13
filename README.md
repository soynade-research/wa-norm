# `wa-norm`

Unified **West African** orthography normalizer, reproducible **ASR evaluation normalizer**, bidirectional **Adlam (`𞤀𞤣𞤤𞤢𞤥`) & N'Ko (`ߒߞߏ`)** script transliterators, **Broad West African IPA** G2P, and corpus keyboard-bias auditor.

Zero external runtime dependencies (pure Python 3.10+ stdlib). Licensed under **Apache-2.0**.

---

## Supported Languages & Capabilities

| Family / Module | Language Codes (`lang=`) | Key Features |
|---|---|---|
| **Fula** (`wa_norm.fula`) | `ful`, `ff`, `fuc`, `fuf`, `ffm`, `fuv`, `fub`, `fue`, `fuh`, `fuq` | Canonical UNESCO Pan-Fula (`bh/dh/yh` & `'b/'d/'y` → `ɓ/ɗ/ƴ`, `ñ/ɲ/ny` unification, `đ/ð → ɗ`, never corrupts `ng` → `ŋ`), **lossless Latin ↔ Adlam (`U+1E900–U+1E95F`)**, Broad-IPA G2P, split keyboard-bias auditor |
| **Manding** (`wa_norm.manding`) | Eastern: `bam`, `bm`, `dyu`, `emk`, `nqo`<br>Western: `mnk`, `mlq`, `jad` | Tone-stripped 7-vowel (`ɛ, ɔ, ɲ, ŋ`) & 5-vowel Mandinka (`aa/ee/oo`, `ñ, ŋ`), fixes caron typos (`ň → ñ`) & Windows-1252 control quotes, preserves contractions (`k'a, b'a, y'u`), **bidirectional N'Ko ↔ Latin (`U+07C0–U+07FF`)** with official *gbakurunen* echo-vowel restoration (`ߞߓߊ → kaba`), *dagbasinna* clusters (`ߓߑߟߊ → bla`), long-tone vowel doubling (`߮/߯/߰/߱`), and nasalization (`߲`), Broad-IPA G2P |
| **Soninke** (`wa_norm.soninke`) | `snk`, `soninke` | Official phonetic Soninke (`x, u, ñ/ɲ, ŋ, j, c, q, e`) bridging French-influenced spellings (`kh → x`, `ou → u`, `gn+V → ñ`, `dj/di+V → j`, `tch/thi+V → c`, `gu+e/i → g`, `é/è → e`) with **two-level French code-switch & Arabic-script guards**, Broad-IPA G2P |
| **Wolof** (`wa_norm.wolof`) | `wol`, `wo` | Canonical CLAD Senegalese orthography (`ë, ñ, ŋ, é, è, à, ó`, geminates, French code-switching), ASR eval normalizer, Broad-IPA G2P |
| **Serer** (`wa_norm.serer`) | `srr`, `serer` | Canonical Seereer-Siin preserving all 4 implosives (`ɓ, ɗ, ƴ, ƥ`), `ñ, ŋ, q, x`, and French code-switching, ASR eval normalizer, Broad-IPA G2P |
| **Shared Core** (`wa_norm.common`) | All | Unicode NFC/NFD hygiene, Windows-1252 C1 repair, safe tone stripping preserving `ñ`/`ë`, annotation tag & glossary-star cleanup, `detect_script()` (`latin`, `adlam`, `nko`, `arabic`, `mixed`), `is_arabic()` |

---

## Quick Start

```python
import wa_norm

# 1. Unified router (accepts ISO 639-3, 2-letter, or BCP-47 script tags like `snk_Latn`)
wa_norm.normalize("Bhiddo on no nyama ka suudu!", lang="fuc_Latn")
# -> "Ɓiddo on no ñama ka suudu!"

wa_norm.normalize("À bɛ́ k'à fɔ́, nyɛ ɲini!", lang="bam_Latn")
# -> "A bɛ k'a fɔ, ɲɛ ɲini!"

wa_norm.normalize("Ňeolu be wo kono, nye i je le", lang="mnk_Latn")
# -> "Ñeolu be wo kono, ñe i je le"

# 2. Soninke French-orthography -> official phonetic (French CS & Arabic safe)
wa_norm.normalize("d'accord o guéri agence donc o khana noundi i diatégui", lang="snk")
# -> "d'accord o geri agence donc o xana nundi i jategi"

# 3. Lossless Latin <-> Adlam (Fula) and bidirectional N'Ko <-> Latin (Manding)
adlam = wa_norm.transliterate("Pulaar e Fulfulde ko ɗemngal gootal.", "latin", "adlam")
wa_norm.transliterate(adlam, "adlam", "latin")
# -> "Pulaar e Fulfulde ko ɗemngal gootal."

wa_norm.nko_to_latin("ߞߓߊ ߘߟߊߡߌ߬ߘߊ߬ ߥߙߍ߬ߥߙߍ ߓߑߟߊ")
# -> "kaba dalamida wɛrɛwɛrɛ bla"

nko = wa_norm.latin_to_nko("a ye baara kɛ ka ɲɛ")
wa_norm.nko_to_latin(nko)
# -> "a ye baara kɛ ka ɲɛ"

# 4. Reproducible ASR evaluation normalizer
wa_norm.normalize_for_asr_eval("Ali ñangta, a mang diyaa!", lang="mnk")
# -> "ali ñaŋta a maŋ diyaa"

# 5. Unified Broad-IPA G2P & script detection
wa_norm.to_ipa("Ɓiɗɗo on no ñama", lang="ful")       # -> "ɓiɗːo on no ɲama"
wa_norm.to_ipa("gbɛlɛn baara kɛ", lang="bam")        # -> "ɡ͡bɛlɛ̃ baːra kɛ"
wa_norm.to_ipa("xana ñama ŋaara", lang="snk")        # -> "χana ɲama ŋaːra"
wa_norm.detect_script("السلام عليكم ورحمة الله")      # -> "arabic"
```

---

## CLI Usage

```bash
wa-norm normalize -l snk "i di khana noundi i diatégui"
wa-norm eval-norm -l mnk "Ali ñangta, a mang diyaa!"
wa-norm to-ipa -l bam "gbɛlɛn baara kɛ"
wa-norm from-nko "ߊ߬ ߦߋ߫ ߓߊ߯ߙߊ ߞߍ߫ ߟߊ߫"
wa-norm to-nko "a ye baara kɛ la"
wa-norm to-adlam "Miɗo weltii no feewi."
wa-norm from-adlam "𞤃𞤭𞤯𞤮 𞤱𞤫𞤤𞤼𞤭𞥅 𞤲𞤮 𞤬𞤫𞥅𞤱𞤭."
wa-norm detect-script "السلام عليكم"
wa-norm audit-fula "o nyaami ɓiɗɗo"
```

## Installation & Testing

```bash
pip install -e ".[dev]"
pytest --cov=wa_norm --cov-report=term-missing
```
