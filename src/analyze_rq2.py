"""Analysis stage, RQ2: which change characteristics go with more human review comments.

Every test, effect size, threshold, correction and verdict rule is the one fixed by
ADR 007; H6 runs twice (all rows and the considered subset) as ADR 005 says.
Reads only changes.parquet from data/processed/. Numbers go to rq2.json and
rq2_summary.json first; the figures in analyze_rq2_figures are drawn from them.
"""

import logging
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import scikit_posthocs as sp
from scipy import stats as st
from statsmodels.stats.multitest import multipletests

from src.analyze import DV, save_figure, write_json
from src import analyze_rq2_figures as figs

log = logging.getLogger("analyze.rq2")

ALPHA = 0.05  # ADR 007 verdict rule
# ADR 007: Romano et al. (2006) upper bounds, applied to |Cliff's delta| and |Spearman rho|
THRESHOLDS = ((0.147, "negligible"), (0.33, "small"), (0.474, "medium"))
H7_GROUPS = ("code", "config_only", "tests_only", "docs_only")  # ADR 007: translation left out
CORR_COLUMNS = ("lines_changed", "files_changed", "n_patchsets", "n_reviewers",
                "owner_is_core", "status", "days_open")
# ADR 007 table: key, column, expected direction. The order is the Holm family order.
SPEC = (("h1", "lines_changed", "positive"), ("h2", "n_patchsets", "positive"),
        ("h3", "n_reviewers", "positive"), ("h4", "owner_is_core", "non-core higher"),
        ("h5", "status", "merged higher"), ("h6", "days_open", "positive"),
        ("h6'", "days_open", "positive"), ("h7", "change_kind", "code higher"))
NO_VERDICT = {"h4"}  # 1.4.1: owner_is_core is a reduced proxy, the author writes H4 by hand


def effect_label(value: float) -> str:
    """Romano et al. label for a Cliff's delta or a Spearman rho, read in absolute value (ADR 007)."""
    a = abs(value)
    return next((label for bound, label in THRESHOLDS if a < bound), "large")


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    """Cliff's delta = P(x > y) - P(x < y), counted exactly via sorted search."""
    ys = np.sort(np.asarray(y, dtype=float))
    x = np.asarray(x, dtype=float)
    below = np.searchsorted(ys, x, side="left").sum()
    above = len(ys) - np.searchsorted(ys, x, side="right")
    return float((below - above.sum()) / (len(x) * len(ys)))


def holm(p_values: list[float]) -> list[float]:
    """Holm-corrected p-values for one family (ADR 007), via statsmodels."""
    return [float(p) for p in multipletests(p_values, method="holm")[1]]


def spearman(df: pd.DataFrame, column: str) -> dict[str, Any]:
    """Spearman rho of one column against the DV; rho is both test and effect size (ADR 007)."""
    rho, p = st.spearmanr(df[column], df[DV])
    return {"test": "spearman", "statistic": round(float(rho), 4), "effect": round(float(rho), 4),
            "effect_name": "spearman_rho", "effect_label": effect_label(rho), "p_raw": float(p),
            "n": int(len(df))}


def two_groups(df: pd.DataFrame, mask: pd.Series, hi: str, lo: str) -> dict[str, Any]:
    """Mann-Whitney U plus Cliff's delta of group `hi` (mask true) against group `lo` (ADR 007)."""
    a, b = df.loc[mask, DV].to_numpy(), df.loc[~mask, DV].to_numpy()
    u, p = st.mannwhitneyu(a, b, alternative="two-sided")
    d = cliffs_delta(a, b)
    return {"test": "mann_whitney_u", "statistic": float(u), "effect": round(d, 4),
            "effect_name": f"cliffs_delta({hi} vs {lo})", "effect_label": effect_label(d),
            "p_raw": float(p), "n": int(len(df)), "n_groups": {hi: int(len(a)), lo: int(len(b))},
            "medians": {hi: float(np.median(a)), lo: float(np.median(b))}}


def kind_groups(df: pd.DataFrame) -> dict[str, Any]:
    """Kruskal-Wallis over four change kinds, then Dunn with Holm and Cliff's delta against code."""
    sub = df[df["change_kind"].isin(H7_GROUPS).fillna(False).astype(bool)][["change_kind", DV]].astype({"change_kind": str})
    groups = {k: sub.loc[sub["change_kind"] == k, DV].to_numpy() for k in H7_GROUPS}
    h, p = st.kruskal(*groups.values())
    dunn = sp.posthoc_dunn(sub, val_col=DV, group_col="change_kind", p_adjust="holm")
    pairs = {k: {"cliffs_delta": round(cliffs_delta(groups["code"], groups[k]), 4),
                 "dunn_p_holm": float(dunn.loc["code", k])} for k in H7_GROUPS[1:]}
    for v in pairs.values():
        v["effect_label"] = effect_label(v["cliffs_delta"])
    weakest = min(pairs.values(), key=lambda v: v["cliffs_delta"])["cliffs_delta"]
    return {"test": "kruskal_wallis", "statistic": float(h), "p_raw": float(p), "n": int(len(sub)),
            "n_excluded": int(len(df) - len(sub)), "n_groups": {k: int(len(v)) for k, v in groups.items()},
            "medians": {k: float(np.median(v)) for k, v in groups.items()}, "pairs_vs_code": pairs,
            "dunn_p_holm": {a: {b: float(dunn.loc[a, b]) for b in H7_GROUPS} for a in H7_GROUPS},
            "effect": weakest, "effect_name": "min cliffs_delta(code vs other)",
            "effect_label": effect_label(weakest)}


