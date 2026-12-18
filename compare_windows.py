#!/usr/bin/env python3
"""Builds the window comparison table from sui_owtfm.py outputs (and the raw JSONL for
load statistics). Each column is one dataset: a label, its data file, its mean-mode
output and its capacity-mode output (either may be '-').

usage: compare_windows.py LABEL:DATA:MEAN_OUT:CAP_OUT [...]
"""
import json
import re
import statistics
import sys


def load_stats(path):
    cps = txs = failed = cancelled = 0
    for line in open(path):
        r = json.loads(line)
        cps += 1
        for t in r["txs"]:
            txs += 1
            failed += (not t["ok"]) and not t.get("cancelled")
            cancelled += bool(t.get("cancelled"))
    return {"checkpoints": cps, "txs/checkpoint": txs / cps, "failed tx share": failed / txs}


def section(text, start, end=None):
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i + len(start)) if end else -1
    return text[i:j if j > 0 else None]


def parse(text):
    out = {}
    s1 = section(text, "1. CONTINGENCY", "2. DEMAND")
    for block in re.split(r"\n   (?=all objects:|excluding )", s1)[1:]:
        label = "all" if block.startswith("all") else re.search(r"> (\d+%)", block).group(1)
        m = re.search(r"unused declared writes\s+([\d.]+)% \.\.\s+([\d.]+)%", block)
        f = re.search(r"unused share of attainable fee\s+([\d.]+)% \.\.\s+([\d.]+)%", block)
        w = re.search(r">=1 unused declared write\s+([\d.]+)% \.\.\s+([\d.]+)%", block)
        n = re.search(r"excluding (\d+) objects", block)
        out[f"contingency {label}: unused writes"] = f"{m.group(1)}-{m.group(2)}%"
        out[f"contingency {label}: unused fee share"] = f"{f.group(1)}-{f.group(2)}%"
        out[f"contingency {label}: txs with >=1 unused"] = f"{w.group(1)}-{w.group(2)}%"
        if n:
            out[f"spam objects (failed share > {label})"] = n.group(1)
    s2 = section(text, "2. DEMAND", "3. OW-TFM")
    m = re.search(r"top-10 share ([\d.]+)%", s2)
    out["top-10 demand share"] = f"{m.group(1)}%" if m else "-"
    rows = re.findall(r"^\s+0x\w+\.\.\s+[\d.]+%\s+([\d.]+)%\s+([\d.]+)\s+(-?[\d.]+)", s2, re.M)[:10]
    if rows:
        cv = [float(r[1]) for r in rows]
        lag = [float(r[2]) for r in rows]
        act = [float(r[0]) for r in rows]
        out["top-10 active blocks"] = f"{min(act):.0f}-{max(act):.0f}%"
        out["top-10 CV"] = f"{min(cv):.2f}-{max(cv):.2f}"
        out["top-10 lag-1 corr"] = f"{min(lag):.2f}-{max(lag):.2f}"
    m = re.search(r"all user txs\s+median\s+([\d.]+)\s+mean\s+([\d.]+)\s+p95\s+([\d.]+)", text)
    out["pi median / mean / p95"] = f"{m.group(1)} / {m.group(2)} / {m.group(3)}" if m else "-"
    s6 = section(text, "6. SUI'S OWN")
    m = re.search(r"cancelled txs: (\d+) of (\d+) user txs \(([\d.]+)%\)", s6)
    out["cancelled txs (share)"] = f"{m.group(1)} ({m.group(3)}%)" if m else "-"
    m = re.search(r"bursts \(gap[^)]*\): (\d+)", s6)
    out["cancellation bursts"] = m.group(1) if m else "0"
    return out


def mode_stats(text, tag):
    out = {}
    if not text:
        return out
    m = re.search(r"top 50 objects: (\d+)/(\d+) \((\d+)%\) cross 1e6", text)
    out[f"{tag}: knife-edge (cross 1e6 at eps=0)"] = f"{m.group(1)}/{m.group(2)} ({m.group(3)}%)" if m else "-"
    for eps in ("0.0", "0.25", "0.5", "1.0"):
        m = re.search(rf"eps={re.escape(eps)}\s+no alpha works: random timing (\d+)/50 by median, (\d+)/50 by CI lower "
                      rf"bound; timing-aware (\d+)/50 by median, (\d+)/50 by CI lower bound\s+median opportunity share "
                      rf"(\d+)% \[(\d+)%, (\d+)%\]", text)
        if m:
            out[f"{tag}: eps={eps} no-alpha random (med/CI)"] = f"{m.group(1)}/{m.group(2)}"
            out[f"{tag}: eps={eps} no-alpha timing-aware (med/CI)"] = f"{m.group(3)}/{m.group(4)}"
            out[f"{tag}: eps={eps} opportunity share"] = f"{m.group(5)}% [{m.group(6)}, {m.group(7)}]"
    table = section(text, "model-cancelled (backlog", "(cancelled txs record")
    rows = re.findall(r"0x\w+\.\.\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)", table)
    if rows:
        sui = sum(int(r[0].replace(",", "")) for r in rows)
        model = sum(int(r[2].replace(",", "")) for r in rows)
        out[f"{tag}: model/Sui cancelled, in-sample (top 10)"] = f"{model / sui:.2f}"
    split = section(text, "6b. SPLIT CHECK")
    if "split not possible" in split:
        out[f"{tag}: model/Sui cancelled, out-of-sample"] = "not possible (1 burst)"
    else:
        rows = re.findall(r"0x\w+\.\.\s+(\d+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)", split)
        if rows:
            sui = sum(int(r[1].replace(",", "")) for r in rows)
            model = sum(int(r[3].replace(",", "")) for r in rows)
            hit = sum(int(r[3].replace(",", "")) > 0 for r in rows)
            out[f"{tag}: model/Sui cancelled, out-of-sample"] = f"{model / sui:.2f} ({hit}/{len(rows)} objects)"
    return out


def main():
    cols = []
    for arg in sys.argv[1:]:
        label, data, mean_out, cap_out = arg.split(":")
        row = {k: (f"{v:.1%}" if "share" in k else f"{v:,.1f}" if isinstance(v, float) else f"{v:,}")
               for k, v in load_stats(data).items()}
        mean_text = open(mean_out).read() if mean_out != "-" else ""
        cap_text = open(cap_out).read() if cap_out != "-" else ""
        row.update(parse(mean_text or cap_text))
        row.update(mode_stats(mean_text, "mean"))
        row.update(mode_stats(cap_text, "capacity") if cap_text else {"capacity": "not run"})
        cols.append((label, row))
    keys = list(dict.fromkeys(k for _, row in cols for k in row))
    width = max(len(k) for k in keys) + 2
    print(f"{'':<{width}}" + "".join(f"{label:>24}" for label, _ in cols))
    for k in keys:
        print(f"{k:<{width}}" + "".join(f"{row.get(k, '-'):>24}" for _, row in cols))


if __name__ == "__main__":
    main()
