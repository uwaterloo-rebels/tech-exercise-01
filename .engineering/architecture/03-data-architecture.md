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
- **Account.** Any identity that acts on Gerrit: a person, or an automated service such as the CI system. Automated accounts post messages and can post inline comments through service accounts. OpenDev runs Gerrit 3.13, which removed the separate robot comments resource.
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

## 3.3 File Layout

```
data/
  raw/                              # real API responses (git-ignored, shipped compressed)
    changes/<number>.json           # one file per change with its metadata and revisions
    comments/<number>.json          # inline review comments for that change
    collection_log.json             # queries, timestamps, counts, failures
  processed/                        # committed, derived from raw/
    changes.parquet                 # one row per change (§3.4)
    comments.parquet                # one row per inline comment, with its bot flag
    messages.parquet                # one row per change message
    authors.parquet                 # one row per account with its bot classification
    file_classes.parquet            # one row per file of the final revision with its class (H7 audit table)
    stats/                          # numbers behind each figure and table
  file_class_rules.yaml             # configurable path patterns that classify files as test, doc, config or translation
  discussions.json.gz               # deliverable: the discussion per report (§3.6)
```

The raw folder can be redirected to another drive through the environment variable `DATA_RAW_DIR`.

## 3.4 Data Dictionaries

Columns are derived from the Gerrit REST API response fields documented at https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html and from the hypotheses declared in 1.4. The "Source" column names the JSON path or any derivation rule. Additional columns may be added accordiing with the needs in the next phases.

### 3.4.1 `changes.parquet`
This is the main table and it is neeed to describe the changes with everything the hypotheses require about it, as how big it was, how many rounds it went through, who wrote it, how long it stayed open, and how many human comments.

Primary key: `change_number`.

| Column | Type | Source | Motivation |
|---|---|---|---|
| `change_number` | int | `_number` | pk |
| `owner_id` | int | `owner._account_id` | H4 |
| `project` | str | `project` | population description, case reading |
| `days_open` | float | `closed_date` minus `created_date` in days | H6 |
| `in_considered_subset` | bool | within the normal lifetime of a review | H6 subset (ADR 005) |
| `owner_is_core` | bool | true if owner_id cast Code-Review +2 in any change of the same project (read from the raw labels at clean time) | H4 |
| `n_patchsets` | int | `len(revisions)` | H2 |
| `files_changed` | int | distinct file paths in the final revision, excluding /COMMIT_MSG and /MERGE_LIST | H1 |
| `lines_changed` | int | sum of `lines_inserted` plus `lines_deleted` across files of the final revision | H1 |
| `change_kind` | str (code, tests_only, docs_only, config_only, translation) | precedence over file classes from `file_class_rules.yaml` applied to the final revision | H7 |
| `n_comments_human` | int | count in comments.parquet where is_bot is false | RQ1, RQ2, RQ3 |
| `n_threads` | int | count in comments.parquet where in_reply_to is null and is_bot is false | secondary metric (ADR 002) |
| `n_reviewers` | int | distinct author_id in comments.parquet where is_bot is false, minus the own change owner_id | H3 |
| `n_messages_human` | int | count in messages.parquet where is_bot is false | secondary metric (ADR 002) |
| `anomaly` | str or null | reason when a column could not be derived, null otherwise | data quality |
| `status` | str (MERGED, ABANDONED) | `status` | H5 |
| `created_date` | datetime | `created` | H6 |
| `closed_date` | datetime | `submitted` for merged, last message date for abandoned | H6 |

### 3.4.2 `comments.parquet`
Table needed once to represent the inline comments, bots included, with the flag `is_bot` if the author is a bot. Keeping the bot rows enable to understand how much was filtered out. This is also where thread structure lives, through `in_reply_to`.

Primary key: `comment_id` (Gerrit's comment id, unique across the instance).

| Column | Type | Source | Motivation |
|---|---|---|---|
| `comment_id` | str | `id` | pk |
| `change_number` | int | parent change | fk |
| `author_id` | int | `author._account_id` | ADR 003 (bot filter), H3 |
| `patch_set` | int | `patch_set` | case reading (which revision was discussed) |
| `file_path` | str | dictionary key in the comments response | case reading, H7 audit |
| `is_bot` | bool | looked up from `authors.parquet` | ADR 003 |
| `in_reply_to` | str or null | `in_reply_to` (null if root comment) | thread counting |

### 3.4.3 `messages.parquet`
Table to represent the entries in the change conversation, which would be a vote, a CI result, a recheck or a free-text remark. The date of the last message is (for now) the best guess for when an abandoned change was closed, and the count of human messages is the secondary metric addressed in the ADR 002.

Primary key: `message_id` (Gerrit's message id, unique across the instance).

| Column | Type | Source | Motivation |
|---|---|---|---|
| `message_id` | str | `id` | pk |
| `change_number` | int | parent change | fk |
| `author_id` | int or null | `author._account_id` (null for system messages) | ADR 003 |
| `is_bot` | bool | looked up from `authors.parquet` | ADR 003 |
| `message_date` | datetime | `date` | `closed_date` for abandoned changes, chronological ordering |

### 3.4.4 `authors.parquet`
One row per account captured in the dataset, with the verdict `is_bot` and the rule used at `bot_rule` as "service_user", "name_pattern", "email_domain" or "manual" (null for human).  This is the table a reader checks when they want to know the reason why a given account was excluded.

Primary key: `account_id`.

| Column | Type | Source | Motivation |
|---|---|---|---|
| `account_id` | int | `_account_id` | pk, join to comments and messages |
| `name` | str | `display_name` or `name` (fallback)  | case reading |
| `is_bot` | bool | classified by ADR 003 rules in order | dependent variable filter |
| `bot_rule` | str or null | which rule matched | ADR 003 audit, RQ1 share by rule |

### 3.4.5 `file_classes.parquet`
One row per file touched in the final patch set, with the class the rules gave it (code, test, doc, config or translation). It exists so that the `change_kind` of every change can be traced back to its files and the rule that fired, and so that the manual check on 30 changes has something concrete to compare against.

Primary key: (`change_number`, `file_path`). Gerrit lists each path once per revision, so the pair is unique without a synthetic id.

| Column | Type | Source | Motivation |
|---|---|---|---|
| `change_number` | int | parent change | pk (part), fk to changes |
| `file_path` | str | dictionary key in `revisions[final].files`, excluding pseudo-files | pk (part), H7 |
| `file_class` | str (code, test, doc, config, translation) | first matching rule from `file_class_rules.yaml` | H7, change_kind derivation |
| `matched_rule` | str or null | the pattern that matched, or null for the default (code) | H7 validation on 30 changes |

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
