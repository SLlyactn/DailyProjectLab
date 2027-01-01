"""Check synthetic two-part upload sessions against an immutable oracle."""
import argparse
import json
from itertools import product

CASES = ("fixed", "overwrite", "arrival", "late")
ACTIONS = ("1A", "2B", "1X", "finish", "abort", "poll")
INITIAL = ("open", None, None, None)


def oracle(state, action):
    phase, first, second, data = state
    if action == "poll":
        return 200, state
    if phase != "open":
        return (200 if action == "finish" and phase == "done" else 410), state
    if action == "abort":
        return 204, ("aborted", None, None, None)
    if action == "finish":
        if first is None or second is None:
            return 409, state
        return 200, ("done", first, second, first + second)
    index = int(action[0])
    if state[index] is not None:
        return (200 if state[index] == action[1] else 409), state
    return 201, state[:index] + (action[1],) + state[index+1:]


class Session:
    def __init__(self, mode):
        self.mode = mode
        self.parts = {}
        self.phase = "open"
        self.result = None

    def snapshot(self):
        return self.phase, self.parts.get(1), self.parts.get(2), self.result

    def request(self, action):
        if action == "poll" or (action == "finish" and self.phase == "done"):
            return 200
        if self.phase != "open":
            if self.mode == "late" and action[0].isdigit():
                self.parts[int(action[0])] = action[1]
            return 410
        if action == "abort":
            self.parts.clear()
            self.phase = "aborted"
            return 204
        if action == "finish":
            if len(self.parts) != 2:
                return 409
            keys = self.parts if self.mode == "arrival" else sorted(self.parts)
            self.result = "".join(self.parts[k] for k in keys)
            self.phase = "done"
            return 200
        k, content = int(action[0]), action[1]
        if k in self.parts:
            if self.parts[k] == content:
                return 200
            if self.mode == "overwrite":
                self.parts[k] = content
            return 409
        self.parts[k] = content
        return 201


def replay(mode, path):
    api, state = Session(mode), INITIAL
    for step, action in enumerate(path, 1):
        expected, state = oracle(state, action)
        actual = api.request(action)
        if actual != expected or api.snapshot() != state:
            return dict(path=path[:step], expected=expected, actual=actual,
                        model=state, observed=api.snapshot())
    return None


def demo(case):
    count = failures = status_only = 0
    first = None
    for size in range(1, 5):
        for path in product(ACTIONS, repeat=size):
            count += 1
            mismatch = replay(case, path)
            if mismatch:
                failures += 1
                first = first or mismatch
            # Independent comparison of the entire status sequence.
            api, state = Session(case), INITIAL
            for action in path:
                expected, state = oracle(state, action)
                if api.request(action) != expected:
                    status_only += 1
                    break
    return dict(case=case, paths=count, status_failures=status_only,
                state_or_status_failures=failures, first=first, ok=not failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, default=CASES[0])
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--ci", action="store_true")
    args = parser.parse_args()
    report = demo(args.case)
    print(json.dumps(report, indent=2 if args.json else None))
    raise SystemExit(int(args.ci and not report["ok"]))
