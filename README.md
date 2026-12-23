# RyuLex

RyuLex (Ryukyuan Lexicography) provides a lexical elicitation resource and
**RyuTeX**, an integrated downstream publication application of the NRDB suite.
It produces local, reproducible Ryukyuan–Japanese dictionary proof packages
(TeX and optionally PDF) from native nrdb-data lexicon snapshots.

## Overview

```text
Questionnaire / research workbook
             |
         nrdb-data  (semantic contracts, validation, canonical snapshots)
             |
      +------+------+
      |             |
   RyuTeX          NRDB (separately authorized online publication)
  TeX / PDF
```

RyuTeX depends on nrdb-data; nrdb-data does not depend on RyuTeX.
Fflow may invoke RyuTeX as an optional workflow capability (planned RY.5).
Neither local generation nor compilation requires the online NRDB platform.
The research owner controls data, presentation settings, template and rights.
A proof package does not certify scientific accuracy or permission to publish.

The [Questionnaire](Questionnaire/README.md) remains an independent fieldwork
resource. [RyuTab](RyuTab/README.md) is the historical predecessor of native
lexicon contracts, not a second active semantic model. The original Excel
[tab2tex](tools/tab2tex/README.md) and [RyuTeX demonstration](RyuTeX/README.md)
remain as migration references and existing workflow compatibility evidence.

## Installation and use

Python 3.11+; install the known local nrdb-data checkout into the same
environment first (do not fetch a namesake from a public package registry).

```bash
python -m pip install -e ~/nrdb-data
python -m pip install -e ~/RyuLex
ryutex build --help
```

From a research repository, after preparing a publication TOML:

```bash
ryutex build DATASET --version latest --settings kumiban/kumiban.toml
ryutex build DATASET --version v001 --settings kumiban/kumiban.toml --entries --reverse --pdf
```

Or use an explicit native snapshot path:

```bash
ryutex build --snapshot data/snapshots/v001 --settings kumiban/kumiban.toml
```

Default builds contain forward entries; select reverse only with
`--reverse`, or both with `--entries --reverse`. TeX-only builds require no
local TeX installation. PDF compilation uses locally installed LuaLaTeX.
Add `--date-stamped` to also generate `entries_YYMMDD.tex` and/or
`reverse_YYMMDD.tex` for Overleaf, using the local build date. The normal
filenames are retained for standalone templates.
For an existing original RyuLex/Ohama Overleaf template, set
`output.macro_style = "legacy"` (emits `\reibun` instead of
`\RyuExample`); retain the project-specific orthography settings.
Outputs default to the settings directory's `build/SNAPSHOT_ID/` and refuse
replacement unless explicitly requested and the existing package is unchanged.

See [publication settings, build details and limitations](docs/kumiban.md)
and the [central migration plan](https://github.com/Matsukani/nrdb-dev/blob/main/docs/ryulex/MIGRATION.md).
RY.1–3 implementation precedes real-dictionary parity checks (RY.4) and
consumer adoption (RY.5). Existing projects and their snapshots are unchanged.

## Development

```bash
python -m pip install pytest
python -m pytest -q tests
RYUTEX_TEST_PDF=1 python -m pytest -q tests -k test_pdf
```

The tests create synthetic snapshots using the installed nrdb-data API.
See [implementation notes](docs/IMPLEMENTATION.md) for provenance and checks.

## License and author

MIT for code and templates unless otherwise specified. Dictionary data,
references, and generated dictionary content retain their own rights.

Kenan Celik — https://researchmap.jp/miyako

## Software version

Run `ryutex --version` in the active environment. Reinstall editable checkouts after metadata or entry point changes. The distribution and command are `ryutex`. Install the sibling Data checkout with this package. The root version flag reports software. The option on `build` continues to select the dataset snapshot.

The [suite policy](https://github.com/Matsukani/nrdb-dev/blob/main/AGENTS.md#versioning-and-dependencies) distinguishes software versions from scientific inputs and deployment records.
