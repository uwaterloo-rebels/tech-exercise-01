# ADR 002: A "code review comment" is a human inline comment on a revision. Change messages are secondary context

- **Status:** Accepted
- **Date:** 2026-12-17
- **Author:** César Costa
- **Internal Reference:** BR-02 (§1.1.3), §3.1, §3.4

## Context
Gerrit has two comment-like artifacts. Inline comments are attached to a file and line of a patch set and may form reply threads. Change messages are entries in the change's conversation: vote summaries, CI results, rechecks and free-text remarks. The exercise says "code review comments" without choosing between them.

## Decision
- The dependent variable `n_comments_human` is the number of inline comments whose author is not an automated account (ADR 003), across all patch sets, replies included.
- Two secondary metrics are reported beside it, `n_threads` (top-level inline comments) and `n_messages_human` (change messages by humans), so that a reader can see how the picture changes with the definition.
- The delivered `discussions.json.gz` contains both inline comments and messages, so the evaluators can recompute with any definition.

## Alternatives rejected
- Messages and inline comments as one count. It mixes CI noise and vote summaries with review content.
- Top-level threads only. It undercounts long back-and-forth discussions, which are the phenomenon under study.

## Consequences
- Positive: the metric measures what reviewers wrote about the code, and the definition is explicit and recomputable.
- Negative: review remarks that some reviewers write as a change message rather than inline are counted only in the secondary metric. The report says so.

## Practical references
- Gerrit inline comments endpoint (`/changes/{id}/comments`, fields `path`, `line`, `patch_set`, `in_reply_to`, `unresolved`): https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#list-change-comments
- Gerrit change messages (the `messages` array in ChangeInfo, fields `author`, `date`, `message`, `_revision_number`): https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#change-info