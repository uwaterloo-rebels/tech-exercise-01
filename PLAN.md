# Plan and daily status

The detailed work plan is kept outside the repository. This file records what was done at the end of each day and what comes next, so that the sequence of decisions can be followed in the Git history.

## Population

- Merged: 3,554
- Abandoned: 656
- Total: 4,210
- ETA for full collection: ~1.4 hours (4210 x 2 calls x 0.6s, robot comments dropped)
- Scope fallback (ADR 001): not needed

## Daily log

| Day | Done | Next |
|---|---|---|
| Thu 2026-12-17 | Exercise received at 09:32 BRT. Architecture written and committed before data collection with requirements, three research questions, seven hypotheses, data model and architecture decision records 001 to 003 done. The Python based environment was set up and verified. The repository structure was created with rule files for bot exclusion and file classification. Preliminary population counted: 3554 merged + 656 abandoned = 4210, representing no scope fallback needed. The coding agent created. gerrit.py client, count_population.py and collect.py written and tested (23 tests pass). Small-sample test with 20 changes passed. It was discovered that OpenDev (Gerrit 3.13) no longer serves robot comments (404 for /botcomments route), dropped the resource from collection and amended ADR 003 before the full run. The ETA was revised to ~1.4 hours (4210 x 2 calls x 0.6s). Some variation tests done, as well as the disk consumption estimated (avg per change: 133 KB, estimated total: 711 MB, free: 39 GB), the machine hardening was adjusted to run without interruptions, overnight collection with watchdog started. | |
| Fri 2026-12-18 | Working again into the data architecture, createde the dictionaries for the five processed tables in .engineering\architecture\03-data-architecture.md (section 3.4). Created two YAML rule files (bot_rules.yaml, file_class_rules.yaml) with a first set of patterns. GEnerated the src/clean.py and src/classify.py with a cleaner-coder agent. Executed the first full run, producing the five parquets and discussions.json.gz. | Review the first results, extend the file-class rules and check the results in a iterative way in order to get the Clean phase as done |
| Sat 2026-12-19 | | |
| Sun 2026-12-20 | Deadline 09:30 BRT. | |
