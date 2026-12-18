#!/usr/bin/env python3
"""Window 3 pipeline (Tue 2026-12-01 10:00-15:00 UTC). Waits for the collector, then
  1. checks the window is contiguous and runs the window-2 configs (mean, capacity; 500 trials)
     on the full window and on each UTC hour;
  2. builds the comparison tables: window 3 vs window 1, and every window and hour together;
  3. waits for the windows 1-2 Move-call backfill and runs the over-declaration split on all
     three windows;
  4. redraws the figures (fig2 then plots every hourly sample with rank correlations).
Outputs go to results/window3/. Safe to restart: finished stages are skipped.

usage: window3_pipeline.py PYTHON
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

from window2_pipeline import CONFIGS

PY = sys.argv[1]
START, COUNT = 351160628, 74079
DATA = "data/sui_351160628_74079_grpc.jsonl"
OUT = "results/window3"
HOURS = ("10", "11", "12", "13", "14")
W1 = "W1 Mon 0159-0248:data/sui_353200000_12000_v2.jsonl:results/clock3/mean_10_keep.txt:" \
     "results/clock3/capacity_primary.txt"
W2 = ["W2 full 1400-1700:data/w2_full_sorted.jsonl:results/window2/full/mean_10_keep.txt:"
      "results/window2/full/capacity_primary.txt"] + \
     [f"W2 {h}00-{int(h) + 1}00:data/w2_hour_{h}.jsonl:results/window2/thirds/{h}/mean_10_keep.txt:"
      f"results/window2/thirds/{h}/capacity_primary.txt" for h in ("14", "15", "16")]
RUNS = ["mean_10_keep", "capacity_primary"]


def log(msg):
    line = f"[{datetime.now(timezone.utc):%H:%M:%S} UTC] {msg}"
    print(line, flush=True)
    with open(f"{OUT}/pipeline.log", "a") as f:
        f.write(line + "\n")


def wait_for(logfile, marker, what):
    log(f"waiting for {what}")
    while not (os.path.exists(logfile) and marker in open(logfile).read()):
        time.sleep(300)
    log(f"{what}: done")


def analyse(data, outdir):
    os.makedirs(outdir, exist_ok=True)
    for name in RUNS:
        path = f"{outdir}/{name}.txt"
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        t = time.time()
        rc = subprocess.run([PY, "sui_owtfm.py", data, *CONFIGS[name]], stdout=open(path + ".tmp", "w"),
                            stderr=subprocess.STDOUT).returncode
        os.replace(path + ".tmp", path)
        log(f"{path}: exit {rc}, {time.time() - t:.0f}s")


def compare(cols, path):
    with open(path, "w") as f:
        rc = subprocess.run([PY, "compare_windows.py", *cols], stdout=f, stderr=subprocess.STDOUT).returncode
    log(f"wrote {path} (exit {rc})")


def main():
    os.makedirs(OUT, exist_ok=True)
    wait_for(f"{OUT}/collect.log", "COLLECTOR DONE", "window-3 collection")
    seqs, first, last = [], None, None
    for line in open(DATA):
        r = json.loads(line)
        seqs.append(r["cp"])
        first = first or r["ts"]
        last = r["ts"]
    if seqs != list(range(START, START + COUNT)):
        log(f"ERROR: {len(seqs)} checkpoints, not the contiguous {START}..{START + COUNT - 1}")
        sys.exit(1)
    log(f"full window: {COUNT} contiguous checkpoints, {first} .. {last}")

    analyse(DATA, f"{OUT}/full")
    hours = f"{OUT}/hours"
    os.makedirs(hours, exist_ok=True)
    if not all(os.path.exists(f"data/w3_hour_{h}.jsonl") for h in HOURS):
        subprocess.run([PY, "split_hours.py", DATA, "data/w3_hour"], stdout=open(f"{hours}/split.txt", "w"))
    cols = [f"W3 full 1000-1500:{DATA}:{OUT}/full/mean_10_keep.txt:{OUT}/full/capacity_primary.txt"]
    for h in HOURS:
        analyse(f"data/w3_hour_{h}.jsonl", f"{hours}/{h}")
        cols.append(f"W3 {h}00-{int(h) + 1}00:data/w3_hour_{h}.jsonl:{hours}/{h}/mean_10_keep.txt:"
                    f"{hours}/{h}/capacity_primary.txt")
    compare([W1, *cols], f"{OUT}/comparison_w3.txt")
    compare([W1, *W2, *cols], f"{OUT}/comparison_all.txt")

    wait_for(f"{OUT}/calls_backfill.log", "BACKFILL DONE", "windows 1-2 Move-call backfill")
    with open(f"{OUT}/overdeclaration.md", "w") as f:
        rc = subprocess.run([PY, "overdeclaration.py",
                             "W1 Mon 7 Dec 0159-0248:data/sui_353200000_12000_v2.jsonl:data/calls_w1.jsonl",
                             "W2 Thu 3 Dec 1400-1700:data/w2_full_sorted.jsonl:data/calls_w2.jsonl",
                             f"W3 Tue 1 Dec 1000-1500:{DATA}"],
                            stdout=f, stderr=subprocess.PIPE, text=True)
    log(f"wrote {OUT}/overdeclaration.md (exit {rc.returncode}) {rc.stderr.strip()}")

    with open(f"{OUT}/figures.log", "w") as f:
        rc = subprocess.run([PY, "make_figures.py"], stdout=f, stderr=subprocess.STDOUT).returncode
    log(f"figures redrawn (exit {rc}); fig2 correlations in {OUT}/fig2_correlations.txt")
    log("PIPELINE DONE")


if __name__ == "__main__":
    main()
