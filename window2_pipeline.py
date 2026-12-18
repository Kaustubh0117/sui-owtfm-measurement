#!/usr/bin/env python3
"""Window 2 pipeline. Polls the collector's output (read-only) and
  1. as soon as 14:00-14:30 UTC is collected contiguously, runs the three window-1 configs
     on that half hour plus the comparison table vs window 1;
  2. when the full window is collected, reruns the three configs on all of it, splits it
     into its 1-hour thirds, runs mean + capacity on each third, and builds the full
     comparison table and the spot-check list.
Outputs go to results/window2/{half,full,thirds}. Safe to restart: finished stages are skipped.

usage: window2_pipeline.py PYTHON
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

PY = sys.argv[1]
START, COUNT = 351932849, 44444
DATA = "data/sui_351932849_44444_grpc.jsonl"
W1 = "data/sui_353200000_12000_v2.jsonl"
W1_COL = f"W1 Mon 0159-0248:{W1}:results/clock3/mean_10_keep.txt:results/clock3/capacity_primary.txt"
OUT = "results/window2"
HALF_END = "2026-12-03T14:30"
CONFIGS = {  # identical to the window-1 runs in results/clock3
    "mean_10_keep": ["--target-mode", "mean", "--target-scale", "1.0", "--keep-cancelled", "--trials", "500"],
    "capacity_primary": ["--target-mode", "capacity", "--keep-cancelled", "--impute-cancelled", "--trials", "500"],
    "capacity_defer10_oldclock": ["--target-mode", "capacity", "--keep-cancelled", "--impute-cancelled",
                                  "--trials", "500", "--max-defer", "10"],
}


def log(msg):
    line = f"[{datetime.now(timezone.utc):%H:%M:%S} UTC] {msg}"
    print(line, flush=True)
    with open(f"{OUT}/pipeline.log", "a") as f:
        f.write(line + "\n")


def load():
    rows = {}
    with open(DATA) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:  # line being written right now
                continue
            rows[r["cp"]] = r
    return rows


def prefix(rows):
    n = 0
    while START + n in rows:
        n += 1
    return [rows[START + i] for i in range(n)]


def write_jsonl(path, rows):
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, separators=(",", ":")) + "\n")


def analyse(data, outdir, names):
    os.makedirs(outdir, exist_ok=True)
    for name in names:
        path = f"{outdir}/{name}.txt"
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        t = time.time()
        rc = subprocess.run([PY, "sui_owtfm.py", data, *CONFIGS[name]], stdout=open(path + ".tmp", "w"),
                            stderr=subprocess.STDOUT).returncode
        os.replace(path + ".tmp", path)
        log(f"{path}: exit {rc}, {time.time() - t:.0f}s")


def usable(path):
    """A capacity run needs cancellations to calibrate; one that failed is 'not comparable'."""
    return path if os.path.exists(path) and "6. SUI" in open(path).read() else "-"


def compare(cols, path):
    args = [f"{label}:{data}:{usable(m)}:{usable(c)}" for label, data, m, c in cols]
    with open(path, "w") as f:
        subprocess.run([PY, "compare_windows.py", W1_COL, *args], stdout=f, stderr=subprocess.STDOUT)
    log(f"wrote {path}")


def main():
    os.makedirs(OUT, exist_ok=True)
    half = f"{OUT}/half"
    if not os.path.exists(f"{half}/comparison.txt"):
        log("waiting for 14:00-14:30 UTC")
        while True:
            p = prefix(load())
            if p and p[-1]["ts"] >= HALF_END:
                break
            log(f"contiguous through {p[-1]['ts'] if p else '-'} ({len(p)} checkpoints)")
            time.sleep(120)
        rows = [r for r in p if r["ts"] < HALF_END]
        write_jsonl("data/w2_half_1400_1430.jsonl", rows)
        log(f"half hour: {len(rows)} checkpoints {rows[0]['cp']}..{rows[-1]['cp']}")
        analyse("data/w2_half_1400_1430.jsonl", half, CONFIGS)
        compare([("W2 14:00-14:30".replace(":", ""), "data/w2_half_1400_1430.jsonl",
                  f"{half}/mean_10_keep.txt", f"{half}/capacity_primary.txt")], f"{half}/comparison.txt")

    log("waiting for the full window")
    while True:
        rows = load()
        if len(rows) >= COUNT and len(prefix(rows)) == COUNT:
            break
        p = prefix(rows)
        log(f"contiguous through {p[-1]['ts'] if p else '-'} ({len(p)}/{COUNT})")
        time.sleep(300)
    full_rows = prefix(rows)
    write_jsonl("data/w2_full_sorted.jsonl", full_rows)
    log(f"full window: {COUNT} checkpoints, {full_rows[0]['ts']} .. {full_rows[-1]['ts']}")
    full = f"{OUT}/full"
    analyse("data/w2_full_sorted.jsonl", full, CONFIGS)

    thirds = f"{OUT}/thirds"
    os.makedirs(thirds, exist_ok=True)
    subprocess.run([PY, "split_hours.py", "data/w2_full_sorted.jsonl", "data/w2_hour"],
                   stdout=open(f"{thirds}/split.txt", "w"))
    cols = [("W2 half 1400-1430", "data/w2_half_1400_1430.jsonl", f"{half}/mean_10_keep.txt",
             f"{half}/capacity_primary.txt"),
            ("W2 full 1400-1700", "data/w2_full_sorted.jsonl", f"{full}/mean_10_keep.txt",
             f"{full}/capacity_primary.txt")]
    for hh in ("14", "15", "16"):
        d = f"data/w2_hour_{hh}.jsonl"
        if not os.path.exists(d):
            log(f"no data for hour {hh}")
            continue
        analyse(d, f"{thirds}/{hh}", ["mean_10_keep", "capacity_primary"])
        cols.append((f"W2 {hh}00-{int(hh) + 1}00", d, f"{thirds}/{hh}/mean_10_keep.txt",
                     f"{thirds}/{hh}/capacity_primary.txt"))
    compare(cols, f"{OUT}/comparison_full.txt")
    with open(f"{OUT}/spotcheck.md", "w") as f:
        subprocess.run([PY, "spotcheck.py", "data/w2_full_sorted.jsonl"], stdout=f, stderr=subprocess.STDOUT)
    log("PIPELINE DONE")


if __name__ == "__main__":
    main()
