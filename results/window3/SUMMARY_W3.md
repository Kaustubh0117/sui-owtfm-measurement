# Window 3: OW-TFM on Sui, holds / changes

- **Window 3:** Tue 2026-12-01 10:00:00–14:59:59 UTC, checkpoints 351,160,628 to 351,234,706 (74,079, contiguous, gRPC).
- **Hours:** 10, 11, 12, 13, 14 UTC, about 14.8k checkpoints each.
- **Configs:** the window-2 runs (corrected clock, max-defer 3, 500 trials, seed 7): mean (`--target-scale 1.0 --keep-cancelled`) and capacity (`--keep-cancelled --impute-cancelled`).
- **Tables:** `comparison_w3.txt` (window 3 and its hours vs window 1) and `comparison_all.txt` (every window and hour).

Every run exited 0 except capacity mode at 10:00. That hour had **zero** Sui cancellations, so the capacity target has nothing to calibrate on; its cells are "-" and it is left out of fig2 (c).

## The window in one line

Window 3 is **quiet for four hours and busy for one**:
- 10:00–14:00: 22–26 user txs/checkpoint, below window 1's 31.
- 14:00: 47 txs/checkpoint, with 2.7% cancelled, which is window-2-like.

The full-window figures mostly reflect the four quiet hours.

## Verdicts

| Finding (windows 1–2) | Window 3 (full; quiet hours / 14:00) | Verdict |
|---|---|---|
| Unused share of attainable fee 13–22% | 19.6–21.5% (every hour 18–22%) | **holds**: the most stable number: 18–22% in every W2 and W3 sample; window 1 is 13–21% |
| Unused declared writes 20–37% | 10.1–22.6% (8–23% / 13–23%) | upper bound **holds** (~22–23%); lower bound **changes** (10% vs 20–24%): see the split below |
| Contingency robust to spam cutoffs | same at >30% and >50% | **holds** |
| Failed-tx share 20–22% | 12.0% (8–10% / 19.1%) | **changes**: tracks load; the busy hour is back at ~20% |
| Sui cancellations rise with load (0.67% W1, 3.0% W2) | 1.01% overall (0–0.33% / 2.73%) | **holds**; ρ = +0.92 over 9 hourly samples |
| On some objects no allowed α deters the shill at ε > 0 | full window: capacity ε=0.25 2/50, mean 0/50; 14:00: capacity 6/50 random, 8/50 timing-aware; mean 8/50 timing-aware | **holds where loaded**, near zero when quiet; ρ = +0.90 with load (capacity, ε=0.25) |
| Every object has a deterring α at ε = 1 | 0/50 in every run | **holds** (0 in every run, all 3 windows and every hour) |
| Mean mode: ε = 0 knife-edge (W1 92%, W2 40% of top 50 cross 10⁶) | 6% (4–8% / 16%) | **changes**: much less unanchored |
| Mean mode: median opportunity share (W1 34%, W2 0%) | 0% in every run | **changes** vs W1; matches W2 |
| Top-10 objects' share of demand (W1 16%, W2 9%) | 7.0% | **changes**: demand is as spread out as W2's, not concentrated like W1's |
| π median ~1.01; mean 3.98 / 7.49 | median 1.00, mean 3.69 (2.5–3.5 / 5.2) | median **holds**; mean tracks load |
| Model under-predicts Sui cancellations under load | capacity, in-sample: 1.2–2.2× at quiet hours, 0.37× at 14:00; out-of-sample 0.21× | **holds**, and the other direction now shows too: the model *over*-predicts when quiet |
| Old clock (max-defer 10) | not run (not in the window-2 config set) | — |

## Window 1 vs window 3: similar load, different results

Window 1 (31 txs/checkpoint) and the quiet window-3 hours (22–26) have similar load, but window 1's mean-mode results were far more extreme:

| | Window 1 | Window 3, quiet hours |
|---|---|---|
| Knife-edge at ε = 0 | 92% | 4–8% |
| Median opportunity | 34% | 0% |
| Lower-bound unused writes | 24% | 8–9% |

What differs is concentration: window 1's top-10 objects took 16% of demand, against 7% here. So **load alone doesn't explain window 1**. Window 1 is one 49-minute sample, early Monday UTC, and its headline mean-mode numbers look like the outlier, not the baseline. The fee-share headline is unaffected.

## Over-declaration vs contingency (`overdeclaration.md`)

