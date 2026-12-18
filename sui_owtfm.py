#!/usr/bin/env python3
"""OW-TFM on real Sui mainnet data (collected by sui_collect.py).

Block = checkpoint, object = shared object, compute t = computation units
(computationCost / gasPrice), priority pi = gasPrice / referenceGasPrice.

1. Contingency: declared-mutable shared objects that were never written, and the
   user/scheduler risk this creates under OW-TFM (Lemma 1, Section 5).
2. Demand: is per-object demand stable across consecutive blocks, as OW-TFM assumes?
3. Price replay: per-object EIP-1559 prices driven by real utilization.
4. Scheduler shill (Lemma 4) replayed on real demand: break-even alpha counting
   the whole price path, with and without a price floor, against the paper's
   one-block formula pi * eta * gamma / (1 - gamma).

usage: sui_owtfm.py DATA.jsonl [--rgp 100] [--figs DIR] [--agg K] [--target-scale S]
                    [--trials N] [--keep-cancelled] [--impute-cancelled]
                    [--max-defer K] [--target-mode {mean,capacity,capacity-2x}]
"""
import argparse
import hashlib
import json
import os
import random
import statistics
from datetime import datetime
from bisect import bisect_left, bisect_right
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from math import exp, log

ETA, GAMMA = 1 / 8, 1 / 2
SEED = 7  # shill injections (per object and eps) and bootstrap resampling
SUI_MAX_DEFERRAL_ROUNDS = 10  # max_deferral_rounds_for_congestion_control, mainnet protocol v144
SUI_TARGET_UTILIZATION = 50   # ExecutionTimeEstimate target_utilization (% of commit period), v102+
SUI_BURST_US = 500_000        # allowed_txn_cost_overage_burst_limit_us
# Consensus commits per checkpoint, measured from consensus-commit-prologue transactions
# (one per commit) in 1,500 checkpoints, 5 samples of 300 across 353,200,000-353,211,999;
# commits fall one per consensus round (median round gap 1).
SUI_COMMITS_PER_CHECKPOINT = 3.59
MAX_DEFER = round(SUI_MAX_DEFERRAL_ROUNDS / SUI_COMMITS_PER_CHECKPOINT)  # 3 checkpoints; set in main()
CLOCK = "0x" + "0" * 63 + "6"


def load(path, rgp, agg=1, keep_cancelled=False):
    """Blocks of `agg` consecutive checkpoints each. pi uses each checkpoint's own
    reference gas price when recorded, else `rgp`. Every transaction is kept; each is
    tagged with its checkpoint ("cp") and block index ("blk"). Truncated transactions
    (unreliable written flags) and congestion-cancelled ones (never executed) are left
    out of contingency; cancelled ones enter demand only with keep_cancelled."""
    blocks, times = [], []
    no_rgp = kept_trunc = n_cancelled = 0
    for line in open(path):
        rec = json.loads(line)
        times.append(datetime.fromisoformat(rec["ts"].replace("Z", "+00:00")).timestamp())
        cp_rgp = rec.get("rgp")
        if cp_rgp is None:
            no_rgp += 1
            cp_rgp = rgp
        txs = []
        for tx in rec["txs"]:
            if tx["price"] <= 0:
                continue
            n_cancelled += bool(tx.get("cancelled"))
            kept_trunc += bool(tx.get("trunc"))
            tx["t"] = tx["t_raw"] = tx["comp"] / tx["price"]
            tx["pi"] = tx["price"] / cp_rgp
            tx["cp"] = rec["cp"]
            tx["blk"] = len(blocks) // agg
            txs.append(tx)
        blocks.append(txs)
    if no_rgp:
        print(f"warning: {no_rgp} checkpoints have no recorded rgp; using --rgp {rgp:g} for them")
    print(f"{n_cancelled} congestion-cancelled txs: excluded from contingency; "
          f"included in demand only with --keep-cancelled")
    print(f"{kept_trunc} truncated txs kept for demand, excluded from contingency")
    return [sum(blocks[i:i + agg], []) for i in range(0, len(blocks) - agg + 1, agg)], times


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


# ------------------------------------------------------------------ 1. contingency

def contingency_bound(blocks, amb_written, exclude=frozenset()):
    """One bound: ambiguous declarations counted as written (lower) or unused (upper).
    Declarations of objects in `exclude` are ignored."""
    decl = {"ok": [0, 0], "fail": [0, 0]}  # [declared mutable, written]
    txs_with_unused = txs_total = 0  # successful txs only
    att = ui = att_ok = ui_ok = 0.0  # attainable vs user-ideal object-time, every price 1
    for txs in blocks:
        for tx in txs:
            # truncated: written flags unreliable; cancelled: never executed, so
            # "declared but unused" doesn't apply
            if tx.get("trunc") or tx.get("cancelled"):
                continue
            shared = [s for s in tx["shared"] if s[0] not in exclude]
            if not shared:
                continue
            mutable = [s for s in shared if s[1]]
            key = "ok" if tx["ok"] else "fail"
            written = sum(1 for s in mutable if s[2] is True or (amb_written and s[2] == "amb"))
            decl[key][0] += len(mutable)
            decl[key][1] += written
            if tx["ok"]:
                txs_total += 1
                txs_with_unused += written < len(mutable)
            # read-only declarations count as used (Sui cannot tell us otherwise); the
            # Clock is left out, as in utilization(): every reader shares it
            n_decl = sum(1 for s in shared if s[0] != CLOCK)
            a = tx["t"] * n_decl
            u = tx["t"] * (n_decl - len(mutable) + written)
            att, ui = att + a, ui + u
            if tx["ok"]:
                att_ok, ui_ok = att_ok + a, ui_ok + u
    unused = {k: 1 - frac(w, d) for k, (d, w) in decl.items()}
    return unused, frac(txs_with_unused, txs_total), 1 - frac(ui, att), 1 - frac(ui_ok, att_ok), decl


