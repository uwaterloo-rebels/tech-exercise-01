"""Unit tests for src/analyze_rq2.py (RQ2, ADR 007) on a synthetic 30-row changes table."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from src import analyze, analyze_rq2
from src import analyze_rq2_figures as figs
from src.clean import SCHEMA

N = 30
DV_VALUES = list(range(N))  # n_comments_human = 0..29
# a fixed permutation with a small positive rho (0.0821) against 0..29: direction right, effect negligible
WEAK = [21, 0, 10, 24, 1, 17, 16, 13, 19, 20, 29, 25, 4, 22, 2, 12, 11, 6, 3, 14,
        27, 5, 18, 7, 9, 26, 23, 15, 28, 8]
KINDS = ["code", "config_only", "tests_only", "docs_only", "translation"]
FIGURES = ("rq2_h1_size.pdf", "rq2_h2_patchsets.pdf", "rq2_h3_reviewers.pdf", "rq2_h4_core.pdf",
           "rq2_h5_status.pdf", "rq2_h6_days.pdf", "rq2_h7_kind.pdf", "rq2_corr.pdf")


def synthetic_changes() -> pd.DataFrame:
    rows = []
    for i, v in enumerate(DV_VALUES):
        rows.append({col: None for col in SCHEMA["changes"]} | {
            "change_number": 1000 + i, "owner_id": i, "project": "p", "n_threads": 0, "n_messages_human": 0,
            "n_comments_human": v,
            "lines_changed": v,              # H1: grows with the DV, rho = 1 -> supported
            "files_changed": 1 + v // 3,
            "n_patchsets": N - v,            # H2: opposite direction -> not supported
            "n_reviewers": WEAK[i],          # H3: right direction, negligible -> partially supported
            "owner_is_core": v < 15,         # H4: every non-core value above every core value
            "status": "MERGED" if v >= 10 else "ABANDONED",
            "days_open": float(v), "in_considered_subset": i < 25,
            "change_kind": KINDS[i % 5],
            "created_date": pd.Timestamp("2026-11-01", tz="UTC"),
            "closed_date": pd.Timestamp("2026-11-02", tz="UTC"),
        })
    return pd.DataFrame(rows, columns=list(SCHEMA["changes"])).astype(SCHEMA["changes"])


@pytest.fixture
def result(tmp_path):
    synthetic_changes().to_parquet(tmp_path / "changes.parquet", index=False)
    code = analyze.main(["--rq", "2", "--in-dir", str(tmp_path), "--out-dir", str(tmp_path / "stats"),
                         "--figures-dir", str(tmp_path / "figures")])
    assert code == 0
    read = lambda name: json.loads((tmp_path / "stats" / name).read_text(encoding="utf-8"))  # noqa: E731
    return tmp_path, read("rq2.json"), read("rq2_summary.json")


def test_size_growing_with_comments_gives_rho_of_one(result):
    _, s, _ = result
    assert s["h1"]["lines_changed"]["effect"] == 1.0
    assert s["h1"]["lines_changed"]["effect_label"] == "large"
    assert s["corr_matrix"]["lines_changed"]["days_open"] == 1.0


def test_fully_separated_groups_give_cliffs_delta_of_one(result):
    _, s, _ = result
    assert abs(s["h4"]["effect"]) == 1.0
    assert s["h4"]["medians"] == {"non-core": 22.0, "core": 7.0}
    assert analyze_rq2.cliffs_delta(np.array([5, 6]), np.array([1, 2, 3])) == 1.0
    assert analyze_rq2.cliffs_delta(np.array([1, 3]), np.array([2])) == 0.0


def test_identical_change_kind_groups_show_no_difference():
    df = pd.DataFrame({"change_kind": [k for k in KINDS[:4] for _ in range(5)],
                       "n_comments_human": [0, 1, 2, 3, 4] * 4})
    r = analyze_rq2.kind_groups(df)
    assert r["statistic"] == pytest.approx(0.0)
    assert r["p_raw"] == pytest.approx(1.0)
    assert all(v["cliffs_delta"] == 0.0 for v in r["pairs_vs_code"].values())


def test_holm_matches_hand_computation():
    # sorted 0.005*4=0.02, 0.01*3=0.03, 0.03*2=0.06, 0.04*1=0.04 -> raised to 0.06 by monotonicity
    assert analyze_rq2.holm([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.03, 0.06, 0.06, 0.02])


def test_effect_labels_follow_romano_thresholds():
    labels = [analyze_rq2.effect_label(v) for v in (0.1, -0.2, 0.4, -0.5, 0.147)]
    assert labels == ["negligible", "small", "medium", "large", "small"]


def test_summary_has_one_entry_per_test_and_the_adr_verdicts(result):
    _, s, summary = result
    by_h = {e["h"]: e for e in summary}
    assert list(by_h) == ["h1", "h2", "h3", "h4", "h5", "h6", "h6'", "h7"]
    assert by_h["h1"]["verdict"] == "supported"
    assert by_h["h2"]["verdict"] == "not supported"
    assert by_h["h3"]["verdict"] == "partially supported"
    assert by_h["h4"]["verdict"] == ""
    assert by_h["h4"]["observed_direction"] == "non-core higher"
    assert by_h["h6'"]["effect"] == s["h6"]["considered_subset"]["effect"]
    assert s["h6"]["considered_subset"]["n"] == 25 and s["h6"]["all_rows"]["n"] == N


def test_json_agrees_with_the_dataframe_it_came_from(result):
    path, s, summary = result
    df = pd.read_parquet(path / "changes.parquet")
    assert s["h5"]["n_groups"] == {"merged": int((df["status"] == "MERGED").sum()),
                                   "abandoned": int((df["status"] == "ABANDONED").sum())}
    assert s["h7"]["n"] + s["h7"]["n_excluded"] == len(df)
    assert s["h7"]["n_excluded"] == int((df["change_kind"] == "translation").sum())
    assert s["h7"]["medians"]["code"] == df.loc[df["change_kind"] == "code", "n_comments_human"].median()
    raw = [e["p_raw"] for e in summary]
    assert [e["p_holm"] for e in summary] == pytest.approx(analyze_rq2.holm(raw))


def test_all_eight_figures_are_written_and_not_empty(result):
    path, _, _ = result
    for name in FIGURES:
        pdf = path / "figures" / name
        assert pdf.exists() and pdf.stat().st_size > 1000
        assert pdf.read_bytes().startswith(b"%PDF")


def test_every_figure_has_visible_data_and_labelled_axes():
    df = synthetic_changes()
    stats, _ = analyze_rq2.rq2_stats(df)
    for name, fig in figs.all_figures(df, stats).items():
        plots = [ax for ax in fig.axes if ax.get_label() != "<colorbar>"]
        assert plots, name
        for ax in plots:
            assert ax.has_data(), name
            assert ax.get_xlabel() and ax.get_ylabel(), name
            # a log(1+x) axis whose limit falls below -1 renders blank although has_data() is true
            for lo, hi in (ax.get_xlim(), ax.get_ylim()):
                assert np.isfinite([lo, hi]).all() and min(lo, hi) > -1, name
        plt.close(fig)