**Method:**
- Successful txs are grouped by (function, shared object declared mutable).
- The function is the first non-framework MoveCall; grouping by the full call sequence gives the same split to within about 3 points.
- A group with at least 20 txs that **never** writes the object counts as over-declaration; one that **sometimes** writes it counts as contingent.
- Groups under 20 txs hold 0.4–1.4% of unused writes, so they are negligible.
- Check: the unused / declared totals reproduce each window's headline exactly.

**Results.** Shares of all unused declared writes; in brackets, as a share of all declared writes.

| Window | Bound | Unused / declared | Over-declaration | Contingent |
|---|---|---|---|---|
| W1 Mon 7 Dec | lower | 24.3% | 13.5% (3.3 pts) | 85.1% (20.7 pts) |
| W1 | upper | 37.4% | 41.8% (15.6 pts) | 57.0% (21.3 pts) |
| W2 Thu 3 Dec | lower | 19.8% | 11.3% (2.2 pts) | 88.3% (17.5 pts) |
| W2 | upper | 29.4% | 30.8% (9.1 pts) | 68.8% (20.2 pts) |
| W3 Tue 1 Dec | lower | 10.1% | 37.0% (3.7 pts) | 61.8% (6.2 pts) |
| W3 | upper | 22.6% | 42.2% (9.5 pts) | 57.1% (12.9 pts) |

**Reading:**
- **Over-declaration is a small, steady floor:**
  - 2–4% of all declared writes at the lower bound, 9–16% at the upper, in every window.
  - It is dominated by a few bots that always declare pools mutable and never write them.
  - The obfuscated `0xc72126..::h86261::h8b64d` (on many pools) and `0x922d9f..::entrypoint` lead in every window.
  - Window 1 also has a `quoter::requote`, and window 3 the perps `clearing_house` start_session / try_cancel_orders calls.
- **Contingency is most of the headline, and it is what moves:**
  - At the lower bound it ranges from 6 points (window 3) to 21 (window 1).
  - Window 3's lower headline (10% vs 20–24%) is almost entirely a smaller contingent part: fewer trades that might have written and didn't.
- **Reading for OW-TFM:**
  - Across windows and both bounds, 57–88% of unused declared writes are contingent: the Move call does sometimes write that object.
  - Static analysis or better wallet declarations would recover only the over-declared part: 11–42% of the waste, at most about 3–16% of declared writes.
  - The rest is contingency that has to be declared because it's only known at run time. This is the case that α actually prices.

## Fig2: outcomes vs load (`figures/fig2_load_vs_outcomes.*`)

9 hourly samples: W1, three W2 hours, five W3 hours. Spearman rank correlation with user txs per checkpoint:

| Outcome | ρ | p | n |
|---|---|---|---|
| Sui-cancelled share | +0.92 | 0.0005 | 9 |
| Unused declared writes (midpoint) | +0.73 | 0.025 | 9 |
| Objects where no α works (capacity, ε=0.25, timing-aware, CI low) | +0.90 | 0.002 | 8 (10:00 has no capacity run) |

**Caveats:**
- Hours within a window are not independent, so the p-values overstate confidence. The effective sample is closer to 3 days.
- The unused-write midpoint correlates with load, but the fee-weighted unused share does not move (18–22% in every W2 and W3 hour; window 1, a single sample, is 13–21%). Busier hours have more txs with contingent writes, but those txs aren't the expensive ones.
- This is association, not causation.

## Files

- **Data:**
  - `data/sui_351160628_74079_grpc.jsonl`: full window. It records each tx's MoveCall targets (the new `calls` field).
  - `data/w3_hour_{10..14}.jsonl`: the five hours.
  - `data/calls_w1.jsonl`, `data/calls_w2.jsonl`: the Move-call backfill for windows 1–2.
- **Results:** `full/`, `hours/HH/`, `comparison_w3.txt`, `comparison_all.txt`, `overdeclaration.md`, `fig2_correlations.txt`.
- **Logs:** `pipeline.log`, `collect.log`, `calls_backfill.log`, `figures.log`.
- **Code:**
  - `find_range.py`: time window to checkpoint range, plus a check that the node serves it.
  - `sui_calls_grpc.py`: the Move-call backfill.
  - `overdeclaration.py`
  - `window3_pipeline.py`
  - `sui_collect_grpc.py`: now records `calls`, and retries rate limiting without limit.
  - `make_figures.py`: generic table parser and the new fig2.
- **Collection:** Mysten's public node rate-limited us (HTTP 429) to about 4–5 requests/s, against about 50/s for window 2, so the 5 hours took about 5 h to collect.
