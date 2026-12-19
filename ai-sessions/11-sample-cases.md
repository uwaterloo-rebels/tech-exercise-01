Before writing anything, read `.engineering/architecture/adr/008-case-selection.md`. It fixes the groups, the rule of each group, the order to fill the groups, the coding block and the format of each case file. Follow it. Do not change any rule. Also read `03-data-architecture.md` (3.4.1, 3.4.2, 3.4.3 and 3.6) for the column names of the parquets and the structure of the discussion file.

Write a new module, `src/sample_cases.py`, run as `python -m src.sample_cases`. It reads only processed data and never `data/raw/`.

## Input

- `changes.parquet`, read from `--in-dir` (default `data/processed`), for the selection and the metrics.
- `comments.parquet`, from the same directory, for the file path and line of each inline comment.
- `data/discussions.json.gz`, read from `--discussions` (default `data/discussions.json.gz`), for the text of the discussion. This is the discussion file of section 3.6. The clean stage builds it from the raw responses, so it is processed data and this module can read it. It has one object per change, with the `change_number` and a list called `events`. Each event has `author_id`, `date`, `is_bot`, `patch_set`, `text`, `type` (message or comment) and `id`.

## Output, `report/cases/selected.json`

Write this file before any case file. One entry per selected change, with the `change_number`, the group (most_discussed, unexpected or contrast), the value that put the change in that group, and the hypothesis that the group targets, as the ADR says (all for most_discussed, H1 or H2 for the two unexpected cases, H1 for contrast).

## Output, one markdown file per change under `report/cases/`

Name each file `<change_number>.md`. Each file has three parts, in this order.

The first part is a small table with the values of that change in `changes.parquet`, all the columns of 3.4.1, so I see the numbers before I read the discussion.

The second part is the coding block, empty, for me to fill by hand. Use exactly this text.

```
## Coding (to fill by hand)

Dominant mechanism (design disagreement, small fixes across patch sets, failing tests and rework, newcomer learning the conventions, coordination between teams, other):

| H | What the case shows | Agrees with the hypothesis (yes, no, not informative) |
|---|---|---|
| H1 | | |
| H2 | | |
| H3 | | |
| H4 | | |
| H5 | | |
| H6 | | |
| H7 | | |
```

The third part is the discussion. It comes from the `events` of that change in the discussion file. Keep the order by date and group the events by patch set. For each event write the date, the `author_id`, the bot flag, the type and the full text. For a comment also write the file path and the line, found in `comments.parquet` by the same `id`.

## Tests

Put the tests in `tests/test_sample_cases.py`. Build inside the test a synthetic `changes.parquet` with the 3.4.1 columns, a small `comments.parquet` and a small `discussions.json.gz` with two or three invented events per change. Write all of them to `tmp_path`. Use around 100 rows in `changes.parquet`, so that every group has a candidate outside the earlier groups. Choose the values so the selection is easy to check by hand. Check that

- `selected.json` has six entries, three in the most_discussed group, two in the unexpected group and one in the contrast group
- the most_discussed group holds the three rows with the most `n_comments_human`
- the unexpected cases follow the ADR rule, the smallest change above the 95th percentile of comments and the most commented change among those with at most two patch sets
- the contrast case is the largest change among those with at most one human comment
- when two changes have the same value, the one with the lowest `change_number` is taken
- a change that fits two groups appears once, in the first of them, and the other group takes its next candidate, so there are always six different changes
- each case file exists and has the metrics table, the empty coding block with its seven hypothesis rows, and the text of its events in date order
- a comment event shows its file path and line, and a message event shows its text
- two runs give the same six changes

All existing tests must still pass.

## What to deliver

- the code
- the output of `pytest -q`
- the output of `python -m src.sample_cases` on the real data
- the contents of `report/cases/selected.json`
- the first 40 lines of the discussion part of one case file

Do not touch `.engineering/`, `data/raw/`, the YAML files, or any column of the parquets.
