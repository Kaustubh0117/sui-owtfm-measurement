# Window 2 vs window 1: OW-TFM on Sui

- **Window 1:** Mon 2026-12-07 01:59–02:48 UTC, checkpoints 353,200,000 to 353,211,999 (12,000).
- **Window 2:** Thu 2026-12-03 14:00:00–16:59:59 UTC, checkpoints 351,932,849 to 351,977,292 (44,444, contiguous, gRPC).
- **Half hour:** 14:00–14:30 UTC, 7,390 checkpoints.
- **Hourly thirds:** 14:00, 15:00 and 16:00 UTC, about 14.8k checkpoints each.

All runs use the window-1 flags (corrected clock, max-defer 3, 500 trials, seed 7):

- **mean:** `--target-mode mean --target-scale 1.0 --keep-cancelled`
- **capacity (primary):** `--target-mode capacity --keep-cancelled --impute-cancelled`
- **capacity, max-defer 10:** the old-clock sensitivity run (half and full window only)

Every run exited 0. The full numbers are in `comparison_full.txt` (all columns) and `half/comparison.txt`.

## Verdicts

| Finding (window 1) | Window 2 | Verdict |
|---|---|---|
| Load: 31 user txs/checkpoint | 68.5 (hourly thirds 82.5 / 69.6 / 53.3) | **changes**: about 2.2× busier |
| Failed-tx share about 22% | 20.3% (22.9 / 20.2 / 16.4) | **holds** |
| Contingency: 24–37% of declared writes unused (successful txs) | 20–29% (23–32 / 19–29 / 16–26) | **holds** (band shifts down slightly and falls with load) |
| Unused share of the attainable fee 13–21% | 19–22% (each hour 19–22%) | **holds**, tighter |
| Contingency robust to spam cutoffs (>30%, >50% failed) | same pattern at both cutoffs | **holds** |
| Spam-object counts (654 / 475) | 1,028 / 803 | **not comparable** (count grows with window length) |
| Top-10 objects take 16% of demand | 8.9% | **changes**: demand is spread over more objects |
| Demand bursty (top-10 CV 0.9–2.0), weakly autocorrelated (lag-1 ≤ 0.6) | CV 0.9–5.8, lag-1 ≤ 0.5 | **holds** (burstier) |
| π median 1.01, mean 3.98 | median 1.01, mean 7.49 | median **holds**, mean **changes** (heavier tail) |
| Sui cancels 0.67% of txs in 4 bursts | 3.00% in 89 bursts (4.1% / 3.3% / 0.9%) | **changes** |
| ε = 0 is unanchored; 92% of the top 50 cross 10⁶ (mean mode) | 40% (56 / 70 / 16%) | **holds** qualitatively (unanchored by construction); **changes** quantitatively |
| On some objects no allowed α deters the shill at ε > 0 (mean, ε=0.25: 2/50 random, 7/50 timing-aware) | 4/50 random, 18/50 timing-aware (hour 14: 17 / 27) | **holds**, stronger |
| Every object has a deterring α at ε = 1.0 | 0/50 in every run | **holds** |
| Median opportunity share 34% (mean, ε=0) | 0% (34 / 6 / 0%) | **changes**, but see note 1 |
| Capacity mode: an allowed α almost always deters the shill (0/50, opportunity ≤ 4%) | ε=0.25: 14/50 random, 19/50 timing-aware; top-8 opportunity 35–99% | **changes**: under heavy load, some objects have no deterring α in capacity mode (note 2) |
| Model cancels at about Sui's rate (in-sample 0.66–1.45×; out-of-sample 1.31×) | in-sample 0.27–0.30×; out-of-sample 0.18× (10/10 objects) | **changes**: the model under-predicts Sui by 3–5× (note 3) |
| Max-defer 10 (old clock) cancels far less than Sui (0.17 / 0.11×) | 0.10 / 0.07× | **holds** (the corrected clock of 3 is still the better fit) |

## Notes

1. **The opportunity share is a median across the top 50 objects.**
   - Opportunity on the busiest objects is still high in window 2. Of the top 8 per-object blocks (mean, ε=0.25, full horizon), 7 are at 20% or more (range 11–54%); window 1 had 22–50%.
   - The median falls to 0% because objects ranked about 9–50 have no opportunity in window 2.
   - Demand is spread thinner (top-10 share 9% vs 16%), so mid-ranked objects rarely get above the floor.
   - The effect has not shrunk; it is concentrated on the busiest objects.
