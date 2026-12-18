#!/usr/bin/env python3
"""Publication figures (PNG 300 dpi + PDF) for the OW-TFM-on-Sui study, one finding per
figure, in figures/. Reads saved results only: the window comparison tables, the
sui_owtfm.py outputs, failed_objects.md, and figures/data/ (figures_data.py: the inputs no
saved file contains). Prints a caption and the source files of every figure, and writes
them to figures/CAPTIONS.md.

usage: make_figures.py
"""
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

OUT = "figures"
CMP = "results/window2/comparison_full.txt"
CMP_ALL = "results/window3/comparison_all.txt"  # all windows and hours, for fig2 once window 3 exists
OUTPUTS = {("W1", "mean"): "results/clock3/mean_10_keep.txt",
           ("W1", "capacity"): "results/clock3/capacity_primary.txt",
           ("W2", "mean"): "results/window2/full/mean_10_keep.txt",
           ("W2", "capacity"): "results/window2/full/capacity_primary.txt"}
FAILED = "results/window2/failed_objects.md"
DATA = "figures/data"

# Colours: window 1 blue, window 2 orange, its hours an ordinal orange ramp (busiest hour darkest).
# Validated with the dataviz skill's validate_palette.js (categorical pair; ordinal ramp).
C = {"W1": "#2a78d6", "W2": "#eb6834", "14": "#8f3410", "15": "#c4501c", "16": "#f4a07a",
     "W3": "#1baf7a",  # window 3: categorical slot 3 (aqua); W1/W2/W3 validated all-pairs for fig2's scatter
     # window-3 hours: an ordinal aqua ramp in hour order, earliest darkest like window 2's (validated --ordinal)
     "W3-10": "#08402d", "W3-11": "#0c5c40", "W3-12": "#117a55", "W3-13": "#18996b", "W3-14": "#3fb889"}
SMALL = "#b8b7b2"  # fig8: groups under 20 txs (neutral, not a series colour)
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
GROUPS = [("W1", "W1 Mon 0159-0248", "Window 1\nMon 7 Dec\n01:59-02:48"),
          ("W2", "W2 full 1400-1700", "Window 2\nThu 3 Dec\n14:00-17:00"),
          ("14", "W2 1400-1500", "W2\n14:00"),
          ("15", "W2 1500-1600", "W2\n15:00"),
          ("16", "W2 1600-1700", "W2\n16:00")]
SHORT = {"W1": "W1", "W2": "W2 full", "14": "W2 14:00", "15": "W2 15:00", "16": "W2 16:00"}
GROUPS_ALL = [("W1", "W1 Mon 0159-0248", "W1\n7 Dec"), ("W2", "W2 full 1400-1700", "W2 full\n3 Dec")] + \
    GROUPS[2:] + [("W3", "W3 full 1000-1500", "W3 full\n1 Dec")] + \
    [(f"W3-{h}", f"W3 {h}00-{h + 1}00", f"W3\n{h}:00") for h in (10, 11, 12, 13, 14)]
OVERDECL = "results/window3/overdeclaration.md"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 12, "axes.titlesize": 13, "axes.labelsize": 12,
    "xtick.labelsize": 11, "ytick.labelsize": 11, "legend.fontsize": 11, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "lines.linewidth": 2, "lines.markersize": 8,
    "figure.facecolor": "white", "savefig.facecolor": "white", "pdf.fonttype": 42,
})

CAPTIONS = []


