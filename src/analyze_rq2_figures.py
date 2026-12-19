"""RQ2 figures. Each function takes the changes dataframe and the rq2.json numbers and returns
one matplotlib figure; the caller saves it. Every number printed on a figure is read from rq2.json.
"""

from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.analyze import COLORS, DV, FIGSIZE

LOG1P = (np.log1p, np.expm1)  # log(1+x) axis keeps zeros on the plot
# Every RQ2 text is 2 points smaller than the matplotlib defaults used by RQ1 (font.size 10):
# titles 12 -> 10, axis labels and tick values 10 -> 8, in-figure notes 9 -> 7, matrix cells 8 -> 6.
SMALL_FONTS = {"font.size": 8, "axes.titlesize": 10, "figure.titlesize": 10, "axes.labelsize": 8,
               "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8}
TICKS = [0, 1, 3, 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000]


def _log1p_axis(ax: plt.Axes, which: str, vmax: float) -> None:
    """Put one axis on a log(1+x) scale with readable integer ticks."""
    ticks = [t for t in TICKS if t <= max(vmax, 1) * 1.05]
    getattr(ax, f"set_{which}scale")("function", functions=LOG1P)
    getattr(ax, f"set_{which}ticks")(ticks, [str(t) for t in ticks])
    # Pin the limits: matplotlib's default margin (computed before the scale change) puts the lower
    # limit below -1, where log(1+x) is NaN, and the whole axes then renders blank.
    getattr(ax, f"set_{which}lim")(0, max(vmax, 1) * 1.1)


def _scatter(ax: plt.Axes, df: pd.DataFrame, column: str, res: dict[str, Any]) -> None:
    """One log(1+x) scatter of the DV against a characteristic, with rho and Holm p from rq2.json."""
    ax.scatter(df[column], df[DV], s=6, alpha=0.3, color=COLORS[0], linewidths=0)
    _log1p_axis(ax, "x", float(df[column].max()))
    _log1p_axis(ax, "y", float(df[DV].max()))
    ax.set_xlabel(f"{column} (log(1+x) scale)")
    ax.set_ylabel(f"{DV} (log(1+x) scale)")
    ax.text(0.02, 0.97, f"rho = {res['effect']:.3f}, Holm p = {res['p_holm']:.2g}, n = {res['n']}",
            transform=ax.transAxes, va="top", fontsize=7)


def scatter_figure(df: pd.DataFrame, column: str, res: dict[str, Any]) -> plt.Figure:
    """Scatter of n_comments_human against one continuous characteristic (H1, H2, H3)."""
    fig, ax = plt.subplots(figsize=FIGSIZE)
    _scatter(ax, df, column, res)
    ax.set_title(f"{DV} vs {column}")
    fig.tight_layout()
    return fig


def days_figure(df: pd.DataFrame, res: dict[str, Any]) -> plt.Figure:
    """Two panels for H6: all rows and the considered subset (ADR 005)."""
    fig, axes = plt.subplots(1, 2, figsize=(FIGSIZE[0] * 1.6, FIGSIZE[1]), sharey=True)
    parts = ((df, res["all_rows"], "all rows"),
             (df[df["in_considered_subset"]], res["considered_subset"], "considered subset"))
    for ax, (part, r, name) in zip(axes, parts):
        _scatter(ax, part, "days_open", r)
        ax.set_title(f"{DV} vs days_open, {name}")
    fig.tight_layout()
    return fig


def box_figure(groups: dict[str, np.ndarray], res: dict[str, Any], title: str, xlabel: str,
               note: str) -> plt.Figure:
    """Boxplot of the DV per group on a log(1+y) axis, medians from rq2.json under each label."""
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.boxplot(list(groups.values()), showfliers=True, flierprops={"markersize": 2, "alpha": 0.4},
               medianprops={"color": COLORS[1]})
    ax.set_xticks(range(1, len(groups) + 1),
                  [f"{k}\nn = {res['n_groups'][k]}, median = {res['medians'][k]:g}" for k in groups])
    _log1p_axis(ax, "y", max(float(v.max()) if len(v) else 0 for v in groups.values()))
    ax.set_xlabel(xlabel)
    ax.set_ylabel(f"{DV} (log(1+y) scale)")
    ax.set_title(title)
    ax.text(0.02, 0.97, note, transform=ax.transAxes, va="top", fontsize=7)
    fig.tight_layout()
    return fig


def corr_figure(matrix: dict[str, dict[str, float]]) -> plt.Figure:
    """Heatmap of the Spearman matrix with every value printed in its cell."""
    names = list(matrix)
    m = np.array([[matrix[a][b] for b in names] for a in names])
    fig, ax = plt.subplots(figsize=(FIGSIZE[0], FIGSIZE[0] * 0.85))
    im = ax.imshow(m, cmap="RdBu_r", vmin=-1, vmax=1)
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(j, i, f"{m[i, j]:.2f}", ha="center", va="center", fontsize=6,
                    color="white" if abs(m[i, j]) > 0.6 else "black")
    ax.set_xticks(range(len(names)), names, rotation=45, ha="right")
    ax.set_yticks(range(len(names)), names)
    ax.set_xlabel("characteristic")
    ax.set_ylabel("characteristic")
    fig.colorbar(im, ax=ax, label="Spearman rho", fraction=0.046, pad=0.04)  # bar no taller than the matrix
    fig.suptitle("Spearman correlation between the seven characteristics")
    fig.tight_layout()
    return fig


def all_figures(df: pd.DataFrame, s: dict[str, Any]) -> dict[str, plt.Figure]:
    """The eight RQ2 figures keyed by file name, built with the smaller RQ2 font sizes."""
    with plt.rc_context(SMALL_FONTS):
        return _build_all(df, s)


def _build_all(df: pd.DataFrame, s: dict[str, Any]) -> dict[str, plt.Figure]:
    def dv(mask: pd.Series) -> np.ndarray:
        return df.loc[mask, DV].to_numpy()

    def two(r: dict[str, Any]) -> str:
        return f"Cliff's delta = {r['effect']:.3f}, Holm p = {r['p_holm']:.2g}"

    h7 = s["h7"]
    kinds = {k: dv(df["change_kind"].eq(k).fillna(False).astype(bool)) for k in h7["medians"]}
    h7_note = "Cliff's delta vs code: " + ", ".join(
        f"{k} {v['cliffs_delta']:.3f}" for k, v in h7["pairs_vs_code"].items())
    h7_note += f"\nKruskal-Wallis Holm p = {h7['p_holm']:.2g}"
    return {
        "rq2_h1_size.pdf": scatter_figure(df, "lines_changed", s["h1"]["lines_changed"]),
        "rq2_h2_patchsets.pdf": scatter_figure(df, "n_patchsets", s["h2"]),
        "rq2_h3_reviewers.pdf": scatter_figure(df, "n_reviewers", s["h3"]),
        "rq2_h4_core.pdf": box_figure({"non-core": dv(~df["owner_is_core"]), "core": dv(df["owner_is_core"])},
                                      s["h4"], f"{DV} by owner_is_core", "change owner", two(s["h4"])),
        "rq2_h5_status.pdf": box_figure({"merged": dv(df["status"] == "MERGED"),
                                         "abandoned": dv(df["status"] != "MERGED")},
                                        s["h5"], f"{DV} by status", "change status", two(s["h5"])),
        "rq2_h6_days.pdf": days_figure(df, s["h6"]),
        "rq2_h7_kind.pdf": box_figure(kinds, h7, f"{DV} by change_kind (translation left out)",
                                      "change kind", h7_note),
        "rq2_corr.pdf": corr_figure(s["corr_matrix"]),
    }
