#!/usr/bin/env python3
"""Backfills MoveCall targets (package::module::function, in command order) for a JSONL
collected before sui_collect_grpc.py recorded them (windows 1 and 2). Only successful
transactions that declare a mutable shared object other than the Clock are fetched: the
ones overdeclaration.py groups. Uses BatchGetTransactions, 200 digests per request.

Output: one line per batch, {"calls": {digest: ["0xpkg::module::function", ...]}}.
Resume-safe: digests already in OUT are skipped; an interrupted last line is dropped.

Window 1 was collected without digests. --by-checkpoint fetches each checkpoint instead and
keys transactions as "CP:INDEX" (position among the checkpoint's programmable transactions,
the order the collector kept), checking that each transaction's shared-input list matches.

usage: sui_calls_grpc.py DATA.jsonl OUT.jsonl [--workers N] [--by-checkpoint]
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from google.protobuf import field_mask_pb2

from sui_collect_grpc import PROGRAMMABLE, SHARED, call, ledger

CLOCK = "0x" + "0" * 63 + "6"
BATCH = 200  # the node's limit
MASK = field_mask_pb2.FieldMask(paths=["digest", "transaction.kind.programmable_transaction.commands"])


CP_MASK = field_mask_pb2.FieldMask(paths=[
    "transactions.transaction.kind.kind", "transactions.transaction.kind.programmable_transaction.inputs",
    "transactions.transaction.kind.programmable_transaction.commands",
])


def needs_calls(t):
    return t["ok"] and not t.get("cancelled") and any(s[1] and s[0] != CLOCK for s in t["shared"])


def wanted(path):
    return [t["digest"] for line in open(path) for t in json.loads(line)["txs"] if needs_calls(t)]


def fetch_checkpoint(rec):
    """Calls for one checkpoint's transactions, keyed CP:INDEX, aligned to the file's order."""
    cp = call("GetCheckpoint", ledger.GetCheckpointRequest(sequence_number=rec["cp"], read_mask=CP_MASK)).checkpoint
    prog = [tx.transaction.kind.programmable_transaction for tx in cp.transactions
            if tx.transaction.kind.kind == PROGRAMMABLE]
    if len(prog) != len(rec["txs"]):
        raise RuntimeError(f"checkpoint {rec['cp']}: {len(prog)} programmable txs on the node, {len(rec['txs'])} in file")
    calls = {}
    for i, (pt, t) in enumerate(zip(prog, rec["txs"])):
        node_shared = [(inp.object_id, bool(inp.mutable)) for inp in pt.inputs if inp.kind == SHARED]
        if node_shared != [(s[0], s[1]) for s in t["shared"]]:
            raise RuntimeError(f"checkpoint {rec['cp']} tx {i}: shared inputs differ, alignment broken")
        if needs_calls(t):
            calls[f"{rec['cp']}:{i}"] = [f"{c.move_call.package}::{c.move_call.module}::{c.move_call.function}"
                                         for c in pt.commands if c.HasField("move_call")]
    return {"calls": calls, "cp": rec["cp"]}


def existing(path):
    have, good = set(), []
    try:
        lines = open(path).read().splitlines()
    except FileNotFoundError:
        return have
    for line in lines:
        try:
            have.update(json.loads(line)["calls"])
            good.append(line)
        except (ValueError, KeyError):
            continue
    if len(good) != len(lines):
        open(path, "w").write("".join(g + "\n" for g in good))
    return have


def fetch(digests):
    r = call("BatchGetTransactions", ledger.BatchGetTransactionsRequest(digests=digests, read_mask=MASK))
    calls = {}
    for d, res in zip(digests, r.transactions):
        if not res.HasField("transaction"):
            raise RuntimeError(f"transaction {d} not returned: {res}")
        cmds = res.transaction.transaction.kind.programmable_transaction.commands
        calls[d] = [f"{c.move_call.package}::{c.move_call.module}::{c.move_call.function}"
                    for c in cmds if c.HasField("move_call")]
    return {"calls": calls}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--by-checkpoint", action="store_true")
    args = ap.parse_args()

    have = existing(args.out)
    if args.by_checkpoint:
        done_cps = {int(k.split(":")[0]) for k in have}
        # a checkpoint with no qualifying tx writes an empty dict; record those via "cp"
        try:
            done_cps |= {json.loads(line).get("cp") for line in open(args.out)}
        except FileNotFoundError:
            pass
        batches = [r for r in (json.loads(line) for line in open(args.data)) if r["cp"] not in done_cps]
        work, unit = fetch_checkpoint, "checkpoints"
    else:
        todo = [d for d in dict.fromkeys(wanted(args.data)) if d not in have]
        batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]
        work, unit = fetch, "batches"
    print(f"{len(have)} transactions already in {args.out}; fetching {len(batches)} {unit}",
          file=sys.stderr, flush=True)
    done, t0 = 0, time.time()
    with open(args.out, "a") as out, ThreadPoolExecutor(args.workers) as pool:
        for record in pool.map(work, batches):
            out.write(json.dumps(record, separators=(",", ":")) + "\n")
            out.flush()
            done += 1
            if done % 200 == 0 or done == len(batches):
                rate = done / (time.time() - t0)
                print(f"{done}/{len(batches)} {unit} ({rate:.2f}/s, ~{(len(batches) - done) / rate / 60:.0f} min left)",
                      file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
