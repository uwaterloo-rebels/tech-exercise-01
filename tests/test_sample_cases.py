"""Tests for src/sample_cases.py (RQ3 case selection, ADR 008) on a synthetic 100-row changes table."""

import gzip
import json

import numpy as np
import pandas as pd
import pytest

from src import sample_cases

# Hand-built values (P95 of n_comments_human is 50, see test_p95_threshold_of_synthetic_data_is_50):
#   most_discussed: 2010 (100), 2011 (90), 2012 (80, ties 2013 and wins by lower number)
#   unexpected H1:  fewest lines above P95 is 2010 (taken) -> next is 2013 (lines 3)
#   unexpected H2:  most comments with <= 2 patch sets is 2010 (taken) -> 2020 (50, ties 2021)
#   contrast:       most lines with <= 1 comment is 2050 (5000, ties 2051)
EXPECTED = [2010, 2011, 2012, 2013, 2020, 2050]
SPECIAL = {
    2010: {"n_comments_human": 100, "lines_changed": 1, "n_patchsets": 1},
    2011: {"n_comments_human": 90},
    2012: {"n_comments_human": 80},
    2013: {"n_comments_human": 80, "lines_changed": 3},
    2020: {"n_comments_human": 50, "n_patchsets": 2},
    2021: {"n_comments_human": 50, "n_patchsets": 2},
    2050: {"lines_changed": 5000},
    2051: {"lines_changed": 5000},
    2052: {"n_comments_human": 1, "lines_changed": 4000},
}


def synthetic_changes() -> pd.DataFrame:
    rows = []
    for n in range(2000, 2100):
        row = {"change_number": n, "owner_id": n, "project": "p", "days_open": 1.5,
               "in_considered_subset": True, "owner_is_core": False, "n_patchsets": 5, "files_changed": 1,
               "lines_changed": 10, "change_kind": "code", "n_comments_human": 0, "n_threads": 0,
               "n_reviewers": 1, "n_messages_human": 2, "anomaly": None, "status": "MERGED",
               "created_date": pd.Timestamp("2026-11-01", tz="UTC"),
               "closed_date": pd.Timestamp("2026-11-02", tz="UTC")}
        rows.append(row | SPECIAL.get(n, {}))
    return pd.DataFrame(rows)[list(sample_cases.COLUMNS)]


def events_for(n: int) -> list[dict]:
    # deliberately out of date order in the file
    return [
        {"id": f"m2-{n}", "type": "message", "patch_set": 2, "date": "2026-11-01 12:00:00", "author_id": 7,
         "is_bot": True, "text": f"Build succeeded for {n}.", "file_path": None, "line": None},
        {"id": f"m1-{n}", "type": "message", "patch_set": 1, "date": "2026-11-01 09:00:00", "author_id": 5,
         "is_bot": False, "text": f"Uploaded patch set 1 of {n}.", "file_path": None, "line": None},
        {"id": f"c1-{n}", "type": "comment", "patch_set": 1, "date": "2026-11-01 10:00:00", "author_id": 6,
         "is_bot": False, "text": f"Please rename this variable in {n}.", "file_path": "x.py", "line": 42},
        {"id": f"c2-{n}", "type": "comment", "patch_set": 1, "date": "2026-11-01 13:00:00", "author_id": 6,
         "is_bot": False, "text": f"Late note on patch set 1 of {n}.", "file_path": "x.py", "line": None},
    ]


@pytest.fixture
def dirs(tmp_path):
    in_dir = tmp_path / "processed"
    in_dir.mkdir()
    synthetic_changes().to_parquet(in_dir / "changes.parquet")
    numbers = range(2000, 2100)
    pd.DataFrame({"comment_id": [f"c1-{n}" for n in numbers], "change_number": list(numbers),
                  "author_id": 6, "patch_set": 1, "file_path": [f"src/mod_{n}.py" for n in numbers],
                  "is_bot": False, "in_reply_to": None}).to_parquet(in_dir / "comments.parquet")
    disc = tmp_path / "discussions.json.gz"
    with gzip.open(disc, "wt", encoding="utf-8") as fh:
        json.dump([{"change_number": n, "events": events_for(n)} for n in numbers], fh)
    return in_dir, disc, tmp_path / "cases"


