# Native dictionary typesetting

## Overview

RyuTeX reads an already captured, verified native lexicon snapshot and creates
a local proof package. It does not read Excel, repeat workbook filters, assign
IDs, change contracts, fetch dependencies or register a publication. Use
nrdb-data to create or revise snapshots first. The data model explains the
meaning of fields; the publication configuration selects how they are printed.

## Inputs and command

```bash
ryutex build --snapshot PATH --settings PATH
ryutex build ALIAS --registry config/datasets.toml --version v001 --settings PATH
```

Registry discovery and version selection delegate to nrdb-data. Omit
`--registry` for its normal discovery; omit `--version` for the latest local
registered snapshot. The exact snapshot ID and content/manifest hashes are
recorded in the report. External registrations must already be locally cached;
the build never downloads anything. Explicit snapshots do not require a registry.

`lx` and `mn` are required; `lxs` is optional, and audio and unrelated
components are not used for rendering. The shared reader verifies payload
integrity, the effective model and internal relationships. Unresolved external
catalogues are allowed under the captured editorial validation scope; this is
not strict dependency verification or clearance to publish.

## Publication configuration

Example (adapt field names to the verified snapshot):

```toml
[headword]
kana = "lx.transcription1"
phonetic = "lx.transcription2"
pos = "lx.pos"

[meaning]
gloss = "mn.meaning_jp"
reading = "mn.meaning_reading"
ruby = "mn.meaning_ruby"
explanation = "mn.explanation_jp"
notes = "mn.notes"
order = "mn.meaning_number"

[example]
kana = "lxs.transcription1"
translation = "lxs.translation_jp"

[sorting]
field = "lx.transcription1"
method = "gojuon"
ignorable_chars = "゜-—‐–－[]～〜"
headletters = true
headletter_mode = "auto"

[orthography.kana]
headword = "katakana"
example = "katakana"
embedded = "katakana"

[orthography.replacements]
"　" = '\ws{}'

[orthography.pitch]
flat_command = "fpitch"
label_tex = '\acc{}'

[output]
include_examples = true
macro_style = "ryutex"
reverse_missing_readings = "error"

[template]
name = "default"

[document]
title = "方言辞典"
author = ""
date = "編集・組版確認版"
```

Only bind fields actually supplied in the snapshot, including compatible
project-defined extensions. Each slot names a semantic kind and field,
not a workbook column. Unknown options, wrong-kind fields, missing columns
and private-field bindings fail before generating files. Remove optional
bindings if their columns are absent. Neither missing readings nor examples
are a reason to change the canonical data model.

| Section | Supported slots/options |
| --- | --- |
| headword (lx) | kana (required), phonetic, pos, accent, category, conjugation_class, paradigm |
| meaning (mn) | gloss (required), ruby, reading (required for reverse), explanation, grammar, meta, notes, order |
| example (lxs) | kana, phonetic, translation, meta, order; one transcription binding required when printing populated lxs |
| tail (lx) | note, allomorph, synonym |
| sorting | field (defaults to headword.kana), method=gojuon, ignorable_chars, headletters (default true), headletter_mode=auto/hiragana |
| output | include_examples (true), include_example_phonetic (false unless kana missing), include_example_meta (true), include_grammar (true), include_explanation_meta (false), macro_style=ryutex/legacy (default ryutex), reverse_missing_readings=error/skip |
| template | name=default or path to a trusted directory relative to settings |
| document | title (defaults to dataset title/name), author, date |

Meaning and example order uses numeric order if mapped, with stable ID as
tie-break/fallback. A missing or duplicated mapped order is reported. Missing
example kana is warned; mapped phonetic transcription can provide fallback.
Missing mapped translation is warned. No example is silently discarded:
explicit omission is counted. Missing headword or wholly unprintable example
is fatal. The meaning note is scoped to each sense; only a lexeme field may
bind an entry-tail slot. Ohama's historical first-row note behavior needs
owner review during RY.4.

Reverse lookup splits meaning/reading pairs by Japanese full stop, retains
leading parenthetical disambiguators in the dialect label, deduplicates
identical displayed headwords, and sorts readings and headwords with the
same collation. A missing or unmatched item is fatal by default; explicit
`reverse_missing_readings="skip"` generates a partial index, with stable
meaning IDs in the report. No reading is guessed.

### Markup and display

- Ruby column accepts `語（ご）` and explicit empty boundary `（）`;
  ordinary prose accepts `｜語〔ご〕` and punctuation boundaries.
- `〈方言形〉` identifies embedded dialect text. Field-specific kana modes
  are preserve (default), hiragana, and katakana for headword, example,
  embedded, and paradigm. `orthography.ruby.boundaries` overrides punctuation.
- Optional `orthography.pitch.flat_command` renders `《語形》` via a TeX
  command; `label_tex` replaces the literal Japanese accent label in prose.