def save(fig, name, caption, sources):
    fig.savefig(f"{OUT}/{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(f"{OUT}/{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    CAPTIONS.append((name, caption, sources))
    print(f"{name}: {caption}")
    for s in sources:
        print(f"    source: {s}")


# ------------------------------------------------------------------ parsing saved files

def comparison(path=CMP):
    """A compare_windows.py table -> {column label: {row key: cell}} (fixed-width columns of 24)."""
    lines = open(path).read().splitlines()
    key_w = max(len(re.split(r"\s{2,}", line)[0]) for line in lines[1:]) + 2
    ncol = (len(lines[0]) - key_w) // 24
    labels = [lines[0][key_w + 24 * i: key_w + 24 * (i + 1)].strip() for i in range(ncol)]
    table = {lab: {} for lab in labels}
    for line in lines[1:]:
        key = line[:key_w].strip()
        for i, lab in enumerate(labels):
            table[lab][key] = line[key_w + 24 * i: key_w + 24 * (i + 1)].strip()
    return table


def rng_pct(cell):
    lo, hi = re.match(r"([\d.]+)-([\d.]+)%", cell).groups()
    return float(lo), float(hi)


def lead_float(cell):
    return float(re.match(r"-?[\d.]+", cell).group(0))


def per_object_opp(path):
    """Saved per-object opportunity shares (ranks 1..8): [(object prefix, {eps: (est, lo, hi)})]."""
    text = open(path).read()
    text = text[text.find("4. SCHEDULER"):text.find("over the top")]
    out = []
    for blk in re.split(r"\n   (?=0x\w+\.\.  active)", text)[1:]:
        prefix = blk[:12]
        part = blk[blk.find("opportunity share [95% CI]:"):]
        rows = [l for l in part.splitlines()[1:] if re.match(r"\s+\d+\s", l)]
        cells = {r.split()[0]: re.findall(r"unanchored|\d+% \[\d+%, \d+%\]", r) for r in rows}
        eps_vals = {}
        for j, e in enumerate((0.0, 0.25, 0.5, 1.0)):
            row = cells["10"] if e == 0 else cells[max(cells, key=int)]
            c = row[j]
            eps_vals[e] = tuple(int(x) / 100 for x in re.findall(r"\d+", c)) if c != "unanchored" else None
        out.append((prefix, eps_vals))
    return out


# ------------------------------------------------------------------ figures

def window_gaps(ax, groups):
    """Thin vertical separators between windows (W1 | W2 + hours | W3 + hours)."""
    starts = [i for i, (g, _, _) in enumerate(groups) if g in ("W2", "W3")]
    for i in starts:
        ax.axvline(i - 0.5, color=GRID, lw=1.2, zorder=0)


def fig1(t, groups, src):
    n = len(groups)
    fig, axes = plt.subplots(1, 2, figsize=(max(11, 1.45 * n), 4.6), sharey=False)
    rows = [("contingency all: unused writes", "Unused declared writes\n(% of declared writes, successful txs)"),
            ("contingency all: unused fee share", "Unused share of attainable fee\n(%, successful txs)")]
    fee = {g: rng_pct(t[col][rows[1][0]]) for g, col, _ in groups}
    for ax, (key, ylabel) in zip(axes, rows):
        for i, (g, col, xl) in enumerate(groups):
            lo, hi = rng_pct(t[col][key])
            ax.errorbar(i, (lo + hi) / 2, yerr=[[(hi - lo) / 2], [(hi - lo) / 2]], fmt="none",
                        ecolor=C[g], elinewidth=3, capsize=6 if n > 6 else 9, capthick=2.5)
            ax.annotate(f"{lo:.0f}-\n{hi:.0f}%" if n > 6 else f"{lo:.0f}-{hi:.0f}%", (i, hi),
                        textcoords="offset points", xytext=(0, 5), ha="center", fontsize=8.5 if n > 6 else 10,
                        color=INK2)
        ax.set_xticks(range(n), [x for _, _, x in groups], fontsize=8 if n > 6 else 9.5)
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, 47)
        ax.set_xlim(-0.6, n - 0.4)
        ax.grid(axis="x", visible=False)
        window_gaps(ax, groups)
    rest = [v for g, v in fee.items() if g != "W1"]
    lo, hi = min(v[0] for v in rest), max(v[1] for v in rest)
    w1 = fee.get("W1")
    title = (f"The unused share of the attainable fee is {lo:.0f}-{hi:.0f}% in every hour of windows 2 and 3"
             + (f" (window 1: {w1[0]:.0f}-{w1[1]:.0f}%)" if w1 else ""))
    fig.suptitle(title, x=0.01, ha="left", fontsize=12.5)
    fig.tight_layout()
    save(fig, "fig1_contingency",
         "Share of declared shared-object writes that were never used (left) and their share of the attainable "
         "fee (right), drawn as a bar from the lower to the upper bound, for each window and each of its hours: "
         f"the fee share is {lo:.1f}-{hi:.1f}% in every window-2 and window-3 sample"
         + (f" and {w1[0]:.1f}-{w1[1]:.1f}% in window 1" if w1 else "") + "; the unused-write count varies more "
         "(its lower bound falls to 8% in the quiet window-3 hours).",
         [f"{src} rows 'contingency all: unused writes' and 'contingency all: unused fee share' (parsed from "
          f"section 1 of the mean_10_keep.txt outputs: {OUTPUTS[('W1', 'mean')]}, results/window2/full/, "
          f"results/window2/thirds/HH/, results/window3/full/, results/window3/hours/HH/)"])


def fig2_all(t):
    """All hourly samples: W1, the three W2 hours, the five W3 hours. Coloured by window
    (first three categorical slots, validated all-pairs for a scatter), each point labelled
    with its hour; Spearman rank correlation with load per panel."""
    pts = [("W1", "W1 Mon 0159-0248", "W1")] + [("W2", f"W2 {h}00-{h + 1}00", f"{h}:00") for h in (14, 15, 16)] \
        + [("W3", f"W3 {h}00-{h + 1}00", f"{h}:00") for h in (10, 11, 12, 13, 14)]
    pts = [p for p in pts if p[1] in t]
    specs = [("Sui-cancelled share of user txs (%)", "Sui cancellations",
              lambda c: float(re.search(r"\(([\d.]+)%\)", c["cancelled txs (share)"]).group(1))),
             ("Unused declared writes, midpoint (%)", "unused writes",
              lambda c: sum(rng_pct(c["contingency all: unused writes"])) / 2),
             ("Objects where no alpha works\n(capacity, eps 0.25, timing-aware CI low)", "no-alpha objects",
              lambda c: int(c["capacity: eps=0.25 no-alpha timing-aware (med/CI)"].split("/")[1]))]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))
    rhos, skipped = [], set()
    for ax, (ylabel, name, fn), tag in zip(axes, specs, "abc"):
        # a capacity run needs Sui cancellations to calibrate; an hour with none has no value ("-")
        have = [p for p in pts if "-" != t[p[1]].get("capacity: eps=0.25 no-alpha timing-aware (med/CI)")
                or tag != "c"]
        skipped.update(p[1] for p in pts if p not in have)
        xs = [float(t[col]["txs/checkpoint"].replace(",", "")) for _, col, _ in have]
        ys = [fn(t[col]) for _, col, _ in have]
        # the quiet W3 hours (load < 35) sit on top of each other: one label for the cluster
        quiet = [(lab, x, y) for (g, _, lab), x, y in zip(have, xs, ys) if g == "W3" and x < 35]
        for (g, _, lab), x, y in zip(have, xs, ys):
            ax.scatter(x, y, s=90, color=C[g], edgecolor="white", linewidth=2, zorder=3)
            if g == "W3" and x < 35:
                continue
            ax.annotate(lab, (x, y), textcoords="offset points", xytext=(7, 4), fontsize=9, color=INK2)
        if quiet:  # labelled to the left of the cluster, clear of W1 on its right
            lab = f"{quiet[0][0][:2]}-{quiet[-1][0]}" if len(quiet) > 1 else quiet[0][0]
            x = min(q[1] for q in quiet)
            y = sum(q[2] for q in quiet) / len(quiet)
            ax.annotate(lab, (x, y), textcoords="offset points", xytext=(-9, -3), ha="right", fontsize=9,
                        color=INK2)
            ax.set_xlim(left=5)
        rho, p = spearmanr(xs, ys)
        rhos.append((name, rho, p))
        ax.text(0.03, 0.96, f"Spearman ρ = {rho:+.2f} (p = {p:.2g}, n = {len(xs)})", transform=ax.transAxes,
                va="top", fontsize=10, color=INK)
        ax.set_xlabel("User txs per checkpoint")
        ax.set_ylabel(ylabel)
        ax.set_ylim(bottom=-0.04 * max(ys), top=max(ys) * 1.18)
        ax.set_title(f"({tag})", loc="left")
    handles = [plt.Line2D([], [], marker="o", ls="", color=C[g], markersize=9, label=lab)
               for g, lab in (("W1", "Window 1 (Mon 7 Dec)"), ("W2", "Window 2 hours (Thu 3 Dec)"),
                              ("W3", "Window 3 hours (Tue 1 Dec)"))]
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle(f"Outcomes against load, {len(pts)} hourly samples over 3 days", x=0.01, ha="left", fontsize=12.5)
    fig.tight_layout()
    corr = "; ".join(f"{n} ρ = {r:+.2f} (p = {p:.2g})" for n, r, p in rhos)
    save(fig, "fig2_load_vs_outcomes",
         "Load (user txs per checkpoint) against (a) Sui's cancelled share, (b) the unused-write midpoint and "
         "(c) objects where no allowed alpha deters the shill (capacity target, eps 0.25, timing-aware, CI lower "
         f"bound), one point per hour: window 1 (49 min), the three window-2 hours and the five window-3 hours. "
         f"Spearman rank correlation with load: {corr}. An association across {len(pts)} samples on 3 days; "
         "hours within a window are not independent, and the figure does not establish that load causes them."
         + (f" Panel (c) omits {', '.join(sorted(skipped))}: no Sui cancellations, so the capacity target cannot be "
            "calibrated." if skipped else ""),
         [f"{CMP_ALL} rows 'txs/checkpoint', 'cancelled txs (share)', 'contingency all: unused writes', "
          f"'capacity: eps=0.25 no-alpha timing-aware (med/CI)' (CI value after the slash), columns W1, "
          f"W2 14/15/16:00 and W3 10-14:00 (parsed from results/window2/thirds/HH/ and results/window3/hours/HH/)"])
    return rhos


