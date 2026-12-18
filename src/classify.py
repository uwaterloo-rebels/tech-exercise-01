"""Bot and file classification driven only by the YAML rule files (ADR 003, H7).

No pattern lives in Python: every rule comes from data/bot_rules.yaml or
data/file_class_rules.yaml, so the author can audit and change them without code.
"""

import re
from pathlib import Path
from typing import Any

import yaml

BOT_KEYS = ("name_patterns", "email_domains", "manual_accounts")
FILE_KEYS = ("ignore", "translation", "test", "doc", "config")
FILE_ORDER = FILE_KEYS  # first match wins, in this order (H7)
KIND_PRECEDENCE = (("code", "code"), ("test", "tests_only"), ("doc", "docs_only"),
                   ("config", "config_only"), ("translation", "translation"))


class RuleFileError(ValueError):
    """Raised when a rule file is missing a required key."""


def load_rules(path: Path, required: tuple[str, ...]) -> dict[str, list[Any]]:
    """Load a YAML rule file and fail loudly if any expected key is absent.

    A silently missing key would classify everything as human or as code, so it stops the run.
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    missing = [k for k in required if k not in data]
    if missing:
        raise RuleFileError(f"{path}: missing required key(s) {missing}")
    return {k: list(data[k] or []) for k in required}


def bot_rule(account: dict[str, Any], rules: dict[str, list[Any]]) -> str | None:
    """Return the first ADR 003 rule that marks the account as automated, or None if human."""
    if "SERVICE_USER" in account.get("tags", []):
        return "service_user"
    names = [account.get("name") or "", account.get("display_name") or ""]
    if any(re.search(p, n, re.IGNORECASE) for p in rules["name_patterns"] for n in names if n):
        return "name_pattern"
    domain = (account.get("email") or "").rpartition("@")[2].lower()
    if domain and domain in {d.lower() for d in rules["email_domains"]}:
        return "email_domain"
    if account.get("_account_id") in set(rules["manual_accounts"]):
        return "manual"
    return None


def file_class(path: str, rules: dict[str, list[Any]]) -> tuple[str, str | None]:
    """Classify one path: (class, matched pattern). 'ignore' marks pseudo-files; default is code."""
    for cls in FILE_ORDER:
        for pattern in rules[cls]:
            if re.search(pattern, path):
                return cls, pattern
    return "code", None


def change_kind(classes: list[str]) -> str | None:
    """Reduce file classes to the change's kind by precedence; None when no real file exists."""
    present = set(classes)
    for cls, kind in KIND_PRECEDENCE:
        if cls in present:
            return kind
    return None
