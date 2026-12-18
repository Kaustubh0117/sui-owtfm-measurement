#!/usr/bin/env python3
"""Finds the checkpoint range covering a UTC time window (binary search on checkpoint
timestamps over gRPC) and confirms the node still serves both ends.

usage: find_range.py START_ISO END_ISO     e.g. 2026-12-01T10:00:00Z 2026-12-01T15:00:00Z
prints: first checkpoint at or after START, last checkpoint before END, and the count
"""
import sys
from datetime import datetime

from google.protobuf import field_mask_pb2

from sui_collect_grpc import call, ledger

TS_MASK = field_mask_pb2.FieldMask(paths=["summary.timestamp"])


def ts(seq):
    cp = call("GetCheckpoint", ledger.GetCheckpointRequest(sequence_number=seq, read_mask=TS_MASK)).checkpoint
    return cp.summary.timestamp.ToDatetime()


def first_at_or_after(t, lo, hi):
    """Smallest checkpoint in [lo, hi] with timestamp >= t."""
    while lo < hi:
        mid = (lo + hi) // 2
        if ts(mid) < t:
            lo = mid + 1
        else:
            hi = mid
    return lo


def main():
    start, end = (datetime.fromisoformat(a.replace("Z", "+00:00")).replace(tzinfo=None) for a in sys.argv[1:3])
    info = call("GetServiceInfo", ledger.GetServiceInfoRequest())
    lowest, latest = info.lowest_available_checkpoint, info.checkpoint_height - 1
    print(f"node serves checkpoints {lowest:,} .. {latest:,} "
          f"({ts(lowest):%Y-%m-%d %H:%M:%S} .. {ts(latest):%Y-%m-%d %H:%M:%S} UTC)")
    if ts(lowest) > start:
        sys.exit(f"node has pruned the window start ({start} is before its lowest checkpoint)")
    a = first_at_or_after(start, lowest, latest)
    b = first_at_or_after(end, a, latest) - 1
    print(f"window {start} .. {end} UTC")
    print(f"first {a:,} at {ts(a)}  (previous {a - 1:,} at {ts(a - 1)})")
    print(f"last  {b:,} at {ts(b)}  (next {b + 1:,} at {ts(b + 1)})")
    print(f"RANGE {a} {b - a + 1}")


if __name__ == "__main__":
    main()
