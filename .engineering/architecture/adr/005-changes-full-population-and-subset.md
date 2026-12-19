# ADR 005: H6 is reported on the full population and on a two-year subset

- **Status:** Accepted
- **Date:** 2026-12-18
- **Author:** César Costa
- **Internal Reference:** 1.4, ADR 001

## Context

H6 states changes staying open longer attract more comments. What is actually being examined is a back-and-forth movement during the revision process such as deviations, changes in direction, and rework.

The first Clean run revealed something that would lead to data discrepancies. Some abandoned changes in the November 2026 population were created years earlier, between 2016 and 2018. They supposedly appear now because someone carried out a cleanup of abandoned items during the November 2026. That is a legitimate use of Gerrit, and ADR 001 keeps them in the population on purpose, but their `days_open` value is greater than 3000, and it would only take a few of them to affect any H6 statistics.

## Decision

H6 is reported twice.

The first number uses the full population as ADR 001 defines it. The second number drops any change with `days_open > 730`, which is two years. The time intervals (full and 2 years) have been defined now, prior to the calculation of H6, and this is not a cutoff point chosen to produce a specific artificial result. Two years is well past the normal lifetime of a review and short enough to exclude the cleanup cases.

`clean.py` adds one column to `changes.parquet`, `in_considered_subset` (bool, true when `days_open <= 730`), so the analysis in phase 5 does not have to recompute the cut.

## Alternatives rejected

- Remove the old population changes. If this were done, they would also disappear from RQ1 and the other hypotheses, which would be an overreach, given that these are actual data.
- Reporting only the subset considered ideal would mean that the data-cleaning steps remain hidden, and other researchers might question the resulting data if they were to attempt to replicate the study.

## Consequences

- Positive: H6 keeps its original meaning, and the reader sees what the cleanup cases do to the number.
- Negative: two numbers instead of one. If they diverge in terms of direction, the discussion should explain why.

## Practical references

- Gerrit abandon has no dedicated date field as `abandon_at` or `abandon_data`: https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#change-info
