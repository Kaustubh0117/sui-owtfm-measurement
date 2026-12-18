#!/usr/bin/env python3
"""Collects consecutive Sui mainnet checkpoints through the full node's gRPC API
(sui.rpc.v2 LedgerService.GetCheckpoint, fullnode.mainnet.sui.io:443) into the same
compact JSONL format as sui_collect.py, which uses the slower, heavily rate-limited
GraphQL endpoint.

One GetCheckpoint call returns every transaction of a checkpoint with its effects and the
objects it read and wrote, already decoded, with no 50-item page limit; "trunc" is
therefore always false. Write detection is shared with sui_collect.py: each object
change is reshaped into the GraphQL form and passed to sui_collect.written_objects().

Resume-safe in the same way as sui_collect.py (skips checkpoints already in OUT.jsonl,
drops an interrupted last line, ends with the file in checkpoint order).

Needs grpcio, protobuf and googleapis-common-protos; stubs are in sui_rpc_pb/.

usage: sui_collect_grpc.py START_CHECKPOINT COUNT OUT.jsonl [--workers N]
"""
import argparse
import base64
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import grpc
from google.protobuf import field_mask_pb2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sui_rpc_pb"))
from sui.rpc.v2 import effects_pb2, execution_status_pb2, input_pb2, owner_pb2, transaction_pb2  # noqa: E402
from sui.rpc.v2 import ledger_service_pb2 as ledger, ledger_service_pb2_grpc as ledger_grpc  # noqa: E402

from sui_collect import load_existing, sort_file, written_objects  # noqa: E402

ENDPOINT = "fullnode.mainnet.sui.io:443"
CHECKPOINT_MASK = field_mask_pb2.FieldMask(paths=[
    "summary.timestamp", "summary.epoch",
    "transactions.digest", "transactions.transaction.kind",
    "transactions.transaction.gas_payment.price",
    "transactions.effects.status", "transactions.effects.gas_used",
    "transactions.effects.changed_objects", "transactions.effects.unchanged_consensus_objects",
    "objects.objects.object_id", "objects.objects.version", "objects.objects.contents",
])
EPOCH_MASK = field_mask_pb2.FieldMask(paths=["reference_gas_price"])

CO = effects_pb2.ChangedObject
CONGESTION = execution_status_pb2.ExecutionError.EXECUTION_CANCELED_DUE_TO_CONSENSUS_OBJECT_CONGESTION
PROGRAMMABLE = transaction_pb2.TransactionKind.PROGRAMMABLE_TRANSACTION
SHARED = input_pb2.Input.SHARED
OBJECT_OWNER = owner_pb2.Owner.OBJECT

_local = threading.local()
_rgp_cache, _rgp_lock = {}, threading.Lock()


def stub():
    if not hasattr(_local, "stub"):
        channel = grpc.secure_channel(ENDPOINT, grpc.ssl_channel_credentials(),
                                      options=[("grpc.max_receive_message_length", 1 << 30)])
        _local.stub = ledger_grpc.LedgerServiceStub(channel)
    return _local.stub


def call(method, request, retries=8):
    """Retries transient failures (deadline, unavailable) with backoff. HTTP 429 rate limiting
    (reported as UNAVAILABLE) is retried without limit, with jitter, and does not use up retries."""
    attempt = limited = 0
    while True:
        try:
            return getattr(stub(), method)(request, timeout=120)
        except grpc.RpcError as exc:
            if "429" in (exc.details() or ""):
                limited += 1
                time.sleep(min(30, 2 ** min(limited, 5)) * (0.5 + random.random()))
                continue
            attempt += 1
            if attempt == retries:
                raise
            time.sleep(min(60, 2 ** attempt))