def fig2(t):
    pts = [g for g in GROUPS if g[0] != "W2"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    specs = [("Sui-cancelled share of user txs (%)",
              lambda c: float(re.search(r"\(([\d.]+)%\)", c["cancelled txs (share)"]).group(1))),
             ("Unused declared writes, midpoint (%)",
              lambda c: sum(rng_pct(c["contingency all: unused writes"])) / 2),
             ("Objects where no alpha works\n(capacity, eps 0.25, timing-aware CI low)",
              lambda c: int(c["capacity: eps=0.25 no-alpha timing-aware (med/CI)"].split("/")[1]))]
    for ax, (ylabel, fn), tag in zip(axes, specs, "abc"):
        for g, col, _ in pts:
            x = float(t[col]["txs/checkpoint"])
            y = fn(t[col])
            ax.scatter(x, y, s=90, color=C[g], edgecolor="white", linewidth=2, zorder=3)
            ax.annotate(SHORT[g], (x, y), textcoords="offset points", xytext=(8, 4), fontsize=10, color=INK2)
        ax.set_xlabel("User txs per checkpoint")
        ax.set_ylabel(ylabel)
        ax.set_xlim(20, 95)
        ax.set_ylim(bottom=-0.04 * max(fn(t[c]) for _, c, _ in pts))
        ax.set_title(f"({tag})", loc="left")
    fig.suptitle("Higher load: more Sui cancellations and more objects without a deterring alpha; unused writes stay at 21-31%",
                 x=0.01, ha="left", fontsize=12.5)
    fig.tight_layout()
    save(fig, "fig2_load_vs_outcomes",
         "Load (user txs per checkpoint) against (a) Sui's cancelled share, (b) the unused-write midpoint and "
         "(c) objects where no allowed alpha deters the shill (capacity target, eps 0.25, timing-aware, CI lower "
         "bound), one point per window or hour. These outcomes are associated with load (4 samples, 2 days); "
         "the figure does not establish that load causes them.",
         [f"{CMP} rows 'txs/checkpoint', 'cancelled txs (share)', 'contingency all: unused writes', "
          f"'capacity: eps=0.25 no-alpha timing-aware (med/CI)' (CI value after the slash), columns W1 and the "
          f"three W2 hours"])


def fig3():
    fig, axes = plt.subplots(2, 2, figsize=(12, 5.6), sharex="col", sharey="row", gridspec_kw={"height_ratios": [2.2, 1]})
    spans = []
    for j, (w, g) in enumerate((("W1", "W1"), ("W2", "W2"))):
        d = json.load(open(f"{DATA}/burst_{w}.json"))
        n = len(d["price"])
        x = np.arange(n) + d["first_cp"]
        b0, b1 = d["burst_cp"]
        top, bot = axes[0][j], axes[1][j]
        for ax in (top, bot):
            ax.axvspan(b0, b1, color=GRID, alpha=0.6, lw=0)
        top.plot(x, d["price"], color=C[g], lw=1.6)
        top.set_yscale("log")
        top.axhline(1, color=INK2, ls=":", lw=1)
        top.set_title(f"{'Window 1' if w == 'W1' else 'Window 2'}: object {d['object'][:8]}..{d['object'][-4:]}",
                      loc="left")
        bot.bar(x, d["sui_cancelled"], width=1.0, color=C[g], lw=0)
        bot.set_xlabel("Checkpoint")
        bot.ticklabel_format(axis="x", style="plain", useOffset=False)
        bot.tick_params(axis="x", labelrotation=20)
        if j == 0:
            top.set_ylabel("OW-TFM price\n(x reference, log)")
            bot.set_ylabel("Sui-cancelled\ntxs / checkpoint")
        spans.append((top, (b0 + b1) / 2))
    for top, mid in spans:
        top.annotate("biggest cancellation burst", (mid, top.get_ylim()[1]), ha="center", va="top",
                     fontsize=9.5, color=INK2)
    fig.suptitle("Busiest object around its biggest cancellation burst (capacity target, eps 0.5)",
                 x=0.01, ha="left", fontsize=12.5)
    fig.tight_layout()
    save(fig, "fig3_burst_zoom",
         "OW-TFM price (log, capacity target, eps 0.5, 3-checkpoint deferral) on each window's busiest shared "
         "object, with Sui's congestion cancellations on that object per checkpoint below; shaded: its biggest "
         "cancellation burst, +-150 checkpoints shown; both panels share each row's y-axis. In window 2 the price "
         "never returns to the floor during the burst (minimum 14.1x reference over its 1,003 checkpoints; "
         "window 1's minimum is 3.1x over 247).",
         [f"{DATA}/burst_W1.json, {DATA}/burst_W2.json (figures_data.py: sui_owtfm.prices() on the capacity-"
          f"config demand of data/sui_353200000_12000_v2.jsonl and data/w2_full_sorted.jsonl; bursts from "
          f"sui_owtfm.burst_ranges())"])


def fig4(t, groups, src):
    # an hour with no Sui cancellations has no capacity run (nothing to calibrate on): skipped, noted
    skipped = [xl.replace("\n", " ") for g, col, xl in groups
               if t[col]["capacity: model/Sui cancelled, in-sample (top 10)"] == "-"]
    groups = [grp for grp in groups if t[grp[1]]["capacity: model/Sui cancelled, in-sample (top 10)"] != "-"]
    n = len(groups)
    fig, ax = plt.subplots(figsize=(max(9, 1.3 * n), 4.6))
    w = 0.36
    ratios = []
    for i, (g, col, xl) in enumerate(groups):
        ins = float(t[col]["capacity: model/Sui cancelled, in-sample (top 10)"])
        oos = lead_float(t[col]["capacity: model/Sui cancelled, out-of-sample"])
        ratios.append((ins, oos))
        ax.bar(i - w / 2 - 0.01, ins, w, color=C[g], edgecolor="white", linewidth=2)
        ax.bar(i + w / 2 + 0.01, oos, w, color="white", edgecolor=C[g], linewidth=2, hatch="///")
        for xpos, v in ((i - w / 2, ins), (i + w / 2, oos)):
            ax.annotate(f"{v:.2f}", (xpos, v), textcoords="offset points", xytext=(0, 4), ha="center",
                        fontsize=8.5 if n > 6 else 10, color=INK2, rotation=90 if n > 6 else 0,
                        va="bottom")
    ax.axhline(1.0, color=INK, ls="--", lw=1.2)
    ax.annotate("model = Sui", (n - 0.5, 1.0), textcoords="offset points", xytext=(-2, 4), ha="right",
                fontsize=10, color=INK2)
    ax.set_xticks(range(n), [x for _, _, x in groups], fontsize=8 if n > 6 else 9.5)
    ax.set_xlim(-0.6, n - 0.4)
    ax.set_ylim(0, max(max(r) for r in ratios) * 1.25)
    ax.set_ylabel("Model-cancelled / Sui-cancelled")
    ax.grid(axis="x", visible=False)
    window_gaps(ax, groups)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=INK2, edgecolor="white", label="in-sample (top 10 objects)"),
                       Patch(facecolor="white", edgecolor=INK2, hatch="///", label="out-of-sample (later bursts)")],
              loc="upper left")
    hi_in, lo_in, lo_all = max(r[0] for r in ratios), min(r[0] for r in ratios), min(min(r) for r in ratios)
    ax.set_title(f"The model misses in both directions: it over-predicts in quiet hours (up to {hi_in:.1f}x) "
                 f"and under-predicts under load (down to {lo_all:.2f}x)", loc="left", fontsize=12.5)
    note = (f"Not shown: {', '.join(skipped)} (no Sui cancellations, so the capacity target cannot be calibrated)."
            if skipped else "")
    if note:
        fig.text(0.01, -0.02, note, ha="left", va="top", fontsize=9.5, color=INK2)
    fig.tight_layout()
    save(fig, "fig4_model_vs_sui",
         "Ratio of model-cancelled to Sui-cancelled compute (capacity target, eps 0.5), in-sample on the 10 most-"
         "cancelled objects and out-of-sample with the budget calibrated on the first burst only; dashed: "
         f"perfect agreement. In-sample the model over-predicts in the quiet window-3 hours (up to {hi_in:.2f}x) "
         f"and under-predicts in busy samples (down to {lo_in:.2f}x); out of sample it under-predicts everywhere "
         f"except window 1 (down to {lo_all:.2f}x). " + note,
         [f"{src} rows 'capacity: model/Sui cancelled, in-sample (top 10)' and 'capacity: model/Sui cancelled, "
          f"out-of-sample' (parsed from sections 6 and 6b of the capacity_primary.txt outputs)"])