def observed_direction(key: str, result: dict[str, Any]) -> str:
    """Direction of the effect in the words of the ADR 007 'Expected' column."""
    e = result["effect"]
    if key == "h7":
        signs = {np.sign(v["cliffs_delta"]) for v in result["pairs_vs_code"].values()}
        return {frozenset({1.0}): "code higher", frozenset({-1.0}): "code lower"}.get(frozenset(signs), "mixed")
    if key == "h4":
        return "non-core higher" if e > 0 else "core higher" if e < 0 else "none"
    if key == "h5":
        return "merged higher" if e > 0 else "abandoned higher" if e < 0 else "none"
    return "positive" if e > 0 else "negative" if e < 0 else "none"


def verdict(expected: str, observed: str, p_holm: float, label: str) -> str:
    """ADR 007 rule: supported, partially supported (direction right, effect negligible), else not."""
    if observed != expected or math.isnan(p_holm):
        return "not supported"
    if label == "negligible":
        return "partially supported"
    return "supported" if p_holm < ALPHA else "not supported"


def corr_matrix(df: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Spearman matrix of the seven characteristics; owner_is_core and merged coded 1, else 0."""
    num = df[list(CORR_COLUMNS)].copy()
    num["owner_is_core"] = num["owner_is_core"].astype(int)
    num["status"] = (num["status"] == "MERGED").astype(int)
    m = num.astype(float).corr(method="spearman").round(4)
    return {a: {b: float(m.loc[a, b]) for b in CORR_COLUMNS} for a in CORR_COLUMNS}


def rq2_stats(changes: pd.DataFrame) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """All ADR 007 tests, one Holm family over the eight rows, plus the summary entries."""
    subset = changes[changes["in_considered_subset"]]
    results = {
        "h1": spearman(changes, "lines_changed"), "h2": spearman(changes, "n_patchsets"),
        "h3": spearman(changes, "n_reviewers"),
        "h4": two_groups(changes, ~changes["owner_is_core"], "non-core", "core"),
        "h5": two_groups(changes, changes["status"] == "MERGED", "merged", "abandoned"),
        "h6": spearman(changes, "days_open"), "h6'": spearman(subset, "days_open"),
        "h7": kind_groups(changes)}
    for key, p in zip(results, holm([r["p_raw"] for r in results.values()])):
        results[key]["p_holm"] = p
    files = spearman(changes, "files_changed")  # ADR 007: context only, outside the Holm family
    out: dict[str, Any] = {k: results[k] for k in ("h2", "h3", "h4", "h5", "h7")}
    out["h1"] = {"lines_changed": results["h1"], "files_changed_context": files}
    out["h6"] = {"all_rows": results["h6"], "considered_subset": results["h6'"]}
    out["corr_matrix"] = corr_matrix(changes)
    out["alpha"], out["holm_family"] = ALPHA, [k for k, _, _ in SPEC]
    summary = []
    for key, column, expected in SPEC:
        r = results[key]
        obs = observed_direction(key, r)
        summary.append({"h": key, "column": column, "expected": expected, "observed_direction": obs,
                        "effect": r["effect"], "effect_label": r["effect_label"], "p_raw": r["p_raw"],
                        "p_holm": r["p_holm"],
                        "verdict": "" if key in NO_VERDICT else verdict(expected, obs, r["p_holm"],
                                                                        r["effect_label"])})
    return out, summary


def run_rq2(in_dir: Path, out_dir: Path, figures_dir: Path) -> dict[str, Any]:
    """Compute RQ2, write rq2.json and rq2_summary.json, then draw the eight figures from them."""
    changes = pd.read_parquet(in_dir / "changes.parquet")
    stats, summary = rq2_stats(changes)
    write_json(out_dir / "rq2.json", stats)
    write_json(out_dir / "rq2_summary.json", summary)
    for e in summary:
        log.info("%-4s %-14s effect=%+.4f (%s) p_holm=%.3g verdict=%r", e["h"], e["column"], e["effect"],
                 e["effect_label"], e["p_holm"], e["verdict"])
    for name, fig in figs.all_figures(changes, stats).items():
        save_figure(fig, figures_dir / name)
        log.info("wrote %s", figures_dir / name)
    return stats
