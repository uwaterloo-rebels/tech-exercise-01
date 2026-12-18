
Before writing anything, read `.engineering/architecture/03-data-architecture.md` and ADRs 001, 002 and 003 in `.engineering/architecture/adr/`. These are the single source of truth for the schema, the derivations and the quality rules.

Create `src/clean.py`. This script will read the raw Gerrit responses which are stored in `data/raw/`, it will produce the processed tables in `data/processed/` and the delivered discussion file. It will run offline, as deterministic, and it will never change the files at `data/raw/` and it will never touch the network.

Take in consideration some rules were created at `data/bot_rules.yaml` and `data/file_class_rules.yaml`. So, load them with `yaml.safe_load` to treat the ruleset. Do not edit them, and do not hard-code any pattern in Python: every rule must come from these files.

## Requirements

1. **Entry point.** `python -m src.clean` (and `python src/clean.py`). Accept `--raw-dir` (default from `raw_dir()` in `src.gerrit`), `--out-dir` (default `data/processed`), `--discussion-out` (default `data/discussions.json.gz`), `--limit N` for testing on a subset.

2. **Inputs.** Walk `raw_dir() / "changes"` and `raw_dir() / "comments"`. Every JSON file starts with the `)]}'` anti-XSSI prefix which must be stripped before parsing (reuse the helper from `src.gerrit` if one exists, otherwise write a small loader). Also read `data/bot_rules.yaml` and `data/file_class_rules.yaml` with `yaml.safe_load`. If any expected key is missing in either YAML, raise a clear error and stop.

3. **Outputs.** Five parquet files in `--out-dir` and one gzipped JSON. The columns and primary keys are exactly as declared in §3.4 (do not add, rename or omit columns):
   - `changes.parquet` (pk `change_number`): 17 columns.
   - `comments.parquet` (pk `comment_id`): 7 columns.
   - `messages.parquet` (pk `message_id`): 5 columns.
   - `authors.parquet` (pk `account_id`): 4 columns.
   - `file_classes.parquet` (pk `(change_number, file_path)`): 4 columns.
   - `discussions.json.gz` (BR-06): one JSON object per change with its id, project, status, created_date, closed_date, and the full list of messages and inline comments in chronological order, each carrying `author_id` and `is_bot`. Names and e-mail addresses are NOT included.

4. **Bot classification (ADR 003).** Four rules in this order, the matching one recorded in `authors.bot_rule`:
   1. Gerrit `tags` contains `SERVICE_USER` → `"service_user"`.
   2. `name` or `display_name` matches any pattern in `bot_rules.yaml["name_patterns"]` (case-insensitive) → `"name_pattern"`.
   3. E-mail domain in `bot_rules.yaml["email_domains"]` → `"email_domain"`.
   4. Account id in `bot_rules.yaml["manual_accounts"]` → `"manual"`.
   Otherwise human, `bot_rule` is null. The classification is done once, over the union of accounts seen anywhere in the data, and stored in `authors.parquet`. Every downstream `is_bot` comes from a lookup against this table.

5. **Dependent variable (ADR 002).** `n_comments_human` is the number of rows in `comments.parquet` for that `change_number` where `is_bot` is false. **Comments posted at the pseudo-file `/PATCHSET_LEVEL` are inline comments and count toward `n_comments_human`.** `/PATCHSET_LEVEL` only gets special treatment in file classification (H7), where it is in the `ignore` list of `file_class_rules.yaml` and does not contribute to `change_kind`. Secondary metrics `n_threads`, `n_reviewers`, `n_messages_human` are computed as declared in §3.4.1.

6. **File classification (H7).** For each file of the final revision (highest `_number` in `revisions`), apply the patterns of `file_class_rules.yaml` in this order: `ignore → translation → test → doc → config`. First match wins and is recorded in `file_classes.matched_rule`. A file matching nothing is `code`, with `matched_rule` null. The change's `change_kind` is then decided by precedence: any `code` → `code`; else any `test` → `tests_only`; else any `doc` → `docs_only`; else any `config` → `config_only`; else `translation`.

7. **`owner_is_core` (H4, reduced form).** True if `owner_id` cast Code-Review +2 in any change of the same project in the population. Read from `labels["Code-Review"]["all"]` of every change at clean time; no intermediate vote table is kept. Compute this in a single pass before populating `changes.parquet`.

8. **Dates (ADR 001).** `created_date` from `created`. `closed_date` from `submitted` for merged, from the date of the last message for abandoned. All timestamps in UTC. `days_open` is the difference in days (float).

9. **Quality rules (§3.5).** Enforce all six rules in `clean.py`. For each one, log a WARNING if violated and write a summary to `data/processed/stats/clean_quality.json` with the counts per rule. Rule 6 (the manual H7 check on 30 changes) is not enforced in code, but the stats file reserves a slot for it.

10. **Atomic writes.** Every parquet and the json.gz are written to a `.tmp` sibling and renamed on success. Use pandas with `pyarrow` for parquet. Keep dtypes stable (int64, string, bool, datetime64[ns, UTC]).

11. **Logging.** One INFO line per stage (reading raw, classifying accounts, building each table, writing output). WARNING for each quality rule violation and anomaly. No JSON bodies in the log.

12. **Determinism.** No random order. Rows sorted by primary key. The same input must produce byte-identical outputs.

13. **Size.** Keep `clean.py` under 250 lines. If it grows past that, split into `src/clean.py` (orchestrator) and `src/classify.py` (bot and file classification).

## Tests

Add `tests/test_clean.py` with at least these cases, using fixtures copied from real `data/raw/`:

1. **`test_yaml_keys_required`**: load both YAML files; assert every expected key is present (`name_patterns`, `email_domains`, `manual_accounts` for `bot_rules.yaml`; `ignore`, `translation`, `test`, `doc`, `config` for `file_class_rules.yaml`). If any is missing, the test fails with a clear message. This test must pass against the current state of both files, with no modification to them.
2. **`test_typical_change`**: a merged change with several human comments and one bot message; verify row counts in each parquet, the `is_bot` flags, and that `n_comments_human` matches the human comments in the fixture.
3. **`test_zero_comments_change`**: a change whose comments file is `{}`; verify that `n_comments_human = 0`, `n_threads = 0`, `n_reviewers = 0`, and that no row is written to `comments.parquet` for it.
4. **`test_abandoned_closed_date`**: an abandoned change; verify that `closed_date` is the date of the last message, not null.
5. **`test_patchset_level_counted`**: a change whose only comments are at `/PATCHSET_LEVEL`; verify they count toward `n_comments_human` and that the change's `change_kind` is derived from the real files, not from `/PATCHSET_LEVEL`.
6. **`test_h7_precedence`**: a change touching code + tests + docs; verify `change_kind == "code"`.
7. **`test_owner_is_core_from_votes`**: fixtures covering two changes of the same project, one where account A votes +2 and one where A is the owner; verify `owner_is_core` is true in the second.

Do not touch the network. Do not read `data/raw/` from the user's disk; copy the needed fixtures into `tests/fixtures/` and read from there. Do not modify `data/bot_rules.yaml` or `data/file_class_rules.yaml`.

## Deliverables

- `src/clean.py` (and optionally `src/classify.py` if the split was needed)
- `tests/test_clean.py` with all seven tests
- `tests/fixtures/` with the raw JSON fixtures each test needs
- One run of `pytest -q` showing all tests pass

When done, show me the command to run it end-to-end on the real data, the first ten lines of each produced parquet (just `head -c` on the parquet info and a `len(df)` per file), and the contents of `data/processed/stats/clean_quality.json`.