2. **The capacity-mode change depends on load, and partly on calibration.**
   - The empirical cap came out lower: U* = 2,250 compute units per block vs 3,000 in window 1, calibrated on 30,411 object-blocks vs 785.
   - Demand doubled at the same time, so prices stay above the floor (top object: 0% of blocks at the floor).
   - The shill's price increase then persists, so the revenue change continues beyond Lemma 4's one-block horizon.
   - The 16:00 hour (lowest load, 0.87% cancelled) falls back to 5/50 at ε=0.25, between window 1 and the other hours.
3. **The backlog model under-predicts Sui's cancellations under heavy load.**
   - This is the main new caveat.
   - Window 1's agreement with Sui's cancellations came from one low-load sample. In window 2 the model agrees only in the quietest hour (0.64–0.89× at 16:00).
   - So the model of congestion control (a cap of 2U* with 3-checkpoint expiry) is too lenient when load is high.
   - Sui's `ExecutionTimeEstimate` budget is probably binding on estimated execution time, not on the compute units we use for t.
4. **Two numbers coincide but aren't a bug.** Mean and capacity mode give the same knife-edge count in several columns (e.g. 20/50), but their blocks-to-cross differ (median 1,729 vs 299 blocks). The same set of objects crosses 10⁶ in both modes, at different speeds.

## Spot checks

### Spot-check list (`spotcheck.md`)

10 distinct transactions with Suiscan links and object ids:
- 4 declared-but-unused writes;
- 2 real writes;
- 2 congestion-cancelled;
- 2 from the highest failed-share objects.

Each cancelled and failed row now shows the status as reported by the node:
- Both cancelled txs: `EXECUTION_CANCELED_DUE_TO_CONSENSUS_OBJECT_CONGESTION`, with the listed object named as congested.
- `0x81becf..0768` is 100% failed (230/230). Its failure is `INSUFFICIENT_COIN_BALANCE`, from a flash swap that couldn't be repaid, not a Move abort.
- `0xf9fd84..5726` is 96% failed (23,236/24,098). It is a `MOVE_ABORT` in `validation::check_min_amount`, a minimum-output check.

### Object-version check (`spotcheck_diff.md`)

Each object was fetched at its input and output version (gRPC `GetObject` at a version) and diffed field by field. Children were included: dynamic fields owned directly or through a UID embedded in the object, such as a `Bag`.

| Row | Node result |
|---|---|
| 4 unused | Byte-identical contents, no changed children: **all 4 match the collector** |
| 2 real writes | **Both differ.** `Hcszsu..`: a USDC balance in the BalanceManager's Bag goes 65,883.30 → 86,027.74. `42KRcS..`: `order_ids` changes, plus 2 position children |

One caveat: the first version of the diff script followed only direct ownership and missed the Bag write. The collector follows embedded UIDs, and so does the diff now.

### Failed arbitrage vs spam (`failed_objects.md`)

Method: the top 20 objects by failed share (at least 200 declaring txs), 30 failed txs sampled per object (600 in all), each fetched from the node.

- **Object types:** every one is a DEX `pool::Pool` or a DeepBook `balance_manager::BalanceManager` (a trader's own account object). Most have a single sender in the sample.
- **Failure types:** `MOVE_ABORT` 87%, `INSUFFICIENT_COIN_BALANCE` 11%, `INSUFFICIENT_GAS` 2%.
- **Shape, from the top-level Move calls:**
  - 39% are arbitrage-shaped: a `flash_swap` / flash loan, or swaps on 2 or more DEX packages.
  - 47% are obfuscated bot contracts (`m::gz`, `m::go`, ...). They abort in their own module (code 101) or in `balance::split` code 2 (not enough balance). These calls route swaps internally and often call Cetus's `config::checked_package_version`.
  - 4% are single-package swaps; 10% are other. Other includes `0x485304..` (perps `clearing_house` start_session / place_limit_order / end_session aborting with code 11) and `0xf9fd84..` (DeepBook vault plus limit order, aborting in `check_min_amount`).
- **Reading:**
  - The evidence points to **failed arbitrage and bot trading that aborts when the trade doesn't pay**, not junk spam.
  - For the obfuscated 47% this is an inference from the abort pattern: the swaps inside the contract aren't visible at the top level.
  - So the >30% / >50% "spam" cutoffs in section 1 mostly remove failed arbitrage.

## Data and code

- `data/sui_351932849_44444_grpc.jsonl`: raw collection, in collector order.
- `data/w2_full_sorted.jsonl`: the full window, sorted.
- `data/w2_half_1400_1430.jsonl`: the half hour.
- `data/w2_hour_{14,15,16}.jsonl`: the hourly thirds.
- Spot-check scripts: `spotcheck.py`, `spotcheck_diff.py`, `failed_objects.py`, with gRPC helpers in `sui_inspect.py`.
- Pipeline: `window2_pipeline.py`. Log: `pipeline.log`. Collector log: `collect.log`.
