## Context

I opened the eight PDFs. rq2_h6_days.pdf is correct. rq2_corr.pdf has the right values, but the title overlaps the color bar. The other six figures (rq2_h1_size, rq2_h2_patchsets, rq2_h3_reviewers, rq2_h4_core, rq2_h5_status, rq2_h7_kind) show only the title and one line of text. They have no axes and no data.

It looks like the data was drawn in one place and an empty figure was saved. I do not know the exact cause in the code. Find the cause and fix the six single panel figures, so each one draws and saves the same figure. Fix the layout of rq2_corr.pdf so the title does not touch the color bar. Then regenerate the eight PDFs.

This task is only about the figures. Follow the instructions below.

- Do not change the statistics. After the rerun, `rq2.json` and `rq2_summary.json` must be identical to the current ones.
- Change only the figures module and its tests. Git status at the end must show only them and the eight PDFs.
- Add to the figure tests that every figure, before saving, has at least one axes, that `ax.has_data()` is true, and that the two axis labels are not empty. The current test only checks that the file exists and is not empty, and that was not enough to find this problem.
- Each figure already shows one line of text with the numbers (the correlation or the effect size, the p and the n). Keep that line as it is.
- Make all text in the eight figures 2 points smaller than it is now: the titles, the values on the axes, the axis titles, the line of numbers and any other text or note. Change only the size, not the text itself.
- Run `pytest -q`. All tests must pass.

## What to deliver

- the code changes
- the output of `pytest -q`
- confirmation that `rq2.json` and `rq2_summary.json` did not change
