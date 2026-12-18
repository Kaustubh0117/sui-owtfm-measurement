#!/usr/bin/env python3
"""Collects consecutive Sui mainnet checkpoints from the public GraphQL endpoint into
a compact JSONL file, one line per checkpoint:

  {"cp": seq, "ts": iso, "rgp": int | null,
   "txs": [{"digest": str, "ok": bool, "price": int, "comp": int, "trunc": bool, "cancelled": bool,
            "shared": [[objectId, declaredMutable, written], ...]}]}
  digest: the transaction digest, for checking it on an explorer (the analysis ignores it)
  rgp: the epoch's reference gas price, null if it could not be fetched
  trunc: the transaction changed more than 50 objects, so some changes are missing and
         its written flags are unreliable
  cancelled: Sui cancelled the transaction for shared-object congestion
             (ExecutionCancelledDueToSharedObjectCongestion) without executing it
  written: true, false, "amb" (unwritten but untraceable), or null (declared read-only)

Only programmable (user) transactions are kept. Sui bumps the version of every shared
object declared mutable, even when nothing is written (always on failure), so the
version change alone does not show use. A declared-mutable object counts as written if
its Move contents changed, or if a changed object sits under it: owned by it directly,
or by a UID embedded in its contents (a Table or Bag field), following the ownership
chain upward. If some changed object hangs from a UID that can't be traced to any object
in the transaction's effects (an unchanged intermediate object hides the link), an
unwritten declaration is reported as "amb" (ambiguous) instead of false.
written is None for objects declared read-only.

Resume-safe: if OUT.jsonl exists, checkpoints already in it are skipped and new ones are
appended (an unparseable last line from an interrupted run is dropped); at the end the file
is put in checkpoint order.

usage: sui_collect.py START_CHECKPOINT COUNT OUT.jsonl [--workers N]
"""
import argparse
import base64
import json
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ENDPOINT = "https://graphql.mainnet.sui.io/graphql"

QUERY = """
query ($seq: UInt53!, $after: String) {
  checkpoint(sequenceNumber: $seq) {
    timestamp
    transactions(first: 50, after: $after) {
      pageInfo { hasNextPage endCursor }
      nodes {
        digest
        transactionJson
        gasInput { gasPrice }
        effects {
          status
          executionError { message }
          gasEffects { gasSummary { computationCost } }
          unchangedConsensusObjects(first: 50) {
            nodes { ... on ConsensusObjectCancelled { cancellationReason } }
          }
          objectChanges(first: 50) {
            pageInfo { hasNextPage }
            nodes {
              address idCreated idDeleted
              inputState { owner { ... on ObjectOwner { address { address } } } asMoveObject { contents { bcs } } }
              outputState { owner { ... on ObjectOwner { address { address } } } asMoveObject { contents { bcs } } }
            }
          }
        }
      }
    }
  }
}"""

RGP_QUERY = """
query ($seq: UInt53!) {
  checkpoint(sequenceNumber: $seq) { epoch { epochId referenceGasPrice } }
}"""

_rgp_warned = threading.Lock()


