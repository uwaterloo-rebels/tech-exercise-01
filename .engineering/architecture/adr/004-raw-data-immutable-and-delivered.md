# ADR 004: Every API response is stored verbatim and the raw data is delivered with the submission

- **Status:** Proposed
- **Date:** 2026-12-17
- **Author:** César Costa
- **Internal Reference:** BR-06, §2.1, §3.3, §4.2

## Context
Gerrit data changes over time (late comments, deleted accounts). The evaluators ask for a zip or compressed JSON with the discussion per report, and may want to re-run the analysis.

## Decision
- The collection stage writes each response unchanged to `data/raw/` and never rewrites an existing file. All later stages run offline from it.
- `discussions.json.gz` is derived from raw and committed (BR-06).

## Alternatives rejected
- Processed data only. Lighter, but it makes the numbers unverifiable against the source as it was on collection day.

## Consequences
- Positive: full reproducibility and resumable collection.
- Negative: disk and delivery size, mitigated by compression and by git-ignoring raw.

## Practical references
- Gerrit REST API output format (JSON with anti-XSSI prefix, UTF-8): https://gerrit-review.googlesource.com/Documentation/rest-api.html#output
- Gerrit backwards compatibility policy (new fields may be added to JSON entities at any time, so raw responses are a snapshot of the schema at collection time): https://gerrit-review.googlesource.com/Documentation/rest-api.html#backwards-compatibility
