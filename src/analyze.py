"""Analysis stage. RQ1: how human review comments are distributed across the population.

Reads only data/processed/ (never raw, never the network). Numbers are written to
data/processed/stats/rq<N>.json first; figures are drawn from those same numbers.
Later phases add their RQs here behind the same --rq switch.
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # files only, no display
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

log = logging.getLogger("analyze")

DV = "n_comments_human"  # dependent variable (ADR 002)
PERCENTILES = {"p25": 25, "p75": 75, "p90": 90, "p95": 95, "p99": 99}
FIGSIZE = (6, 4)
COLORS = plt.get_cmap("tab10").colors  # colorblind-safe enough for two lines and one series
PDF_META = {"CreationDate": None, "Creator": None, "Producer": None}  # byte-stable PDFs
plt.rcParams.update({"font.size": 10})


def describe(values: pd.Series) -> dict[str, Any]:
    """Summarise one distribution: size, zero share, median and tail percentiles, mean beside the median."""
    v = values.to_numpy(dtype=float)
    if len(v) == 0:
        return {"n": 0, "zero_share": None, "median": None, "mean": None, "max": None,
                **{k: None for k in PERCENTILES}}
    out = {"n": len(v), "zero_share": round(float((v == 0).mean()), 4),
           "median": float(np.median(v)), "mean": round(float(v.mean()), 4), "max": float(v.max())}
    out.update({k: round(float(np.percentile(v, q)), 4) for k, q in PERCENTILES.items()})
    return out


def rq1_stats(changes: pd.DataFrame, quality: dict[str, Any]) -> dict[str, Any]:
    """RQ1 numbers: all changes, merged and abandoned side by side, and the bot share copied from clean."""
    stats = describe(changes[DV])
    for status in ("MERGED", "ABANDONED"):
        stats[status.lower()] = describe(changes.loc[changes["status"] == status, DV])
    stats["bot_share_by_rule"] = quality["rule3_comment_volume_by_rule"]
    v = changes[DV].to_numpy()
    edges = np.unique(np.round(np.geomspace(1, max(stats["max"], 1) + 1, 25)))
    counts, _ = np.histogram(v[v > 0], bins=edges)  # every bar of rq1_hist_log.pdf
    stats["hist"] = {"zero_count": int((v == 0).sum()), "edges": edges.tolist(), "counts": counts.tolist()}
    return stats


def rq1_cdf(changes: pd.DataFrame, stats: dict[str, Any]) -> plt.Figure:
    """Empirical CDF of the dependent variable with the median and P95 from rq1.json marked."""
    x = np.sort(changes[DV].to_numpy())
    y = np.arange(1, len(x) + 1) / len(x)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.step(x, y, where="post", color=COLORS[0])
    for key, label, color in (("median", "median", COLORS[1]), ("p95", "P95", COLORS[2])):
        ax.axvline(stats[key], color=color, linestyle="--", linewidth=1)
        ax.annotate(f"{label} = {stats[key]:g}", (stats[key], 0.05), xytext=(4, 0),
                    textcoords="offset points", color=color)
    ax.set_xscale("symlog", linthresh=1)
    ax.set_xlabel("human inline comments per change (symlog scale)")
    ax.set_ylabel("share of changes")
    ax.set_xlim(0, max(stats["max"], 1) * 1.2)
    ax.set_ylim(0, 1.01)
    ax.set_title(f"Empirical CDF of {DV} (n = {stats['n']})")
    fig.tight_layout()
    return fig


def rq1_hist_log(changes: pd.DataFrame, stats: dict[str, Any]) -> plt.Figure:
    """Log-x histogram of the dependent variable; zeros get their own bar since log(0) is undefined."""
    hist = stats["hist"]
    edges = np.array(hist["edges"])
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.bar(edges[:-1], hist["counts"], width=np.diff(edges), align="edge", color=COLORS[0], edgecolor="white")
    ax.bar(0.6, hist["zero_count"], width=0.3, color=COLORS[1], edgecolor="white")
    ax.set_xscale("log")
    ax.set_xlim(0.4, edges[-1] * 1.1)
    ticks = [0.6] + [t for t in (1, 10, 100, 1000) if t <= edges[-1]]
    ax.set_xticks(ticks, ["0"] + [str(t) for t in ticks[1:]])
    ax.set_xlabel("human inline comments per change (log scale)")
    ax.set_ylabel("number of changes")
    ax.set_title(f"Histogram of {DV} (first bar: 0 comments)")
    fig.tight_layout()
    return fig


def write_json(path: Path, data: dict[str, Any] | list[Any]) -> None:
    """Write sorted, indented JSON via a temp file and rename, so a crash leaves no partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def save_figure(fig: plt.Figure, path: Path) -> None:
    """Save a figure as PDF via a temp file and rename, then release it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.pdf")
    fig.savefig(tmp, format="pdf", metadata=PDF_META)
    plt.close(fig)
    os.replace(tmp, path)


def run_rq1(in_dir: Path, out_dir: Path, figures_dir: Path) -> dict[str, Any]:
    """Compute RQ1, write rq1.json, then draw both figures from the written numbers."""
    changes = pd.read_parquet(in_dir / "changes.parquet", columns=["change_number", "status", DV])
    quality = json.loads((in_dir / "stats" / "clean_quality.json").read_text(encoding="utf-8"))
    stats = rq1_stats(changes, quality)
    write_json(out_dir / "rq1.json", stats)
    log.info("wrote %s (n=%d, median=%g, p95=%g)", out_dir / "rq1.json", stats["n"], stats["median"], stats["p95"])
    for name, draw in (("rq1_cdf.pdf", rq1_cdf), ("rq1_hist_log.pdf", rq1_hist_log)):
        save_figure(draw(changes, stats), figures_dir / name)
        log.info("wrote %s", figures_dir / name)
    return stats


def run_rq2(in_dir: Path, out_dir: Path, figures_dir: Path) -> dict[str, Any]:
    """Route --rq 2 to src.analyze_rq2 (imported here because that module imports helpers from this one)."""
    from src.analyze_rq2 import run_rq2 as run

    return run(in_dir, out_dir, figures_dir)


RUNNERS = {1: run_rq1, 2: run_rq2}


def main(argv: list[str] | None = None) -> int:
    """Run the analysis for one research question."""
    parser = argparse.ArgumentParser(description="Analysis stage (reads data/processed only).")
    parser.add_argument("--rq", type=int, choices=sorted(RUNNERS), required=True)
    parser.add_argument("--in-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed/stats"))
    parser.add_argument("--figures-dir", type=Path, default=Path("figures"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    RUNNERS[args.rq](args.in_dir, args.out_dir, args.figures_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
