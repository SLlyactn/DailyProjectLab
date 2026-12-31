"""Synthetic test-order diagnostics. No external test discovery."""
import argparse
import json
from collections import Counter
from itertools import combinations, permutations
from math import factorial
from random import Random

CASES = ("translate", "header", "enable_cache", "preview", "render", "restore")


def fresh():
    return {"locale": "en", "cache": False, "preview": False}


def execute(case, state):
    if case == "translate":
        state["locale"] = "fr"
    elif case == "header":
        return state["locale"] == "en"
    elif case == "enable_cache":
        state["cache"] = True
    elif case == "preview":
        state["preview"] = True
    elif case == "render":
        return not (state["cache"] and state["preview"])
    elif case == "restore":
        state.update(fresh())
    else:
        raise ValueError("unknown case")
    return True


def replay(order, isolated=False):
    state = fresh()
    trace = []
    for name in order:
        if isolated:
            state = fresh()
        before = state.copy()
        ok = execute(name, state)
        trace.append(dict(case=name, before=before, after=state.copy(), passed=ok))
    return trace


def minimize(prefix, victim):
    # Increasing cardinality guarantees minimal size within this prefix.
    for size in range(len(prefix) + 1):
        for subset in combinations(prefix, size):
            if not replay((*subset, victim))[-1]["passed"]:
                return list(subset)
    raise ValueError("failure not reproduced")


def analyze(sample=720, seed=17, isolated=False):
    if type(sample) is not int or not 1 <= sample <= factorial(len(CASES)):
        raise ValueError("sample outside fixed domain")
    orders = list(permutations(CASES))
    if sample < len(orders):
        orders = Random(seed).sample(orders, sample)
    baseline = {name: replay([name])[0]["passed"] for name in CASES}
    failed_orders = 0
    counts = Counter()
    witnesses = {}
    for order in orders:
        trace = replay(order, isolated)
        failures = [i for i, row in enumerate(trace) if not row["passed"]]
        failed_orders += bool(failures)
        for i in failures:
            victim = order[i]
            counts[victim] += 1
            if victim not in witnesses and baseline[victim]:
                reduced = minimize(order[:i], victim)
                witnesses[victim] = dict(original=list(order), prefix=reduced,
                                         trace=replay([*reduced, victim]))
    return dict(sample=sample, seed=seed, isolated=isolated, standalone=baseline,
                failed_orders=failed_orders, failures=dict(counts), witnesses=witnesses)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--sample", type=int, default=720)
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--isolated", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--ci", action="store_true")
    a = p.parse_args()
    if not 1 <= a.sample <= 720:
        p.error("sample must be 1..720")
    r = analyze(a.sample, a.seed, a.isolated)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print("failed orders {failed_orders}/{sample}, isolated={isolated}".format(**r))
        for victim, count in r["failures"].items():
            witness = r["witnesses"][victim]
            print(victim, count, "reproduce:", " -> ".join(witness["prefix"] + [victim]))
            print("  leaked state", witness["trace"][-1]["before"])
    return int(a.ci and r["failed_orders"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
