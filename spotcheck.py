#!/usr/bin/env python3
"""Picks transactions to verify by hand on Suiscan: 4 declared-but-unused writes, 2
successful real writes, 2 congestion-cancelled, 2 from 100%-failed objects.

usage: spotcheck.py DATA.jsonl > spotcheck.md
"""
import json
import sys
from collections import defaultdict

from sui_inspect import FRAMEWORK, failure_label, get_tx, short

CLOCK = "0x" + "0" * 63 + "6"
LINK = "https://suiscan.xyz/mainnet/tx/{}"
# Fallback cancelled transactions from window 1 (checkpoint 353,200,246), if the data has none.
W1_CANCELLED = [("4Qzi5G55sAtfkSeFd9pyLbt2mEBxSyXvBbMR8CaCWFAm", 353200246,
                 "0xe05dafb5133bcffb8d59f4e12465dc0e9faeaa05e3e342a08fe135800e3e4407"),
                ("6AgqJzSZmPKUr3pg2ggfsE1HJtMS9PgTJxNq17eb3GMY", 353200246,
                 "0xe05dafb5133bcffb8d59f4e12465dc0e9faeaa05e3e342a08fe135800e3e4407")]


def main():
    unused, written, cancelled, txs_by_obj = [], [], [], defaultdict(list)
    stats = defaultdict(lambda: [0, 0])  # object -> [declaring txs, failed]
    seen_unused, seen_written, seen_tx = set(), set(), set()
    for line in open(sys.argv[1]):
        r = json.loads(line)
        for t in r["txs"]:
            muts = [s for s in t["shared"] if s[1] and s[0] != CLOCK]
            for oid, _, _ in muts:
                stats[oid][0] += 1
                stats[oid][1] += (not t["ok"]) and not t["cancelled"]
                if not t["ok"] and not t["cancelled"]:
                    txs_by_obj[oid].append((t["digest"], r["cp"]))
            if t["cancelled"]:
                if len(cancelled) < 2 and muts and t["digest"] not in seen_tx:
                    seen_tx.add(t["digest"])
                    cancelled.append((t["digest"], r["cp"], muts[0][0]))
                continue
            if not t["ok"]:
                continue
            for oid, _, w in muts:
                if t["digest"] in seen_tx:
                    break
                if w is False and oid not in seen_unused and len(unused) < 4:
                    unused.append((t["digest"], r["cp"], oid)); seen_unused.add(oid); seen_tx.add(t["digest"])
                elif w is True and oid not in seen_written and len(written) < 2:
                    written.append((t["digest"], r["cp"], oid)); seen_written.add(oid); seen_tx.add(t["digest"])
    ranked = sorted(stats.items(), key=lambda kv: -kv[1][0])
    spam = [o for o, (n, f) in ranked if n >= 200 and f == n][:2]
    if len(spam) < 2:  # fewer than 2 busy objects fail every time: fill with the highest failed shares
        busy = sorted(((f / n, o) for o, (n, f) in stats.items() if n >= 200), reverse=True)
        spam += [o for _, o in busy if o not in spam][:2 - len(spam)]
    full = sum(stats[o][0] == stats[o][1] for o in spam)
    failed_title = ("From 100%-failed objects" if full == len(spam) else
                    f"From the highest failed-share objects (>= 200 txs; {full} of {len(spam)} is 100% failed, "
                    f"the next-highest fills the rest)")
    failed = [(txs_by_obj[o][0][0], txs_by_obj[o][0][1], o,
               f" ({stats[o][1]:,} of {stats[o][0]:,} declaring txs failed, {stats[o][1] / stats[o][0]:.0%})")
              for o in spam]
    src = "window 2"
    if len(cancelled) < 2:
        cancelled, src = W1_CANCELLED, "window 1 (window 2 has fewer than 2)"

    def status(digest, oid):
        """The transaction's actual status from the node, so descriptions are not assumed."""
        tx = get_tx(digest)
        line = f"status: {failure_label(tx)}"
        if tx.get("cancelled"):
            line += f"; object named as congested: {'yes' if oid in tx['congested'] else 'no'}"
        calls = [f"{short(p)}::{m}::{f}" for p, m, f in tx["calls"] if p not in FRAMEWORK]
        if calls:
            line += "; Move calls: " + ", ".join(f"`{c}`" for c in calls[:6]) + (" ..." if len(calls) > 6 else "")
        return line

    def block(title, rows, what, show_status=False):
        print(f"## {title}\n")
        for d, cp, o, *note in rows:
            print(f"- [{d}]({LINK.format(d)}) (checkpoint {cp:,}); object `{o}`{''.join(note)}")
            if show_status:
                print(f"  - {status(d, o)}")
        print(f"\n  What to look for: {what}\n")

    print("# Spot-check list\n")
    block("Declared but unused (successful)", unused,
          "the object is listed as a shared, mutable input; in the effects / object changes it appears as "
          "mutated (new version), but its fields are identical before and after, and no child object under "
          "it changed. Open the object at the input and output versions to compare.")
    block("Successful with real writes", written,
          "the same object is a mutable shared input and its fields (e.g. pool balances, sequence numbers) "
          "differ between the input and output versions, or a child (dynamic field) object under it changed.")
    block(f"Congestion-cancelled (from {src})", cancelled,
          "status Failure, EXECUTION_CANCELED_DUE_TO_CONSENSUS_OBJECT_CONGESTION, with this object in the "
          "congested-objects list; nothing executed and no object contents changed.", show_status=True)
    block(failed_title, failed,
          "status Failure of the type shown on each row (taken from the node, not assumed: e.g. "
          "INSUFFICIENT_COIN_BALANCE when a flash swap cannot be repaid, MOVE_ABORT with the aborting "
          "module); the object is a mutable shared input whose version was bumped but whose contents did "
          "not change, since a failed transaction reverts. failed_objects.md has the failure mix per object.",
          show_status=True)


if __name__ == "__main__":
    main()
