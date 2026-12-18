"""Unit tests for src/gerrit.py. No test touches the network."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests

from src import gerrit
from src.gerrit import GerritClient, strip_xssi

FIXTURES = Path(__file__).parent / "fixtures"


def fake_response(status: int, fixture: str | None = None, text: str = "", headers: dict | None = None) -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status
    resp.content = (FIXTURES / fixture).read_bytes() if fixture else text.encode("utf-8")
    resp.headers = headers or {}
    return resp


@pytest.fixture
def client() -> GerritClient:
    return GerritClient(base_url="https://gerrit.test", delay=0)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(gerrit.time, "sleep", lambda s: None)


def test_xssi_prefix_is_removed_before_decoding(client):
    body = (FIXTURES / "change_123.txt").read_text(encoding="utf-8")
    assert not strip_xssi(body).startswith(")]}'")
    with patch.object(requests.Session, "get", return_value=fake_response(200, "change_123.txt")):
        assert client.get_change(123)["_number"] == 123


def test_raw_body_is_saved_unchanged(client, tmp_path):
    dest = tmp_path / "changes" / "123.json"
    with patch.object(requests.Session, "get", return_value=fake_response(200, "change_123.txt")):
        client.get_json("/changes/123", dest=dest)
    assert dest.read_bytes() == (FIXTURES / "change_123.txt").read_bytes()
    assert not list(dest.parent.glob("*.tmp"))


def test_cache_hit_avoids_http_call(client):
    with patch.object(requests.Session, "get") as get:
        data = client.get_json("/changes/456", dest=FIXTURES / "cached_change_456.json")
    get.assert_not_called()
    assert data["_number"] == 456


def test_pagination_stops_on_page_without_more_changes(client):
    pages = [fake_response(200, "query_page1.txt"), fake_response(200, "query_page2.txt")]
    with patch.object(requests.Session, "get", side_effect=pages) as get:
        numbers = [c["_number"] for c in client.query_changes("project:openstack/nova", page_size=2)]
    assert numbers == [1, 2, 3]
    assert get.call_count == 2
    assert ("S", 2) in get.call_args_list[1].kwargs["params"]


def test_503_then_200_succeeds_after_one_retry(client):
    responses = [fake_response(503, text="<html>busy</html>"), fake_response(200, "change_123.txt")]
    with patch.object(requests.Session, "get", side_effect=responses) as get:
        assert client.get_change(123)["_number"] == 123
    assert get.call_count == 2


def test_html_page_under_load_is_retried(client):
    responses = [fake_response(200, text="<html>overloaded</html>"), fake_response(200, "change_123.txt")]
    with patch.object(requests.Session, "get", side_effect=responses) as get:
        assert client.get_change(123)["_number"] == 123
    assert get.call_count == 2


def test_retry_after_header_sets_the_wait(client, monkeypatch):
    waits: list[float] = []
    monkeypatch.setattr(gerrit.time, "sleep", waits.append)
    responses = [fake_response(429, headers={"Retry-After": "7"}), fake_response(200, "change_123.txt")]
    with patch.object(requests.Session, "get", side_effect=responses):
        client.get_change(123)
    assert 7.0 in waits


def test_not_found_fails_without_retry(client):
    with patch.object(requests.Session, "get", return_value=fake_response(404, text="Not found")) as get, \
            pytest.raises(gerrit.GerritError):
        client.get_change(999)
    assert get.call_count == 1


def test_non_ascii_body_is_decoded_as_utf8(client, tmp_path):
    body = ")]}'\n{\"subject\": \"Corrige configuração\"}\n".encode()
    resp = fake_response(200)
    resp.content = body
    dest = tmp_path / "c.json"
    with patch.object(requests.Session, "get", return_value=resp):
        assert client.get_json("/changes/1", dest=dest)["subject"] == "Corrige configuração"
    assert dest.read_bytes() == body


def test_persistent_failure_raises_gerrit_error(client):
    resp = fake_response(503, text="busy")
    with patch.object(requests.Session, "get", return_value=resp), pytest.raises(gerrit.GerritError) as err:
        client.get_change(123)
    assert err.value.status == 503


def test_raw_dir_honours_environment(monkeypatch):
    monkeypatch.setenv("DATA_RAW_DIR", "D:/elsewhere")
    assert gerrit.raw_dir() == Path("D:/elsewhere")
    monkeypatch.delenv("DATA_RAW_DIR")
    assert gerrit.raw_dir() == Path("data/raw")