def reference_gas_price(epoch):
    with _rgp_lock:
        if epoch in _rgp_cache:
            return _rgp_cache[epoch]
    try:
        value = int(call("GetEpoch", ledger.GetEpochRequest(epoch=epoch, read_mask=EPOCH_MASK)).epoch.reference_gas_price)
    except grpc.RpcError as exc:
        print(f"warning: reference gas price for epoch {epoch} unavailable ({exc.code().name}); writing rgp null",
              file=sys.stderr, flush=True)
        value = None
    with _rgp_lock:
        _rgp_cache[epoch] = value
    return value


def state(contents, owner):
    """A GraphQL-shaped object state, as sui_collect.written_objects() expects."""
    st = {}
    if owner is not None and owner.kind == OBJECT_OWNER:
        st["owner"] = {"address": {"address": owner.address}}
    if contents is not None:
        st["asMoveObject"] = {"contents": {"bcs": base64.b64encode(contents).decode()}}
    return st


def reshape_changes(effects, objects):
    """ChangedObject list -> GraphQL objectChanges nodes. Contents are looked up by
    (object id, version) in the checkpoint's object set; packages have no Move contents."""
    changes = []
    for ch in effects.changed_objects:
        before = after = None
        if ch.input_state == CO.INPUT_OBJECT_STATE_EXISTS:
            before = objects.get((ch.object_id, ch.input_version))
        if ch.output_state == CO.OUTPUT_OBJECT_STATE_OBJECT_WRITE:
            after = objects.get((ch.object_id, ch.output_version))
        changes.append({
            "address": ch.object_id,
            "idCreated": ch.id_operation == CO.CREATED,
            "idDeleted": ch.id_operation == CO.DELETED,
            "inputState": state(before, ch.input_owner if ch.HasField("input_owner") else None)
            if ch.input_state == CO.INPUT_OBJECT_STATE_EXISTS else None,
            "outputState": state(after, ch.output_owner if ch.HasField("output_owner") else None)
            if ch.output_state != CO.OUTPUT_OBJECT_STATE_DOES_NOT_EXIST else None,
        })
    return changes


def reduce_tx(tx, objects):
    kind = tx.transaction.kind
    if kind.kind != PROGRAMMABLE:
        return None
    effects = tx.effects
    status = effects.status
    cancelled = (not status.success and status.HasField("error") and status.error.kind == CONGESTION) or any(
        u.kind == effects_pb2.UnchangedConsensusObject.CANCELED and not status.success and status.error.kind == CONGESTION
        for u in effects.unchanged_consensus_objects)
    touched, ambiguous = written_objects(reshape_changes(effects, objects))
    shared = []
    for inp in kind.programmable_transaction.inputs:
        if inp.kind != SHARED:
            continue
        oid, mutable = inp.object_id, bool(inp.mutable)
        written = True if oid in touched else ("amb" if ambiguous else False)
        shared.append([oid, mutable, written if mutable else None])
    return {
        "digest": tx.digest,
        "ok": bool(status.success),
        "price": int(tx.transaction.gas_payment.price),
        "comp": int(effects.gas_used.computation_cost),
        "trunc": False,
        "cancelled": bool(cancelled),
        "shared": shared,
        # MoveCall targets in command order (window 3 onward; sui_calls_grpc.py backfills older files)
        "calls": [f"{c.move_call.package}::{c.move_call.module}::{c.move_call.function}"
                  for c in kind.programmable_transaction.commands if c.HasField("move_call")],
    }


def fetch_checkpoint(seq):
    cp = call("GetCheckpoint", ledger.GetCheckpointRequest(sequence_number=seq, read_mask=CHECKPOINT_MASK)).checkpoint
    objects = {(o.object_id, o.version): (o.contents.value if o.HasField("contents") else None)
               for o in cp.objects.objects}
    txs = [r for r in (reduce_tx(tx, objects) for tx in cp.transactions) if r is not None]
    return {"cp": seq, "ts": cp.summary.timestamp.ToJsonString(), "rgp": reference_gas_price(cp.summary.epoch),
            "txs": txs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start", type=int)
    ap.add_argument("count", type=int)
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=16)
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


if __name__ == "__main__":
    main()
