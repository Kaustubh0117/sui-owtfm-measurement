#!/usr/bin/env python3
"""Failure anatomy of the highest failed-share shared objects: for the top N objects (at least
MIN_TXS declaring txs, ranked by failed share of declaring txs), samples failed txs, fetches
each over gRPC, and reports failure types, Move calls and senders, to tell failed arbitrage
(flash swaps, swaps across several DEX packages) from spam.

usage: failed_objects.py DATA.jsonl [--top 20] [--sample 30] > failed_objects.md
"""
import argparse
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from sui_inspect import FRAMEWORK, failure_label, get_object, get_tx, short

CLOCK = "0x" + "0" * 63 + "6"
MIN_TXS = 200
SEED = 7


def scan(path, sample):
    stats = defaultdict(lambda: [0, 0, 0])  # object -> [declaring, failed, cancelled]
    pool = defaultdict(list)                # object -> reservoir of failed digests
    rng = random.Random(SEED)
    for line in open(path):
        r = json.loads(line)
        for t in r["txs"]:
            failed = not t["ok"] and not t["cancelled"]
            for oid, mutable, _ in t["shared"]:
                if not mutable or oid == CLOCK:
                    continue
                s = stats[oid]
                s[0] += 1
                s[2] += t["cancelled"]
                if failed:
                    s[1] += 1
                    if len(pool[oid]) < sample:
                        pool[oid].append(t["digest"])
                    elif (j := rng.randrange(s[1])) < sample:
                        pool[oid][j] = t["digest"]
    return stats, pool


def classify(tx):
    calls = [(p, m, f) for p, m, f in tx["calls"] if p not in FRAMEWORK]
    swap = [(p, m, f) for p, m, f in calls if "swap" in f.lower() or "swap" in m.lower()]
    flash = [(p, m, f) for p, m, f in calls if "flash" in f.lower() or "flash" in m.lower()]
    dex_pkgs = {p for p, _, _ in swap + flash}
    if flash or len(dex_pkgs) >= 2:
        return "arbitrage-shaped (flash swap or swaps on >= 2 packages)"
    if swap:
        return "single-package swap"
    if any(len(m) <= 2 and len(f) <= 3 for _, m, f in calls):
        return "obfuscated bot contract (1-2 letter module/function names)"
    if len({p for p, _, _ in calls}) == 1 and len(calls) <= 2:
        return "opaque: 1-2 calls into one non-DEX-named package"
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--sample", type=int, default=30)
    a = ap.parse_args()
    stats, pool = scan(a.data, a.sample)
    ranked = sorted(((s[1] / s[0], s[0], o) for o, s in stats.items() if s[0] >= MIN_TXS), reverse=True)[:a.top]
    digests = sorted({d for _, _, o in ranked for d in pool[o]})
    with ThreadPoolExecutor(16) as ex:
        txs = dict(zip(digests, ex.map(get_tx, digests)))
        types = dict(zip([o for _, _, o in ranked], ex.map(lambda o: get_object(o, None)["type"], [o for _, _, o in ranked])))

    print(f"# Failure anatomy of the {a.top} highest failed-share objects\n")
    print(f"Data: `{a.data}`. Objects with >= {MIN_TXS} txs declaring them as mutable shared inputs (Clock "
          f"excluded), ranked by failed share (failed = executed and reverted; congestion-cancelled txs are "
          f"not failures). Up to {a.sample} failed txs per object sampled uniformly (seed {SEED}) and fetched "
          f"from the full node over gRPC.\n")
    print("Classification is from the transaction's top-level Move calls (calls made inside a contract are not "
          "visible): **arbitrage-shaped** = a call named flash* or swaps into >= 2 packages; **single-package "
          "swap**; **opaque** = 1-2 calls into one package with no swap/flash names (typical of bot contracts "
          "that route internally); **obfuscated bot contract** = 1-2 letter module and function names (e.g. "
          "`m::gz`), whose swaps happen inside the contract; **other**.\n")
    overall_kind, overall_cls = Counter(), Counter()
    rows = []
    for share, n, o in ranked:
        sample = [txs[d] for d in pool[o]]
        kinds = Counter(failure_label(t) for t in sample)
        kinds_coarse = Counter(t["kind"] for t in sample)
        cls = Counter(classify(t) for t in sample)
        senders = Counter(t["sender"] for t in sample)
        fns = Counter(f"{short(p)}::{m}::{f}" for t in sample for p, m, f in t["calls"] if p not in FRAMEWORK)
        overall_kind.update(kinds_coarse)
        overall_cls.update(cls)
        rows.append((o, types[o].split("::", 1)[-1].split("<")[0], share, n, kinds_coarse.most_common(1)[0], cls.most_common(1)[0], len(senders), len(sample)))
        print(f"## `{o}`\n")
        print(f"- object type `{types[o]}`")
        print(f"- {stats[o][1]:,} of {n:,} declaring txs failed ({share:.1%}); {stats[o][2]:,} cancelled; "
              f"sampled {len(sample)} failed")
        print(f"- distinct senders in sample: {len(senders)} (top sender {senders.most_common(1)[0][1]}/{len(sample)})")
        print("- failure types: " + "; ".join(f"{k} x{v}" for k, v in kinds.most_common(4)))
        print("- shape: " + "; ".join(f"{k} x{v}" for k, v in cls.most_common()))
        print("- most common Move calls: " + "; ".join(f"`{k}` x{v}" for k, v in fns.most_common(4)))
        print()
    print("## Summary\n")
    print("| object | type | failed share | txs | main failure type | main shape | senders in sample |\n|---|---|---|---|---|---|---|")
    for o, ty, share, n, (k, kc), (c, cc), ns, m in rows:
        print(f"| `{short(o)}` | {ty} | {share:.0%} | {n:,} | {k} ({kc}/{m}) | {c} ({cc}/{m}) | {ns} |")
    total = sum(overall_kind.values())
    print(f"\nAll {total} sampled failed txs, by failure type: "
          + "; ".join(f"{k} {v / total:.0%}" for k, v in overall_kind.most_common()))
    print("\nBy shape: " + "; ".join(f"{k} {v / total:.0%}" for k, v in overall_cls.most_common()))


if __name__ == "__main__":
    main()
