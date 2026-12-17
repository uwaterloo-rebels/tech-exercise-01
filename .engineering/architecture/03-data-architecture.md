# 3. Data Architecture

## 3.1 Data Context

The data comes from OpenDev, a Gerrit instance. The concepts below are the ones of Gerrit's own review model that the study needs. They are stated as Gerrit defines them, before any decision of this study becomes applied to.

- **Change.** The unit of code review in Gerrit. One change proposes one commit to one branch of one project and carries the whole review around it. It is interpreted as what the exercise calls a "report".
- **Patch set (revision).** Each time the author uploads a new version of the commit, Gerrit stores it as a new patch set of the same change. A change can have one or more patch sets, and the last one is the version that gets merged or abandoned.
- **Status lifecycle.** A change is open while under review and ends as merged (accepted into the branch) or abandoned (closed without merging). Gerrit records the merge date but has no equivalent field for the abandon date.
- **Inline comment.** A note a reviewer attaches to a specific file and line of a specific patch set. Replies form a thread, and each comment can be marked resolved or unresolved. This is the comment Gerrit's interface shows in the diff view.
- **Change message.** An entry in the change's conversation that is not tied to a line of code: the text that accompanies a vote, a CI result, a "recheck" request or a general remark. Gerrit stores inline comments and change messages separately and exposes them through different endpoints.
- **Label and vote.** Reviewers express their verdict through labels such as Code-Review (-2 to +2) and Verified (-1 to +1). Each vote is recorded as a change message. The +2 vote is restricted to the project's core reviewers, so casting it reveals that role.
- **Files of a patch set.** Each patch set lists the files it touches, with their status (added, modified, deleted, renamed) and the lines inserted and deleted. Two pseudo-files, the commit message and the merge list, appear in that list and are not source files.
- **Account.** Any identity that acts on Gerrit: a person, or an automated service such as the CI system. Automated accounts post messages and can post inline comments, which Gerrit may store as robot comments.
- **Project and branch.** A project is a Git repository hosted on the instance, and a change targets one of its branches.

## 3.2 Entities

The entities below are the study's view over the Gerrit concepts. Each one is kept because the Gerrit model requires it or because a research hypothesis cannot be tested without it.

- **CHANGE** A code review report with its project, branch, final status, author, creation and closing dates. It is the unit of analysis of all three research questions.
- **REVISION** One patch set, when it was uploaded, who uploaded it, which files it touched and how many lines changed. Needed because the number of patch sets (H2), the size of the change (H1) and the kind of files changed (H7) are properties of revisions, not of the change itself.
- **COMMENT** An inline note attached to a file and line of a patch set, with its author, thread position and resolution state. It is the variable the exercise asks about, and the object read in the case analysis of RQ3.
- **MESSAGE** A change-level entry in the conversation with a vote, a CI verdict or free text. Needed to deliver the full discussion per report, to estimate the closing date of abandoned changes, and to show that the choice of inline comments as the unit of count is deliberate.
- **ACCOUNT** A person or automated agent that owns changes, writes comments or posts messages. Needed to separate human from automated activity before counting, and to count distinct reviewers (H3) and to tell whether the author is a core reviewer (H4).
- **PROJECT.** The repository the change belongs to. Needed to describe the population and to control for project when reading cases.

A change has many revisions, messages and comments. A comment belongs to one revision. An account owns changes and authors comments and messages.

## 3.3 File layout

```
data/
  raw/                              # real API responses (git-ignored, shipped compressed)
    changes/<number>.json           # one file per change with its metadata and revisions
    comments/<number>.json          # inline review comments for that change
    robotcomments/<number>.json     # automated review comments for that change
    collection_log.json             # queries, timestamps, counts, failures
  processed/                        # committed, derived from raw/
    changes.parquet                 # one row per change (§3.4)
    comments.parquet                # one row per human inline comment
    messages.parquet                # one row per change message
    authors.parquet                 # one row per account with its bot classification
    file_classes.parquet            # one row per file of the final revision with its class (H7 audit table)
    stats/                          # numbers behind each figure and table
  file_class_rules.yaml             # configurable path patterns that classify files as test, doc, config or translation
  discussions.json.gz               # deliverable: the discussion per report (§3.6)
```

The raw folder can be redirected to another drive through the environment variable `DATA_RAW_DIR`.

## 3.4 Data dictionary of `changes.parquet`

WIP, mut be extracted from the entities and columns derived from the Gerrit REST API documentation (https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html) and from the hypotheses declared.

## 3.5 Data quality rules

Enforced in `clean.py`. Each violation is counted and reported in the report's data section.

1. Every change in `changes.parquet` has its comments file, or is listed as failed in `collection_log.json`.
2. `n_patchsets ≥ 1`, `lines_changed ≥ 0`, `days_open ≥ 0`.
3. The share of comment volume attributed to automated accounts is reported, by classification rule.
4. Change numbers are unique.
5. For abandoned changes, the share whose last update is not the abandon event is measured (Gerrit has no operator for the abandon date).
6. `change_kind` is validated by hand on a random sample of 30 changes, classified without seeing the automatic result. The agreement is reported.

## 3.6 Delivered discussion file (`discussions.json.gz`)

One JSON object per change, with the change's identification, its messages and its inline comments in chronological order. Each message and comment carries the author's account id and bot flag. Names and e-mail addresses are not included (they remain in the raw files, as published by Gerrit).
