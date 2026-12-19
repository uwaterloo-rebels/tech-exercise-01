Before writing anything, read `.engineering/architecture/01-business-architecture.md` (section 1.2, RQ1) and `03-data-architecture.md` (section 3.4.1). The column names there are the only ones you may use.

Create `src/analyze.py` with the RQ1 stage. It should run as `python -m src.analyze --rq 1` and also as `python src/analyze.py --rq 1`. This same file can be appended in other phases to run other analysis. This stage is going to describe how `n_comments_human` is currently distributed across the data population. It reads only `data/processed/`, never `data/raw/` (read-only).

## Input

- `changes.parquet`, read from `--in-dir` (default `data/processed`).
- `stats/clean_quality.json`, for the bot share by rule. Copy that block as it is, do not recompute it.

## Output

Write `rq1.json` under `--out-dir` (default `data/processed/stats`) with:
- `n`, the number of changes
- `zero_share`, the share of changes with no human comment
- `median`, `p25`, `p75`, `p90`, `p95`, `p99`, `max` and `mean` of `n_comments_human`
- the same block again for `merged` and for `abandoned`, so the report can put them side by side
- `bot_share_by_rule`, copied from `clean_quality.json["rule3_comment_volume_by_rule"]`
- `hist`, the bin edges and counts behind the histogram, so every bar height is also in the JSON

Draw two figures under `--figures-dir` (default `figures`):
- `rq1_cdf.pdf`, the empirical CDF of `n_comments_human`, with the median and the P95 marked by vertical lines and labelled.
- `rq1_hist_log.pdf`, a histogram of `n_comments_human` on a log x axis. Zeros do not fit on a log axis, so give them a separate first bar labelled "0" and say so in the title.

The figures use the same numbers that went into `rq1.json`. Nothing must be computed twice.

## Tests

Add `tests/test_analyze.py`. Build a 20-row `changes.parquet` inside the test, with the columns of 3.4.1 and `n_comments_human` values chosen so that the median, P90 and zero share are easy to check by hand (six zeros, a clear median, one big outlier works well). Write it to `tmp_path`, point the three `--*-dir` flags there, run RQ1 and check that:
- the numbers in `rq1.json` match what you computed by hand
- the two PDFs exist and are not empty
- `bot_share_by_rule` is a verbatim copy of a small `clean_quality.json` you also write to `tmp_path`
- the counts in `hist` add up to `n`, so no change is left out of the bins

All existing tests must still pass.

## What to deliver

- `src/analyze.py` and `tests/test_analyze.py`
- the output of `pytest -q`
- the output of `python -m src.analyze --rq 1` on the real data
- the contents of `data/processed/stats/rq1.json`

Do not touch `.engineering/`, `data/raw/`, the YAML files, or any column of `changes.parquet`.