def mode_legend(ax):
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color=INK2, ls="-", marker="o", label="capacity target"),
                       Line2D([], [], color=INK2, ls="--", marker="s", label="mean target")], loc="upper right")


def eps0_footnote(fig):
    fig.text(0.01, -0.02, "Hollow markers, eps = 0: unanchored, 10-block horizon (not comparable with eps > 0, "
             "which use the full 2,000-block horizon).", ha="left", va="top", fontsize=10, color=INK2)


def fig5(t):
    eps = [0.0, 0.25, 0.5, 1.0]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), sharey=True)
    for ax, (w, col) in zip(axes, (("W1", "W1 Mon 0159-0248"), ("W2", "W2 full 1400-1700"))):
        for mode, ls, mk in (("capacity", "-", "o"), ("mean", "--", "s")):
            ys = [int(t[col][f"{mode}: eps={e} no-alpha timing-aware (med/CI)"].split("/")[1]) for e in eps]
            ax.plot(eps[1:], ys[1:], ls=ls, marker=mk, color=C[w], markeredgecolor="white", markeredgewidth=1.5)
            ax.plot(eps[:1], ys[:1], ls="none", marker=mk, markerfacecolor="white", markeredgecolor=C[w],
                    markeredgewidth=2)
        ax.set_xticks(eps)
        ax.set_xlabel("Demand elasticity eps")
        ax.set_title("Window 1" if w == "W1" else "Window 2 (full)", loc="left")
    axes[0].set_ylabel("Objects (of top 50) where\nno alpha works (CI lower bound)")
    mode_legend(axes[1])
    eps0_footnote(fig)
    fig.suptitle("Shill incentives fall with elasticity and vanish at eps = 1; under heavy load some objects have no deterring alpha",
                 x=0.01, ha="left", fontsize=12.5)
    fig.tight_layout()
    save(fig, "fig5a_shill_vs_eps",
         "Top-50 objects on which no allowed alpha deters the scheduler's shill (timing-aware injections, "
         "95% CI lower bound of the break-even alpha above 1), by elasticity, for the capacity and mean targets. "
         "eps = 0 (hollow, unconnected) is unanchored and evaluated at a 10-block horizon only, eps > 0 at 2,000 "
         "blocks, so it is not comparable with the others.",
         [f"{CMP} rows '<mode>: eps=<e> no-alpha timing-aware (med/CI)' (value after the slash), columns W1 and "
          f"W2 full (from section 4 of the four primary outputs)"])

    # second version: top-10 objects by demand
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), sharey=True)
    boot = np.random.default_rng(7)
    sources = []
    for ax, w in zip(axes, ("W1", "W2")):
        for mode, ls, mk, dx in (("capacity", "-", "o", -0.012), ("mean", "--", "s", 0.012)):
            saved = per_object_opp(OUTPUTS[(w, mode)])[:8]
            extra = json.load(open(f"{DATA}/shill_top10_{w}_{mode}.json"))
            extra = sorted(extra.values(), key=lambda v: v["0.25"]["rank"])
            objs = [v for _, v in saved] + [{float(e): tuple(r["opp"]) for e, r in x.items()} for x in extra]
            sources += [OUTPUTS[(w, mode)], f"{DATA}/shill_top10_{w}_{mode}.json"]
            med, lo, hi = [], [], []
            for e in eps:
                vals = np.array([o[e][0] for o in objs if o[e] is not None])
                bs = np.median(vals[boot.integers(0, vals.size, size=(1000, vals.size))], axis=1)
                med.append(100 * np.median(vals))
                lo.append(100 * np.percentile(bs, 2.5))
                hi.append(100 * np.percentile(bs, 97.5))
            x = np.array(eps) + dx
            err = np.array([np.array(med) - lo, np.array(hi) - med])
            ax.errorbar(x[1:], med[1:], yerr=err[:, 1:], ls=ls, marker=mk, color=C[w],
                        capsize=5, elinewidth=1.5, markeredgecolor="white", markeredgewidth=1.5)
            ax.errorbar(x[:1], med[:1], yerr=err[:, :1], ls="none", marker=mk, color=C[w], capsize=5,
                        elinewidth=1.5, markerfacecolor="white", markeredgecolor=C[w], markeredgewidth=2)
        ax.set_xticks(eps)
        ax.set_xlabel("Demand elasticity eps")
        ax.set_title("Window 1" if w == "W1" else "Window 2 (full)", loc="left")
        ax.set_ylim(0, 100)
    axes[0].set_ylabel("Opportunity share, top-10 objects\n(median %, 95% CI over objects)")
    mode_legend(axes[1])
    eps0_footnote(fig)
    fig.suptitle("Opportunity on the ten busiest objects falls with elasticity but stays above zero even at eps = 1",
                 x=0.01, ha="left", fontsize=12.5)
    fig.tight_layout()
    save(fig, "fig5b_opportunity_top10",
         "Share of random injection blocks in which no allowed alpha deters the shill, median over the 10 "
         "busiest objects by demand (eps 0 at a 10-block horizon, eps > 0 at the full 2,000-block horizon); "
         "error bars: 95% bootstrap CI over the 10 objects. The eps = 0 point (hollow, unconnected) uses the "
         "shorter horizon and is not comparable with eps > 0.",
         sorted(set(sources)) + ["ranks 1-8 from the per-object 'opportunity share [95% CI]' tables; ranks 9-10 "
                                 "from figures_data.py with the same seed scheme and 500 trials"])


