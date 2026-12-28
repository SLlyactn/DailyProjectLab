"""Run fixed checks in a fresh Python process. JSON on stdout."""
import argparse
import ast
from contextlib import closing
from datetime import datetime, timezone
import inspect
import json
from time import perf_counter
from trace import Trace

from orders import Orders, price


PROFILES = ('defect', 'fixed')
SUITES = ('full', 'smoke')
GATES = (80, 95, 100)


def observation(label, expected, fn):
    try:
        actual = fn()
    except ValueError as error:
        actual = str(error)
    return dict(label=label, expected=expected, actual=actual, ok=actual == expected)


def unit(defect, suite, tracer):
    # Independent oracle table, including the boundary and both neighbours.
    cases = [(3, True, 75), (4, True, 90), (5, True, 115), (4, False, 100)]
    if suite == 'full':
        cases += [(0, False, 'quantity'), (6, True, 'quantity'),
                  (1, True, 25), (5, False, 125)]
    return [observation(f'price({n}, {member})', expected,
                        lambda: tracer.runfunc(price, n, member, defect))
            for n, member, expected in cases]


def integration(defect):
    with closing(Orders(defect)) as app:
        return [
            observation('会员四件结算', 90, lambda: app.place('A', 4, True)),
            observation('同单重试', 90, lambda: app.place('A', 4, True)),
            observation('重复扣库检查', (2, 1), lambda: app.snapshot()[:2]),
            observation('同键不同载荷', 'conflict', lambda: app.place('A', 1, True)),
            observation('超库存拒绝', 'sold out', lambda: app.place('B', 3, False)),
            observation('失败事务回滚', (2, 1), lambda: app.snapshot()[:2]),
            observation('重用已回滚编号', 50, lambda: app.place('B', 2, False)),
            observation('最终库存 / 订单数 / 实收', (0, 2, 140), app.snapshot),
        ]


def coverage(tracer, gate):
    source, first = inspect.getsourcelines(price)
    statements = {node.lineno for node in ast.walk(ast.parse(''.join(source)))
                  if isinstance(node, ast.stmt) and not isinstance(node, ast.FunctionDef)}
    counts = tracer.results().counts
    rows = []
    for offset, code in enumerate(source):
        number = first + offset
        hits = counts.get((price.__code__.co_filename, number), 0)
        rows.append(dict(number=number, code=code.rstrip(),
                         hits=hits if offset+1 in statements else None))
    missed = [r['number'] for r in rows if r['hits'] == 0]
    total = len(statements)
    hit = total - len(missed)
    return dict(lines=rows, missed=missed, hit=hit, total=total, gate=gate,
                ok=total > 0 and hit*100 >= gate*total)


def run(profile, suite, gate):
    if profile not in PROFILES or suite not in SUITES or type(gate) is not int or gate not in GATES:
        raise ValueError('invalid preset')
    defect = profile == 'defect'
    tracer = Trace(count=True, trace=False)
    started = datetime.now(timezone.utc).isoformat(timespec='milliseconds')
    start = perf_counter()
    stages = []
    for name, task in [('定价单测', lambda: unit(defect, suite, tracer)),
                       ('SQLite 交易集成', lambda: integration(defect)),
                       ('行覆盖门槛', lambda: coverage(tracer, gate))]:
        tick = perf_counter()
        result = task()
        if isinstance(result, list):
            checks = result
        else:
            checks = [dict(label='price 行覆盖率', expected=f'≥ {gate}%',
                           actual=f"{result['hit']}/{result['total']}", ok=result['ok'])]
        stages.append(dict(name=name, start_ms=round((tick-start)*1000, 3),
                           duration_ms=round((perf_counter()-tick)*1000, 3),
                           checks=checks, ok=all(c['ok'] for c in checks)))
    return dict(started=started, profile=profile, suite=suite, gate=gate,
                stages=stages, coverage=result, ok=all(s['ok'] for s in stages),
                elapsed_ms=round((perf_counter()-start)*1000, 3))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', choices=PROFILES, default='defect')
    parser.add_argument('--suite', choices=SUITES, default='full')
    parser.add_argument('--gate', choices=GATES, type=int, default=100)
    report = run(**vars(parser.parse_args()))
    print(json.dumps(report))
    raise SystemExit(0 if report['ok'] else 1)
