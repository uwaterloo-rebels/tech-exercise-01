# tech-exercise-01: why do some OpenDev changes receive many review comments?

Screening exercise for the Software REBELs group, University of Waterloo.
Author: César Costa
Date: December 19th, 2026.

The study examines code review comments on review.opendev.org for changes closed (merged or abandoned) in November 2026. It describes how the comments are distributed (RQ1), tests seven hypotheses about which characteristics of a change go with more comments (RQ2), and reads six changes in detail (RQ3). The report is in `report/generated/`, as PDF and DOCX, and the architecture that preceded the code is under `.engineering/architecture/`.

## Population
 
Two Gerrit queries, run on 2026-12-17, define the population. Gerrit records the merge date but has no field for the abandon date, so the second query filters by last update.
 
| Query | Changes |
|---|---|
| `status:merged mergedafter:2026-11-01 mergedbefore:2026-12-01` | 3,554 |
| `status:abandoned after:2026-11-01 before:2026-12-01` | 656 |
 
All 4,210 changes were collected, with every revision, message, label, account, file and inline comment. Collection took 1 hour 41 minutes and finished with no failures.
 
## How to run

You need Python 3.11 or newer. I used 3.13. Everything runs offline, from the raw API responses. The raw data is 127 MB of JSON, so it is in the repository zipped, as `data/raw.zip`, and the first step unpacks it.

Linux and macOS

```bash
git clone https://github.com/uwaterloo-rebels/tech-exercise-01.git
cd tech-exercise-01
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt
unzip data/raw.zip -d data/       # creates data/raw/
python run.py --from raw
pytest -q
```

Windows (PowerShell)

```powershell
git clone https://github.com/uwaterloo-rebels/tech-exercise-01.git
cd tech-exercise-01
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-lock.txt
Expand-Archive data\raw.zip -DestinationPath data\      # creates data\raw\
python run.py --from raw
pytest -q
```

That is all. `run.py` runs four steps in order. `clean` turns the raw files into tables, `rq1` and `rq2` compute the numbers and draw the figures, and `cases` picks the six RQ3 cases again in a temporary folder and checks that they are the same six. The whole thing takes about 12 seconds. If it takes more than a minute, something is wrong, or your laptop needs a coffee ☕.

The tables are already committed, so `python run.py --from processed` skips the clean step if you only want the numbers. `check_env.sh` tells you what is missing before you start.

I ran this from a clean clone on Linux and on Windows. Same numbers on both. The only differences are the last digits of p-values smaller than 1e-90, which is the kind of difference that only a computer can see, and the PDFs, because matplotlib writes the date inside them.

One warning. The six files under `report/cases/` have a coding block that I filled by hand after reading each discussion. `run.py` never touches them. If you run `python -m src.sample_cases` by hand you get the same six files with empty blocks, and the two hours I spent reading 1,700 events of a storage driver review are gone. Please do not. 🙏

## What is where

| Path | Content |
|---|---|
| `.engineering/architecture/` | Requirements, research questions, hypotheses, data model, infrastructure and the decision records (ADR 001 to 008). Written before the code, which is why the code exists. |
| `src/` | One script per step. `gerrit.py` and `collect.py` talk to Gerrit, `clean.py` and `classify.py` build the tables, `analyze.py` does RQ1 and RQ2, `sample_cases.py` picks the RQ3 cases. |
| `tests/` | Unit tests with fixture files. `pytest -q` runs them all. |
| `data/` | The two rule files (`bot_rules.yaml`, `file_class_rules.yaml`), the processed tables and numbers under `processed/`, and `discussions.json.gz` with every discussion of the 4,210 changes. `data/raw/` is git-ignored and comes from the release. |
| `figures/` | One PDF per figure. The report shows four, the other six live here. |
| `report/` | The report as PDF and DOCX under `generated/`, and the six case files under `cases/`. |
| `ai-sessions/` | The prompts that produced the source code of the scripts, in order. |
| `PLAN.md` | What was done at the end of each day, so the sequence of decisions can be followed in the Git history. |

## About the data

Every number in the report comes from `data/processed/stats/*.json` or from a count over the tables in `data/processed/`. The raw responses are kept exactly as Gerrit returned them, one file per change, and nothing in the pipeline edits them. If you want to read any change beyond the six cases, open `data/discussions.json.gz`. It has the full discussion of all 4,210 changes, with the author id, the date, the patch set and a bot flag for every event. Some of them are a good read. Change 971174 has 37 patch sets and 359 comments and still got merged, which says something about patience.