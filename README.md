# tech-exercise-01: why do some OpenDev changes receive many review comments?

Screening exercise for the Software REBELs group, University of Waterloo.

The study examines code review comments on review.opendev.org for changes closed (merged or abandoned) in November 2026. It describes how comment counts are distributed, proposes hypotheses for why some changes receive many comments, and evaluates them on the whole population and on a few specific cases.

## Status

Planning complete. Research questions, hypotheses and data model were written and committed before any data was collected. Data collection is the next step. Execution instructions will be added once the pipeline runs end to end.

## Repository

| Path | Content |
|---|---|
| `.engineering/architecture/` | Requirements, research questions, hypotheses, data model and infrastructure. |
| `src/` | Pipeline, one script per stage. |
| `tests/` | Unit tests with fixture files. |
| `data/` | Raw API responses (git-ignored), processed tables, rule files and the delivered discussion file. |
| `figures/` | Generated figures. |
| `report/` | Report, case notes and generated tables. |
| `ai-sessions/` | Prompts and trajectories of AI assistance that produced code or shaped a decision. |

## Environment

Python 3.11 or newer. Create a virtual environment, install `requirements.txt` (or `requirements-lock.txt` for the exact versions used) and run `check_env.sh` to verify the setup and the access to review.opendev.org.