def run(dirs):
    in_dir, disc, out = dirs
    sample_cases.run(in_dir, disc, out)
    return json.loads((out / "selected.json").read_text(encoding="utf-8")), out


def test_p95_threshold_of_synthetic_data_is_50():
    assert np.percentile(synthetic_changes()["n_comments_human"], 95) == 50


def test_selected_json_has_three_two_one_entries_of_six_distinct_changes(dirs):
    sel, _ = run(dirs)
    groups = [s["group"] for s in sel]
    assert groups.count("most_discussed") == 3 and groups.count("unexpected") == 2
    assert groups.count("contrast") == 1
    assert len({s["change_number"] for s in sel}) == 6


def test_most_discussed_are_the_three_rows_with_most_comments_ties_to_lower_number(dirs):
    sel, _ = run(dirs)
    top = [s for s in sel if s["group"] == "most_discussed"]
    assert [s["change_number"] for s in top] == [2010, 2011, 2012]
    assert [s["value"] for s in top] == [100, 90, 80]
    assert {s["hypothesis"] for s in top} == {"all"}


def test_unexpected_cases_skip_taken_change_and_follow_adr_rule(dirs):
    sel, _ = run(dirs)
    unexp = {s["hypothesis"]: s for s in sel if s["group"] == "unexpected"}
    assert unexp["H1"]["change_number"] == 2013 and unexp["H1"]["value"] == 3  # 2010 already taken
    assert unexp["H2"]["change_number"] == 2020 and unexp["H2"]["value"] == 50  # 2010 taken, 2021 ties


def test_contrast_is_largest_change_with_at_most_one_comment(dirs):
    sel, _ = run(dirs)
    (c,) = [s for s in sel if s["group"] == "contrast"]
    assert (c["change_number"], c["value"], c["hypothesis"]) == (2050, 5000, "H1")


def test_selection_matches_the_dataframe_it_came_from(dirs):
    sel, _ = run(dirs)
    df = synthetic_changes().set_index("change_number")
    assert [s["change_number"] for s in sel] == EXPECTED
    for s in sel:
        assert df.loc[s["change_number"], s["value_column"]] == s["value"]


def test_case_files_have_metrics_empty_coding_block_and_events_in_date_order(dirs):
    _, out = run(dirs)
    for n in EXPECTED:
        text = (out / f"{n}.md").read_text(encoding="utf-8")
        assert "| `lines_changed` |" in text and "| `closed_date` |" in text
        assert sample_cases.CODING_BLOCK in text
        assert all(f"| H{i} | | |" in text for i in range(1, 8))
        a, b, c = (text.index(f"Uploaded patch set 1 of {n}."), text.index(f"Please rename this variable in {n}."),
                   text.index(f"Build succeeded for {n}."))
        d = text.index(f"Late note on patch set 1 of {n}.")
        assert a < b < c < d  # strict date order: a patch set 1 comment after the patch set 2 message
        assert "### Patch set" not in text


def test_comment_shows_file_path_and_line_and_message_shows_text(dirs):
    _, out = run(dirs)
    text = (out / "2010.md").read_text(encoding="utf-8")
    assert "| comment | patch set 1 | file: `src/mod_2010.py` | line: 42" in text  # path from comments.parquet
    assert "line: whole file" in text and "line: None" not in text
    assert "Build succeeded for 2010." in text and "bot: yes" in text


def test_two_runs_give_the_same_six_changes(dirs):
    first, out = run(dirs)
    second, _ = run(dirs)
    assert first == second
    assert (out / "selected.json").exists()
