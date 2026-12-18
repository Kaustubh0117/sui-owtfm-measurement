#!/usr/bin/env python3
"""gRPC lookups for spot checks: one transaction (status, failure, sender, Move calls,
changed objects) and one object at a given version (decoded JSON and raw contents).
Uses the connection and retry logic of sui_collect_grpc.py."""
from google.protobuf import field_mask_pb2, json_format

from sui_collect_grpc import CONGESTION, call
from sui.rpc.v2 import execution_status_pb2, ledger_service_pb2 as ledger  # noqa: E402 (path set by sui_collect_grpc)

FRAMEWORK = {"0x" + "0" * 63 + "1", "0x" + "0" * 63 + "2", "0x" + "0" * 63 + "3"}
TX_MASK = field_mask_pb2.FieldMask(paths=["transaction.sender", "transaction.kind", "effects.status",
                                          "effects.changed_objects"])
OBJ_MASK = field_mask_pb2.FieldMask(paths=["json", "contents", "object_type", "version", "owner"])
KIND = execution_status_pb2.ExecutionError.ExecutionErrorKind


def short(addr):
    return addr[:8] + ".." + addr[-4:] if addr.startswith("0x") and len(addr) > 16 else addr


def get_tx(digest):
    t = call("GetTransaction", ledger.GetTransactionRequest(digest=digest, read_mask=TX_MASK)).transaction
    st = t.effects.status
    out = {"digest": digest, "sender": t.transaction.sender, "ok": st.success, "kind": None,
           "description": "", "abort": None, "congested": [], "calls": [], "changed": list(t.effects.changed_objects)}
    if not st.success:
        e = st.error
        out["kind"] = KIND.Name(e.kind)
        out["description"] = e.description
        out["cancelled"] = e.kind == CONGESTION
        out["congested"] = list(e.congested_objects.objects) if e.HasField("congested_objects") else []
        if e.HasField("abort"):
            loc = e.abort.location
            out["abort"] = {"package": loc.package, "module": loc.module,
                            "function": loc.function_name or str(loc.function), "code": e.abort.abort_code}
    pt = t.transaction.kind.programmable_transaction
    for c in pt.commands:
        if c.HasField("move_call"):
            m = c.move_call
            out["calls"].append((m.package, m.module, m.function))
    return out


def failure_label(tx):
    if tx["ok"]:
        return "success"
    if tx["abort"]:
        a = tx["abort"]
        return f"MOVE_ABORT {short(a['package'])}::{a['module']}::{a['function']} code {a['code']}"
    return tx["kind"]


def get_object(object_id, version):
    req = ledger.GetObjectRequest(object_id=object_id, read_mask=OBJ_MASK)
    if version is not None:  # None = latest version
        req.version = version
    o = call("GetObject", req).object
    return {"type": o.object_type, "json": json_format.MessageToDict(o.json) if o.HasField("json") else None,
            "contents": o.contents.value}


def flatten(value, prefix=""):
    """Nested JSON -> {dotted.path: leaf}."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            out.update(flatten(v, f"{prefix}.{k}" if prefix else k))
        return out
    if isinstance(value, list):
        out = {}
        for i, v in enumerate(value):
            out.update(flatten(v, f"{prefix}[{i}]"))
        return out or {prefix: []}
    return {prefix: value}


def json_diff(a, b):
    fa, fb = flatten(a or {}), flatten(b or {})
    return [(k, fa.get(k, "<absent>"), fb.get(k, "<absent>")) for k in sorted(fa.keys() | fb.keys())
            if fa.get(k, "<absent>") != fb.get(k, "<absent>")]
