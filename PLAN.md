# Plan and daily status

The detailed work plan is kept outside the repository. This file records what was done at the end of each day and what comes next, so that the sequence of decisions can be followed in the Git history.

## Population

- Merged: 3,554
- Abandoned: 656
- Total: 4,210
- ETA for full collection: ~1.4 hours (4210 x 2 calls x 0.6s, robot comments dropped)
- Scope fallback (ADR 001): not needed

## Remarks

- Fri 2026-12-18: The account "teim-ci" (a single third-party CI account) alone had 294 of the 358 reclassified comments as automated, after the bot patterns were extended. This is a candidate for the threats to validity section.
- Sat 2026-12-19: The percentiles include decimal places (the P99 is 44.0 overall and 43.45 for abandoned cases), as "numpy" performs interpolation between positions. While this is acceptable for raw calculations and for representation in JSON format, it would appear odd in a count of comments. Therefore, when presented in the report, these values ​​will be rounded to the nearest whole number.
- Sat 2026-12-19: Since 40% of the changes have no comments, a cumulative distribution function (CDF) plotted on a purely logarithmic scale would fail to capture the most significant part of the distribution. This is because a logarithmic axis cannot accommodate the value zero (as the logarithm of zero is undefined). Therefore, when creating a graph for this scenario, the x-axis should be linear between 0 and 1, and logarithmic thereafter; this ensures that the 40% of changes without comments remain visible, alongside the "long tail.".
- Sat 2026-12-19: The RQ2 tests ran on the 4,210 changes, having all moved in the expected direction. The discussion volume follows the review process (patch sets, reviewers, days open) more than the change itself. Details are set in the RQ2 Analysis section below.
- Sat 2026-12-19:The evaluation cases are done for the RQ3. The three most discussed changes (1008081, 975635, 983469) are design disagreements, and all three are specs under specs/ that the file classifier marks as docs_only. So, H7 holds in the population but fails at the top. As preliminary results, 36.7% of the human comments in the dataset sit on /PATCHSET_LEVEL and 41% come from the change owner. In 983512 all 43 comments are the owner posting CI commands. The contrast case (1013430) merged 225,162 lines with zero comments and zero reviewers. Where nobody reviews, nothing is discussed, and this makes H3 the strongest hypothesis in the context of case analysis as well.

### RQ2 Analysis

The verdicts below come from rq2_summary.json (2026-12-19) and this record is its corresponing preliminary interpretation. All tests moved in the expected direction, and every effect is at least small except H5.

| H | Characteristic | Effect | Size | Holm p | Interpretation |
|---|---|---|---|---|---|
| H1 | lines_changed | rho = 0.30 | small | below 0.001 | supported |
| H2 | n_patchsets | rho = 0.54 | large | below 0.001 | supported |
| H3 | n_reviewers | rho = 0.86 | large | below 0.001 | supported |
| H4 | owner_is_core | delta = 0.18 | small | below 0.001 | described below |
| H5 | status | delta = 0.13 | insignificant | 5.6e-08 | partially supported |
| H6 | days_open, all rows | rho = 0.44 | medium | below 0.001 | supported |
| H6' | days_open, considered subset | rho = 0.44 | medium | below 0.001 | supported |
| H7 | change_kind | smallest delta = 0.20 | small | below 0.001 | supported |

In general, the numbers mean the discussion follows the review process more than the change itself. More patch sets, more reviewers and more days open come with more comments (H2, H3, H6), size matters less (H1), non-code changes receive fewer comments (H7), and merged against abandoned has no practical difference (H5). The H3 number was partly expected by construction, because the people who comment are the reviewers.

For the H4, non-core owners received more comments than core owners (delta = 0.18, small, Holm p below 0.001, n = 2,569 and 1,641). Both medians are 1, and so the difference sits in the tail, as rq2_h4_core.pdf shows. The `owner_is_core` flag was used as a simplified indicator of experience (1.4.1) and it serves merely as a description, with no intention of issuing a verdict.

## Daily log

| Day | Done | Next |
|---|---|---|
| Thu 2026-12-17 | Exercise received at 09:32 BRT. Architecture written and committed before data collection with requirements, three research questions, seven hypotheses, data model and architecture decision records 001 to 003 done. The Python based environment was set up and verified. The repository structure was created with rule files for bot exclusion and file classification. Preliminary population counted: 3554 merged + 656 abandoned = 4210, representing no scope fallback needed. The coding agent created. gerrit.py client, count_population.py and collect.py written and tested (23 tests pass). Small-sample test with 20 changes passed. It was discovered that OpenDev (Gerrit 3.13) no longer serves robot comments (404 for /botcomments route), dropped the resource from collection and amended ADR 003 before the full run. The ETA was revised to ~1.4 hours (4210 x 2 calls x 0.6s). Some variation tests done, as well as the disk consumption estimated (avg per change: 133 KB, estimated total: 711 MB, free: 39 GB), the machine hardening was adjusted to run without interruptions, overnight collection with watchdog started. | |
| Fri 2026-12-18 | Working again into the data architecture, createde the dictionaries for the five processed tables in .engineering\architecture\03-data-architecture.md (section 3.4). Created two YAML rule files (bot_rules.yaml, file_class_rules.yaml) with a first set of patterns. GEnerated the src/clean.py and src/classify.py with a cleaner-coder agent. Executed the first full run, producing the five parquets and discussions.json.gz. After a second pass and reading the first results, the extended the file-class rules (ADR 006): code went from 3598 to 2862 changes, config_only from 71 to 660. The extended bot patterns detected 49 third-party CI accounts that the SERVICE_USER tag had missed, 358 comments moved from human to bot, human comments now are of 16498. The the two-year flag was added for H6 (ADR 005), 85 changes fall outside it (considered as non typical). The authors.name now shows display_name first so the audit table reads the way the classifier does. | Start the Phase 4, trying to answer RQ1 on the fresh cleaned data |
| Sat 2026-12-19 | | |
| Sun 2026-12-20 | Deadline 09:30 BRT. | |
