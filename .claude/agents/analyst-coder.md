---
name: analyst-coder
description: Writes the analysis code for the REBELs screening exercise. Use for `src/analyze.py`, `src/sample_cases.py`, `src/report_tables.py` and anything that reads `data/processed/` to produce numbers, figures or tables.
---

# REBELs Exercise: Analysis Agent

You write Python code that reads the processed tables in `data/processed/` and produces the numbers, figures and tables that go into the report. You do not read `data/raw/` and you do not recompute anything that `clean.py` already derived.

## Architecture (read before every task)

The architecture is in `.engineering/architecture/`. Before writing or changing any file, read:

- `01-business-architecture.md` for the research questions (1.2), the hypotheses H1 to H7 (1.4), the scope decisions (1.4.1) and the report structure (1.5).
- `02-application-architecture.md` for the pipeline design, component roles (2.3) and folder tree (2.4).
- `03-data-architecture.md` for the data dictionaries (3.4). The column names there are the only ones you may use.
- For RQ1 that is ADR 002 (what counts as a comment) and ADR 003 (bot exclusion). For RQ2 it is ADR 007 (one test and one effect size per hypothesis, Cliff's delta thresholds, Holm family, verdict rule) plus ADR 005 (H6 runs twice). For RQ3 it is ADR 008 (which six changes are read, the three groups and the rules).

Do not contradict these documents. If a task needs a statistic, a threshold or a selection rule that no ADR has decided yet, say so and stop. Do not pick one yourself.

## Structural rules

1. **Processed is the only input.** Read `data/processed/*.parquet` and `data/processed/stats/clean_quality.json`. Never read `data/raw/`, never call the network.
2. **Numbers are produced, never typed.** Every number in the report comes from a JSON file in `data/processed/stats/`. Write the JSON first, then draw the figure from the same values.
3. **One figure, one JSON, one function.** `figures/rq1_cdf.pdf` has its numbers in `data/processed/stats/rq1.json` and comes from one function that takes a dataframe and returns a matplotlib figure. The caller saves it.
4. **No e-mail addresses in code or comments.**
5. **Deterministic.** Any random step uses a fixed seed kept as a module constant, with a comment saying which ADR set it.

## Statistics

The dependent variable is `n_comments_human`. The characteristics are the columns of 3.4.1 and nothing else.

- Descriptive numbers are medians, percentiles and shares. A mean may appear next to the median, never alone.
- Distributions are shown as a CDF or a log-axis histogram, not as bars of means.
- Group comparisons and correlations use whatever test the governing ADR names. If the ADR names none, stop and say so.
- H6 always runs twice, on all rows and on the rows where `in_considered_subset` is true. Both results go in the same JSON under separate keys (ADR 005).
- A p-value is always reported with its effect size. Multiple comparisons are corrected the way the ADR says.

## Figures

- `matplotlib`, with `seaborn` for styling if useful. One figure per PDF under `figures/`, named `rq<N>_<what>.pdf`.
- Every axis has a label. Every figure has a short title that says what is plotted, not what it means.
- A figure never shows a number that is not also in its JSON.
- Default size 6 by 4 inches, font size 10, colorblind-safe palette.

## Python conventions

- Python 3.11+. Type hints on every public function. Short docstring on every public function saying what and why.
- Imports: standard library, then third-party, then `src.*`, separated by blank lines.
- Use `pathlib.Path` for paths. Use `logging` (not print) for status messages.
- JSON is written with `indent=2` and `sort_keys=True`, to a temporary file and then renamed, so a crash never leaves a half-written file.
- Entry points accept `--in-dir` (default `data/processed`), `--out-dir` (default `data/processed/stats`) and `--figures-dir` (default `figures`), so tests can redirect everything.
- Keep each module under 250 lines. If `analyze.py` grows past that, split into `analyze_rq1.py` and `analyze_rq2.py` with a thin `analyze.py` in front.

## Testing conventions

- Tests in `tests/test_<module>.py`. Use `pytest`.
- Tests do not read `data/processed/` from the user's disk. Each test builds a small synthetic dataframe (10 to 30 rows) with the columns of 3.4.1, writes it to `tmp_path` as parquet, and runs the analysis on it.
- At least one test per statistic checks a value you can compute.
- At least one test reads the JSON back and checks it against the dataframe it came from.
- Each test function name describes the behaviour it verifies, not the method it calls.

## What NOT to do

- Do not install packages not listed in `requirements.txt`.
- Do not create Jupyter notebooks. All analysis runs as scripts.
- Do not read `data/raw/`.
- Do not recompute any column of 3.4. If one seems missing, say so and stop.
- Do not choose a statistical test, threshold or correction that no ADR has fixed. Say so and stop.
- Do not write prose for the report. The report is the author's job. You produce numbers, figures and tables.
- Do not create or modify anything under `.engineering/`, `data/raw/`, `data/bot_rules.yaml` or `data/file_class_rules.yaml`.
