import argparse
import json


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def reject(value):
    raise ValueError("nonstandard number")


def validate(raw):
    if not isinstance(raw, str) or len(raw) > 4096:
        raise ValueError("expected short text")
    try:
        obj = json.loads(raw, object_pairs_hook=unique, parse_constant=reject)
    except (json.JSONDecodeError, RecursionError):
        raise ValueError("invalid JSON") from None
    if type(obj) is not dict or set(obj) != {"title", "priority"}:
        raise ValueError("expected exactly title and priority")
    title = obj["title"]
    if type(title) is not str or not title.strip() or len(title) > 60:
        raise ValueError("invalid title")
    title.encode("utf8")
    if type(obj["priority"]) is not int or not 1 <= obj["priority"] <= 5:
        raise ValueError("priority must be an integer from 1 to 5")
    return obj


def extract(model, retries):
    if type(retries) is not int or not 0 <= retries <= 5:
        raise ValueError("retries must be in 0..5")
    errors = []
    for attempt in range(1, retries + 2):
        raw = model(errors[-1] if errors else None)
        try:
            return dict(value=validate(raw), attempts=attempt, errors=errors)
        except ValueError as error:
            errors.append(str(error))
    return dict(value=None, attempts=len(errors), errors=errors)


def mock(mode):
    def respond(feedback):
        if mode == "stuck":
            return "{}"
        if mode == "repair":
            if feedback is None:
                return "{"
            if feedback == "invalid JSON":
                return '{"title":"Desk","priority":"3"}'
        return '{"title":"Desk","priority":3}'
    return respond


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=["clean", "repair", "stuck"], nargs="?", default="repair")
    cli.add_argument("--retries", type=int, default=2)
    args = cli.parse_args()
    try:
        result = extract(mock(args.mode), args.retries)
    except ValueError as error:
        cli.error(str(error))
    print(json.dumps(result))
    raise SystemExit(int(result["value"] is None))
