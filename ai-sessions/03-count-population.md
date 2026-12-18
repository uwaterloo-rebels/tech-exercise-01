Read .engineering/architecture/adr/001-population-closed-reports-november-2026.md for the two queries that define the population, and src/gerrit.py for the client API you will use.

Create src/count_population.py. This script has one job: count how many changes match the population defined in ADR 001, without downloading any detail. It runs in under 2 minutes and is the first real contact with the OpenDev server.

## Requirements

1. Use GerritClient.query_changes to paginate through each of the two queries from ADR 001: merged (`status:merged mergedafter:2026-11-01 mergedbefore:2026-12-01`) and abandoned (`status:abandoned after:2026-11-01 before:2026-12-01`). Pass no query options (no ALL_REVISIONS, no MESSAGES): the listing is enough to count. Use page_size=500. Enable cache_dir so that re-running does not repeat the network calls.

2. For each query, count the changes and collect the list of change numbers (the `_number` field). Do not fetch detail, comments or robotcomments.

3. Write `data/raw/collection_log.json` (using `raw_dir()` from gerrit) with: timestamp (UTC ISO 8601), for each query the query string, the count, the first and last change numbers seen, total (merged + abandoned), and a `"failed"` key as an empty list (`collect.py` will append to it later). Use atomic write (temp file + rename).

4. Print a short summary to stdout: merged count, abandoned count, total, and the path where `collection_log.json` was written.

5. Accept `--cache-dir` (default `data/raw/listings`) so the listing pages are cached and a re-run is instant. Accept `--dry-run` to print the queries without executing them.

6. If `collection_log.json` already exists, print its contents and exit without re-querying, unless `--force` is passed.

7. Keep it under 80 lines. Use `argparse`, `logging`, and `pathlib`. Type hints and a module docstring.

8. Add `tests/test_count_population.py`: mock `GerritClient.query_changes` to return a fixed list of 3 merged and 2 abandoned changes, verify the summary counts and the structure of `collection_log.json`.

When done, show me the command to run it and what the output looks like.