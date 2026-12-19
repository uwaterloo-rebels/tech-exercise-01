# ADR 008: Which changes are read in full for RQ3

- **Status:** Approved
- **Date:** 2026-12-19
- **Author:** César Costa
- **Internal Reference:** 1.2.3, 1.5, ADR 007

## Context

The main question of the exercise is why some changes receive many code review comments, and step 4 of the exercise asks to evaluate the hypotheses by analyzing a few specific cases. RQ2 shows which characteristics go together with more comments. RQ3 reads the discussion of a few changes to see the situations behind those numbers and to check each hypothesis against what happened in each case. Six changes fit in the time available. Five of them are changes with many comments, chosen so that different reasons can appear, and one is a contrast case. The rule for choosing them is fixed here, before any candidate is seen.

## Decision

Six changes, chosen by `sample_cases.py` from `changes.parquet`, in three groups, with no random step.

**Group 1, the most discussed, three changes.** The three changes with the highest `n_comments_human`. They answer the question directly.

**Group 2, many comments where the numbers did not predict them, two changes.** One is the change with the fewest `lines_changed` among those above the 95th percentile of `n_comments_human`, a small change with many comments. The other is the change with the highest `n_comments_human` among those with at most two patch sets, a change discussed in detail without rounds of rework. The first separates discussion from size (H1), the second separates discussion from iteration (H2).

**Group 3, the contrast, one change.** The change with the most `lines_changed` among those with at most one human comment, a large change that passed almost in silence. It shows what is missing when the comments do not arrive.

When two changes tie, the one with the lower `change_number` is chosen.

The groups are filled in order, 1, 2 and 3, and a change already chosen is not chosen again. When the candidate of a group is already in an earlier group, the next candidate by the same rule is taken, so the script always returns six different changes.

The script writes `report/cases/selected.json` before it writes anything else, so the list exists before any case file is generated. The file has one entry per change, with the change number, the group, the value that placed the change in that group, and the hypothesis the group targets.

For each change the script writes one markdown file under `report/cases/`. The file starts with the metrics of the change from `changes.parquet`, then an empty coding block, then the full discussion in date order, with the `author_id` of each author, the patch set of each event and a flag saying whether the account is a bot.

The coding block is filled by hand after reading the discussion. It records the dominant mechanism of the discussion, one of design disagreement, small fixes across patch sets, failing tests and rework, newcomer learning the conventions, coordination between teams, or other. Below the mechanism it has one line per hypothesis, H1 to H7, with two fields, what the case shows about that characteristic and whether the case agrees with the hypothesis (yes, no, or not informative). Every case is read against all seven hypotheses, because the metrics block at the top of the file gives the value of every characteristic for that change.

The groups also target hypotheses on purpose. Group 1 lets all seven be checked at the extreme of the distribution. In group 2, the small change with many comments checks H1 where it fails, and the change discussed without rework checks H2 where it fails. Group 3 checks H1 by contrast. H3 to H7 are evaluated only through the values the six cases happen to have, and no case is chosen for them.

## Alternatives rejected

- A change at the median, chosen at random. The median is one comment, and a change with one comment has nothing to read. The place was given to a second case with many comments.
- Random selection from the whole population. Most of the changes have zero or one comment, so a random pick would return changes with nothing to read.
- Ten changes in four groups. There is not enough time in the exercise, and six cases read with care are enough for the "few specific cases" the exercise asks for.

## Consequences

- The selection can be reproduced by running the script again, and the rule was fixed before the candidates were seen.
- Six changes cannot support a broad conclusion. A larger reading is left as future work.
- A single contrast case is not enough to explain why some changes receive few comments. That question is outside the scope of this exercise and is also left as future work.

## Practical references

- Purposeful sampling strategies, extreme case sampling included. Palinkas, L. A., Horwitz, S. M., Green, C. A., Wisdom, J. P., Duan, N., Hoagwood, K. (2015). Purposeful sampling for qualitative data collection and analysis in mixed method implementation research. Administration and Policy in Mental Health and Mental Health Services Research 42(5), 533 to 544. https://pmc.ncbi.nlm.nih.gov/articles/PMC4012002/
