#!/usr/bin/env python3
"""Per-minute declared vs actually written shared-object writes, for fig9, saved to
figures/data/writes_{W}.json. Same rules as sui_owtfm.contingency_bound() (fig1): successful
txs only, price > 0, truncated and congestion-cancelled txs excluded, Clock excluded;
"declared" = shared objects declared mutable, "written" counted two ways: ambiguous flags as
written (high written, low unused) or as unused (low written, high unused).
Also prints the window totals, which must reproduce fig1's unused-write range.

usage: writes_per_minute.py
"""
import json
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor

WINDOWS = {"W1": "data/sui_353200000_12000_v2.jsonl", "W2": "data/w2_full_sorted.jsonl",
           "W3": "data/sui_351160628_74079_grpc.jsonl"}
CLOCK = "0x" + "0" * 63 + "6"
OUT = "figures/data"


def per_minute(item):
    name, path = item
    rows = OrderedDict()  # "HH:MM" -> [checkpoints, declared, written amb=written, written amb=unused]
    for line in open(path):
        rec = json.loads(line)
        r = rows.setdefault(rec["ts"][11:16], [0, 0, 0, 0])
        r[0] += 1
        for t in rec["txs"]:
            if t["price"] <= 0 or not t["ok"] or t.get("trunc") or t.get("cancelled"):
                continue
            for oid, mutable, w in t["shared"]:
                if mutable and oid != CLOCK:
                    r[1] += 1
                    r[2] += w is True or w == "amb"
                    r[3] += w is True
    out = [{"minute": m, "checkpoints": c, "declared": d, "written_amb_written": hi, "written_amb_unused": lo}
           for m, (c, d, hi, lo) in rows.items()]
    json.dump({"window": name, "date": json.loads(open(path).readline())["ts"][:10], "minutes": out},
              open(f"{OUT}/writes_{name}.json", "w"))
    d = sum(r["declared"] for r in out)
    hi = sum(r["written_amb_written"] for r in out)
    lo = sum(r["written_amb_unused"] for r in out)
    return name, len(out), d, 1 - hi / d, 1 - lo / d


def main():
    with ProcessPoolExecutor(3) as ex:
        for name, n, d, u_lo, u_hi in ex.map(per_minute, WINDOWS.items()):
            print(f"{name}: {n} minutes, {d:,} declared writes; unused {u_lo:.1%} .. {u_hi:.1%} (fig1 check)")


if __name__ == "__main__":
    main()
