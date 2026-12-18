"""Unit tests for src/collect.py. No test touches the network."""

import json
from unittest.mock import MagicMock

import pytest

from src import collect
from src.gerrit import GerritClient, GerritError

CHANGES = [{"_number": n} for n in (1, 2, 3, 4, 5)]
BROKEN = 5


@pytest.fixture
def raw(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_RAW_DIR", str(tmp_path))
    log = {
        "queries": {
            "merged": {"query": "status:merged", "count": 5},
            "abandoned": {"query": "status:abandoned", "count": 0},
        },
        "total": 5,
        "failed": [],
    }
    (tmp_path / "collection_log.json").write_text(json.dumps(log), encoding="utf-8")
    return tmp_path


def write(dest, payload="{}"):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(payload, encoding="utf-8")


def make_client() -> MagicMock:
    client = MagicMock(spec=GerritClient)
    client.query_changes.side_effect = lambda q, **kw: iter(CHANGES if "merged" in q else [])

    def get_change(n, options, dest):
        if n == BROKEN:
            raise GerritError(f"https://gerrit.test/changes/{n}", 500)
        write(dest)

    client.get_change.side_effect = get_change
    client.get_comments.side_effect = lambda n, dest: write(dest)
    return client


def network_calls(client: MagicMock) -> int:
    return client.get_change.call_count + client.get_comments.call_count


def test_one_failed_change_is_logged_and_the_run_still_completes(raw):
    assert collect.main([], client=make_client()) == 0
    assert len(list((raw / "changes").glob("*.json"))) == 4
    log = json.loads((raw / "collection_log.json").read_text(encoding="utf-8"))
    assert log["collected"] == 4
    assert [f["change"] for f in log["failed"]] == [BROKEN]
    assert "last_updated" in log and log["total"] == 5


def test_rerun_with_files_on_disk_makes_no_fetch_for_completed_changes(raw):
    collect.main([], client=make_client())
    client = make_client()
    collect.main([], client=client)
    # only the failed change is retried; the 4 completed ones cost nothing
    assert client.get_change.call_count == 1
    assert client.get_comments.call_count == 0


def test_rerun_after_complete_collection_makes_zero_network_calls(raw):
    for sub in ("changes", "comments"):
        for c in CHANGES:
            write(raw / sub / f"{c['_number']}.json")
    client = make_client()
    assert collect.main([], client=client) == 0
    assert network_calls(client) == 0


def test_partially_collected_change_fetches_only_missing_resources(raw):
    write(raw / "changes" / "1.json")
    client = make_client()
    collect.main(["--limit", "1"], client=client)
    assert client.get_change.call_count == 0
    assert client.get_comments.call_count == 1


def test_detail_is_requested_with_the_options_required_by_the_adrs(raw):
    client = make_client()
    collect.main(["--limit", "1"], client=client)
    options = client.get_change.call_args.args[1]
    assert "DETAILED_ACCOUNTS" in options and "MESSAGES" in options and "ALL_REVISIONS" in options


def test_status_filter_skips_the_other_query(raw):
    client = make_client()
    collect.main(["--status", "abandoned"], client=client)
    queries = [c.args[0] for c in client.query_changes.call_args_list]
    assert queries == ["status:abandoned"]


def test_unhandled_exception_exits_with_1(raw):
    client = make_client()
    client.query_changes.side_effect = RuntimeError("boom")
    assert collect.main([], client=client) == 1


def test_change_flag_collects_only_listed_changes_without_listing(raw):
    client = make_client()
    assert collect.main(["--change", "3", "1", "3", "--limit", "99", "--status", "merged"], client=client) == 0
    client.query_changes.assert_not_called()
    assert sorted(p.stem for p in (raw / "changes").glob("*.json")) == ["1", "3"]


def test_interrupt_saves_checkpoint_and_rerun_resumes(raw):
    client = make_client()
    calls = {"n": 0}

    def interrupt_on_third(n, options, dest):
        calls["n"] += 1
        if calls["n"] == 3:
            raise KeyboardInterrupt
        write(dest)

    client.get_change.side_effect = interrupt_on_third
    with pytest.raises(KeyboardInterrupt):
        collect.main(["--limit", "4"], client=client)
    log = json.loads((raw / "collection_log.json").read_text(encoding="utf-8"))
    assert log["collected"] == 2 and log["failed"] == []

    client = make_client()
    assert collect.main(["--limit", "4"], client=client) == 0
    assert [c.args[0] for c in client.get_change.call_args_list] == [3, 4]
    assert json.loads((raw / "collection_log.json").read_text(encoding="utf-8"))["collected"] == 4
