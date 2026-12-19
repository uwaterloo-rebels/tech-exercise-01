Before writing anything, read `.engineering/architecture/adr/007-hypotheses-operationalized.md`. It fixes the test, the effect size, the thresholds, the correction and the verdict rule for each hypothesis. Follow it. Do not choose any test or threshold yourself. Also read ADR 005, `01-business-architecture.md` (1.4 and 1.4.1) and `03-data-architecture.md` (3.4.1) for the column names.

Write the RQ2 stage in a new module, `src/analyze_rq2.py`. Do not move or change the RQ1 code. In `src/analyze.py`, only add the routing so that `python -m src.analyze --rq 2` calls the new module and `--rq 1` keeps working exactly as before. The stage reads only `data/processed/`, never `data/raw/`.

## Input

- `changes.parquet`, read from `--in-dir` (default `data/processed`).

## Output, `rq2.json` under `--out-dir`

One JSON object per row of the ADR 007 table, keyed `h1` to `h7`. Each object holds the test name, the statistic, the raw p, the corrected p, the effect size with its label, the n involved, and the group medians where there are groups. `h6` holds two inner objects, `all_rows` and `considered_subset`, because H6 runs twice as ADR 005 says.

Add a `corr_matrix` key with the Spearman matrix that the ADR asks for. The seven columns are `lines_changed`, `files_changed`, `n_patchsets`, `n_reviewers`, `owner_is_core`, `status` and `days_open`. Use 1 and 0 for `owner_is_core`, and merged 1 and abandoned 0 for `status`. `change_kind` is text, so it stays out of the matrix.

## Output, `rq2_summary.json` under `--out-dir`

One entry per row of the ADR 007 table. The result table will have eight rows/entries because H6 runs twice (due to ADR 005). Each entry has `h`, `column`, `expected`, `observed_direction`, `effect`, `effect_label`, `p_raw`, `p_holm` and `verdict`. The verdict comes from the ADR ruleset. For `h4` leave `verdict` as an empty string and do not fill it in any later step, once the classification behind `owner_is_core` is a reduced proxy (1.4.1). Thus, that part of the report I will write myself, from the `h4` numbers, after this stage runs.

## Figures, eight PDFs under `--figures-dir`

- `rq2_h1_size.pdf`, `n_comments_human` against `lines_changed`. The data has a long tail, so put both axes on a log(1+x) scale.
- `rq2_h2_patchsets.pdf` and `rq2_h3_reviewers.pdf`, same layout for their columns.
- `rq2_h4_core.pdf`, boxplot of `n_comments_human` for core and non-core owners, y axis on log(1+x).
- `rq2_h5_status.pdf`, merged against abandoned, same layout as H4.
- `rq2_h6_days.pdf`, two panels side by side, all rows and considered subset, `n_comments_human` against `days_open` on log(1+x) axes.
- `rq2_h7_kind.pdf`, boxplot of `n_comments_human` by `change_kind`, four groups, y axis on log(1+x).
- `rq2_corr.pdf`, the matrix as a heatmap with the value printed in each cell.

Every statistic shown in a figure must also be in `rq2.json`. Every axis has a label and every figure has a short factual title, as your conventions say.

## Tests

Put the new tests in `tests/test_analyze_rq2.py`. Build a small synthetic `changes.parquet` in `tmp_path` with the 3.4.1 columns and values easy to check by hand. Check that

- a dataframe where `lines_changed` grows together with `n_comments_human` gives a correlation of 1.0
- two groups where every value of one group is above every value of the other give an effect size of 1.0 in absolute value
- `change_kind` groups with identical values give a test that finds no difference
- a fixed list of raw p-values matches corrected values computed by hand
- `rq2_summary.json` read back has the right verdict for one case built for each verdict, and an empty one for `h4`
- all eight PDFs exist and are not empty

All existing tests must still pass.

## What to deliver

- the code changes
- the output of `pytest -q`
- the output of `python -m src.analyze --rq 2` on the real data
- the contents of `data/processed/stats/rq2.json` and `rq2_summary.json`

Do not touch `.engineering/`, `data/raw/`, the YAML files, or any column of `changes.parquet`.
