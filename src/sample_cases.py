"""RQ3 case selection (ADR 008): pick six changes by fixed rules and write one reading file per change.

Reads only processed data: changes.parquet and comments.parquet from --in-dir and the discussion
file of section 3.6. Writes report/cases/selected.json first, then <change_number>.md per change.
No random step: ties are broken by the lower change_number.
"""

import argparse
import gzip
import json
import logging
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.analyze import DV, write_json

log = logging.getLogger("sample_cases")

COLUMNS = ("change_number", "owner_id", "project", "days_open", "in_considered_subset", "owner_is_core",
           "n_patchsets", "files_changed", "lines_changed", "change_kind", "n_comments_human", "n_threads",
           "n_reviewers", "n_messages_human", "anomaly", "status", "created_date", "closed_date")  # 3.4.1
TAIL_PERCENTILE = 95       # ADR 008, group 2, first case
MAX_PATCHSETS_NO_REWORK = 2  # ADR 008, group 2, second case
MAX_COMMENTS_SILENT = 1    # ADR 008, group 3
FENCE = "````"             # four backticks, so a ``` inside a comment text does not close the block

CODING_BLOCK = """## Coding (to fill by hand)

Dominant mechanism (design disagreement, small fixes across patch sets, failing tests and rework, newcomer learning the conventions, coordination between teams, other):

| H | What the case shows | Agrees with the hypothesis (yes, no, not informative) |
|---|---|---|
| H1 | | |
| H2 | | |
| H3 | | |
| H4 | | |
| H5 | | |
| H6 | | |
| H7 | | |
"""


def _ranked(df: pd.DataFrame, column: str, ascending: bool) -> pd.DataFrame:
    """Order candidates by one column, ties broken by the lower change_number (ADR 008)."""
    return df.sort_values([column, "change_number"], ascending=[ascending, True], kind="mergesort")


def select_cases(changes: pd.DataFrame) -> list[dict[str, Any]]:
    """Apply the three ADR 008 groups in order; a change already taken is skipped for the next candidate."""
    p95 = float(np.percentile(changes[DV].to_numpy(dtype=float), TAIL_PERCENTILE))
    rules = [  # (group, hypothesis, rule, candidates, ranking column, ascending, how many)
        ("most_discussed", "all", "highest n_comments_human", changes, DV, False, 3),
        ("unexpected", "H1", f"fewest lines_changed with n_comments_human above P{TAIL_PERCENTILE} = {p95:g}",
         changes[changes[DV] > p95], "lines_changed", True, 1),
        ("unexpected", "H2", f"highest n_comments_human with n_patchsets <= {MAX_PATCHSETS_NO_REWORK}",
         changes[changes["n_patchsets"] <= MAX_PATCHSETS_NO_REWORK], DV, False, 1),
        ("contrast", "H1", f"most lines_changed with n_comments_human <= {MAX_COMMENTS_SILENT}",
         changes[changes[DV] <= MAX_COMMENTS_SILENT], "lines_changed", False, 1),
    ]
    taken: list[dict[str, Any]] = []
    for group, hypothesis, rule, candidates, column, ascending, k in rules:
        picked = 0
        for row in _ranked(candidates, column, ascending).itertuples(index=False):
            if picked == k:
                break
            if any(t["change_number"] == int(row.change_number) for t in taken):
                continue
            taken.append({"change_number": int(row.change_number), "group": group, "hypothesis": hypothesis,
                          "rule": rule, "value_column": column, "value": _plain(getattr(row, column))})
            picked += 1
        if picked < k:
            raise ValueError(f"group {group} ({rule}) has only {picked} candidates, needs {k}")
    return taken


def _plain(value: Any) -> Any:
    """Convert numpy and pandas scalars to JSON-friendly Python values."""
    if value is None or (isinstance(value, float) and np.isnan(value)) or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, pd.Timestamp):
        return str(value)
    return value.item() if hasattr(value, "item") else value


def metrics_table(row: pd.Series) -> str:
    """Markdown table with every 3.4.1 column of one change."""
    lines = ["| Column | Value |", "|---|---|"]
    lines += [f"| `{c}` | {_plain(row[c])} |" for c in COLUMNS]
    return "\n".join(lines) + "\n"


def discussion_md(events: list[dict[str, Any]], paths: dict[str, str]) -> str:
    """Events in strict date order (the "Uploaded patch set N" messages mark each new patch set).
    Comments carry their patch set, file path (comments.parquet) and line, or "whole file" if none."""
    ordered = sorted(events, key=lambda e: (str(e["date"]), str(e["id"])))
    out = ["## Discussion\n"]
    for e in ordered:
        head = f"- **{e['date']}** | author_id {e['author_id']} | bot: {'yes' if e['is_bot'] else 'no'} | {e['type']}"
        if e["type"] == "comment":
            line = e.get("line")
            line = "whole file" if line is None or pd.isna(line) else line
            head += (f" | patch set {e['patch_set']} | file: `{paths.get(str(e['id']), e.get('file_path'))}`"
                     f" | line: {line}")
        out.append(f"{head}\n\n{FENCE}\n{e['text']}\n{FENCE}\n")
    return "\n".join(out)


def case_md(entry: dict[str, Any], row: pd.Series, events: list[dict[str, Any]], paths: dict[str, str]) -> str:
    """Full case file: title, metrics table, empty coding block, discussion."""
    title = (f"# Change {entry['change_number']}\n\nGroup: {entry['group']}, hypothesis: {entry['hypothesis']}, "
             f"rule: {entry['rule']}, {entry['value_column']} = {entry['value']}\n")
    return "\n".join([title, "## Metrics (changes.parquet)\n", metrics_table(row), CODING_BLOCK,
                      discussion_md(events, paths)])


def load_discussions(path: Path, wanted: set[int]) -> dict[int, list[dict[str, Any]]]:
    """Read the section 3.6 discussion file and keep the events of the wanted changes."""
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    return {int(d["change_number"]): d["events"] for d in data if int(d["change_number"]) in wanted}


def run(in_dir: Path, discussions: Path, out_dir: Path) -> list[dict[str, Any]]:
    """Select the six cases, write selected.json, then one markdown file per case."""
    changes = pd.read_parquet(in_dir / "changes.parquet", columns=list(COLUMNS))
    selected = select_cases(changes)
    write_json(out_dir / "selected.json", selected)
    log.info("wrote %s (%s)", out_dir / "selected.json", [s["change_number"] for s in selected])
    numbers = {s["change_number"] for s in selected}
    comments = pd.read_parquet(in_dir / "comments.parquet", columns=["comment_id", "change_number", "file_path"])
    comments = comments[comments["change_number"].isin(numbers)]
    paths = dict(zip(comments["comment_id"].astype(str), comments["file_path"].astype(str)))
    events = load_discussions(discussions, numbers)
    by_number = changes.set_index("change_number", drop=False)
    for entry in selected:
        n = entry["change_number"]
        text = case_md(entry, by_number.loc[n], events.get(n, []), paths)
        target = out_dir / f"{n}.md"
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_text(text, encoding="utf-8", newline="\n")
        tmp.replace(target)
        log.info("wrote %s (%d events)", target, len(events.get(n, [])))
    return selected


def main(argv: list[str] | None = None) -> int:
    """Command line entry point."""
    parser = argparse.ArgumentParser(description="RQ3 case selection (ADR 008).")
    parser.add_argument("--in-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--discussions", type=Path, default=Path("data/discussions.json.gz"))
    parser.add_argument("--out-dir", type=Path, default=Path("report/cases"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    run(args.in_dir, args.discussions, args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
