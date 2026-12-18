Read src/gerrit.py for the client API, src/count_population.py for how the population was counted, and data/raw/collection_log.json for the actual queries and totals. Also read .engineering/architecture/adr/001-population-closed-reports-november-2026.md (population), 002-definition-of-code-review-comment.md (what to collect per change) and the error handling table in .engineering/architecture/02-application-architecture.md section 2.6.

Create src/collect.py. This is the collection driver: it iterates over every change in the population and downloads three resources per change using GerritClient, saving each one unchanged to disk. It is designed to run unattended for two hours and to resume from where it stopped after any interruption.

## Requirements

1. Read `collection_log.json` to get the two query strings. Re-paginate each query using `GerritClient.query_changes` (cached listing pages from `count_population.py` are reused automatically). For each change found, fetch three resources using the corresponding `GerritClient` methods: detail with options `ALL_REVISIONS,MESSAGES,DETAILED_LABELS,DETAILED_ACCOUNTS,ALL_FILES,CURRENT_COMMIT`, inline comments, and robot comments. Save them to `raw_dir() / "changes/{n}.json"`, `raw_dir() / "comments/{n}.json"`, and `raw_dir() / "robotcomments/{n}.json"` respectively.

2. **Idempotent.** Before each fetch, check whether the destination file already exists. If it does, skip that call entirely. This makes the script safe to interrupt with Ctrl+C and re-run: it picks up where it left off with zero repeated network calls.

3. **Fault-tolerant per change.** If any of the three fetches for a change raises `GerritError` (after retries inside `gerrit.py`), record the change number and the error message in `collection_log.json["failed"]` and continue to the next change. Never abort the whole run because of one change.

4. **Progress logging.** Print one INFO line every 50 changes: `"collected 350/4210 (8.3%), 2 failed, ETA 01:42:00"`. Calculate ETA from the average seconds per change so far. Print a WARNING for each failed change. At the end print a summary: `"DONE total=4210 collected=4208 failed=2 elapsed=01:58:33"`.

5. **Update `collection_log.json` incrementally.** After every 50 changes, rewrite the file (atomic write) adding: `"collected"` count, `"failed"` list with `{"change": n, "error": "..."}` entries, and `"last_updated"` timestamp. This way, if the process dies, the log reflects progress up to the last checkpoint.

6. **Exit code.** Exit 0 only when every change has been attempted (collected or failed). Exit 1 on any unhandled exception. The watchdog loop (`while ($true) { python src\collect.py ... }`) relies on this to know when to stop.

7. Accept `--limit N` to collect only the first N changes (for the small-sample test in step 2.6). Accept `--delay` to override the default 0.5s pause (for the backoff test in step 2.7). Accept `--status merged` or `--status abandoned` to collect only one subset.

8. Keep it under 150 lines. Use `argparse`, `logging`, `pathlib`, and `json`. Type hints and a module docstring explaining the idempotency and checkpoint mechanisms.

9. Add `tests/test_collect.py`: mock `GerritClient` to return 5 changes from `query_changes` and succeed on 4 detail fetches but raise `GerritError` on the 5th. Verify that 4 files are written, the failed list has one entry, and the exit code is 0 (all attempted). Verify that re-running with the 4 files already on disk results in zero network calls.

When done, show me the command to run the small-sample test (`--limit 20`) and what the output looks like.