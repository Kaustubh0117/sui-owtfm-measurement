# OW-TFM on Sui mainnet: a measurement

This repository replays the object-wise transaction fee mechanism (OW-TFM) of
*Perils of Parallelism* on about nine hours of real Sui mainnet transactions, and measures
two things the paper's analysis depends on:

1. **Execution contingency:** how often transactions declare a shared object as mutable but
   never write it, and what share of fees those unused declarations carry.
2. **Scheduler shills on real demand:** whether a scheduler's own transaction ("shill")
   pays for itself once the revenue change is counted beyond the next block, given real,
   bursty demand, Sui's congestion limits and a price floor.

The paper:

> Sarisht Wadhwa, Aviv Yaish, Fan Zhang, Kartik Nayak. *Perils of Parallelism: Transaction Fee
> Mechanisms under Execution Uncertainty.* USENIX Security 2026.
> [arXiv:2604.04193](https://arxiv.org/abs/2604.04193)

We could not find a prior measurement of declared-but-unused shared-object writes on Sui, or of
OW-TFM replayed on Sui demand. If one exists, we would be glad to hear about it and cite it.

## The data: three windows

| Window | Time (UTC) | Checkpoints | Count | Load (user txs per checkpoint) | Collected via |
|---|---|---|---|---|---|
| W1 | Mon 2026-12-07 01:59–02:48 | 353,200,000 – 353,211,999 | 12,000 | 31 | GraphQL |
| W2 | Thu 2026-12-03 14:00–16:59 | 351,932,849 – 351,977,292 | 44,444 | 68.5 (Sui cancelled 3.0% of txs) | gRPC |
| W3 | Tue 2026-12-01 10:00–14:59 | 351,160,628 – 351,234,706 | 74,079 | 22–26, then 47 in the last hour | gRPC |

One block in the replay is one checkpoint. Only programmable (user) transactions are kept. The
raw data (about 5 GB of JSONL) is not in this repository; [Reproducing](#reproducing) gives the
commands to collect it again.

## How "unused" is detected

Sui increments the version of every shared object a transaction declares mutable, even if nothing
is written, so the version change alone does not show use. `sui_collect.py` therefore counts a
declared-mutable object as **written** if its Move contents changed, or if a changed object sits
under it: owned by it directly, or by a `UID` embedded in its contents (a `Table` or `Bag` field),
following the ownership chain upward.

If a changed object hangs from a `UID` that cannot be traced to any object in the transaction's
effects, the declaration is marked **ambiguous**. Every result counts ambiguous declarations both
ways, which gives the lower and upper bounds below. Congestion-cancelled transactions (never
executed) are excluded from contingency, as are transactions with more than 50 changed objects in
the GraphQL window (111 in W1), whose write flags are incomplete.

**Checked against the node** (`results/window2/spotcheck.md`, `results/window2/spotcheck_diff.md`): each spot-checked
object was fetched at its input and output version and diffed field by field, children included.
All 4 "unused" declarations are byte-identical before and after; both "real writes" differ.

## Results

All ranges are lower .. upper bound (ambiguous declarations counted as written .. as unused).

### 1. Declared-but-unused writes (successful transactions)

| | W1 | W2 | W3 |
|---|---|---|---|
| Unused declared writes | 24.3–37.4% | 19.8–29.4% | 10.1–22.6% |
| Unused share of the attainable fee | 13.0–21.3% | 19–22% | 19.6–21.5% |

- **The fee share is the most stable number:** 18–22% in every hourly sample of W2 and W3.
- **Most of it is genuine contingency, not careless declaration.** Grouping successful transactions
  by (Move function, object): in 57–88% of unused declarations, depending on window and bound, the
  same function sometimes does write that object. Functions that never write the object they
  declare (over-declaration) account for 2–4% of all declared writes at the lower bound and 9–16%
  at the upper. See `results/window3/overdeclaration.md`.
- **High-failure objects are mostly failed arbitrage, not spam.** Of 600 sampled failed
  transactions on the 20 highest-failure objects, 39% are arbitrage-shaped (flash swaps or swaps
  across several DEX packages) and 47% are obfuscated bot contracts aborting when a trade does not
  pay. See `results/window2/failed_objects.md`.

### 2. Scheduler shills on real demand

Lemma 4 of the paper gives the threshold α ≥ π·η·γ/(1−γ) above which a shill does not pay over
the next block. `tests/test_lemma4.py` reproduces it in our replay at a one-block horizon, to a
relative error of 6×10⁻⁸ (π ∈ {1, 1.2, 5, 16, 100}, γ ∈ {0.3, 0.5, 0.7}).

We then count the revenue change over a longer horizon (H = min(2000, n/4) blocks), on real demand
with Sui's congestion cap, a 3-checkpoint deferral limit and a price floor at the reference gas
price. Demand responds to price as p^−ε. We count the objects on which the 95% bootstrap CI lower bound of the median break-even α
exceeds 1, i.e. on which no α ∈ [0, 1] deters the shill.
Timing-aware injections, 500 trials per object, top 50 objects:

| Objects with no deterring α (of 50), ε = 0.25 | W1 | W2 | W3 (full) | W3, 14:00 hour |
|---|---|---|---|---|
| Capacity target (primary) | 0 | 16 | 2 | 8 |
| Mean target | 5 | 15 | 0 | 8 |

- **The count tracks load.** Across 8 hourly samples, Spearman ρ = +0.90 with transactions per
  checkpoint (capacity target, ε = 0.25).
- **It falls with elasticity:** W2 drops to 6 / 5 at ε = 0.5, and **every object has a deterring α at ε = 1**
  in any run, window or hour.
- **Why the horizon matters:** at demand near target, the price update has no restoring force,
  so a price increase can persist after the next block. Prices that stay above the floor
  are what makes the longer horizon count. On quiet objects the price returns to the floor and the
  effect disappears. Multi-block manipulation of EIP-1559-style base fees has been studied by
  Azouvi et al. (S. Azouvi, G. Goren, L. Heimbach, A. Hicks, *Base Fee Manipulation in
  Ethereum's EIP-1559 Transaction Fee Mechanism*, DISC 2023).

### 3. Congestion on Sui

- Sui's own congestion cancellations rise with load: 0.67% of transactions in W1, 3.0% in W2,
  1.01% in W3 (2.7% in its busy hour); ρ = +0.92 over 9 hourly samples.
- Failed transactions are 12–22% of all transactions, also tracking load.
- The priority multiplier π (gas price / reference gas price) has median ≈ 1.0, mean 3.7–7.5.

The figures in `figures/` (captions in `figures/CAPTIONS.md`) show all of the above. Per-window
detail is in `results/window2/SUMMARY.md` and `results/window3/SUMMARY_W3.md`.

## Limitations

- **Three days.** About nine hours across three days; hours within a window are not independent,
  so the hourly correlations overstate confidence. Window 1 is a single 49-minute sample and looks
  like an outlier on several measures.
- **The congestion model does not match Sui closely.** The replay caps each object at 2U\* per
  checkpoint and drops backlog older than 3 checkpoints. Under heavy load it under-predicts Sui's
  cancellations by 3–5× (W2); when quiet it over-predicts. Sui's real budget is on estimated
  execution time, not the compute units used here. Shill results are therefore directional.
- **Elasticity is assumed, not estimated.** ε ∈ {0, 0.25, 0.5, 1} are scenarios. At ε = 0 the
  price is unanchored by construction, so those runs use only a 10-block horizon.
- **γ = 1/2.** The scheduler's fee share follows the paper's own parameterisation.
- **The scheduler is assumed to build every block** in the horizon. A scheduler that builds only
  some of them would gain proportionally less from the later blocks.
- **The fee share uses uniform prices.** "Unused share of the attainable fee" prices every
  declaration at the same price, not at OW-TFM's per-object prices.

## Reproducing

Python 3.9 or later. Analysis: `pip install numpy matplotlib scipy`. Collection also needs
`pip install grpcio protobuf googleapis-common-protos` (the generated stubs are in `sui_rpc_pb/`).
Run everything from the repository root.

**1. Collect the raw data** (public endpoints, no API key; rate-limited, W3 took about 5 hours).
Old checkpoints may stop being served by full nodes; an archival node would then be needed.

```sh
python sui_collect.py      353200000 12000 data/sui_353200000_12000_v2.jsonl       # W1, GraphQL
python sui_collect_grpc.py 351932849 44444 data/sui_351932849_44444_grpc.jsonl     # W2
python sui_collect_grpc.py 351160628 74079 data/sui_351160628_74079_grpc.jsonl \
  > results/window3/collect.log && echo "COLLECTOR DONE" >> results/window3/collect.log  # W3
```

**2. Window 1 analysis** (the window 2 and 3 pipelines compare against it):

```sh
python sui_owtfm.py data/sui_353200000_12000_v2.jsonl --target-mode mean --target-scale 1.0 \
  --keep-cancelled --trials 500 > results/clock3/mean_10_keep.txt
python sui_owtfm.py data/sui_353200000_12000_v2.jsonl --target-mode capacity --keep-cancelled \
  --impute-cancelled --trials 500 > results/clock3/capacity_primary.txt
```

**3. Windows 2 and 3, the Move-call backfill and the figures:**

```sh
python window2_pipeline.py python
python sui_calls_grpc.py data/sui_353200000_12000_v2.jsonl data/calls_w1.jsonl --by-checkpoint
python sui_calls_grpc.py data/w2_full_sorted.jsonl data/calls_w2.jsonl \
  > results/window3/calls_backfill.log && echo "BACKFILL DONE" >> results/window3/calls_backfill.log
python window3_pipeline.py python
python figures_data.py && python writes_per_minute.py && python make_figures.py
```

`make_figures.py` alone rebuilds every figure from the saved results already in this repository.

**4. Test:** `python tests/test_lemma4.py` (also runs under pytest).

**Determinism:** shill trials use fixed seeds. Rows with tied values in some tables can come out in a
different order between runs because of Python's hash randomisation; set `PYTHONHASHSEED=0` for
byte-identical output.

## Files

| Path | What it is |
|---|---|
| `sui_collect.py`, `sui_collect_grpc.py` | Checkpoint collectors (GraphQL, gRPC) and write detection |
| `sui_calls_grpc.py`, `find_range.py`, `validate_grpc.py` | Move-call backfill, time→checkpoint range, gRPC vs GraphQL check |
| `sui_owtfm.py` | Contingency, demand, OW-TFM price replay and shill measurement |
| `window2_pipeline.py`, `window3_pipeline.py`, `split_hours.py`, `compare_windows.py` | Per-window pipelines and comparison tables |
| `overdeclaration.py`, `failed_objects.py`, `spotcheck.py`, `spotcheck_diff.py`, `sui_inspect.py` | Over-declaration split, failure anatomy, spot checks against the node |
| `figures_data.py`, `writes_per_minute.py`, `make_figures.py` | Figure inputs and figures |
| `results/` | Saved outputs and per-window summaries |
| `figures/` | Figures (PNG and PDF), captions, and figure inputs in `figures/data/` |

## License

- **Code:** MIT (`LICENSE`).
- **Figures and results** (`figures/`, `results/`): CC BY 4.0 (`LICENSE-CC-BY-4.0`).
- **`sui_rpc_pb/`:** stubs generated from Mysten Labs' [sui-apis](https://github.com/MystenLabs/sui-apis)
  protobuf schema, Apache-2.0, under that license.

## A note on how this was made

The code was written with Claude (Anthropic), directed and verified by me. Results were checked
against the node (spot checks above), against the paper's Lemma 4 (`tests/test_lemma4.py`), and
by rerunning the analysis.

Corrections and comments are welcome: please open an issue.
