# 2. Application Architecture: the Analysis Pipeline

## 2.1 Overview

The application is a **batch pipeline over files**: each stage reads files produced by the previous stage and writes files consumed by the next. There is no database and no service. The interface between stages is the file layout. This keeps the pipeline re-runnable from any stage, inspectable with a text editor, and reproducible.

Three structural rules:

1. **Raw is immutable.** Only the collection stage touches the network. Every response is saved unchanged, and everything downstream runs offline from the directory `data/raw/`.
2. **One stage, one script.** Each stage of the macro-process (§1.3.2) is one script in `src/` with a single entry point. The script `run.py` runs them in order and can resume from any stage.
3. **Numbers are produced, never typed.** Tables and figures in the report are generated from processed data, and the report cites the file that produced each one.

**Why Python.** It covers the whole chain (API access, JSON, tabular data, statistics and figures) in one language, it is the language of the reference replication packages in this research area, and lets a reviewer reproduce the work with a virtual environment and one command.

```
review.opendev.org (source)
└──▶ collect ──▶ data/raw/ 
                  └──▶ clean ──▶ data/processed/ 
                                  └──▶ describe (RQ1)     ──▶ figures/, eport/
                                  └──▶ explain (RQ2, RQ3) ──▶ figures/, eport/

```

## 2.2 Technology

| Layer | Choice | Motivation |
|---|---|---|
| Language | Python 3.13 | Covers the whole chain (API, JSON, tabular data, statistics, figures) in one language |
| API access | Gerrit REST API | review.opendev.org is a Gerrit instance. Its public, anonymous REST API returns changes, patch sets, messages and inline comments as structured JSON |
| HTTP | `requests` | Mature, well-documented HTTP library with built-in session handling and retry support |
| Data | `pandas`, `pyarrow` (parquet) | Standard tabular data stack for filtering, grouping and joining change-level metrics. Parquet gives compact, typed, columnar storage readable from Python |
| Statistics | `scipy`, `statsmodels` and related packages | Which tests to use is decided in phase 5 |
| Figures | `matplotlib`, `seaborn` | Scriptable, publication-quality static figures reproducible from a single command |
| Tests | `pytest` | Lightweight, fixture-friendly test runner that integrates with the standard Python toolchain |
| Report | Markdown, with PDF via `pandoc` when available | Human-readable source that renders to PDF without a typesetting toolchain, and diffs cleanly in Git |

## 2.3 Components

The pipeline is organized into five components, one per stage of the macro-process. Each component will be implemented as one or two scripts in `src/`, and the exact logic of each one will be defined when that stage is built.

- **Collect** will be responsible for querying the Gerrit API, downloading the population of changes with their inline comments, and saving every response unchanged under `data/raw/`. It will be designed to run unattended and to resume from where it stopped.
- **Clean** will read the raw responses, apply the population and bot-exclusion rules, derive one row per change with the metrics needed by the hypotheses, and write the processed tables and the `discussions.json.gz` deliverable.
- **Describe (RQ1)** will summarize and plot the distribution of comment counts across the population.
- **Explain (RQ2 and RQ3)** will test each hypothesis quantitatively on the whole population and select specific changes for qualitative reading.
- **Report** will generate the tables and captions the final report includes, so that no number in the report is typed by hand.

Two additional components will serve every stage: an orchestrator (`run.py`) that runs the stages in order and lets a reviewer start from any point, and a test suite (`tests/`) with fixture-based unit tests.

How each component computes its outputs (metrics, statistics, case selection) is decided and documented when that stage is built (phases 3 to 5), in the chapter that owns that decision.

## 2.4 Internal structure

```
tech-exercise-01/
├── src/                     # one script per pipeline stage
├── tests/                   # fixture-based unit tests
├── data/                    # all pipeline inputs and outputs
│   ├── raw/                 # immutable API responses (git-ignored, relocatable via DATA_RAW_DIR)
│   │   ├── changes/         # one JSON file per change
│   │   ├── comments/        # inline comments per change
│   │   ├── robotcomments/   # robot comments per change
│   └── processed/           # derived tables and deliverables
│       └── stats/           # JSON files backing each figure and table
├── figures/                 # generated PDF figures (rq1_*.pdf, rq2_*.pdf)
├── report/                  # final report content
│   ├── cases/               # one markdown file per manually annotated case (RQ3)
│   └── generated/           # tables and captions produced by report_tables.py
├── ai-sessions/             # AI prompts and trajectories (exercise requirement)
├── run.py                   # pipeline orchestrator (--from raw, --from processed)
├── check_env.sh             # environment validation script
├── requirements.txt         # pinned dependencies
├── .gitignore               # excludes data/raw/ and generated files
└── README.md                # execution instructions and project overview
```

## 2.5 Execution

```
python run.py                 # full pipeline: collect → clean → describe → explain → tables
python run.py --from raw      # offline, from data/raw/
python run.py --from processed
```

Each stage prints its inputs, outputs, row counts and wall time to `data/processed/run_log.json`. A failed assertion (for example, a change without its comments file) stops the run with a non-zero exit code.

## 2.6 Error handling

| Failure | Handling |
|---|---|
| HTTP 429 / 5xx from Gerrit | Backoff and retry. After the last attempt, record the change in `collection_log.json["failed"]` and continue |
| Change missing or unreadable at detail fetch | Recorded as failed and excluded from the population. The count is reported |
| Interrupted collection | Idempotent: existing files are skipped, so re-running resumes |
| Metric cannot be derived for a change | Row kept with a null value and an `anomaly` flag. The count is reported |
