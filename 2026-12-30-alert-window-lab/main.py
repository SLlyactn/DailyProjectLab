"""Replay a synthetic queue-depth alert. No clock, network or dependencies."""
import argparse
import json

DEPTHS = (121, 34, 125, 131, 118, 39, 111, 122, 115, 41, 35, 26)
SAMPLES = tuple((i * 10, depth) for i, depth in enumerate(DEPTHS))


def replay(samples, wait=20, keep=20, threshold=100):
    """A sample is one completed evaluation, with elapsed seconds and depth."""
    if any(type(x) is not int or x < 0 for x in (wait, keep, threshold)):
        raise ValueError("settings must be nonnegative integers")

    previous = since = clear_since = None
    state = "inactive"
    timeline = []
    for second, depth in samples:
        if any(type(x) is not int or x < 0 for x in (second, depth)):
            raise ValueError("expected nonnegative integer time and depth")
        if previous is not None and second <= previous:
            raise ValueError("evaluation times must strictly increase")
        previous = second
        before = state
        if depth > threshold:
            clear_since = None
            if state == "inactive":
                since = second
                state = "pending"
            if state == "pending" and second - since >= wait:
                state = "firing"
        elif state == "firing":
            if clear_since is None:
                clear_since = second
            if second - clear_since >= keep:
                state = "inactive"
                since = clear_since = None
        else:
            state = "inactive"
            since = None

        event = "-"
        if before != state:
            event = {
                ("inactive", "pending"): "watch",
                ("inactive", "firing"): "open",
                ("pending", "firing"): "open",
                ("pending", "inactive"): "cancel",
                ("firing", "inactive"): "resolve",
            }[before, state]
        timeline.append(dict(second=second, depth=depth, state=state, event=event,
                             first_high=since, first_clear=clear_since))
    return timeline


def compare(wait, keep, threshold):
    result = {}
    for name, delay, grace in (("immediate", 0, 0), ("windowed", wait, keep)):
        rows = replay(SAMPLES, delay, grace, threshold)
        result[name] = dict(
            wait=delay, keep=grace, threshold=threshold, timeline=rows,
            opened=[r["second"] for r in rows if r["event"] == "open"],
            resolved=[r["second"] for r in rows if r["event"] == "resolve"],
        )
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wait", type=int, default=20, help="seconds above threshold")
    cli.add_argument("--keep", type=int, default=20, help="seconds to hold after first clear")
    cli.add_argument("--threshold", type=int, default=100, help="strict upper bound")
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    try:
        report = compare(args.wait, args.keep, args.threshold)
    except ValueError as exc:
        cli.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2))
        return
    print("second  depth  immediate    windowed     event     clear_since")
    for a, b in zip(report["immediate"]["timeline"], report["windowed"]["timeline"]):
        clear = b["first_clear"] if b["first_clear"] is not None else "-"
        print(f"{b['second']:>6}  {b['depth']:>5}  {a['state']:<11}  "
              f"{b['state']:<11}  {b['event']:<8}  {clear}")
    for name, row in report.items():
        print(f"{name}: open={row['opened']} resolve={row['resolved']}")


if __name__ == "__main__":
    main()
