#!/usr/bin/env python3
"""Splits a collected JSONL file into one file per UTC hour (by checkpoint timestamp).

usage: split_hours.py DATA.jsonl OUT_PREFIX   ->  OUT_PREFIX_HH.jsonl
"""
import json
import sys
from collections import defaultdict


def main():
    src, prefix = sys.argv[1], sys.argv[2]
    hours = defaultdict(list)
    for line in open(src):
        hours[json.loads(line)["ts"][11:13]].append(line)
    for hh, lines in sorted(hours.items()):
        path = f"{prefix}_{hh}.jsonl"
        open(path, "w").writelines(lines)
        first, last = json.loads(lines[0]), json.loads(lines[-1])
        print(f"{path}: {len(lines)} checkpoints, {first['cp']}..{last['cp']}, {first['ts']} .. {last['ts']}")


if __name__ == "__main__":
    main()