def fig6(t):
    fig, ax = plt.subplots(figsize=(9, 4.4))
    bins = np.logspace(np.log10(0.9), np.log10(1000), 70)
    for w in ("W1", "W2"):
        pi = np.load(f"{DATA}/pi_{w}.npy")
        ax.hist(np.clip(pi, bins[0], bins[-1]), bins=bins, histtype="step", lw=2, color=C[w],
                weights=np.full(pi.size, 100 / pi.size), label=f"{'Window 1' if w == 'W1' else 'Window 2'} "
                f"(n = {pi.size:,})")
    ax.set_xscale("log")
    for v, lab in ((1.2, "median 1.2"), (5, "mean 5"), (16, "p95 16")):
        ax.axvline(v, color=INK2, ls="--", lw=1.2)
        ax.annotate(f"Ethereum {lab}", (v, ax.get_ylim()[1]), rotation=90, ha="left", va="top", fontsize=9.5,
                    color=INK2, xytext=(3, 0), textcoords="offset points")
    ax.set_xlabel("Priority pi = gas price / reference gas price (log)")
    ax.set_ylabel("Share of user txs (%)")
    ax.legend(loc="center right")
    ax.set_title("Most Sui txs pay the reference price; the tail is heavier in window 2", loc="left", fontsize=12.5)
    fig.tight_layout()
    save(fig, "fig6_priority",
         "Distribution of priority pi over all user transactions in each window (log x), with the paper's "
         "Ethereum median, mean and p95 marked.",
         [f"{DATA}/pi_W1.npy, {DATA}/pi_W2.npy (figures_data.py: sui_owtfm.load() pi, mean config with "
          f"cancelled txs kept; summary checked against section 5 of {OUTPUTS[('W1', 'mean')]} and "
          f"{OUTPUTS[('W2', 'mean')]})",
          "Ethereum values (median 1.2, mean 5, p95 16): the paper, as quoted in sui_owtfm.py section 5"])


