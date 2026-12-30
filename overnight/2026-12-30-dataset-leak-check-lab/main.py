"""Synthetic split audit. No files or network."""
import argparse
import json
import unicodedata
from collections import Counter
from itertools import combinations
from typing import NamedTuple


class Row(NamedTuple):
    id: str
    split: str
    group: str
    day: int
    ready: int
    text: str


WINDOW = {'train': (1, 11), 'valid': (11, 16), 'test': (16, 21)}
DATA = (
    Row('A','train','g1',1,1,'rotor speed warning'),
    Row('B','valid','g2',12,12,'rotor speed warning'),
    Row('C','train','g3',3,3,'north bay sensor reports pressure drop'),
    Row('D','test','g4',18,18,'north bay sensor reports pressure drop again'),
    Row('E','valid','g5',13,13,'circuit temperature normal'),
    Row('F','test','g5',17,17,'fan vibration'),
    Row('G','train','g6',12,12,'loose pin'),
    Row('H','valid','g7',14,15,'future service note'),
    Row('I','train','g8',8,7,'motor offline'),
    Row('J','valid','g9',11,11,'valve open'),
    Row('K','test','g10',16,15,'load balanced'),
)


def norm(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def audit(rows, threshold=80):
    items = sorted(rows, key=lambda x:x.id)
    if len({r.id for r in items}) != len(items) or not 1 <= threshold <= 100:
        raise ValueError('duplicate ID or invalid threshold')
    issues = []
    tokens = {}
    for r in items:
        if not (r.id.strip() and r.group.strip() and norm(r.text) and r.split in WINDOW):
            raise ValueError('missing identifier, text or invalid split')
        tokens[r.id] = set(norm(r.text).split())
        lo, hi = WINDOW[r.split]
        if not lo <= r.day < hi:
            issues.append(dict(kind='window', ids=[r.id], day=r.day, allowed=[lo,hi]))
        if r.ready > r.day:
            issues.append(dict(kind='future_feature', ids=[r.id], lag=r.ready-r.day))
    for a,b in combinations(items,2):
        if a.split == b.split:
            continue
        ids = [a.id,b.id]
        if a.group == b.group:
            issues.append(dict(kind='group', ids=ids, group=a.group))
        x,y = tokens[a.id],tokens[b.id]
        common,total = len(x & y),len(x | y)
        if norm(a.text) == norm(b.text):
            issues.append(dict(kind='exact', ids=ids, raw_equal=a.text == b.text))
        elif common*100 >= threshold*total:
            issues.append(dict(kind='near', ids=ids, overlap=common, union=total))
    return issues


def preview(rows=DATA, threshold=80):
    rows = sorted(rows, key=lambda r:r.id)
    before = audit(rows, threshold)
    kept, changes = [], []
    # Exclude time violations before granting any split priority.
    for row in sorted(rows,key=lambda r: (-WINDOW[r.split][0], r.id)):
        reasons = audit(kept+[row], threshold)
        if reasons:
            changes.append(dict(id=row.id, old=row.split, new='quarantine', reasons=reasons))
        else:
            kept.append(row)
    return dict(threshold=threshold, windows=WINDOW, samples=[r._asdict() for r in rows],
                before=before, changes=changes, kept=[r.id for r in kept],
                remaining=dict(Counter(r.split for r in kept)),
                empty=sorted(set(WINDOW)-{r.split for r in kept}), after=audit(kept,threshold))


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--threshold', type=int, choices=[60,80,90,100], default=80)
    cli.add_argument('--json',action='store_true')
    args = cli.parse_args()
    r = preview(threshold=args.threshold)
    if args.json:
        print(json.dumps(r,indent=2))
    else:
        print('Synthetic preview | findings',len(r['before']),'->',len(r['after']))
        for c in r['changes']:
            print(c['id'],c['old'],'-> quarantine',c['reasons'])
        print('retained',r['remaining'],'empty splits',r['empty'])