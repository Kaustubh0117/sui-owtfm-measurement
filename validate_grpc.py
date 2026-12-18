#!/usr/bin/env python3
"""Compares a gRPC-collected JSONL file against a GraphQL-collected one on their common
checkpoints, field by field, for every field the analysis uses.

usage: validate_grpc.py GRAPHQL.jsonl GRPC.jsonl
"""
import json
import sys
from collections import Counter


def load(path):
    return {r["cp"]: r for r in map(json.loads, open(path))}


def main():
    gql, grpc = load(sys.argv[1]), load(sys.argv[2])
    common = sorted(set(gql) & set(grpc))
    print(f"common checkpoints: {len(common)} ({common[0]}..{common[-1]})")
    diffs = Counter()
    examples = {}
    n_tx = n_trunc = trunc_flag_diffs = 0

    def note(kind, cp, digest, detail):
        diffs[kind] += 1
        examples.setdefault(kind, (cp, digest, detail))

    for cp in common:
        a, b = gql[cp], grpc[cp]
        if a["ts"] != b["ts"]:
            note("ts", cp, None, (a["ts"], b["ts"]))
        if a.get("rgp") != b.get("rgp"):
            note("rgp", cp, None, (a.get("rgp"), b.get("rgp")))
        da = {t["digest"]: t for t in a["txs"]}
        db = {t["digest"]: t for t in b["txs"]}
        if [t["digest"] for t in a["txs"]] != [t["digest"] for t in b["txs"]]:
            note("tx set/order", cp, None, (len(da), len(db), sorted(set(da) ^ set(db))[:3]))
        for d in da.keys() & db.keys():
            ta, tb = da[d], db[d]
            n_tx += 1
            for f in ("ok", "price", "comp", "cancelled"):
                if ta[f] != tb[f]:
                    note(f, cp, d, (ta[f], tb[f]))
            sa = [(o, m) for o, m, _ in ta["shared"]]
            sb = [(o, m) for o, m, _ in tb["shared"]]
            if sa != sb:
                note("shared inputs/mutable", cp, d, (sa, sb))
                continue
            wa = [w for _, _, w in ta["shared"]]
            wb = [w for _, _, w in tb["shared"]]
            if ta.get("trunc"):
                n_trunc += 1
                trunc_flag_diffs += wa != wb  # GraphQL saw at most 50 object changes here
            elif wa != wb:
                note("written/amb/false", cp, d, (list(zip([o[:10] for o, _ in sa], wa, wb))))
    print(f"transactions compared: {n_tx:,}")
    if not diffs:
        print("RESULT: every compared field identical (ts, rgp, tx set and order, ok, price, comp, cancelled, "
              "shared inputs + mutable flags, written/amb/false)")
    for kind, count in diffs.most_common():
        print(f"DIFF {kind}: {count}; example {examples[kind]}")
    print(f"GraphQL-truncated transactions (>50 object changes): {n_trunc}; of these, written flags differ "
          f"in {trunc_flag_diffs} (gRPC has the complete change list)")


if __name__ == "__main__":
    main()
