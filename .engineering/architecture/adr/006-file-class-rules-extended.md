# ADR 006: File-class rules extended after the first clean run

- **Status:** Proposed
- **Date:** 2026-12-18
- **Author:** César Costa
- **Internal Reference:** 3.4.5, 3.5 rule 6, 1.4 H7

## Context

When `clean.py` ran for the first time on the full dataset, looking at the distribution of `change_kind` some few things did not fit. The release notes under `releasenotes/notes/` were coming out as `code`. So were dependency manifests like `requirements.txt` and `pyproject.toml`, and CI config files like `.zuul.yaml` and `tox.ini`. None of these are real code in the sense H7 is asking about as they do not alter behavior, and they are not what reviewers examine when looking for logic.

The first version of `file_class_rules.yaml` was written before the clean data was in hand. However,  it was also written from a small set of path patterns and missed these common OpenStack conventions.

## Decision

Extend `file_class_rules.yaml` with:

- in `doc`
  - `^releasenotes/`
  - `^api-ref/`
  - `^api-guide/`
  - `\.md$`
  - `(^|/)README[^/]*$`
- in `config`
  - `^pyproject\.toml$`
  - `requirements.*\.txt$`
  - `^bindep\.txt$`
  - `^\.zuul\.yaml$`
  - `^zuul\.d/`
  - `^\.gitreview$`
  - `^\.pre-commit-config\.yaml$`
  - `^playbooks/`
  - `^roles/`
- in `test`
  - `(^|/)test_[^/]+\.py$`
  - `(^|/)functional/`
  - `(^|/)unit/`
- in `ignore`
  - `^/PATCHSET_LEVEL$`

The new patterns come from public and verificable conventions. Python packaging has PEP 621 for `pyproject.toml` and the OpenStack contributor docs for dependency pinning. Release notes and Zuul config come from the OpenStack and Zuul documentation. The test patterns are common pytest layouts found in almost every Python project on OpenDev. The README and markdown patterns cover documentation written next to the code. `.gitreview`, `.pre-commit-config.yaml`, `playbooks/` and `roles/` are standard tooling in the OpenInfra ecosystem.

`/PATCHSET_LEVEL` goes in `ignore` for the same reason `/COMMIT_MSG` and `/MERGE_LIST` do. This is a Gerrit pseudo-file that appears alongside actual files in certain comment responses and does not constitute code to be reviewed. The existing test that checks `change_kind` comes from real files already covers it.

All of these enhancements were chosen from these public conventions, keeping the ordering of observe the gap, close it, then test.

## Alternatives rejected

- Leave the rules as they were and let the 30-change manual check (quality rule 6) surface each case. It would work, but it would waste manual verifications on incorrect classifications that could already be identified as systematic.

## Consequences

- Positive: The H7 will be tested against a classifier that follows the conventions of the projects within the population. The 30-change manual check becomes a check on the residual, not on the obvious ones.
- Negative: not yet addressed.

## Practical references

Each pattern points to its source, as it follows:
- `^releasenotes/`, reno: https://docs.openstack.org/reno/latest/user/usage.html
- `^api-ref/`, `^api-guide/`, openstackdocstheme: https://docs.openstack.org/openstackdocstheme/latest/
- `\.md$`, `(^|/)README[^/]*$`, standard markdown and README conventions.
- `^pyproject\.toml$`, PEP 621: https://peps.python.org/pep-0621/
- `requirements.*\.txt$`, OpenStack dependency management: https://docs.openstack.org/project-team-guide/dependency-management.html
- `^bindep\.txt$`, bindep: https://docs.opendev.org/opendev/bindep/latest/
- `^\.zuul\.yaml$`, `^zuul\.d/`, Zuul project config: https://zuul-ci.org/docs/zuul/latest/config/project.html
- `^\.gitreview$`, git-review: https://docs.opendev.org/opendev/git-review/latest/
- `^\.pre-commit-config\.yaml$`, pre-commit: https://pre-commit.com/
- `^playbooks/`, `^roles/`, Ansible layout: https://docs.ansible.com/ansible/latest/user_guide/playbooks_intro.html
- `(^|/)test_[^/]+\.py$`, `(^|/)functional/`, `(^|/)unit/`, pytest conventions: https://docs.pytest.org/en/stable/explanation/goodpractices.html
- `^/PATCHSET_LEVEL$`, Gerrit pseudo-file, same role as `/COMMIT_MSG` and `/MERGE_LIST`: https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#comment-info