def frac(num, den):
    return num / den if den else float("nan")


def contingency(blocks, stats, spam_shares=(0.3, 0.5)):
    print("1. CONTINGENCY (shared objects declared mutable; lower bound .. upper bound)")
    runs = [("all objects", frozenset())]
    for cut in spam_shares:
        spam = frozenset(o for o, (n, failed, _) in stats.items() if failed / n > cut)
        runs.append((f"excluding {len(spam)} objects with failed share > {cut:.0%}", spam))
    for label, exclude in runs:
        lo = contingency_bound(blocks, amb_written=True, exclude=exclude)
        hi = contingency_bound(blocks, amb_written=False, exclude=exclude)
        print(f"   {label}:")
        print(f"   declared-mutable in successful txs {lo[4]['ok'][0]}")
        print(f"   successful txs: unused declared writes           {lo[0]['ok']:6.1%} .. {hi[0]['ok']:6.1%}")
        print(f"   successful txs: unused share of attainable fee   {lo[3]:6.1%} .. {hi[3]:6.1%}")
        print(f"   successful txs with >=1 unused declared write    {lo[1]:6.1%} .. {hi[1]:6.1%}")
        print(f"   failed txs: 100% unused by construction (reverted), shown for completeness "
              f"({lo[4]['fail'][0]} declared-mutable)")
    print("   => this share is what alpha splits: scheduler forgoes it at alpha=0, "
          "users pay for it at alpha=1\n")


def object_stats(blocks):
    """object -> (declaring txs, failed, cancelled), over every tx declaring it mutable;
    failed counts executed failures only, so the three shares (ok, failed, cancelled) add up."""
    stats = defaultdict(lambda: [0, 0, 0])
    for txs in blocks:
        for tx in txs:
            for oid in {s[0] for s in tx["shared"] if s[1]}:
                st = stats[oid]
                st[0] += 1
                if tx.get("cancelled"):
                    st[2] += 1
                elif not tx["ok"]:
                    st[1] += 1
    return {o: tuple(v) for o, v in stats.items()}


# ------------------------------------------------------------------ 2. demand

def utilization(blocks, include_reads=False, keep_cancelled=False):
    """U[o] = list over blocks of compute declaring o (mutable only by default);
    PI[o] = per-block utilization-weighted priority. Cancelled txs only if keep_cancelled."""
    nb = len(blocks)
    U = defaultdict(lambda: [0.0] * nb)
    PI = defaultdict(lambda: [0.0] * nb)
    for b, txs in enumerate(blocks):
        for tx in txs:
            if tx.get("cancelled") and not keep_cancelled:
                continue
            for oid, mutable, _ in tx["shared"]:
                if mutable or (include_reads and oid != CLOCK):
                    U[oid][b] += tx["t"]
                    PI[oid][b] += tx["t"] * tx["pi"]
    for oid in U:
        PI[oid] = [p / u if u else 0.0 for p, u in zip(PI[oid], U[oid])]
    return U, PI


def autocorr(xs):
    m = statistics.fmean(xs)
    num = sum((a - m) * (b - m) for a, b in zip(xs, xs[1:]))
    den = sum((a - m) ** 2 for a in xs)
    return num / den if den else 0.0


def demand(U, top, blocks, stats, keep_cancelled=False, min_txs=200):
    total = {o: sum(v) for o, v in U.items()}
    grand = sum(total.values())
    ranked = sorted(total, key=total.get, reverse=True)
    shown = set(ranked[:max(top, 10)])
    trunc = defaultdict(int)  # truncated txs declaring each shown object mutable
    for txs in blocks:
        for tx in txs:
            if tx.get("trunc") and (keep_cancelled or not tx.get("cancelled")):
                for oid in {s[0] for s in tx["shared"] if s[1] and s[0] in shown}:
                    trunc[oid] += 1
    print("2. DEMAND ON SHARED OBJECTS (write declarations)")
    print(f"   distinct objects {len(ranked)}; top-10 share {sum(total[o] for o in ranked[:10]) / grand:.1%}, "
          f"top-100 share {sum(total[o] for o in ranked[:100]) / grand:.1%}")
    print(f"   {'object':<14}{'share':>7}{'active blocks':>15}{'CV':>7}{'lag-1 corr':>12}{'trunc txs':>11}"
          f"{'failed':>8}{'cancelled':>11}")
    for o in ranked[:max(top, 10)]:
        u = U[o]
        active = sum(1 for x in u if x) / len(u)
        cv = statistics.pstdev(u) / statistics.fmean(u)
        n, failed, cancelled = stats.get(o, (0, 0, 0))
        print(f"   {o[:12]+'..':<14}{total[o] / grand:7.1%}{active:15.1%}{cv:7.2f}{autocorr(u):12.2f}"
              f"{trunc[o]:11d}{frac(failed, n):8.1%}{frac(cancelled, n):11.1%}")
    print("   (CV = std/mean per block; stable demand would have high activity, low CV, high lag-1 corr;")
    print("    trunc txs = truncated transactions writing the object, kept here but not in contingency;")
    print("    failed / cancelled = share of all txs declaring the object mutable)")
    rank = {o: i + 1 for i, o in enumerate(ranked)}
    busy = [o for o, (n, _, _) in stats.items() if n >= min_txs]
    worst = sorted(busy, key=lambda o: stats[o][1] / stats[o][0], reverse=True)[:10]
    print(f"   top 10 objects by failed-tx share (at least {min_txs} declaring txs):")
    print(f"   {'object':<14}{'declaring txs':>14}{'failed':>8}{'rank by demand':>16}")
    for o in worst:
        n, failed, _ = stats[o]
        print(f"   {o[:12]+'..':<14}{n:14d}{failed / n:8.1%}{str(rank.get(o, '-')):>16}")
    print()
    return ranked


