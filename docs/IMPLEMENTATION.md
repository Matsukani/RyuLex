# RY.1–3 implementation

Implemented in the RyuLex repository after owner approval on 2026-12-20:
official integrated optional downstream publication application, no change
to the seven-core repository boundary or platform firewall. See
[central plan](https://github.com/Matsukani/nrdb-dev/blob/main/docs/ryulex/MIGRATION.md).

## Source and decision provenance

- RyuLex main `63265d3e85001ccf11fb854d8b1f547c96926ed2`, original converter/macros/template.
- Yabu main `f190150aef3cfc2c9e5feb475227e64dcbc3a215`,
  `src/yabu/ryutex.py`, `src/yabu/kumiban.py`, templates/tests. Single-pass
  escape, full-length gojuon sorting, native joins, staged report-protected
  packages and optional compiler. Generic presentation slot names replace
  Yabu-specific macros in the new template.
- lg-yaeyama main `2df5548b688dfeda3a028d70e277707f13430a5d`,
  Ohama `kumiban/tab2tex/tab2tex_ohama.py` and tests: source-first ruby,
  embedded forms, per-field kana, flat-pitch presentation, semantic category.
- nrdb-data main `251c004c68befb4f88bdd89f5c569d7dbea57b7f`: shared
  registry/version and snapshot-reader APIs. No dependency source was changed.
  The 34 local nrdb-data source file blob hashes were matched to this commit.

MIT code/template attribution retained. No project dictionaries, workbooks,
questionnaire content, bibliographies or research snapshots imported.
The old tools and legacy sample remain in Git unchanged except documentation
labels. No changes to nrdb-data, Yabu, Ohama, Tarapin or Fflow.

## Verification

Python 3.12: synthetic end-to-end nrdb-data export/read and proof tests,
including unresolved unassigned dataset dependency, optional examples,
privacy, tamper protection, sorting/markup, meaning-level notes, reverse
strict/skip, registry resolution, safe replacement, custom template, mocked
two-pass PDF invocation and compiler failure preservation: 10 passed,
1 optional PDF test skipped. CLI help checked; wheel built and verified
bundled default template and console entry point.

Real LuaLaTeX smoke attempted; local executable lacks lualatex.fmt and
Japanese LaTeX packages. No successful real PDF claimed. Mocked invocation
only verifies build orchestration; actual compilation and template
appearance require a configured TeX environment in RY.4.

Next: configure Ohama v001 under its own kumiban directory, create draft
TeX and PDF, inspect output, then compare Yabu. Approve project note scope,
exact pitch style, and any output differences before legacy retirement.


## RY.4.1 Ohama macro compatibility — 2026-12-20

Owner's first Overleaf import exposed undefined `\RyuExample` in the
existing Ohama template. Add explicit `output.macro_style = "legacy"`;
the generic `ryutex` default remains unchanged. Legacy rendering uses
`\reibun`, expands the four new annotation labels as ordinary markup,
and stops on phonetic output that the two-argument command cannot express.
Meaning notes retain their mn scope. The bundled template supplies a
non-overriding alias for the old configurable `\s` spacing command.

Verification: baseline 10 passed/1 optional PDF skip; after compatibility
fix, 15 passed/1 skip (Python 3.12). Real-snapshot TeX test used a temporary
byte-verified copy of lg-yaeyama main `2df5548`, Ohama v001; all eight
snapshot blobs matched the repository and nrdb-data verified the snapshot.
Legacy settings using dictionary kana and `\s{}` produced 2,541 lexemes,
2,621 meanings and 272 legacy examples (zero omitted, no new Ryu macros);
one existing warning (mn.id=2744, empty gloss/explanation). No populated
meaning notes in this snapshot. Strict reverse index: 2,506 entries,
zero warnings. No actual Overleaf/PDF compilation performed by Chappy;
owner needs to inspect layout and compilation; Yabu acceptance remains
pending. No research repository, contract, snapshot or legacy converter
modified.


## RY.4.1 — date-stamped Overleaf exports (2026-12-20)

Owner requested a date suffix for exported TeX files. `ryutex build
--date-stamped` adds byte-identical copies of the selected standard outputs
with the local build-date suffix YYMMDD, without changing snapshot identity,
output selection, template references, or the default build behavior.
The build report lists the dated files and includes their hashes; a
custom template collision is refused. Replacement remains whole-package
and protects edited dated files. No change to semantic contracts, renderer,
or template files. Tests: 20 passed, 1 optional PDF smoke skipped (Python
3.12); CLI selection (entries, reverse, both), fixed local date, content and
report parity, unchanged default, guarded replacement, and collision check.
The verified Ohama v001 scratch snapshot also built successfully: 2,541
lexemes, 2,621 meanings, 272 examples, 2,506 reverse entries; one existing
warning. Both date-stamped files matched canonical files byte-for-byte.
The owner confirmed the preceding compatibility build; actual Overleaf
compilation/visual acceptance remains unverified.
