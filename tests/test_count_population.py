"""Unit tests for src/count_population.py. No test touches the network."""

import json
from unittest.mock import MagicMock

import pytest

from src import count_population
from src.gerrit import GerritClient

MERGED = [{"_number": n} for n in (101, 102, 103)]
ABANDONED = [{"_number": n} for n in (201, 202)]


@pytest.fixture
def raw(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_RAW_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture
def client():
    fake = MagicMock(spec=GerritClient)
    fake.query_changes.side_effect = lambda q, **kw: iter(MERGED if "merged" in q.split()[0] else ABANDONED)
    return fake


def test_counts_are_printed_and_logged(raw, client, capsys):
    assert count_population.main([], client=client) == 0
    out = capsys.readouterr().out
    assert "merged:    3" in out and "abandoned: 2" in out and "total:     5" in out

    log = json.loads((raw / "collection_log.json").read_text(encoding="utf-8"))
    assert set(log) == {"timestamp", "queries", "total", "failed"}
    assert log["total"] == 5 and log["failed"] == []
    assert log["queries"]["merged"] == {
        "query": count_population.QUERIES["merged"], "count": 3, "first_change": 101, "last_change": 103,
    }
    assert log["queries"]["abandoned"]["first_change"] == 201
    assert log["queries"]["abandoned"]["last_change"] == 202


def test_listing_uses_no_options_and_page_size_500(raw, client):
    count_population.main([], client=client)
    for call in client.query_changes.call_args_list:
        assert call.kwargs["page_size"] == 500
        assert "options" not in call.kwargs
        assert call.kwargs["cache_dir"] is not None


def test_existing_log_is_reused_without_querying(raw, client, capsys):
    (raw / "collection_log.json").write_text('{"total": 9}', encoding="utf-8")
    count_population.main([], client=client)
    client.query_changes.assert_not_called()
    assert '"total": 9' in capsys.readouterr().out


def test_force_requeries_even_if_log_exists(raw, client):
    (raw / "collection_log.json").write_text('{"total": 9}', encoding="utf-8")
    count_population.main(["--force"], client=client)
    assert json.loads((raw / "collection_log.json").read_text())["total"] == 5


def test_dry_run_prints_queries_without_querying(raw, client, capsys):
    count_population.main(["--dry-run"], client=client)
    client.query_changes.assert_not_called()
    assert not (raw / "collection_log.json").exists()
    assert "mergedafter:2026-11-01" in capsys.readouterr().out