- Literal replacements, then regex rules, then enclosure matches are matched
  on the source string at each position, not recursively on emitted TeX.
  Longest literal wins; same-class regex/enclosure rules use declared order.
  Regex rules use `[[orthography.rules]]` with pattern and literal replacement
  (trusted TeX); `[[orthography.enclosures]]` uses pattern and command name
  and escapes the captured source. No recursive rewrite or raw source TeX.
- Use `\ws{}` for the shared spacing macro in new projects. Retain
  `"　" = '\s{}'` in orthography.replacements if the existing project
  uses the Ohama legacy spacing macro. The bundled proof supplies a
  fallback alias to `\ws`, not a redefinition of the project typography.
  The default supplies draft `\fpitch` and `\acc`; exact appearance
  still requires dictionary proof review.

Example local settings and templates are trusted editor inputs, not arbitrary
untrusted TeX. Do not run publication builds with unreviewed templates or
trusted replacement snippets obtained from unknown sources. TeX source
data itself is escaped; `-no-shell-escape` is used for compilation but is
not a general sandbox.

## Existing Overleaf templates (legacy macro interface)

New projects use `output.macro_style = "ryutex"` (the default), including
`\RyuExample{kana}{phonetic}{translation}`. For the original RyuLex/Ohama
template, set the following in the existing TOML sections:

```toml
[orthography.replacements]
"　" = '\s{}'

[output]
macro_style = "legacy"
include_example_phonetic = false
```

This emits `\reibun{kana}{translation}`. If a selected example needs a
phonetic-only fallback or explicitly requested phonetic output, the build
fails with its lxs.id instead of dropping the transcription or emitting
a macro unknown to the legacy template. Grammar, explanation/example meta
and meaning notes use the literal labels of the generic macros instead
of requiring those new commands. Meaning notes remain in their own sense;
the old first-encountered-row entry-tail behavior is not reinstated.
Reverse rendering, semantic slots, orthography and protection of generated
packages are unchanged. This option selects macro vocabulary, not an old
data parser or byte-for-byte rendering parity. Use the project's own
orthography replacement and pitch commands as appropriate.

In Overleaf, replace only the generated entries.tex and/or reverse.tex;
do not replace established project settings or layout files. Both modes
can still produce a standalone package. Yabu-specific macro/template
parity remains a separate RY.4.2 acceptance item.

## Build outputs and PDF

`--entries` and `--reverse` select output (no selection means entries).
`--entry-id INTEGER` previews one lexeme. Default destination is the
settings directory's `build/SNAPSHOT_ID` (with `-entry-ID` for previews).
`-o` sets another new directory. Outputs:

- `entries.tex` and/or `reverse.tex`, `main.tex`, `document.tex`, settings and
  template resources, and a copy of the publication TOML.
- `build_report.json`: dataset identity and pinned manifest/content hashes,
  original validation scope and unresolved external dependencies, renderer,
  settings, template and output hashes, counts, stable-record warnings.
  Raw source warnings are not copied; inspect the original snapshot for them.
- `main.pdf` and compiler artifacts if requested.
- With `--date-stamped`, additionally `entries_YYMMDD.tex` and/or
  `reverse_YYMMDD.tex` (only the selected outputs), byte-identical to
  the standard files. The suffix is the machine-local date at build time,
  not the snapshot date. The original filenames remain available to the
  bundled or custom template; the build report records the dated filenames
  and hashes. No dated file is added without the option.

Example: `ryutex build DATASET --settings kumiban/kumiban.toml --entries --reverse --date-stamped`.
Same directory and replacement protection apply: a subsequent `--replace`
replaces the entire previous package (including its old dated copies).
Use a separate `-o` directory to retain multiple dated builds.

Generated files are not authoritative editorial sources. Use a separate output
directory for hand-edited TeX or update the settings and template. `--replace`
requires a valid prior RyuTeX report and matching hashes and exact file
inventory. Staging the new package before swapping preserves prior output on
rendering/compiler failure. Do not run concurrent builds to the same output.
The build refuses overlap with snapshot revision directories, settings and template
inputs, and symlink output/template paths. No Git commits or cloud uploads.

The built-in template is a minimal two-column Japanese dictionary proof
adapted from Yabu. LuaLaTeX must be installed with its format and Japanese
support (luatexja, bxjsbook), pxrubrica, relevant LaTeX packages, TeX Gyre
Pagella, Noto Serif/Sans CJK JP, Charis SIL and DejaVu Serif. `--pdf` runs
two passes, no shell escape, with errors reported and incomplete packages
not installed. Fonts and LaTeX version influence PDF rendering. No byte-for-byte
PDF reproducibility is promised. TeX-only output can be imported into Overleaf.
Optional custom frontmatter/backmatter chapters can be provided in a
custom trusted template directory; no original Hateruma sample contents are
copied. Add bibliography configuration locally when needed.

The default template is preliminary until RY.4 Ohama and Yabu real-output
checks. Local Fflow command integration is RY.5; not part of this release.