def fig7():
    fig = plt.figure(figsize=(13, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 0.62], wspace=0.45)
    ax0 = fig.add_subplot(gs[0])
    ax1 = fig.add_subplot(gs[1], sharey=ax0)
    for ax, w in ((ax0, "W1"), (ax1, "W2")):
        rows = [r for r in json.load(open(f"{DATA}/objects_{w}.json")) if r["declaring"] >= 200]
        x = np.array([r["rank"] for r in rows])
        y = np.array([100 * r["failed_share"] for r in rows])
        s = np.array([r["declaring"] for r in rows])
        ax.scatter(x, y, s=8 + 160 * np.sqrt(s / s.max()), color=C[w], alpha=0.45, edgecolor="white",
                   linewidth=0.6)
        ax.set_xscale("log")
        ax.set_xlabel("Demand rank of object (log)")
        ax.set_title(f"{'Window 1' if w == 'W1' else 'Window 2'}: {len(rows):,} objects\n"
                     f"(all with >= 200 txs declaring them mutable)", loc="left", fontsize=11.5)
        ax.set_ylim(-3, 103)
    ax0.set_ylabel("Failed share of declaring txs (%)")
    ax2 = fig.add_subplot(gs[2])
    line = [l for l in open(FAILED) if l.startswith("By shape:")][0]
    shares = {k.strip(): int(v) for k, v in re.findall(r"([^;:]+?) (\d+)%", line.split(":", 1)[1])}
    arb = shares["arbitrage-shaped (flash swap or swaps on >= 2 packages)"]
    obf = shares["obfuscated bot contract (1-2 letter module/function names)"]
    other = 100 - arb - obf
    cats = [("Obfuscated\nbot contract\n(inferred)", obf), ("Arbitrage-\nshaped", arb), ("Other", other)]
    ax2.barh(range(3), [v for _, v in cats], color=C["W2"], height=0.6, edgecolor="white", linewidth=2)
    for i, (_, v) in enumerate(cats):
        ax2.annotate(f"{v}%", (v, i), textcoords="offset points", xytext=(5, 0), va="center", fontsize=11,
                     color=INK2)
    ax2.set_yticks(range(3), [c for c, _ in cats])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 60)
    ax2.set_xlabel("% of 600 sampled failed txs")
    ax2.set_title("W2 top-20 failed objects", loc="left", fontsize=11.5)
    ax2.grid(axis="y", visible=False)
    fig.suptitle("High failure rates sit on busy DEX pools and bot accounts, and look like failed arbitrage",
                 x=0.01, y=1.04, ha="left", fontsize=12.5)
    save(fig, "fig7_failed",
         "Left: every shared object declared mutable by >= 200 txs in the window (474 in window 1, 1,000 in window 2), demand rank vs failed share (marker area ~ declaring "
         "txs). Right: shape of 600 sampled failed txs on window 2's 20 highest-failed-share objects.",
         [f"{DATA}/objects_W1.json, {DATA}/objects_W2.json (figures_data.py: sui_owtfm.object_stats() and the "
          f"section-2 demand ranking, mean config)",
          f"{FAILED} line 'By shape:' ('Other' = single-package swap + other + opaque)"])


