# ADR 007: How each hypothesis is measured and tested

- **Status:** Accepted
- **Date:** 2026-12-19
- **Author:** César Costa
- **Internal Reference:** 1.4, 3.4.1, ADR 005

## Context

All the hypotheses in 1.4 were declared before the data existed, on purpose, and they registered a characteristic and a direction but not a column or a test. Now having the `changes.parquet` in hand, this ADR documents a research safeguard, in which tests are defined for each hypothesis, prior to conducting the test and before interacting with the data. Consequently, even if a test yields a result different from what was preliminary expected, the chosen approach remains documented in advance. This practice helps ensure that the analysis is pre-registered and can be verified.

The distribution of comment counts exhibits a long tail, with a median of 1 and a maximum of 393. In this scenario, any calculated average would be influenced by a few extreme values ​​and would not represent the typical change, making the use of the average inappropriate. The alternative to be usede is the non-parametric approach, by which distributions are described by median and percentiles, group comparisons by rank-based tests, and each test is reported next to an effect size. This is the same choice made by McIntosh et al. (2016) and Thongtanunam et al. (2017), when studying code review participation with the same combination of statistical tests and effect sizes.

## Decision

The table below defines one test and one effect size for each hypothesis. The test says if there is a difference or an association, and the effect size says how big it is and if it matters in practice.

Three tests cover everything the hypotheses need. For two groups, Mann-Whitney U compares distributions and Cliff's delta measures how often a value from one group is above a value from the other. Cliff's delta goes from -1 to +1 and the thresholds of Romano et al. (2006) read it as negligible, small, medium or large. For three or more groups, Kruskal-Wallis is the omnibus test and Dunn's test with Holm correction identifies which pairs differ, with the same Cliff's delta reported per pair. For associations between two continuous or ordinal variables, Spearman's rank correlation ρ covers both roles at once, as test and as effect size, read with the same thresholds in absolute value.

With seven hypotheses tested on the same data, the risk of finding a difference by chance grows with every test. The p-values across all the tests in the table below are corrected with the Holm procedure (Holm 1979), and both the raw and the corrected value are reported, so the reader can see how much the correction moved each one.

The dependent variable is always `n_comments_human`. One row per hypothesis:

| H | Columns | Groups or scale | Test | Effect size | Expected |
|---|---|---|---|---|---|
| H1 | `lines_changed`, `files_changed` | continuous | Spearman ρ | ρ itself | positive |
| H2 | `n_patchsets` | continuous | Spearman ρ | ρ itself | positive |
| H3 | `n_reviewers` | continuous | Spearman ρ | ρ itself | positive |
| H4 | `owner_is_core` | two groups | Mann-Whitney U | Cliff's δ | non-core higher |
| H5 | `status` | two groups | Mann-Whitney U | Cliff's δ | merged higher |
| H6 | `days_open` | continuous | Spearman ρ | ρ itself | positive |
| H6' | `days_open` where `in_considered_subset` | continuous | Spearman ρ | ρ itself | positive |
| H7 | `change_kind` | four groups, `translation` left out | Kruskal-Wallis, then Dunn with Holm | Cliff's δ per pair against `code` | code higher |

Cliff's δ is read with the usual thresholds, negligible below 0.147, small below 0.33, medium below 0.474, and large above that. Spearman ρ is read the same way in absolute value, with the sign carrying the direction. Across the eight tests, p-values are corrected with Holm, and both the raw and the corrected value are reported. McIntosh et al. (2016) use Spearman for the same reason, noting that "rank correlation is resilient to data that is not normally distributed". H1, H2, H3 and H6 rely on this approach, because `n_comments_human` has a median of 1 and a maximum of 393.

A hypothesis is supported when the direction matches, the corrected p is below 0.05 and the effect is at least small. It is partially supported when the direction coincides, but the effect is negligible. In every other case it is not supported. This rule is a choice of this exercise, written down here before any test runs, so that the verdict does not depend on the result.

H1 is decided by `lines_changed`. The ρ for `files_changed` is reported in the same block for context, without a verdict of its own and outside the Holm family. H4 follows the rule above but is reported descriptively only, as 1.4.1 says. H6 is tested twice, as ADR 005 says. H7 produces three pairwise deltas against `code`, and its verdict uses the smallest of the three, so H7 only counts as supported when all three pairs point the same way. This last rule was chosen at analysis time, on 2026-12-19, because this ADR had not fixed it in advance.

The script also writes a Spearman matrix between the seven characteristics, so the reader can see how much they overlap. The group's prior work uses a Spearman matrix for the same purpose, with an explicit cut-off. Thongtanunam et al. (2017) report that "we select |ρ| = 0.7 as our threshold for removing highly correlated variables". This exercise keeps all seven characteristics, because H1 to H7 were pre-registered in 1.4 before `changes.parquet` existed, and removing a variable after measuring the correlation would undo that commitment. The overlap is reported and treated as a limitation in RQ2.

## Alternatives rejected

- Pearson correlation and t-tests. These assume a normal distribution, which the data does not follow.
- Cutting each continuous characteristic in two at the median and comparing the halves. A change of a few hundred lines and a change of a few thousand lines would land in the same half, so most of what the number says would be lost.

## Consequences

- Every result in RQ2 traces back to one row of this table and one block of `rq2.json`. Nothing enters the report without a row and a block behind it.
- The seven characteristics overlap with each other, so the tests are not independent. The Spearman matrix shows how much they overlap, the discussion names this as a limitation, and no model is fitted to adjust for it.

## Practical and Academic references

- Cliff's delta thresholds: Romano et al. 2006, as used in the REBELS group's papers (I was not able to get this paper).
- Holm correction: Holm 1979, implemented in `statsmodels.stats.multitest`.
- Dunn post-hoc test: `scikit_posthocs.posthoc_dunn`.