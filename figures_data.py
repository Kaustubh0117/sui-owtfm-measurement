#!/usr/bin/env python3
"""Computes the figure inputs that no saved result file contains, with sui_owtfm.py's own
functions and settings, and saves them to figures/data/. Everything already saved
(comparison tables, sui_owtfm.py outputs, failed_objects.md) is read by make_figures.py
instead of recomputed.

  shill_top10_{W}_{mode}.json  opportunity share of demand ranks 9-10 (ranks 1-8 are in
                               the saved outputs), 500 trials, seed "7:<object>:<eps>"
  burst_{W}.json               capacity-mode price path (eps 0.5) and Sui-cancelled txs per
                               checkpoint on the busiest object around its biggest burst
  pi_{W}.npy                   priority pi of every user tx (mean config: keep-cancelled)
  objects_{W}.json             per object: demand rank, declaring txs, failed share

usage: figures_data.py
"""
import json
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import sui_owtfm as m

WINDOWS = {"W1": "data/sui_353200000_12000_v2.jsonl", "W2": "data/w2_full_sorted.jsonl"}
OUT = "figures/data"
TRIALS = 500
PAD = 150  # checkpoints shown either side of the burst


def setup(path, mode):
    """Replicates sui_owtfm.main() up to the demand ranking for the two primary configs."""
    m.MAX_DEFER = 3
    impute = mode == "capacity"
    blocks, _ = m.load(path, 100.0, 1, keep_cancelled=True)
    m.impute_cancelled(blocks, impute)
    base = m.ustar_basis(blocks)
    if mode == "capacity":
        cap, _ = m.capacity_ustar(blocks)
        ustar = {o: 0.5 * cap for o in base}
    else:
        ustar = dict(base)
    U, PI = m.utilization(blocks, keep_cancelled=True)
    total = {o: sum(v) for o, v in U.items()}
    ranked = sorted(total, key=total.get, reverse=True)
    return blocks, base, ustar, U, PI, ranked


def shill_ranks_9_10(name, mode, base, ustar, U, PI, ranked):
    priced = [o for o in ranked if base.get(o, 0.0) > 0]
    n = len(next(iter(U.values())))
    horizon = min(2000, n // 4)
    objs = priced[8:10]
    print(name, mode, "ranks 1-10:", " ".join(o[:12] for o in priced[:10]), flush=True)
    tasks = [(PI[o], U[o], ustar[o], e, horizon, TRIALS, f"{m.SEED}:{o}:{e}", m.MAX_DEFER)
             for o in objs for e in m.EPS]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(m._shill_task, tasks))
    out = {}
    for (o, e), r in zip(((o, e) for o in objs for e in m.EPS), res):
        h = 10 if e == 0 else horizon  # the rows the saved outputs report
        out.setdefault(o, {})[str(e)] = {"opp": r["stats"][h]["opp"], "horizon": h, "rank": priced.index(o) + 1}
    json.dump(out, open(f"{OUT}/shill_top10_{name}_{mode}.json", "w"), indent=1)


def burst(name, blocks, ustar, U, ranked):
    o = ranked[0]
    per_burst = []
    for first_cp, last_cp, first_blk, last_blk in m.burst_ranges(blocks):
        hits = sum(1 for txs in blocks[first_blk:last_blk + 1] for tx in txs
                   if tx.get("cancelled") and any(s[1] and s[0] == o for s in tx["shared"]))
        per_burst.append((hits, first_blk, last_blk, first_cp, last_cp))
    hits, b0, b1, cp0, cp1 = max(per_burst)
    lo, hi = max(0, b0 - PAD), min(len(blocks), b1 + PAD + 1)
    path = m.prices(U[o], ustar[o], 0.5)[0]
    cancelled = [sum(1 for tx in blocks[b] if tx.get("cancelled") and any(s[1] and s[0] == o for s in tx["shared"]))
                 for b in range(lo, hi)]
    first_cp = blocks[lo][0]["cp"] if blocks[lo] else None
    json.dump({"object": o, "burst_cp": [cp0, cp1], "burst_cancelled_on_object": hits, "first_block": lo,
               "first_cp": first_cp, "price": path[lo:hi], "sui_cancelled": cancelled, "ustar": ustar[o],
               "eps": 0.5, "max_defer": m.MAX_DEFER},
              open(f"{OUT}/burst_{name}.json", "w"))


def objects(name, blocks, ranked):
    stats = m.object_stats(blocks)
    rank = {o: i + 1 for i, o in enumerate(ranked)}
    rows = [{"object": o, "rank": rank[o], "declaring": n, "failed_share": f / n}
            for o, (n, f, c) in stats.items() if o in rank and n >= 20]
    json.dump(rows, open(f"{OUT}/objects_{name}.json", "w"))


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, path in WINDOWS.items():
        blocks, base, ustar, U, PI, ranked = setup(path, "mean")
        np.save(f"{OUT}/pi_{name}.npy", np.array([tx["pi"] for txs in blocks for tx in txs], dtype=np.float32))
        objects(name, blocks, ranked)
        shill_ranks_9_10(name, "mean", base, ustar, U, PI, ranked)
        del blocks, U, PI
        blocks, base, ustar, U, PI, ranked = setup(path, "capacity")
        burst(name, blocks, ustar, U, ranked)
        shill_ranks_9_10(name, "capacity", base, ustar, U, PI, ranked)
        del blocks, U, PI
        print(f"{name} done", flush=True)


if __name__ == "__main__":
    main()