# ------------------------------------------------------------------ 3/4. prices and shills

def prices(u, target, eps, floor=1.0, start=0, stop=None, p0=1.0, queue0=(), bump_at=None, bump=0.0,
           max_defer=None):
    """Per-object EIP-1559 price path on replayed demand, for blocks start..stop-1.

    Real arrivals u[b] are scaled by p^-eps when they arrive (eps = demand elasticity;
    eps = 0 replays demand that ignores price, the paper's stable-demand assumption).
    Each block executes at most 2x target (EIP-1559's block limit, Sui's per-object
    congestion cap), oldest backlog first; the rest waits, as Sui defers transactions
    over a shared object's budget. Compute queued for more than `max_defer` blocks is
    dropped ("model-cancelled"), as Sui cancels transactions deferred too long. The price
    never drops below `floor` (Sui's reference gas price plays this role). A shill of size
    `bump` is the scheduler's own transaction in block `bump_at`, so it goes first.
    Returns prices, honest compute executed, the backlog entering each block as a tuple
    of (compute, age in blocks) oldest first, and the compute model-cancelled per block."""
    stop = len(u) if stop is None else stop
    max_defer = MAX_DEFER if max_defer is None else max_defer
    cap = 2 * target
    out_p, out_u, out_q, out_c = [], [], [], []
    p, queue = p0, [list(e) for e in queue0]
    for b in range(start, stop):
        shill = min(bump, cap) if b == bump_at else 0.0
        out_p.append(p)
        out_q.append(tuple(tuple(e) for e in queue))
        queue.append([u[b] * p ** (-eps), 0])
        room, honest = cap - shill, 0.0
        while queue and room > 0:
            take = min(queue[0][0], room)
            honest, room = honest + take, room - take
            queue[0][0] -= take
            if queue[0][0] <= 1e-9:
                queue.pop(0)
        for entry in queue:
            entry[1] += 1
        dropped = 0.0
        while queue and queue[0][1] > max_defer:
            dropped += queue.pop(0)[0]
        out_u.append(honest)
        out_c.append(dropped)
        x = (honest + shill - target) / target
        p *= exp(ETA * x)
        if floor is not None:
            p = max(p, floor)
    return out_p, out_u, out_q, out_c


def _same_state(p, q, bp, bq):
    """True when two replay states (price, backlog) are equal up to float noise."""
    if abs(p - bp) > 1e-12 * max(1.0, bp) or len(q) != len(bq):
        return False
    return all(a1 == a2 and abs(c1 - c2) <= 1e-9 * max(1.0, c2) for (c1, a1), (c2, a2) in zip(q, bq))


def shill_breakeven(pis, u, target, eps, horizon, trials, seed, max_defer, floor=1.0, size=0.1,
                    cuts=(1, 10, 100), boot=1000):
    """Break-even alpha for a shill of `size`*target injected at block b.

    The change in honest fee revenue is summed from block b itself (the shill takes
    capacity, deferring honest demand) through block b+h, for every h in `cuts` and the
    full `horizon` (the attacker builds all of these blocks); eps = 0 stops at h = 10
    (longer horizons are unanchored). A replay stops early once the shocked state equals
    the baseline state again: every later difference is then zero.
      random: `trials` blocks drawn uniformly from the candidates
      aware:  `trials` blocks drawn from candidates whose base price is above the floor
              (all of them if fewer exist)
      opp:    share of the random draws with break-even alpha > 1
    Every statistic comes with a 95% bootstrap CI over `boot` resamples of the trials.
    Returns {"stats": {h or "lemma4": {name: (estimate, lo, hi)}}, "aware_used", "aware_n"}."""
    import numpy as np

    rng = random.Random(seed)
    if eps == 0:
        horizon = min(10, horizon)
    hs = sorted({h for h in cuts if h < horizon} | {horizon})
    base_p, base_u, base_q, _ = prices(u, target, eps, floor, max_defer=max_defer)
    candidates = range(horizon, len(u) - horizon - 1)  # skip warm-up from p0

    def trial(b):
        ts = size * target
        cost = (1 - GAMMA) * base_p[b] * ts  # shill pays alpha * p * ts; scheduler keeps gamma back
        deltas, k, p0, q0, bump_at = [], b, base_p[b], base_q[b], b
        while k <= b + horizon:
            stop = min(k + 64, b + horizon + 1)
            p2, u2, q2, _ = prices(u, target, eps, floor, start=k, stop=stop + 1 if stop <= b + horizon else stop,
                                   p0=p0, queue0=q0, bump_at=bump_at, bump=ts, max_defer=max_defer)
            for j in range(stop - k):
                deltas.append(pis[k + j] * (p2[j] * u2[j] - base_p[k + j] * base_u[k + j]))
            if stop > b + horizon:
                break
            p0, q0, k, bump_at = p2[stop - k], q2[stop - k], stop, None
            if _same_state(p0, q0, base_p[k], base_q[k]):
                break  # converged back to the baseline: all later deltas are zero
        out, running = {}, 0.0
        for h in range(horizon + 1):
            running += deltas[h] if h < len(deltas) else 0.0
            if h in hs:
                out[h] = GAMMA * running / cost
        out["lemma4"] = GAMMA * (deltas[1] if len(deltas) > 1 else 0.0) / cost
        return out

    rand = [trial(rng.choice(candidates)) for _ in range(trials)]
    above = [b for b in candidates if base_p[b] > floor + 1e-12]
    aware = [trial(b) for b in rng.sample(above, min(trials, len(above)))]

    bs = np.random.default_rng(int.from_bytes(hashlib.sha256(str(seed).encode()).digest()[:8], "little"))
    def ci(values, fn):
        x = np.asarray(values, dtype=float)
        if x.size == 0:
            return (float("nan"),) * 3
        idx = bs.integers(0, x.size, size=(boot, x.size))
        dist = fn(x[idx], axis=1)
        return float(fn(x)), float(np.percentile(dist, 2.5)), float(np.percentile(dist, 97.5))

    stats = {}
    for h in hs + ["lemma4"]:
        r = [t[h] for t in rand]
        stats[h] = {"median": ci(r, np.median), "mean": ci(r, np.mean)}
        if h != "lemma4":
            stats[h]["aware"] = ci([t[h] for t in aware], np.median)
            stats[h]["opp"] = ci([float(v > 1) for v in r], np.mean)
    return {"stats": stats, "aware_used": len(aware), "aware_n": len(above)}


