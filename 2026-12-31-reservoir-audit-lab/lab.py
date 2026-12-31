"""Sample stream positions and check all random choices for small streams."""
import argparse
import json
from collections import Counter
from itertools import product
from math import comb
from random import Random


def sample(rows, k, draw):
    """draw(stop) returns an integer in [0, stop). Keep original positions."""
    if k < 0:
        raise ValueError("negative capacity")
    slots = []
    if k == 0:
        return slots
    for i, row in enumerate(rows, 1):
        if i <= k:
            slots.append((i, row))
        else:
            slot = draw(i)
            if slot < k:
                slots[slot] = (i, row)
    return sorted(slots)


def audit(n, k):
    """Enumerate equal-probability draw paths using the same sampling code."""
    if not 0 <= n <= 8 or k < 0:
        raise ValueError("audit needs 0 <= n <= 8 and k >= 0")
    choices = [range(i) for i in range(k + 1, n + 1)] if k else []
    counts = Counter()
    for path in product(*choices):
        draws = iter(path)
        bounds = iter(range(k + 1, n + 1))

        def replay(stop):
            if stop != next(bounds):
                raise ValueError("unexpected random range")
            return next(draws)

        result = sample(range(n), k, replay)
        counts[tuple(i for i, _ in result)] += 1
    expected = comb(n, min(n, k))
    return dict(paths=sum(counts.values()), subsets=len(counts),
                expected=expected, least=min(counts.values()),
                most=max(counts.values()),
                uniform=len(counts) == expected and len(set(counts.values())) == 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=5)
    parser.add_argument("--size", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.rows <= 100000 or args.size < 0:
        parser.error("rows must be 0..100000 and size nonnegative")
    if args.audit and args.rows > 8:
        parser.error("audit supports up to 8 rows")
    stream = (f"sensor-{i % 3}" for i in range(args.rows))
    report = dict(sample=sample(stream, args.size, Random(args.seed).randrange))
    if args.audit:
        report["audit"] = audit(args.rows, args.size)
    print(json.dumps(report, indent=2))
    return int(args.audit and not report["audit"]["uniform"])


if __name__ == "__main__":
    raise SystemExit(main())
