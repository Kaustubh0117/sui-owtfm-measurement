#!/usr/bin/env python3
"""Splits the unused-declared-write headline (sui_owtfm.py section 1, "successful txs:
unused declared writes") into over-declaration and contingency.

Successful transactions are grouped by (function, shared object declared mutable). A group
with >= MIN_TXS transactions that never writes the object is over-declaration (the call
always declares it mutable and never needs it); one that writes it sometimes is contingent
(whether the write happens depends on run-time state). Groups that always write contribute
no unused writes; groups under MIN_TXS are left unclassified.

function = the first non-framework MoveCall target (package::module::function), else the
first MoveCall, else "(no move call)". Sensitivity: the full ordered call signature.
Both written-flag bounds are reported: ambiguous ("amb") counted as written (lower bound of
unused) or unused (upper bound), as in sui_owtfm.contingency_bound().

Calls come from the data file's "calls" field (window 3) or a sui_calls_grpc.py backfill
(keyed by digest, or "CP:INDEX" for window 1).

usage: overdeclaration.py LABEL:DATA.jsonl[:CALLS.jsonl] [...] > overdeclaration.md
"""
import json
import sys
from collections import Counter, defaultdict

from sui_inspect import FRAMEWORK

MIN_TXS = 20
CATS = ("over-declaration", "contingent", "unclassified (< 20 txs)")


def load_calls(path):
    calls = {}
    for line in open(path):
        calls.update(json.loads(line)["calls"])
    return calls


def first_call(calls):
    if not calls:
        return "(no move call)"
    return next((c for c in calls if c.split("::")[0] not in FRAMEWORK), calls[0])


def short(target):
    pkg, mod, fn = target.split("::") if target.count("::") == 2 else (target, "", "")
    return f"{pkg[:8]}..{pkg[-4:]}::{mod}::{fn}" if mod else target


def declarations(data, calls_path):
    """(signature, first call, object, written flag) for every mutable shared declaration of a
    successful, executed, non-truncated tx; same filter as sui_owtfm (price > 0)."""
    calls = load_calls(calls_path) if calls_path else None
    missing = 0
    for line in open(data):
        rec = json.loads(line)
        for i, t in enumerate(rec["txs"]):
            if t["price"] <= 0 or not t["ok"] or t.get("cancelled") or t.get("trunc"):
                continue
            mutable = [s for s in t["shared"] if s[1]]
            if not mutable:
                continue
            if calls is None:
                c = t.get("calls")
            else:
                c = calls.get(t["digest"]) if "digest" in t else calls.get(f"{rec['cp']}:{i}")
            if c is None:
                missing += len(mutable)
                c = ["(calls missing)"]
            sig = " > ".join(dict.fromkeys(c)) or "(no move call)"
            for oid, _, w in mutable:
                yield sig, first_call(c), oid, w
    if missing:
        print(f"WARNING: {missing} declarations have no calls recorded", file=sys.stderr)


def split(decls, key_index, amb_written):
    groups = defaultdict(lambda: [0, 0])  # (function, object) -> [txs, written]
    for d in decls:
        g = groups[(d[key_index], d[2])]
        g[0] += 1
        g[1] += d[3] is True or (amb_written and d[3] == "amb")
    unused, ngroups, top = Counter(), Counter(), Counter()
    for k, (n, w) in groups.items():
        if n == w:
            continue
        cat = CATS[2] if n < MIN_TXS else CATS[0] if w == 0 else CATS[1]
        unused[cat] += n - w
        ngroups[cat] += 1
        if cat == CATS[0]:
            top[k] = n
    declared = sum(n for n, _ in groups.values())
    return declared, unused, ngroups, top


def main():
    print("# Over-declaration vs contingency\n")
    print(f"Groups: successful txs keyed by (function, mutable shared object). >= {MIN_TXS} txs and never "
          "writes = over-declaration; sometimes writes = contingent. Shares are of all unused declared "
          "writes (the section-1 headline). Bounds: ambiguous written flags counted as written (lower) / "
          "unused (upper).\n")
    summary = []
    for arg in sys.argv[1:]:
        label, data, *calls = arg.split(":")
        decls = list(declarations(data, calls[0] if calls else None))
        print(f"## {label}\n")
        print("| keying | bound | unused / declared | over-declaration | contingent | unclassified (<20) | "
              "groups over / contingent |")
        print("|---|---|---|---|---|---|---|")
        tops = None
        for key_name, key_index in (("first call", 1), ("full signature", 0)):
            for bound, amb in (("lower", True), ("upper", False)):
                declared, unused, ng, top = split(decls, key_index, amb)
                total = sum(unused.values())
                shares = [unused[c] / total for c in CATS]
                print(f"| {key_name} | {bound} | {total:,} / {declared:,} ({total / declared:.1%}) | "
                      + " | ".join(f"{s:.1%}" for s in shares) + f" | {ng[CATS[0]]:,} / {ng[CATS[1]]:,} |")
                if key_index == 1:
                    summary.append((label, bound, total / declared, *shares))
                    if not amb:
                        tops = top
        print("\nLargest over-declaration groups (first call, upper bound): txs that declared the object "
              "mutable and never wrote it\n")
        for (fn, oid), n in tops.most_common(8):
            print(f"- `{short(fn)}` on `{oid[:10]}..{oid[-4:]}`: {n:,} txs")
        print()
    print("## Summary (first-call keying)\n")
    print("| window | bound | unused / declared | over-declaration | contingent | unclassified |")
    print("|---|---|---|---|---|---|")
    for label, bound, u, o, c, s in summary:
        print(f"| {label} | {bound} | {u:.1%} | {o:.1%} | {c:.1%} | {s:.1%} |")


if __name__ == "__main__":
    main()
