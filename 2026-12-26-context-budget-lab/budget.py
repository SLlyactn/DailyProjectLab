"""Offline, reversible run-length encoding for synthetic tool events."""
import argparse
import json
import sys
from itertools import groupby


def demo():
    ping = ("INFO", "worker-7 waiting for shard A")
    return ([ping] * 18 + [("ERROR", "shard A timeout")] * 2
            + [ping] * 12 + [("WARN", "retry limit reached"),
                             ("RESULT", "partial output: 3 of 4 shards")])


def pack(events):
    """Each block is [one-based start, count, level, message]."""
    blocks = []
    start = 1
    for (level, message), group in groupby(events):
        count = sum(1 for _ in group)
        if level == "INFO":
            blocks.append([start, count, level, message])
        else:
            blocks.extend([i, 1, level, message] for i in range(start, start + count))
        start += count
    return blocks


def expand(blocks):
    events = []
    for start, count, level, message in blocks:
        if start != len(events) + 1 or count < 1:
            raise ValueError("invalid evidence range")
        events.extend([(level, message)] * count)
    return events


def encode(rows):
    return json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def choose(events, budget):
    raw = encode(events)
    blocks = pack(events)
    folded = encode(blocks)
    if len(folded) < len(raw):
        mode, payload = "blocks", folded
    else:
        mode, payload = "raw", raw
    return mode, payload, len(raw), len(payload) <= budget


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, default=300, help="UTF-8 payload bytes")
    parser.add_argument("--restore", action="store_true", help="print restored input instead")
    args = parser.parse_args()
    if args.budget < 0:
        parser.error("budget must be nonnegative")
    events = demo()
    mode, payload, before, fits = choose(events, args.budget)
    print(f"{mode} {before} -> {len(payload)} bytes / {args.budget} "
          f"{'FIT' if fits else 'OVER'}", file=sys.stderr)
    if args.restore:
        if mode == "blocks":
            payload = encode(expand(json.loads(payload)))
        print("restored original (outside budget)", file=sys.stderr)
    sys.stdout.buffer.write(payload)
    return 0 if fits else 1


if __name__ == "__main__":
    sys.exit(main())