def _shill_task(args):
    return shill_breakeven(*args)



EPS = (0.0, 0.25, 0.5, 1.0)


def fmt(x):
    return f"{'diverges':>9}" if abs(x) > 1e6 else f"{x:9.2f}"


def fmt_ci(stat, pct=False, width=21):
    """'0.36 [0.21, 0.52]' or '25% [21%, 29%]'; 'diverges' beyond any meaningful alpha."""
    est, lo, hi = stat
    if pct:
        return f"{f'{est:.0%} [{lo:.0%}, {hi:.0%}]':>{width}}"
    if max(abs(est), abs(lo), abs(hi)) > 1e6:
        return f"{'diverges':>{width}}"
    return f"{f'{est:.2f} [{lo:.2f}, {hi:.2f}]':>{width}}"


def fmt_cell(mean, median):
    """'median (mean)', or 'diverges' when either is beyond any meaningful alpha."""
    if abs(mean) > 1e6 or abs(median) > 1e6:
        return f"{'diverges':>19}"
    return f"{f'{median:.2f} ({mean:.2f})':>19}"


def replay(U, PI, ranked, top, figs, base, ustar, ustar_label, stats, pool=50, trials=60):
    n = len(next(iter(U.values())))
    priced = [o for o in ranked if base.get(o, 0.0) > 0]  # objects with some executed demand
    pool = min(pool, len(priced))
    print("3. OW-TFM PRICES ON REAL DEMAND")
    print(f"   U* = {ustar_label}; backlog older than {MAX_DEFER} blocks is dropped (model-cancelled)")
    if len(priced) < len(ranked):
        print(f"   ({len(ranked) - len(priced)} objects with no executed demand are not priced)")
    print("   eps = 0: price is unanchored by construction, because demand ignores price.")
    print("   blocks until the price first exceeds 1e6 x floor (floor 1):")
    crossings = []
    for i, o in enumerate(priced[:pool]):
        path = prices(U[o], ustar[o], 0.0)[0]
        cross = next((b for b, p in enumerate(path) if p > 1e6), None)
        if cross is not None:
            crossings.append(cross)
        if i < 3:
            print(f"     {o[:12]}..  {cross if cross is not None else 'never'}")
    median_cross = f"{statistics.median(crossings):.0f} blocks" if crossings else "n/a"
    print(f"   top {pool} objects: {len(crossings)}/{pool} ({frac(len(crossings), pool):.0%}) cross 1e6 within "
          f"the {n}-block window; median blocks-to-cross {median_cross}")
    print("   with a price floor of 1 (Sui's reference price): max price, and share of blocks at the floor")
    for o in priced[:3]:
        cells = []
        for e in EPS:
            path = prices(U[o], ustar[o], e)[0]
            peak = f"{'unanchored':>10}" if e == 0 else fmt(max(path))
            cells.append(f"eps={e}:{peak} {sum(p <= 1 for p in path) / len(path):4.0%}")
        print(f"     {o[:12]}..  " + "  ".join(cells))
    over = []  # report, not a failure: eps > 0 prices above 1e12 on the top objects
    for o in priced[:pool]:
        for e in EPS:
            if e == 0:
                continue
            path, _, queues, _ = prices(U[o], ustar[o], e)
            if max(path) > 1e12:
                n_decl, failed, _ = stats.get(o, (1, 0, 0))
                active = sum(1 for x in U[o] if x) / len(U[o])
                oldest = max((age for q in queues for _, age in q), default=0)
                over.append((o, e, max(path), failed / n_decl, active, oldest))
    print(f"   prices above 1e12 at eps > 0 (top {pool} objects): {len(over) or 'none'}")
    for o, e, peak, failed, active, oldest in over:
        print(f"     {o[:12]}..  eps={e}: {peak:.3g}  failed {failed:.1%}, active {active:.1%}, "
              f"max backlog age {oldest} blocks")

    print("\n4. SCHEDULER SHILL (Lemma 4) ON REAL DEMAND")
    print(f"   eta={ETA}, gamma={GAMMA}, U* = {ustar_label}, price floor 1, shill = 0.1*U*,")
    print(f"   attacker builds every block; {trials} random and {trials} timing-aware injection blocks per")
    print(f"   object and eps; seed {SEED}; 95% bootstrap CIs from 1,000 resamples of each object's trials.")
    print("   break-even alpha sums the revenue change from the shill's own block b through b+h; > 1 means no")
    print("   allowed alpha deters the shill. 'Lemma 4' is block b+1 alone. eps = 0 is unanchored, so only")
    print("   horizons 1 and 10 are computed for it. timing-aware = injections where the base price is above")
    print("   the floor; opportunity share = share of random injections with break-even alpha > 1.")
    horizon = min(2000, n // 4)
    h0 = 10 if horizon > 10 else horizon  # eps = 0 summary horizon
    objects = priced[:pool]
    tasks = [(PI[o], U[o], ustar[o], e, horizon, trials, f"{SEED}:{o}:{e}", MAX_DEFER)
             for o in objects for e in EPS]
    with ProcessPoolExecutor() as pool_exec:
        results = list(pool_exec.map(_shill_task, tasks))
    res_of = {(o, e): r for (o, e), r in zip(((o, e) for o in objects for e in EPS), results)}
    summary = {e: {"rand": [], "rand_lo": [], "aware": [], "aware_lo": [], "opp": []} for e in EPS}
    paper_over = 0
    head = "".join(f"{'eps=' + str(e):>21}" for e in EPS)
    for i, o in enumerate(objects):
        u, pis = U[o], PI[o]
        mean_pi = sum(p * x for p, x in zip(pis, u)) / sum(u)
        paper = mean_pi * ETA * GAMMA / (1 - GAMMA)
        paper_over += paper > 1
        res = {e: res_of[(o, e)] for e in EPS}
        for e in EPS:
            st = res[e]["stats"][h0 if e == 0 else horizon]
            summary[e]["rand"].append(st["median"][0])
            summary[e]["rand_lo"].append(st["median"][1])
            summary[e]["aware"].append(st["aware"][0])
            summary[e]["aware_lo"].append(st["aware"][1])
            summary[e]["opp"].append(st["opp"][0])
        if i < top:
            active = sum(1 for x in u if x) / len(u)
            print(f"\n   {o[:12]}..  active {active:.0%}, mean pi {mean_pi:.2f}, paper formula {paper:.3f}")
            hs = [k for k in res[EPS[-1]]["stats"] if k != "lemma4"]
            def cells(h, name, pct=False):
                return "".join(f"{'unanchored':>21}" if h not in res[e]["stats"]
                               else fmt_ci(res[e]["stats"][h][name], pct) for e in EPS)
            for title, name, pct in (("random timing, median [95% CI]", "median", False),
                                     ("random timing, mean [95% CI]", "mean", False)):
                print(f"     {title}:")
                print(f"     {'h':>9}{head}")
                for h in hs:
                    print(f"     {h:>9}" + cells(h, name))
                print(f"     {'Lemma 4':>9}" + cells("lemma4", name))
            print("     timing-aware, median [95% CI]; above-floor blocks used/available: "
                  + ", ".join(f"eps={e}: {res[e]['aware_used']}/{res[e]['aware_n']}" for e in EPS))
            for h in hs:
                print(f"     {h:>9}" + cells(h, "aware"))
            print("     opportunity share [95% CI]:")
            for h in hs:
                print(f"     {h:>9}" + cells(h, "opp", pct=True))

    import numpy as np
    obj_rng = np.random.default_rng(SEED)
    print(f"\n   over the top {pool} objects (full horizon {horizon} blocks; eps = 0 at horizon {h0}):")
    print(f"     paper's own formula already exceeds 1 on {paper_over}/{pool} objects")
    for e in EPS:
        sm = summary[e]
        opp = np.asarray(sm["opp"])
        boot = np.median(opp[obj_rng.integers(0, opp.size, size=(1000, opp.size))], axis=1)
        print(f"     eps={e:<5} no alpha works: random timing {sum(x > 1 for x in sm['rand'])}/{pool} by median, "
              f"{sum(x > 1 for x in sm['rand_lo'])}/{pool} by CI lower bound; timing-aware "
              f"{sum(x > 1 for x in sm['aware'])}/{pool} by median, {sum(x > 1 for x in sm['aware_lo'])}/{pool} "
              f"by CI lower bound")
        print(f"     {'':<9} median opportunity share {np.median(opp):.0%} "
              f"[{np.percentile(boot, 2.5):.0%}, {np.percentile(boot, 97.5):.0%}] (CI from resampling objects)"
              + (f"  (horizon {h0})" if e == 0 else ""))
    print()
    if figs:
        plot(priced, U, figs, ustar)


def priorities(blocks, U, ranked, keep_cancelled=False):
    txs_in = [tx for txs in blocks for tx in txs if keep_cancelled or not tx.get("cancelled")]
    allpi = [tx["pi"] for tx in txs_in]
    hot = set(ranked[:10])
    hotpi = [tx["pi"] for tx in txs_in if any(s[1] and s[0] in hot for s in tx["shared"])]
    print("5. PRIORITY pi = gasPrice / referenceGasPrice (paper's Ethereum values: median 1.2, mean 5, p95 16)")
    for label, xs in (("all user txs", allpi), ("txs writing top-10 objects", hotpi)):
        print(f"   {label:<28} median {pct(xs, .5):6.2f}  mean {statistics.fmean(xs):6.2f}  p95 {pct(xs, .95):7.2f}")
    print()


def cancellations(blocks, U, ranked, base, ustar, ustar_label, top=10, burst_gap=100):
    """Section 6: Sui's own congestion cancellations, whatever --keep-cancelled says."""
    all_txs = [tx for txs in blocks for tx in txs]
    cancelled = [tx for tx in all_txs if tx.get("cancelled")]
    print("6. SUI'S OWN CONGESTION CANCELLATIONS")
    print(f"   cancelled txs: {len(cancelled)} of {len(all_txs)} user txs ({frac(len(cancelled), len(all_txs)):.2%})")
    if not cancelled:
        print()
        return
    bursts = []  # a gap of more than burst_gap checkpoints starts a new burst
    for cp in sorted({tx["cp"] for tx in cancelled}):
        if bursts and cp - bursts[-1][1] <= burst_gap:
            bursts[-1][1] = cp
        else:
            bursts.append([cp, cp])
    print(f"   bursts (gap > {burst_gap} checkpoints starts a new one): {len(bursts)}")
    for first, last in bursts:
        n = sum(1 for tx in cancelled if first <= tx["cp"] <= last)
        print(f"     checkpoints {first}..{last} ({last - first + 1} checkpoints): {n} cancelled txs")
    declaring = defaultdict(int)  # txs declaring each object mutable, cancelled or not
    hits = defaultdict(list)      # object -> cancelled txs declaring it mutable
    for tx in all_txs:
        for oid in {s[0] for s in tx["shared"] if s[1]}:
            declaring[oid] += 1
            if tx.get("cancelled"):
                hits[oid].append(tx)
    rank = {o: i + 1 for i, o in enumerate(ranked)}
    worst = sorted(hits, key=lambda o: len(hits[o]), reverse=True)[:top]
    print(f"   {'object':<14}{'cancelled':>10}{'of declaring':>14}{'first cp':>12}{'last cp':>12}{'rank (s.2)':>11}")
    for o in worst:
        cps = [tx["cp"] for tx in hits[o]]
        print(f"   {o[:12]+'..':<14}{len(hits[o]):10d}{len(hits[o]) / declaring[o]:14.1%}"
              f"{min(cps):12d}{max(cps):12d}{str(rank.get(o, '-')):>11}")
    print(f"   OW-TFM comparison (eps=0.5, U* = {ustar_label}), over the blocks with cancellations:")
    model = {}
    for o in worst:
        raw = sum(tx["t_raw"] for tx in hits[o])
        imputed = sum(tx["t_imp"] for tx in hits[o])
        if o in U and base.get(o, 0.0) > 0:
            path, _, _, dropped = prices(U[o], ustar[o], 0.5)
            blks = {tx["blk"] for tx in hits[o] if tx["blk"] < len(path)}
            peak = f"{max(path[b] for b in blks):.2f}" if blks else "n/a"
            if blks:
                first, last = min(blks), max(blks)
                model[o] = (sum(dropped[first:last + 1]), sum(dropped), raw, imputed)
        else:
            peak = "n/a (no executed demand on the object)"
        print(f"     {o[:12]}..  Sui rejected {raw:,.0f} compute raw (lower bound), {imputed:,.0f} imputed; "
              f"OW-TFM would have charged up to price {peak}")
    print(f"   model-cancelled (backlog older than {MAX_DEFER} blocks, eps=0.5) vs Sui's real cancellations,")
    print("   over each object's first..last cancellation block:")
    print(f"   {'object':<14}{'Sui raw':>12}{'Sui imputed':>13}{'model, same blocks':>20}{'model, whole window':>21}")
    for o in worst:
        if o in model:
            same, whole, raw, imputed = model[o]
            print(f"   {o[:12]+'..':<14}{raw:12,.0f}{imputed:13,.0f}{same:20,.0f}{whole:21,.0f}")
    print("   (cancelled txs record Sui's minimum computation bucket, 1,000 units: 'raw' is a lower bound;")
    print("    'imputed' uses nearby successful txs on the same objects. Most successful txs also fall in")
    print("    the 1,000-unit bucket, so the two are usually close)\n")


def impute_cancelled(blocks, apply, window=50):
    """Estimates each cancelled tx's real compute (t_imp) as the median compute of
    successful txs declaring any of the same shared objects mutable within +/-window
    checkpoints, falling back to those objects' overall median. With apply, the estimate
    replaces t, so it enters demand when cancelled txs are kept."""
    by_obj = defaultdict(list)  # object -> [(cp, t, tx id)] of successful txs declaring it mutable
    for txs in blocks:
        for tx in txs:
            if tx["ok"] and not tx.get("cancelled"):
                for oid in {s[0] for s in tx["shared"] if s[1]}:
                    by_obj[oid].append((tx["cp"], tx["t"], id(tx)))
    for v in by_obj.values():
        v.sort()
    cps = {o: [c for c, _, _ in v] for o, v in by_obj.items()}
    n_imputed, raw_total, imp_total = 0, 0.0, 0.0
    for txs in blocks:
        for tx in txs:
            if not tx.get("cancelled"):
                continue
            tx["t_imp"] = tx["t_raw"]
            objs = {s[0] for s in tx["shared"] if s[1] and s[0] in by_obj}
            near = {}  # tx id -> t, so a tx sharing several of the objects counts once
            for o in objs:
                lo = bisect_left(cps[o], tx["cp"] - window)
                hi = bisect_right(cps[o], tx["cp"] + window)
                near.update((i, t) for _, t, i in by_obj[o][lo:hi])
            if not near:
                near = {i: t for o in objs for _, t, i in by_obj[o]}
            if near:
                tx["t_imp"] = statistics.median(near.values())
                n_imputed += 1
            raw_total += tx["t_raw"]
            imp_total += tx["t_imp"]
            if apply:
                tx["t"] = tx["t_imp"]
    state = "applied to demand" if apply else "section 6 only; --impute-cancelled applies it to demand"
    print(f"imputed compute for {n_imputed} cancelled txs: total {imp_total:,.0f} (raw {raw_total:,.0f}); {state}")


def capacity_ustar(blocks, top=10, blk_range=None):
    """Sui's per-object budget per commit in compute units. The budget itself is time
    (target_utilization% of the estimated commit period, in estimated execution us) and
    per-tx execution estimates are not public, so it is calibrated from Sui's behaviour:
    while Sui is cancelling an object's transactions, the per-object debt limit holds its
    throughput at the budget, so U* = median executed compute on the object per block over
    the blocks with cancellations, pooled over the `top` most-cancelled objects.
    With blk_range=(first, last), only those blocks are used.
    Returns (budget in compute units per block, number of (object, block) samples)."""
    executed = defaultdict(float)  # (object, block) -> executed compute
    cancel_blocks = defaultdict(set)
    cancel_count = defaultdict(int)
    for txs in blocks:
        for tx in txs:
            if blk_range and not blk_range[0] <= tx["blk"] <= blk_range[1]:
                continue
            for oid in {s[0] for s in tx["shared"] if s[1]}:
                if tx.get("cancelled"):
                    cancel_blocks[oid].add(tx["blk"])
                    cancel_count[oid] += 1
                else:
                    executed[(oid, tx["blk"])] += tx["t"]
    worst = sorted(cancel_count, key=cancel_count.get, reverse=True)[:top]
    samples = [executed[(o, b)] for o in worst for b in cancel_blocks[o]]
    return (statistics.median(samples) if samples else None), len(samples)


def burst_ranges(blocks, gap=100):
    """Cancellation bursts (a gap of more than `gap` checkpoints starts a new one) as
    (first cp, last cp, first block, last block)."""
    cancelled = sorted(((tx["cp"], tx["blk"]) for txs in blocks for tx in txs if tx.get("cancelled")))
    bursts = []
    for cp, blk in cancelled:
        if bursts and cp - bursts[-1][1] <= gap:
            bursts[-1][1], bursts[-1][3] = cp, blk
        else:
            bursts.append([cp, cp, blk, blk])
    return [tuple(b) for b in bursts]


def split_check(blocks, U, base, scale, top=10):
    """Out-of-sample check of the capacity calibration: budget from the first burst only,
    model-cancelled vs Sui's cancellations on the later bursts (eps = 0.5)."""
    bursts = burst_ranges(blocks)
    print("6b. SPLIT CHECK (capacity calibrated on the first cancellation burst only)")
    if len(bursts) < 2:
        print(f"   only {len(bursts)} burst in the data: split not possible\n")
        return
    budget, samples = capacity_ustar(blocks, blk_range=bursts[0][2:])
    target = scale * budget
    later = bursts[1:]
    print(f"   burst 1: checkpoints {bursts[0][0]}..{bursts[0][1]}; budget {budget:,.0f} compute units/block "
          f"({samples} object-blocks); U* = {target:,.0f}")
    print(f"   evaluated on {len(later)} later bursts: "
          + ", ".join(f"{a}..{b}" for a, b, _, _ in later))
    sui = defaultdict(lambda: [0, 0.0, 0.0])  # object -> [cancelled txs, raw, imputed] in later bursts
    for txs in blocks:
        for tx in txs:
            if tx.get("cancelled") and any(a <= tx["blk"] <= b for _, _, a, b in later):
                for oid in {s[0] for s in tx["shared"] if s[1]}:
                    sui[oid][0] += 1
                    sui[oid][1] += tx["t_raw"]
                    sui[oid][2] += tx["t_imp"]
    worst = sorted(sui, key=lambda o: sui[o][0], reverse=True)[:top]
    print(f"   {'object':<14}{'Sui txs':>9}{'Sui raw':>12}{'Sui imputed':>13}{'model, later bursts':>21}")
    for o in worst:
        if o in U and base.get(o, 0.0) > 0:
            dropped = prices(U[o], target, 0.5)[3]
            model = f"{sum(sum(dropped[a:b + 1]) for _, _, a, b in later):,.0f}"
        else:
            model = "n/a"
        print(f"   {o[:12]+'..':<14}{sui[o][0]:9d}{sui[o][1]:12,.0f}{sui[o][2]:13,.0f}{model:>21}")
    print()


def ustar_basis(blocks):
    """Each object's mean compute per block from executed txs (successful and failed, not
    cancelled) declaring it mutable: the U* basis, the same whatever is kept or imputed."""
    total = defaultdict(float)
    for txs in blocks:
        for tx in txs:
            if not tx.get("cancelled"):
                for oid, mutable, _ in tx["shared"]:
                    if mutable:
                        total[oid] += tx["t"]
    return {o: v / len(blocks) for o, v in total.items()}


def plot(ranked, U, figs, ustar):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(figs, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(7.5, 4.6), sharex=True)
    for o in ranked[:3]:
        target = ustar[o]
        axes[0].plot([x / target for x in U[o]], lw=0.4, label=o[:10])
        axes[1].plot(prices(U[o], target, 0.5)[0], lw=0.8, label=o[:10])
    axes[0].set_ylabel("demand / U*")
    axes[0].set_title(f"Real Sui demand on the three busiest shared objects ({len(U[ranked[0]]):,} blocks)",
                      fontsize=9.5)
    axes[1].set_ylabel("OW-TFM price (eps = 0.5)")
    axes[1].set_xlabel("checkpoint")
    axes[1].legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "sui_prices.png"), dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--rgp", type=float, default=100.0)
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--figs", default=None)
    ap.add_argument("--agg", type=int, default=1, help="checkpoints per block")
    ap.add_argument("--target-scale", type=float, default=1.0, help="U* = scale x mean demand")
    ap.add_argument("--trials", type=int, default=60,
                    help="random and timing-aware shill injections per object and eps (each)")
    ap.add_argument("--keep-cancelled", action="store_true", help="keep congestion-cancelled txs")
    ap.add_argument("--impute-cancelled", action="store_true",
                    help="give cancelled txs the median compute of nearby successful txs on the same objects")
    ap.add_argument("--max-defer", type=int, default=None,
                    help=f"drop backlog older than K blocks (default: Sui's {SUI_MAX_DEFERRAL_ROUNDS} rounds / "
                         f"{SUI_COMMITS_PER_CHECKPOINT} commits per checkpoint / agg)")
    ap.add_argument("--target-mode", choices=("mean", "capacity", "capacity-2x"), default="mean",
                    help="mean: U* = scale x object's executed-tx mean demand; "
                         "capacity: one U* for all objects = Sui's per-object budget / 2, so the model's "
                         "2xU* cap equals Sui's (primary); capacity-2x: U* = the budget itself, so the "
                         "model's cap is twice Sui's (sensitivity check)")
    args = ap.parse_args()
    global MAX_DEFER
    default_defer = max(1, round(SUI_MAX_DEFERRAL_ROUNDS / SUI_COMMITS_PER_CHECKPOINT / args.agg))
    MAX_DEFER = args.max_defer if args.max_defer is not None else default_defer

    blocks, times = load(args.data, args.rgp, args.agg, args.keep_cancelled)
    impute_cancelled(blocks, args.impute_cancelled)
    base = ustar_basis(blocks)
    stats = object_stats(blocks)
    period_ms = 1000 * statistics.median(b - a for a, b in zip(times, times[1:]))
    capacity_scale = None
    if args.target_mode.startswith("capacity"):
        cap, samples = capacity_ustar(blocks)
        if cap is None:
            raise SystemExit("--target-mode capacity needs congestion cancellations in the data to calibrate")
        aligned = args.target_mode == "capacity"
        capacity_scale = args.target_scale * (0.5 if aligned else 1.0)
        value = capacity_scale * cap
        ustar = {o: value for o in base}
        ustar_label = (f"{value:,.0f} compute units per block for every object "
                       f"({'budget / 2: model cap = Sui cap' if aligned else 'budget: model cap = 2x Sui cap'})")
        mode_note = (f"target mode: {args.target_mode} "
                     f"({'PRIMARY: model cap 2U* equals Sui cap' if aligned else 'SENSITIVITY CHECK: model cap 2U* is twice Sui cap'}), "
                     f"U* = {value:,.0f} compute units/block (~{value / 1000:.1f} txs; budget {cap:,.0f} "
                     f"x {capacity_scale:g}).")
        commit_ms = period_ms / SUI_COMMITS_PER_CHECKPOINT
        budget_ms = SUI_TARGET_UTILIZATION / 100 * commit_ms
        mode_note += (f"\ncapacity calibration: Sui's budget is per commit, {SUI_TARGET_UTILIZATION}% of the commit "
                      f"period (~{budget_ms:.0f} ms of estimated execution per {commit_ms:.0f} ms commit, i.e. "
                      f"~{budget_ms * SUI_COMMITS_PER_CHECKPOINT:.0f} ms per {period_ms:.0f} ms checkpoint) + "
                      f"{SUI_BURST_US // 1000} ms burst per commit [protocol v144, ExecutionTimeEstimate, "
                      f"shared_object_congestion_tracker.rs commit_budget()]. The calibration is empirical per "
                      f"block (median executed compute per block on the 10 most-cancelled objects while Sui "
                      f"cancelled, {samples} object-blocks), so it already sums ~{SUI_COMMITS_PER_CHECKPOINT} "
                      f"commits per checkpoint: no commit-to-checkpoint conversion is needed")
    else:
        ustar = {o: args.target_scale * v for o, v in base.items()}
        ustar_label = f"{args.target_scale:g} x object's executed-tx mean demand"
        mode_note = f"target mode: mean, U* = {ustar_label}"
    ntx = sum(len(b) for b in blocks)
    executed = [tx for txs in blocks for tx in txs if not tx.get("cancelled")]
    min_bucket = frac(sum(1 for tx in executed if round(tx["t_raw"]) == 1000), len(executed))
    print(f"{len(blocks)} blocks of {args.agg} checkpoint(s), {ntx} user transactions; "
          f"keep-cancelled: {'on' if args.keep_cancelled else 'off'}; "
          f"impute-cancelled: {'on' if args.impute_cancelled else 'off'}")
    print("U* basis: executed txs (ok + failed, no cancelled)")
    print(f"seed: {SEED}")
    print(mode_note)
    print(f"max defer: {MAX_DEFER} blocks = {MAX_DEFER * args.agg} checkpoints. Sui "
          f"max_deferral_rounds_for_congestion_control = {SUI_MAX_DEFERRAL_ROUNDS} consensus rounds (live mainnet "
          f"config, protocol v144); measured {SUI_COMMITS_PER_CHECKPOINT} consensus commits per checkpoint from "
          f"commit-prologue transactions (1,500 checkpoints, one commit per round), so "
          f"{SUI_MAX_DEFERRAL_ROUNDS} rounds ~ {SUI_MAX_DEFERRAL_ROUNDS / SUI_COMMITS_PER_CHECKPOINT:.1f} checkpoints")
    if MAX_DEFER != default_defer:
        note = (" (old clock: one consensus round taken as one checkpoint)"
                if MAX_DEFER * args.agg == SUI_MAX_DEFERRAL_ROUNDS else "")
        print(f"SENSITIVITY: --max-defer {MAX_DEFER} overrides the corrected default of {default_defer}{note}")
    print(f"one checkpoint ~ {SUI_COMMITS_PER_CHECKPOINT:.1f} consensus commits (measured); deferral limit "
          f"converted to {round(SUI_MAX_DEFERRAL_ROUNDS / SUI_COMMITS_PER_CHECKPOINT)} checkpoints")
    print(f"note: compute t on Sui ~ transaction count ({min_bucket:.1%} of executed txs in the "
          f"minimum 1,000-unit bucket)\n")
    contingency(blocks, stats)
    U, PI = utilization(blocks, keep_cancelled=args.keep_cancelled)
    ranked = demand(U, args.top, blocks, stats, args.keep_cancelled)
    replay(U, PI, ranked, args.top, args.figs, base, ustar, ustar_label, stats, trials=args.trials)
    priorities(blocks, U, ranked, args.keep_cancelled)
    cancellations(blocks, U, ranked, base, ustar, ustar_label)
    if capacity_scale is not None:
        split_check(blocks, U, base, capacity_scale)


if __name__ == "__main__":
    main()
