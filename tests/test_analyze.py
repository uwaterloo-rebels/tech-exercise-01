"""Unit tests for src/analyze.py (RQ1) on a synthetic 20-row changes table."""

import json

import pandas as pd
import pytest

from src import analyze
from src.clean import SCHEMA

# six zeros, 1..13, one outlier: median 4.5, P90 12.1 (linear), zero share 0.30, max 200
VALUES = [0] * 6 + list(range(1, 14)) + [200]
QUALITY = {
    "rule3_comment_volume_by_rule": {
        "human": {"comments": 90, "share": 0.9},
        "service_user": {"comments": 10, "share": 0.1},
    },
    "rule4_duplicate_change_numbers": 0,
}


def synthetic_changes() -> pd.DataFrame:
    rows = []
    for i, v in enumerate(VALUES):
        rows.append({col: None for col in SCHEMA["changes"]} | {
            "change_number": 1000 + i, "owner_id": 1, "project": "p", "days_open": 1.0,
            "in_considered_subset": True, "owner_is_core": False, "n_patchsets": 1, "files_changed": 1,
            "lines_changed": 1, "change_kind": "code", "n_comments_human": v, "n_threads": 0,
            "n_reviewers": 0, "n_messages_human": 0,
            "status": "ABANDONED" if v == 0 else "MERGED",  # abandoned = the six zeros
            "created_date": pd.Timestamp("2026-11-01", tz="UTC"),
            "closed_date": pd.Timestamp("2026-11-02", tz="UTC"),
        })
    return pd.DataFrame(rows, columns=list(SCHEMA["changes"])).astype(SCHEMA["changes"])


@pytest.fixture
def result(tmp_path):
    (tmp_path / "stats").mkdir()
    synthetic_changes().to_parquet(tmp_path / "changes.parquet", index=False)
    (tmp_path / "stats" / "clean_quality.json").write_text(json.dumps(QUALITY), encoding="utf-8")
    code = analyze.main(["--rq", "1", "--in-dir", str(tmp_path), "--out-dir", str(tmp_path / "stats"),
                         "--figures-dir", str(tmp_path / "figures")])
    assert code == 0
    return tmp_path, json.loads((tmp_path / "stats" / "rq1.json").read_text(encoding="utf-8"))


def test_overall_numbers_match_hand_computation(result):
    _, s = result
    assert s["n"] == 20
    assert s["zero_share"] == 0.3
    assert s["median"] == 4.5
    assert s["p90"] == pytest.approx(12.1)
    assert s["max"] == 200
    assert s["mean"] == pytest.approx((sum(range(1, 14)) + 200) / 20)
    assert (s["hist"]["zero_count"], sum(s["hist"]["counts"])) == (6, 14)


def test_merged_and_abandoned_are_described_separately(result):
    _, s = result
    assert (s["merged"]["n"], s["merged"]["zero_share"], s["merged"]["median"]) == (14, 0.0, 7.5)
    assert (s["abandoned"]["n"], s["abandoned"]["zero_share"], s["abandoned"]["max"]) == (6, 1.0, 0)


def test_json_agrees_with_the_dataframe_it_came_from(result):
    path, s = result
    df = pd.read_parquet(path / "changes.parquet")
    assert s["n"] == len(df)
    assert s["median"] == df["n_comments_human"].median()
    assert s["zero_share"] == round((df["n_comments_human"] == 0).mean(), 4)


def test_bot_share_is_a_verbatim_copy_of_clean_quality(result):
    _, s = result
    assert s["bot_share_by_rule"] == QUALITY["rule3_comment_volume_by_rule"]


def test_both_figures_are_written_and_not_empty(result):
    path, _ = result
    for name in ("rq1_cdf.pdf", "rq1_hist_log.pdf"):
        pdf = path / "figures" / name
        assert pdf.exists() and pdf.stat().st_size > 1000
        assert pdf.read_bytes().startswith(b"%PDF")