def fig9():
    """Declared vs actually written shared-object writes per checkpoint, one point per hour (W1 whole), from
    writes_per_minute.py's per-minute counts summed by UTC hour."""
    from matplotlib.patches import Patch
    pts = []  # (colour key, tick label, window, checkpoints, declared, written amb=written, written amb=unused)
    for w in ("W1", "W2", "W3"):
        hours = {}
        for r in json.load(open(f"{DATA}/writes_{w}.json"))["minutes"]:
            h = hours.setdefault("all" if w == "W1" else r["minute"][:2], [0, 0, 0, 0])
            for i, k in enumerate(("checkpoints", "declared", "written_amb_written", "written_amb_unused")):
                h[i] += r[k]
        for h, v in hours.items():
            label = "W1\n7 Dec" if w == "W1" else f"{w}\n{h}:00"
            pts.append((w, label, w, *v))
    # load (user txs per checkpoint) for each point, from the comparison table, shown under its tick label
    t_all = comparison(CMP_ALL)
    cols = ["W1 Mon 0159-0248"] + [f"{p[2]} {p[1][-5:-3]}00-{int(p[1][-5:-3]) + 1}00" for p in pts[1:]]
    loads = [float(t_all[c]["txs/checkpoint"]) for c in cols]
    x = np.arange(len(pts))
    dec = np.array([p[4] / p[3] for p in pts])
    hi = np.array([p[5] / p[3] for p in pts])  # written, ambiguous counted as written
    lo = np.array([p[6] / p[3] for p in pts])  # written, ambiguous counted as unused
    fig, ax = plt.subplots(figsize=(12, 5))
    for w in ("W1", "W2", "W3"):
        idx = [i for i, p in enumerate(pts) if p[2] == w]
        # lines join hours within a window only; a lone point (W1) is drawn as a short flat segment
        xs = x[idx] if len(idx) > 1 else np.array([x[idx[0]] - 0.22, x[idx[0]] + 0.22])
        rep = (lambda a: a[idx]) if len(idx) > 1 else (lambda a: np.repeat(a[idx], 2))
        # % of declared writable: declared = 100%; unused band from ambiguous-as-written to ambiguous-as-unused
        un_lo, un_hi = 100 * (1 - hi / dec), 100 * (1 - lo / dec)
        ax.fill_between(xs, rep(un_lo), rep(un_hi), color=C[w], alpha=0.35, lw=0, zorder=2)
        ax.plot(xs, rep((un_lo + un_hi) / 2), color=C[w], lw=2, zorder=3)
        ax.scatter(x[idx], ((un_lo + un_hi) / 2)[idx], s=36, color=C[w], edgecolor="white", linewidth=1.5, zorder=4)
    un_lo, un_hi = 100 * (1 - hi / dec), 100 * (1 - lo / dec)
    for i in range(len(pts)):
        u_lo, u_hi = 100 * (1 - hi[i] / dec[i]), 100 * (1 - lo[i] / dec[i])
        ax.annotate(f"{u_lo:.0f}-{u_hi:.0f}%", (x[i], un_hi[i]), textcoords="offset points", xytext=(0, 6),
                    ha="center", fontsize=9.5, color=INK2, zorder=5)
    for i in range(1, len(pts)):
        if pts[i][2] != pts[i - 1][2]:
            ax.axvline(i - 0.5, color=GRID, lw=1.2, zorder=0)
    ax.set_xticks(x, [f"{p[1]}\n{ld:.0f} tx/cp" for p, ld in zip(pts, loads)], fontsize=9.5)
    ax.set_xlim(-0.6, len(pts) - 0.4)
    ax.set_ylim(0, 45)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(decimals=0))
    ax.set_ylabel("Declared-but-unused writes\n(% of declared writable, successful txs)")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[plt.Line2D([], [], color=INK2, lw=2, marker="o", markersize=6, label="midpoint"),
                       Patch(facecolor=INK2, alpha=0.35, label="low-high (ambiguous flags as written / unused)")],
              loc="upper right", fontsize=10)
    rho = spearmanr(loads, (un_lo + un_hi) / 2)[0]
    ax.set_title(f"{un_lo.min():.0f}-{un_hi.max():.0f}% of declared writes go unused every hour; within each window "
                 "the share rises with load", loc="left", fontsize=12.5)
    fig.tight_layout()
    gap_lo, gap_hi = dec - hi, dec - lo
    save(fig, "fig9_declared_vs_written",
         "Declared-but-unused writes as a share of declared writable shared objects in successful txs, one point "
         "per UTC hour (window 1: its 49 minutes), with each hour's load (user txs per checkpoint) under its label; "
         "line = midpoint, band = ambiguous written flags counted as written / unused. Labels and band edges are "
         f"identical to fig 1's left panel. Spearman rho between load and the midpoint = {rho:+.2f} (n = 9): within "
         "each window the share rises with load, while window 1 sits above the trend for its load. Lines join "
         "hours within a window only.",
         [f"{DATA}/writes_W1.json, writes_W2.json, writes_W3.json (writes_per_minute.py), summed by UTC hour; the "
          f"unused shares equal {CMP_ALL} row 'contingency all: unused writes'"])
    return [(p[1].replace(chr(10), " "), 100 * (1 - hi[i] / dec[i]), 100 * (1 - lo[i] / dec[i]))
            for i, p in enumerate(pts)]


