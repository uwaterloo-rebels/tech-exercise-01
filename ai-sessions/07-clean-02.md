Two artefacts in `.engineering/architecture/` were just updated and the code needs to be adjusted to fit the nee directions.

ADR 005 (`adr/005-changes-full-population-and-subset.md`) introduces a new column `in_considered_subset` in `changes.parquet`, also reflected in the .engineering\architecture\03-data-architecture.md (data dictionary).

ADR 006 (`adr/006-file-class-rules-extended.md`) extends `data/file_class_rules.yaml` with new path patterns and adds `/PATCHSET_LEVEL` to `ignore`. The adjusted YAML file was just updated and reviewed. Do not touch it.

## Change in the code

Add one new column to `changes.parquet`.

- Name: `in_considered_subset`
- Type: bool
- Value: True when `days_open <= 730`, False otherwise
- Variable: Consider this 730 a variable which can be easily changed in the code (if someone wants to change it).

Keep every other column, derivation and output file unchanged.

## Context to re-read, not to reinvent

- `data/bot_rules.yaml` and `data/file_class_rules.yaml` already exist and were reviewed. The second one now carries more patterns than before. Do not create, rename or edit either YAML. The current code already loads them with `yaml.safe_load`, which is correct.
- Do not touch the imutable `data/raw/` (read-only).
- Do not change the schema of other parquets.
- Do not modify anything under `.engineering/`, which is already updated.

## Tests

Add one test to `tests/test_clean.py`.

- `test_in_considered_subset_boundary`: two synthetic rows, one with `days_open = 100` and one with `days_open = 3000`. Ensure that the flag is set to True for the first one and False for the second one.

Every existing test must still pass without modification.

## What to deliver

- Updated `src/clean.py`.
- Updated `tests/test_clean.py`.
- Output of `pytest -q`.
- Output of `python -m src.clean`.
- Output of `python -c "import pandas as pd; df = pd.read_parquet('data/processed/changes.parquet'); print(df['in_considered_subset'].value_counts(dropna=False))"` to see the True/False split.
- Output of `python -c "import pandas as pd; df = pd.read_parquet('data/processed/changes.parquet'); print(df['change_kind'].value_counts(dropna=False))"` so I can compare the new distribution of `change_kind` against the one from the first run (14 code, 4194 code_or_mixed, etc., whatever the first run showed).

Report the two `value_counts` tables at the end of your reply.