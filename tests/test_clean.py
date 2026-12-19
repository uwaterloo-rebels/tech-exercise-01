"""Unit tests for src/clean.py and src/classify.py, on real raw fixtures (e-mails redacted)."""

import gzip
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from src import clean
from src.classify import BOT_KEYS, FILE_KEYS, RuleFileError, load_rules
from src.gerrit import strip_xssi

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "data"
RAW = Path(__file__).parent / "fixtures" / "clean"

TYPICAL, ZERO, ABANDONED, PATCHSET_ONLY, MIXED = 1013406, 937731, 306078, 968011, 1012843
CORE_OWNER_CHANGE, CORE_VOTE_CHANGE, CORE_ACCOUNT = 791487, 1013569, 7847


def raw_json(kind: str, n: int):
    return json.loads(strip_xssi((RAW / kind / f"{n}.json").read_text(encoding="utf-8")))


@pytest.fixture(scope="module")
def out(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("processed")
    clean.main(["--raw-dir", str(RAW), "--out-dir", str(d), "--discussion-out", str(d / "discussions.json.gz"),
                "--rules-dir", str(RULES)])
    return d


def table(out: Path, name: str) -> pd.DataFrame:
    return pd.read_parquet(out / f"{name}.parquet")


def change(out: Path, n: int) -> pd.Series:
    df = table(out, "changes")
    return df[df.change_number == n].iloc[0]


def test_yaml_keys_required():
    for path, keys in ((RULES / "bot_rules.yaml", BOT_KEYS), (RULES / "file_class_rules.yaml", FILE_KEYS)):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        missing = [k for k in keys if k not in data]
        assert not missing, f"{path.name} is missing required key(s): {missing}"


def test_missing_yaml_key_stops_the_run(tmp_path):
    bad = tmp_path / "bot_rules.yaml"
    bad.write_text("name_patterns: []\n", encoding="utf-8")
    with pytest.raises(RuleFileError, match="email_domains"):
        load_rules(bad, BOT_KEYS)


def test_typical_change(out):
    authors = table(out, "authors").set_index("account_id")
    comments = raw_json("comments", TYPICAL)
    raw_comments = [c for cs in comments.values() for c in cs]
    human = [c for c in raw_comments if not authors.loc[c["author"]["_account_id"], "is_bot"]]
    msgs = raw_json("changes", TYPICAL)["messages"]
    bot_msgs = [m for m in msgs if authors.loc[m["author"]["_account_id"], "is_bot"]]

    assert bot_msgs, "fixture must contain at least one bot message"
    assert all(authors.loc[m["author"]["_account_id"], "bot_rule"] for m in bot_msgs)
    cm, ms = table(out, "comments"), table(out, "messages")
    assert (cm.change_number == TYPICAL).sum() == len(raw_comments)
    assert (ms.change_number == TYPICAL).sum() == len(msgs)
    assert ms[ms.change_number == TYPICAL].is_bot.sum() == len(bot_msgs)
    row = change(out, TYPICAL)
    assert row.n_comments_human == len(human) > 0
    assert row.n_messages_human == len(msgs) - len(bot_msgs)


def test_zero_comments_change(out):
    assert raw_json("comments", ZERO) == {}
    row = change(out, ZERO)
    assert (row.n_comments_human, row.n_threads, row.n_reviewers) == (0, 0, 0)
    assert (table(out, "comments").change_number == ZERO).sum() == 0


def test_abandoned_closed_date(out):
    raw = raw_json("changes", ABANDONED)
    row = change(out, ABANDONED)
    assert row.status == "ABANDONED"
    assert row.closed_date == pd.Timestamp(raw["messages"][-1]["date"], tz="UTC")
    assert row.days_open >= 0


def test_patchset_level_counted(out):
    comments = raw_json("comments", PATCHSET_ONLY)
    assert set(comments) == {"/PATCHSET_LEVEL"}
    row = change(out, PATCHSET_ONLY)
    assert row.n_comments_human == len(comments["/PATCHSET_LEVEL"]) > 0
    fc = table(out, "file_classes")
    assert "/PATCHSET_LEVEL" not in set(fc.file_path)
    assert row.change_kind == "docs_only"  # derived from the real files of the final revision


def test_h7_precedence(out):
    fc = table(out, "file_classes")
    assert {"code", "test", "doc"} <= set(fc[fc.change_number == MIXED].file_class)
    assert change(out, MIXED).change_kind == "code"


def test_owner_is_core_from_votes(out):
    votes = raw_json("changes", CORE_VOTE_CHANGE)["labels"]["Code-Review"]["all"]
    assert any(v["_account_id"] == CORE_ACCOUNT and v.get("value") == 2 for v in votes)
    row = change(out, CORE_OWNER_CHANGE)
    assert row.owner_id == CORE_ACCOUNT and bool(row.owner_is_core)


def test_columns_match_the_data_dictionary(out):
    for name, cols in clean.SCHEMA.items():
        assert list(table(out, name).columns) == list(cols)


def test_discussion_file_has_no_names_or_emails(out):
    data = json.loads(gzip.decompress((out / "discussions.json.gz").read_bytes()))
    assert [d["change_number"] for d in data] == sorted(d["change_number"] for d in data)
    for d in data:
        for e in d["events"]:
            assert "name" not in e and "email" not in e and "author" not in e
            assert {"author_id", "is_bot"} <= set(e)
        assert [e["date"] for e in d["events"]] == sorted(e["date"] for e in d["events"])


def test_same_input_gives_byte_identical_outputs(out, tmp_path):
    clean.main(["--raw-dir", str(RAW), "--out-dir", str(tmp_path), "--discussion-out",
                str(tmp_path / "discussions.json.gz"), "--rules-dir", str(RULES)])
    for f in [*(f"{n}.parquet" for n in clean.SCHEMA), "discussions.json.gz", "stats/clean_quality.json"]:
        assert hashlib.sha256((out / f).read_bytes()).digest() == hashlib.sha256((tmp_path / f).read_bytes()).digest(), f


def test_in_considered_subset_boundary():
    rows = [{"days_open": 100.0}, {"days_open": 3000.0}]
    flags = [clean.in_considered_subset(r["days_open"]) for r in rows]
    assert flags == [True, False]
    assert clean.in_considered_subset(float(clean.SUBSET_MAX_DAYS)) is True  # the limit itself is included
    assert clean.in_considered_subset(None) is False


def test_authors_name_prefers_display_name():
    """Third-party CI accounts carry a person in name and the CI label in display_name.
    The audit table must show the label, so display_name wins when both exist."""
    acc = {"_account_id": 999, "name": "Jane Doe", "display_name": "ACME CI"}
    fake_change = {"_number": 1, "owner": acc, "revisions": {}, "messages": [], "labels": {}}
    bot_rules = {"name_patterns": [], "email_domains": [], "manual_accounts": []}
    authors = clean.classify_accounts([(fake_change, None)], bot_rules).set_index("account_id")
    assert authors.loc[999, "name"] == "ACME CI"