# ADR 001: Population = Gerrit changes closed (merged or abandoned) in November 2026, all OpenDev projects

- **Status:** Accepted
- **Date:** 2026-12-17
- **Author:** César Costa
- **Internal References:** BR-01 (§1.1.3), §3.1, §3.2

## Context
The exercise says "closed reports in November 2026" on review.opendev.org. In Gerrit, `status:closed` covers both merged and abandoned changes. The `after:` and `before:` operators filter by last update, not by closing date. `mergedafter:` and `mergedbefore:` exist only for merged changes, and there is no equivalent for the abandon date. The statement does not restrict projects.

## Decision
1. A "report" is a Gerrit change. "Closed in November 2026" means merged with `mergedafter:2026-11-01 mergedbefore:2026-12-01`, or abandoned with last update in November (`status:abandoned after:2026-11-01 before:2026-12-01`), the only operator available for abandoned changes.
2. All OpenDev projects are included. If the population is too large to collect within the schedule, the fallback is to restrict it to projects under OpenStack governance.
3. The share of abandoned changes whose last update is not the abandon event is measured and reported. If it is large, this record is amended.

## Alternatives rejected
- `status:closed after: before:` alone. It would include changes closed in October but touched in November, and miss merged changes updated after the merge.
- Merged changes only. It ignores abandoned changes, which are the cases where review discussion may have been decisive (H5).
- A handful of core projects only. Smaller and cleaner, but it silently answers a different question than the one asked.

## Consequences
- Positive: the population matches the statement literally, and H5 (merged vs. abandoned) becomes testable.
- Negative: the abandon-date approximation is a known threat to validity, reported with its measured size.

## Practical references
- Gerrit REST API overview (anti-XSSI prefix): https://gerrit-review.googlesource.com/Documentation/rest-api.html
- Gerrit search operators (`after:`, `before:`, `mergedafter:`, `mergedbefore:`, absence of `abandonedafter:`): https://gerrit-review.googlesource.com/Documentation/user-search.html
- Gerrit REST API for changes (pagination with `_more_changes`, query options, comment endpoints): https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html