def overdecl_summary():
    """overdeclaration.md summary table (first-call keying) -> [(window, bound, unused, over, contingent, small)],
    all as % of declared writes (the file gives shares of the unused; multiplied out here)."""
    text = open(OVERDECL).read()
    text = text[text.find("## Summary"):]
    rows = []
    for m in re.finditer(r"^\| (W\d)[^|]*\| (lower|upper) \| ([\d.]+)% \| ([\d.]+)% \| ([\d.]+)% \| ([\d.]+)% \|$",
                         text, re.M):
        w, bound, unused, *shares = m.groups()
        u = float(unused)
        rows.append((w, bound, u, *(u * float(s) / 100 for s in shares)))
    return rows


def fig8():
    from matplotlib.patches import Patch
    rows = overdecl_summary()
    labels = {"W1": "Window 1\nMon 7 Dec", "W2": "Window 2\nThu 3 Dec", "W3": "Window 3\nTue 1 Dec"}
    fig, ax = plt.subplots(figsize=(9.5, 5))
    w, ticks = 0.36, []
    for i, win in enumerate(("W1", "W2", "W3")):
        for j, bound in enumerate(("lower", "upper")):
            _, _, u, over, cont, small = next(r for r in rows if r[0] == win and r[1] == bound)
            x = i + (j - 0.5) * (w + 0.06)
            ax.bar(x, over, w, color="white", edgecolor=C[win], linewidth=2, hatch="///")
            ax.bar(x, cont, w, bottom=over, color=C[win], edgecolor="white", linewidth=2)
            ax.bar(x, small, w, bottom=over + cont, color=SMALL, edgecolor="white", linewidth=2)
            ax.annotate(f"{u:.0f}%", (x, u), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=10,
                        color=INK)
            ax.annotate(f"{over:.1f}", (x, over / 2), ha="center", va="center", fontsize=9, color=INK,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
            ax.annotate(f"{cont:.1f}", (x, over + cont / 2), ha="center", va="center", fontsize=9, color="white")
            ticks.append((x, "low" if bound == "lower" else "high"))
    ax.set_xticks([x for x, _ in ticks], [lab for _, lab in ticks], fontsize=10)
    for i, win in enumerate(("W1", "W2", "W3")):
        ax.annotate(labels[win], (i, 0), xycoords=("data", "axes fraction"), textcoords="offset points",
                    xytext=(0, -24), ha="center", va="top", fontsize=10.5, color=INK)
    ax.set_ylabel("Unused declared writes\n(% of all declared writes, successful txs)")
    ax.set_ylim(0, 42)
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Patch(facecolor=INK2, edgecolor="white", label="contingent (group sometimes writes)"),
                       Patch(facecolor="white", edgecolor=INK2, hatch="///",
                             label="over-declaration (group never writes)"),
                       Patch(facecolor=SMALL, edgecolor="white", label="small groups (< 20 txs)")],
              loc="upper right", fontsize=10)
    ax.set_title("Most unused writes are genuine contingency; over-declaration is a small steady floor",
                 loc="left", fontsize=12.5)
    fig.tight_layout()
    over_lo = [r[3] for r in rows if r[1] == "lower"]
    over_hi = [r[3] for r in rows if r[1] == "upper"]
    cont_share = [r[4] / r[2] for r in rows]
    save(fig, "fig8_contingency_vs_overdeclaration",
         "Unused declared writes as % of all declared writes in successful txs, split by (first non-framework "
         "MoveCall, mutable shared object) group: never writes the object in >= 20 txs (over-declaration, hatched), "
         "sometimes writes it (contingent, solid), or fewer than 20 txs (grey); low and high estimates count "
         f"ambiguous written flags as written / unused. Over-declaration is {min(over_lo):.1f}-{max(over_lo):.1f} "
         f"points (low) and {min(over_hi):.1f}-{max(over_hi):.1f} (high) in every window; contingency is "
         f"{min(cont_share):.0%}-{max(cont_share):.0%} of the unused writes and is the part that varies.",
         [f"{OVERDECL} section 'Summary (first-call keying)': unused / declared and the three shares of the "
          f"unused (multiplied out to % of declared); computed by overdeclaration.py from the window data files "
          f"and data/calls_w1.jsonl, data/calls_w2.jsonl"])


def main():
    t = comparison()
    t_all = comparison(CMP_ALL) if os.path.exists(CMP_ALL) else None
    if t_all:
        fig1(t_all, GROUPS_ALL, CMP_ALL)
    else:
        fig1(t, GROUPS, CMP)
    if t_all:
        rhos = fig2_all(t_all)
        with open("results/window3/fig2_correlations.txt", "w") as f:
            f.write("Spearman rank correlation with load (user txs per checkpoint), hourly samples\n")
            f.writelines(f"{n}: rho = {r:+.3f}, p = {p:.3g}\n" for n, r, p in rhos)
    else:
        fig2(t)
    fig3()
    fig4(t_all, GROUPS_ALL, CMP_ALL) if t_all else fig4(t, GROUPS, CMP)
    fig5(t)
    fig6(t)
    fig7()
    if os.path.exists(OVERDECL):
        fig8()
    if all(os.path.exists(f"{DATA}/writes_{w}.json") for w in ("W1", "W2", "W3")):
        for label, u_lo, u_hi in fig9():
            print(f"    {label}: unused {u_lo:.1f}-{u_hi:.1f}%")
    with open(f"{OUT}/CAPTIONS.md", "w") as f:
        f.write("# Figure captions and sources\n\n")
        for name, cap, srcs in CAPTIONS:
            f.write(f"## {name}\n\n{cap}\n\nSources:\n" + "".join(f"- {s}\n" for s in srcs) + "\n")


if __name__ == "__main__":
    main()
