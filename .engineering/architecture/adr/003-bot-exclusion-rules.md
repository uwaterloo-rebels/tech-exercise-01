# ADR 003: Automated accounts are quantified and excluded from the dependent variable

- **Status:** Accepted
- **Date:** 2026-12-17
- **Author:** César Costa
- **Internal Reference:** BR-02, §3.4 (`authors.parquet`), RQ1

## Context
OpenDev review threads carry automated content: CI results from Zuul, recheck bots, release and translation bots. Counting them would measure CI activity, not review discussion. OpenDev runs Gerrit 3.13, which removed robot comments as a separate resource (the `/robotcomments` endpoint returns 404 "robot comments unsupported", verified on 2026-12-17). Automated tools now post through service accounts as ordinary inline comments or messages, or through the Checks API, which produces no comments. Bot exclusion therefore rests on account classification alone.

## Decision
An account is classified as automated when any rule matches, in this order, and the matching rule is recorded per account in `authors.parquet`:
1. The account carries Gerrit's own service-user tag.
2. The display name or e-mail domain matches a pattern kept in a configuration file in the repository (`data/bot_rules.yaml`).
3. The account is in a manual list in the same file, for accounts found during case reading.

RQ1 reports the share of raw comment volume removed by each rule.

The patterns in `data/bot_rules.yaml` started small and can grow anytime. As more bots are found by reading cases or by looking at `authors.parquet`, new names or e-mail domains go into the file and the classification is rerun. The rule itself does not change, only the list it reads from.

The first run on the full data showed that third-party CI accounts carry a person's name in name and the CI label in display_name, and only the naming patterns gave them away. For the same reason authors.name now shows display_name first. Thus, the audit table is structured in the same way as the classifier.

## Alternatives rejected
- No exclusion. It inflates counts on CI-heavy projects and turns "comment count" into a proxy for recheck count.
- Name patterns only. They miss service users without "bot" in the name, hence the layered rules.

## Consequences
- Positive: the dependent variable measures human review effort, and the exclusion is auditable per account.
- Negative: a human account with a bot-like name could be excluded. The manual list and the reported share mitigate it.

## Practical references
- Gerrit 3.13 release notes (removal of robot comments): https://www.gerritcodereview.com/3.13.html
- Gerrit account `tags` field (includes `SERVICE_USER` for service accounts): https://gerrit-review.googlesource.com/Documentation/rest-api-accounts.html#account-info
- Gerrit `DETAILED_ACCOUNTS` query option (returns account details including tags in the change response): https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#additional-fields
