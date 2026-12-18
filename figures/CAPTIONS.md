# Figure captions and sources

## fig1_contingency

Share of declared shared-object writes that were never used (left) and their share of the attainable fee (right), drawn as a bar from the lower to the upper bound, for each window and each of its hours: the fee share is 18.4-22.1% in every window-2 and window-3 sample and 13.0-21.3% in window 1; the unused-write count varies more (its lower bound falls to 8% in the quiet window-3 hours).

Sources:
- results/window3/comparison_all.txt rows 'contingency all: unused writes' and 'contingency all: unused fee share' (parsed from section 1 of the mean_10_keep.txt outputs: results/clock3/mean_10_keep.txt, results/window2/full/, results/window2/thirds/HH/, results/window3/full/, results/window3/hours/HH/)

## fig2_load_vs_outcomes

Load (user txs per checkpoint) against (a) Sui's cancelled share, (b) the unused-write midpoint and (c) objects where no allowed alpha deters the shill (capacity target, eps 0.25, timing-aware, CI lower bound), one point per hour: window 1 (49 min), the three window-2 hours and the five window-3 hours. Spearman rank correlation with load: Sui cancellations ρ = +0.92 (p = 0.00051); unused writes ρ = +0.73 (p = 0.025); no-alpha objects ρ = +0.90 (p = 0.0021). An association across 9 samples on 3 days; hours within a window are not independent, and the figure does not establish that load causes them. Panel (c) omits W3 1000-1100: no Sui cancellations, so the capacity target cannot be calibrated.

Sources:
- results/window3/comparison_all.txt rows 'txs/checkpoint', 'cancelled txs (share)', 'contingency all: unused writes', 'capacity: eps=0.25 no-alpha timing-aware (med/CI)' (CI value after the slash), columns W1, W2 14/15/16:00 and W3 10-14:00 (parsed from results/window2/thirds/HH/ and results/window3/hours/HH/)

## fig3_burst_zoom

OW-TFM price (log, capacity target, eps 0.5, 3-checkpoint deferral) on each window's busiest shared object, with Sui's congestion cancellations on that object per checkpoint below; shaded: its biggest cancellation burst, +-150 checkpoints shown; both panels share each row's y-axis. In window 2 the price never returns to the floor during the burst (minimum 14.1x reference over its 1,003 checkpoints; window 1's minimum is 3.1x over 247).

Sources:
- figures/data/burst_W1.json, figures/data/burst_W2.json (figures_data.py: sui_owtfm.prices() on the capacity-config demand of data/sui_353200000_12000_v2.jsonl and data/w2_full_sorted.jsonl; bursts from sui_owtfm.burst_ranges())

## fig4_model_vs_sui

Ratio of model-cancelled to Sui-cancelled compute (capacity target, eps 0.5), in-sample on the 10 most-cancelled objects and out-of-sample with the budget calibrated on the first burst only; dashed: perfect agreement. In-sample the model over-predicts in the quiet window-3 hours (up to 2.24x) and under-predicts in busy samples (down to 0.19x); out of sample it under-predicts everywhere except window 1 (down to 0.12x). Not shown: W3 10:00 (no Sui cancellations, so the capacity target cannot be calibrated).

Sources:
- results/window3/comparison_all.txt rows 'capacity: model/Sui cancelled, in-sample (top 10)' and 'capacity: model/Sui cancelled, out-of-sample' (parsed from sections 6 and 6b of the capacity_primary.txt outputs)

## fig5a_shill_vs_eps

Top-50 objects on which no allowed alpha deters the scheduler's shill (timing-aware injections, 95% CI lower bound of the break-even alpha above 1), by elasticity, for the capacity and mean targets. eps = 0 (hollow, unconnected) is unanchored and evaluated at a 10-block horizon only, eps > 0 at 2,000 blocks, so it is not comparable with the others.

Sources:
- results/window2/comparison_full.txt rows '<mode>: eps=<e> no-alpha timing-aware (med/CI)' (value after the slash), columns W1 and W2 full (from section 4 of the four primary outputs)

## fig5b_opportunity_top10

Share of random injection blocks in which no allowed alpha deters the shill, median over the 10 busiest objects by demand (eps 0 at a 10-block horizon, eps > 0 at the full 2,000-block horizon); error bars: 95% bootstrap CI over the 10 objects. The eps = 0 point (hollow, unconnected) uses the shorter horizon and is not comparable with eps > 0.

Sources:
- figures/data/shill_top10_W1_capacity.json
- figures/data/shill_top10_W1_mean.json
- figures/data/shill_top10_W2_capacity.json
- figures/data/shill_top10_W2_mean.json
- results/clock3/capacity_primary.txt
- results/clock3/mean_10_keep.txt
- results/window2/full/capacity_primary.txt
- results/window2/full/mean_10_keep.txt
- ranks 1-8 from the per-object 'opportunity share [95% CI]' tables; ranks 9-10 from figures_data.py with the same seed scheme and 500 trials

## fig6_priority

Distribution of priority pi over all user transactions in each window (log x), with the paper's Ethereum median, mean and p95 marked.

Sources:
- figures/data/pi_W1.npy, figures/data/pi_W2.npy (figures_data.py: sui_owtfm.load() pi, mean config with cancelled txs kept; summary checked against section 5 of results/clock3/mean_10_keep.txt and results/window2/full/mean_10_keep.txt)
- Ethereum values (median 1.2, mean 5, p95 16): the paper, as quoted in sui_owtfm.py section 5

## fig7_failed

Left: every shared object declared mutable by >= 200 txs in the window (474 in window 1, 1,000 in window 2), demand rank vs failed share (marker area ~ declaring txs). Right: shape of 600 sampled failed txs on window 2's 20 highest-failed-share objects.

Sources:
- figures/data/objects_W1.json, figures/data/objects_W2.json (figures_data.py: sui_owtfm.object_stats() and the section-2 demand ranking, mean config)
- results/window2/failed_objects.md line 'By shape:' ('Other' = single-package swap + other + opaque)

## fig8_contingency_vs_overdeclaration

Unused declared writes as % of all declared writes in successful txs, split by (first non-framework MoveCall, mutable shared object) group: never writes the object in >= 20 txs (over-declaration, hatched), sometimes writes it (contingent, solid), or fewer than 20 txs (grey); low and high estimates count ambiguous written flags as written / unused. Over-declaration is 2.2-3.7 points (low) and 9.1-15.6 (high) in every window; contingency is 57%-88% of the unused writes and is the part that varies.

Sources:
- results/window3/overdeclaration.md section 'Summary (first-call keying)': unused / declared and the three shares of the unused (multiplied out to % of declared); computed by overdeclaration.py from the window data files and data/calls_w1.jsonl, data/calls_w2.jsonl

## fig9_declared_vs_written

Declared-but-unused writes as a share of declared writable shared objects in successful txs, one point per UTC hour (window 1: its 49 minutes), with each hour's load (user txs per checkpoint) under its label; line = midpoint, band = ambiguous written flags counted as written / unused. Labels and band edges are identical to fig 1's left panel. Spearman rho between load and the midpoint = +0.73 (n = 9): within each window the share rises with load, while window 1 sits above the trend for its load. Lines join hours within a window only.

Sources:
- figures/data/writes_W1.json, writes_W2.json, writes_W3.json (writes_per_minute.py), summed by UTC hour; the unused shares equal results/window3/comparison_all.txt row 'contingency all: unused writes'

