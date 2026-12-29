"""Offline teaching resolver: deliberately not a PEP 440 or PubGrub implementation."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import re

VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")
CLAUSE = re.compile(r"(>=|<=|==|>|<)([0-9]+\.[0-9]+\.[0-9]+)\Z")
NAME = re.compile(r"[a-z][a-z0-9-]{0,63}\Z")


def version(s):
    if not isinstance(s, str) or not VERSION.fullmatch(s):
        raise ValueError("only x.y.z nonnegative versions")
    return tuple(map(int, s.split(".")))


@dataclass(frozen=True)
class Need:
    name: str
    spec: str
    source: str

    def __post_init__(self):
        if not NAME.fullmatch(self.name):
            raise ValueError("invalid package name")
        for clause in self.spec.split(","):
            match = CLAUSE.fullmatch(clause)
            if not match:
                raise ValueError("unsupported constraint: " + self.spec)
            version(match[2])

    def accepts(self, v):
        n = version(v)
        for clause in self.spec.split(","):
            op, target = CLAUSE.fullmatch(clause).groups()
            t = version(target)
            if not {">=": n>=t, "<=": n<=t, "==": n==t, ">": n>t, "<": n<t}[op]:
                return False
        return True


def deps(catalog, name, v):
    return [Need(n, s, f"{name}=={v}") for n,s in catalog[name][v]]


def resolve(catalog, roots, budget=1000):
    """MRV ordering, descending versions, bounded depth-first backtracking."""
    if type(budget) is not int or not 1 <= budget <= 10000:
        raise ValueError("budget must be 1..10000")
    if len(catalog) > 64:
        raise ValueError("demo catalog limited to 64 packages")
    steps, trace = 0, []

    def record(event, **fields):
        trace.append({"event": event, **fields})

    def search(chosen):
        nonlocal steps
        steps += 1
        if steps > budget:
            raise RuntimeError("search_budget_exhausted")
        needs = defaultdict(list)
        for r in roots:
            needs[r.name].append(r)
        for n,v in chosen.items():
            for r in deps(catalog, n,v):
                needs[r.name].append(r)
        candidates = {}
        for n, rs in sorted(needs.items()):
            versions = sorted(catalog.get(n, {}), key=version, reverse=True)
            allowed = [v for v in versions if all(r.accepts(v) for r in rs)]
            if not allowed or (n in chosen and chosen[n] not in allowed):
                record("conflict", package=n, chosen=chosen.get(n), available=versions,
                       requirements=[{"source":r.source,"spec":r.spec} for r in rs])
                return None
            if n not in chosen:
                candidates[n] = allowed
        if not candidates:
            return dict(sorted(chosen.items()))
        n = min(candidates, key=lambda k: (len(candidates[k]), k))
        for v in candidates[n]:
            record("try", package=n, version=v)
            result = search({**chosen, n:v})
            if result is not None:
                return result
            record("backtrack", package=n, version=v)
        return None

    try:
        chosen = search({})
        return {"status":"resolved" if chosen is not None else "unsatisfiable",
                "packages":chosen, "explored":steps, "trace":trace}
    except RuntimeError as ex:
        if str(ex) != "search_budget_exhausted":
            raise
        return {"status":"budget_exhausted","packages":None,"explored":budget,"trace":trace}


def canonical_digest(roots, selected_metadata):
    payload = {"roots": sorted((r.name,r.spec) for r in roots),
               "packages": selected_metadata}
    compact = json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=True)
    return hashlib.sha256(compact.encode()).hexdigest()


def lock(catalog, roots, selection):
    metadata = {}
    for n,v in sorted(selection.items()):
        metadata[n] = {"version":v, "dependencies":sorted([list(pair) for pair in catalog[n][v]])}
    return {"schema":1,"packages":dict(sorted(selection.items())),
            "digest":canonical_digest(roots, metadata)}


def verify_lock(catalog, roots, saved):
    """Do not select new versions: validate reachability, pinned constraints and metadata."""
    errors, visited = [], set()
    if not isinstance(saved, dict) or saved.get("schema") != 1 or not isinstance(saved.get("packages"),dict):
        return {"status":"stale","errors":["invalid_lock_schema"]}
    selected = saved["packages"]
    queue = list(roots)
    while queue:
        r = queue.pop(0)
        v = selected.get(r.name)
        if not isinstance(v,str) or v not in catalog.get(r.name,{}):
            errors.append(f"{r.source}: missing pinned version for {r.name}")
            continue
        if not r.accepts(v):
            errors.append(f"{r.source}: {r.name}=={v} violates {r.spec}")
        if r.name in visited:
            continue
        visited.add(r.name)
        queue.extend(deps(catalog,r.name,v))
    for n in sorted(set(selected)-visited):
        errors.append(f"unreachable pin: {n}")
    if not errors:
        rebuilt = lock(catalog,roots,selected)
        if saved.get("digest") != rebuilt["digest"]:
            errors.append("root constraints or selected dependency metadata changed")
    return {"status":"valid" if not errors else "stale","errors":errors}


def fixture():
    return {
        "notebook": {"2.0.0":[("arraylib",">=2.0.0"),("renderer",">=1.0.0")],
                     "1.0.0":[("arraylib",">=1.0.0,<2.0.0"),("renderer",">=1.0.0")]},
        "arraylib": {"2.0.0":[], "1.5.0":[]},
        "renderer": {"1.0.0":[("arraylib","<2.0.0")]},
        "legacy-plugin":{"1.0.0":[("arraylib","<2.0.0")]},
        "modern-plugin":{"1.0.0":[("arraylib",">=2.0.0")]},
        "cycle-a":{"1.0.0":[("cycle-b","==1.0.0")]},
        "cycle-b":{"1.0.0":[("cycle-a","==1.0.0")]}
    }


def roots_for(scenario):
    names = {"backtrack":["notebook"],"conflict":["legacy-plugin","modern-plugin"],
             "cycle":["cycle-a"],"empty":[]}[scenario]
    return [Need(n,">=1.0.0","root") for n in names]


def demo(scenario):
    registry, roots = fixture(), roots_for(scenario)
    result = resolve(registry,roots)
    if result["status"] == "resolved":
        saved = lock(registry,roots,result["packages"])
        result["lock"] = saved
        result["locked_check"] = verify_lock(registry,roots,saved)
        # Change only selected metadata; no fake dependency download.
        if scenario == "backtrack":
            changed = fixture()
            changed["renderer"]["1.0.0"] = [("arraylib",">=2.0.0")]
            result["after_metadata_change"] = verify_lock(changed,roots,saved)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario",choices=["backtrack","conflict","cycle","empty"],default="backtrack",nargs="?")
    args = p.parse_args()
    result = demo(args.scenario)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return {"resolved":0,"unsatisfiable":2,"budget_exhausted":3}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
