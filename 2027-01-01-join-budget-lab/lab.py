"""Predict inner join size without constructing row pairs."""
import argparse
import json
from collections import Counter


def plan(left, right, mode="m:1", nulls="match", budget=8):
    if mode not in ("1:1", "1:m", "m:1", "m:m") or nulls not in ("match", "skip") or budget < 0:
        raise ValueError("invalid policy")
    a, b = Counter(left), Counter(right)
    if nulls == "skip":
        a.pop(None, None)
        b.pop(None, None)
    violations = {}
    for side, rule, counts in zip(("left", "right"), mode.split(":"), (a, b)):
        if rule == "1":
            duplicates = [key for key, n in counts.items() if n > 1]
            if duplicates:
                violations[side] = duplicates
    pairs = [(key, a[key] * b[key]) for key in a if key in b]
    total = sum(n for _, n in pairs)
    return dict(rows=total, largest=max(pairs, key=lambda pair: pair[1], default=None),
                violations=violations, over=total > budget,
                allowed=not violations and total <= budget)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["1:1", "1:m", "m:1", "m:m"], default="m:1")
    parser.add_argument("--nulls", choices=["match", "skip"], default="match")
    parser.add_argument("--budget", type=int, default=8)
    parser.add_argument("--ci", action="store_true")
    args = parser.parse_args()
    if args.budget < 0:
        parser.error("negative budget")
    result = plan(["A", "A", "A", "B", None], ["A", "A", "B", None, None],
                  args.mode, args.nulls, args.budget)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(args.ci and not result["allowed"]))
