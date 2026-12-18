#!/usr/bin/env python3
"""Verifies the 'declared but unused' and 'real write' rows of spotcheck.md against the
node: fetches each named object at its input and output version (gRPC GetObject at a
version), diffs the decoded contents field by field, and does the same for every changed
object owned (directly or through other objects) by it, i.e. its dynamic fields.

usage: spotcheck_diff.py spotcheck.md > spotcheck_diff.md
"""
import re
import sys

from sui_collect_grpc import CO, OBJECT_OWNER
from sui_inspect import get_object, get_tx, json_diff, short

ROW = re.compile(r"^- \[(\w+)\]\(.*?\) \(checkpoint ([\d,]+)\); object `(0x[0-9a-f]+)`")


def rows(path):
    section, out = None, []
    for line in open(path):
        if line.startswith("## "):
            section = ("unused" if "unused" in line else "written" if "real writes" in line else None)
        m = ROW.match(line)
        if m and section:
            out.append((section, m.group(1), m.group(2), m.group(3)))
    return out


def descendants(changed, root, root_contents):
    """Changed objects owned by root, or by a UID embedded in root's contents (e.g. a Bag or
    Table field), or by such an object in turn: the same rule as sui_collect.written_objects()."""
    found, frontier = {}, {root: root_contents}
    while frontier:
        new = {}
        for c in changed:
            if c.object_id in found or c.object_id == root or c.object_id in new:
                continue
            for owner in (c.input_owner, c.output_owner):
                if owner.kind != OBJECT_OWNER:
                    continue
                via = next((f"embedded UID in {short(p)}" if owner.address != p else "direct"
                            for p, raw in frontier.items()
                            if owner.address == p or bytes.fromhex(owner.address[2:]) in raw), None)
                if via:
                    kb, _ = versions(c)
                    new[c.object_id] = (get_object(c.object_id, kb)["contents"] if kb else b"", via)
                    break
        found.update(new)
        frontier = {k: v[0] for k, v in new.items()}
    return [(c, found[c.object_id][1]) for c in changed if c.object_id in found]


def versions(c):
    before = c.input_version if c.input_state == CO.INPUT_OBJECT_STATE_EXISTS else None
    after = c.output_version if c.output_state == CO.OUTPUT_OBJECT_STATE_OBJECT_WRITE else None
    return before, after


def show_diff(diff, limit=15):
    for k, a, b in diff[:limit]:
        print(f"    - `{k}`: `{str(a)[:80]}` -> `{str(b)[:80]}`")
    if len(diff) > limit:
        print(f"    - ... {len(diff) - limit} more fields")


def main():
    verdicts = []
    print("# Spot-check diff: object contents at input vs output version\n")
    print("Source: Sui mainnet full node gRPC (`LedgerService.GetObject` at a version, "
          "`GetTransaction` for the effects). Contents compared as decoded JSON, field by field, "
          "and as raw Move bytes.\n")
    for section, digest, cp, oid in rows(sys.argv[1]):
        tx = get_tx(digest)
        expect = "identical" if section == "unused" else "different"
        print(f"## {'Declared but unused' if section == 'unused' else 'Real write'}: "
              f"[{digest}](https://suiscan.xyz/mainnet/tx/{digest})\n")
        print(f"- checkpoint {cp}, status {'success' if tx['ok'] else tx['kind']}; object `{oid}`")
        target = next((c for c in tx["changed"] if c.object_id == oid), None)
        if target is None:
            print("- object not in the transaction's changed objects (declared, never versioned)\n")
            verdicts.append((section, digest, oid, "not changed at all", expect == "identical"))
            continue
        before, after = versions(target)
        a, b = get_object(oid, before), get_object(oid, after)
        diff = json_diff(a["json"], b["json"])
        same_bytes = a["contents"] == b["contents"]
        print(f"- type `{a['type']}`")
        print(f"- input version {before}, output version {after}")
        print(f"- raw contents identical: {same_bytes}; JSON fields differing: {len(diff)}")
        show_diff(diff)
        kids = descendants(tx["changed"], oid, a["contents"])
        kid_changed = 0
        print(f"- child objects (dynamic fields) changed in this transaction: {len(kids)}")
        for c, via in kids:
            kb, ka = versions(c)
            if kb is None or ka is None:
                kid_changed += 1
                print(f"  - `{short(c.object_id)}` ({via}) {'created' if kb is None else 'deleted/wrapped'}")
                continue
            ca, cb = get_object(c.object_id, kb), get_object(c.object_id, ka)
            d = json_diff(ca["json"], cb["json"])
            kid_changed += bool(d) or ca["contents"] != cb["contents"]
            print(f"  - `{short(c.object_id)}` ({via}; {ca['type'][-70:]}): {len(d)} fields differ")
            show_diff(d, 5)
        unchanged = same_bytes and not diff and kid_changed == 0
        result = "identical (no write)" if unchanged else "different (real write)"
        ok = unchanged == (expect == "identical")
        print(f"- **result: {result}; expected {expect} -> {'MATCHES' if ok else 'DOES NOT MATCH'} the collector's flag**\n")
        verdicts.append((section, digest, oid, result, ok))
    print("## Summary\n")
    print("| row | transaction | object | node says | matches collector |\n|---|---|---|---|---|")
    for section, digest, oid, result, ok in verdicts:
        print(f"| {section} | {digest[:10]}.. | `{short(oid)}` | {result} | {'yes' if ok else 'NO'} |")


if __name__ == "__main__":
    main()
