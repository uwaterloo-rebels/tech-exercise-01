# 4. Infrastructure Architecture: Environment, Reproducibility and Delivery

## 4.1 Scope
There is no deployed service. Infrastructure here means the execution environment, the reproducibility guarantees and the delivery channel.

## 4.2 Decisions
| Decision | Choice |
|---|---|
| Author's environment | Windows 10, Git Bash, Python 3.13 in a virtual environment inside the repository, validated on 2026-12-17 |
| Reviewer's environment | Any OS with Python 3.11 or newer and git, with no OS-specific paths in code |
| Dependencies | `requirements.txt` (minimum versions) and `requirements-lock.txt` (exact versions, from `pip freeze`) |
| Network | Only the collection stage uses the network. Everything else runs offline from `data/raw/` |
| Delivery | GitHub repository `uwaterloo-rebels/tech-exercise-01`, private during the work, public at delivery |
| Large files | `data/raw/` is git-ignored and shipped compressed, attached to a GitHub Release. `discussions.json.gz` is committed if small enough, otherwise attached to the same Release |
| Secrets | None required (Gerrit is anonymous). `.env` is git-ignored as a precaution |

## 4.3 Topology
```
Author workstation (Windows 10 / Git Bash)
  C:\repos\uwaterloo-rebels\tech-exercise-01\   delivery repository
    .venv\                                     (git-ignored)
    src\, run.py, tests\                       pipeline
    data\raw\                                  (git-ignored, may be redirected to another drive via DATA_RAW_DIR)
    data\processed\, figures\, report\         outputs (committed)
    .engineering\architecture\                 this documentation
    ai-sessions\                               AI prompts and trajectories
  C:\repos\waterloo\                           preparation and reference material (not delivered)

GitHub (public at delivery) ◀── git push ── workstation. Release with data/raw.tar.gz and report.pdf
review.opendev.org ◀── HTTPS, anonymous, ≤ 2 requests/s ── collect
```

## 4.4 Way to Reproduce
1. From a clean clone: `python -m venv .venv`, `pip install -r requirements-lock.txt`, extract raw data, `python run.py --from raw` rebuilds every figure and table. Verified by the author before delivery.
2. `tests/` runs with `pytest` and covers the Gerrit client and the metric derivations.
3. The README file will list the exact query strings and the collection timestamp.

## 4.5 Time-pressure
- Collection must be prepared to run without supervision overnight, with a watchdog that restarts the script if it stops and so, must be idempotent.

## 4.6 Quality gates and delivery checklist
| Gate | Pass criterion |
|---|---|
WIP (to be created)