def post(variables, query=QUERY, retries=6):
    body = json.dumps({"query": query, "variables": variables}).encode()
    for attempt in range(retries):
        try:
            req = urllib.request.Request(ENDPOINT, body, {"content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.load(resp)
            if "errors" in data:
                raise RuntimeError(data["errors"])
            return data["data"]
        except Exception as exc:  # rate limits and transient errors: back off and retry
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)
            last = exc
    raise RuntimeError(last)


def contents(state):
    obj = (state or {}).get("asMoveObject") or {}
    return (obj.get("contents") or {}).get("bcs")


def owner(state):
    return (((state or {}).get("owner") or {}).get("address") or {}).get("address")


def addr_bytes(address):
    return bytes.fromhex(address[2:].rjust(64, "0"))


def written_objects(changes):
    """Addresses of objects that were really written, directly or through a changed
    object below them in the ownership tree, and whether some changed object's
    ownership chain could not be traced (making "not written" uncertain)."""
    raw = {}       # address -> decoded contents (input or output state)
    touched = set()
    owners = set()  # addresses (object ids or embedded UIDs) that own a changed object
    for ch in changes:
        addr = ch["address"]
        before, after = contents(ch["inputState"]), contents(ch["outputState"])
        raw[addr] = base64.b64decode(before or after or "")
        if ch["idCreated"] or ch["idDeleted"] or (before is not None and before != after):
            touched.add(addr)
            for st in (ch["inputState"], ch["outputState"]):
                if owner(st):
                    owners.add(owner(st))
    # propagate upward: an object owning a touched object (directly, or via a UID in its
    # contents) is itself touched, and so is its own owner
    changed = True
    while changed:
        changed = False
        for ch in changes:
            addr = ch["address"]
            if addr in touched:
                continue
            if addr in owners or any(addr_bytes(o) in raw[addr] for o in owners):
                touched.add(addr)
                for st in (ch["inputState"], ch["outputState"]):
                    if owner(st) and owner(st) not in owners:
                        owners.add(owner(st))
                changed = True
    linked = {ch["address"] for ch in changes}
    dangling = [o for o in owners
                if o not in linked and not any(addr_bytes(o) in raw[a] for a in linked)]
    return touched, bool(dangling)


def reduce_tx(node):
    kind = node["transactionJson"]["kind"]
    if kind.get("kind") != "PROGRAMMABLE_TRANSACTION":
        return None
    effects = node["effects"]
    trunc = bool(effects["objectChanges"]["pageInfo"]["hasNextPage"])
    reasons = [n.get("cancellationReason") for n in effects["unchangedConsensusObjects"]["nodes"]]
    message = (effects.get("executionError") or {}).get("message") or ""
    cancelled = "CONGESTED" in reasons or "cancelled due to congestion" in message
    touched, ambiguous = written_objects(effects["objectChanges"]["nodes"])
    shared = []
    for inp in kind["programmableTransaction"].get("inputs", []):
        if inp.get("kind") != "SHARED":
            continue
        oid, mutable = inp["objectId"], bool(inp.get("mutable"))
        written = True if oid in touched else ("amb" if ambiguous else False)
        shared.append([oid, mutable, written if mutable else None])
    return {
        "digest": node["digest"],
        "ok": effects["status"] == "SUCCESS",
        "price": int(node["gasInput"]["gasPrice"]),
        "comp": int(effects["gasEffects"]["gasSummary"]["computationCost"]),
        "trunc": trunc,
        "cancelled": cancelled,
        "shared": shared,
    }


def reference_gas_price(seq):
    """The checkpoint's epoch reference gas price, or None (with one warning) on any error."""
    try:
        return int(post({"seq": seq}, query=RGP_QUERY)["checkpoint"]["epoch"]["referenceGasPrice"])
    except Exception as exc:
        if _rgp_warned.acquire(blocking=False):  # first failure only; never released
            print(f"warning: reference gas price unavailable ({exc}); writing rgp null",
                  file=sys.stderr, flush=True)
        return None


def fetch_checkpoint(seq):
    rgp = reference_gas_price(seq)
    txs, after, ts = [], None, None
    while True:
        cp = post({"seq": seq, "after": after})["checkpoint"]
        ts = cp["timestamp"]
        for node in cp["transactions"]["nodes"]:
            tx = reduce_tx(node)
            if tx is not None:
                txs.append(tx)
        page = cp["transactions"]["pageInfo"]
        if not page["hasNextPage"]:
            return {"cp": seq, "ts": ts, "rgp": rgp, "txs": txs}
        after = page["endCursor"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start", type=int)
    ap.add_argument("count", type=int)
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    wanted = range(args.start, args.start + args.count)
    have = load_existing(args.out)
    seqs = [q for q in wanted if q not in have]
    print(f"{len(have)} checkpoints already in {args.out}; collecting {len(seqs)} more",
          file=sys.stderr, flush=True)
    done, t0 = 0, time.time()
    with open(args.out, "a") as out, ThreadPoolExecutor(args.workers) as pool:
        for record in pool.map(fetch_checkpoint, seqs):  # map keeps checkpoint order
            out.write(json.dumps(record, separators=(",", ":")) + "\n")
            out.flush()
            done += 1
            if done % 500 == 0 or done == len(seqs):
                rate = done / (time.time() - t0)
                eta = (len(seqs) - done) / rate / 60 if rate else float("nan")
                print(f"{len(have) + done}/{args.count} checkpoints ({rate:.1f}/s, ~{eta:.0f} min left)",
                      file=sys.stderr, flush=True)
    sort_file(args.out)


def load_existing(path):
    """Checkpoints already collected; drops an unparseable (interrupted) line by rewriting."""
    try:
        lines = open(path).read().splitlines()
    except FileNotFoundError:
        return set()
    good, have = [], set()
    for line in lines:
        try:
            have.add(json.loads(line)["cp"])
            good.append(line)
        except (ValueError, KeyError):
            continue
    if len(good) != len(lines):
        with open(path, "w") as f:
            f.write("".join(g + "\n" for g in good))
    return have


def sort_file(path):
    """Rewrites the file in checkpoint order (and without duplicates) if needed."""
    records = {}
    lines = open(path).read().splitlines()
    for line in lines:
        records[json.loads(line)["cp"]] = line
    ordered = [records[q] for q in sorted(records)]
    if ordered != lines:
        with open(path, "w") as f:
            f.write("".join(line + "\n" for line in ordered))


if __name__ == "__main__":
    main()
