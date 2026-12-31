"""Reproducible dual-clock feature retrieval for fictional sensors."""
import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

SCHEMA = """
CREATE TABLE samples(
    sid TEXT PRIMARY KEY NOT NULL, device TEXT NOT NULL, cutoff INTEGER NOT NULL
);
CREATE TABLE events(
    device TEXT NOT NULL, occurred INTEGER NOT NULL, available INTEGER NOT NULL,
    revision INTEGER NOT NULL CHECK(revision>=1), value REAL,
    PRIMARY KEY(device,occurred,revision), CHECK(available>=occurred)
);
CREATE INDEX lookup ON events(device,occurred DESC,revision DESC,available);
CREATE TABLE snapshots(
    clock TEXT NOT NULL, sid TEXT NOT NULL REFERENCES samples(sid), cutoff INTEGER,
    occurred INTEGER, available INTEGER, revision INTEGER, value REAL, state TEXT,
    PRIMARY KEY(clock,sid)
);
"""
SAMPLES=[('early','M',9),('late','M',12),('fixed','M',14),('retract','M',16),
         ('edge','N',15),('stale','N',16),('none','P',15),('before','M',2)]
EVENTS=[('M',4,4,1,40),('M',8,11,1,80),('M',8,14,2,82),
        ('M',8,16,3,None),('M',20,20,1,200),('N',10,10,1,7)]
# An invisible version must be excluded before ranking. Tombstones remain eligible.
QUERY="""
WITH ranked AS (
 SELECT s.sid,s.cutoff,e.occurred,e.available,e.revision,e.value,
        ROW_NUMBER() OVER (
          PARTITION BY s.sid ORDER BY e.occurred DESC,e.revision DESC
        ) AS rn
 FROM samples s LEFT JOIN events e
   ON e.device=s.device AND e.occurred<=s.cutoff
   AND (:clock='event_only' OR e.available<=s.cutoff)
), classified AS (
 SELECT *, CASE
   WHEN occurred IS NULL THEN 'missing'
   WHEN cutoff-occurred>:ttl THEN 'stale'
   WHEN value IS NULL THEN 'retracted'
   ELSE 'ready' END AS state
 FROM ranked WHERE rn=1
)
SELECT :clock,sid,cutoff,occurred,available,revision,
       CASE WHEN state='ready' THEN value END,state FROM classified
"""


def build(db, samples=SAMPLES, events=EVENTS):
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(SCHEMA)
    with db:
        db.executemany('INSERT INTO samples VALUES(?,?,?)', samples)
        db.executemany('INSERT INTO events VALUES(?,?,?,?,?)', events)


def materialize(db, ttl=5):
    if type(ttl) is not int or ttl<0:
        raise ValueError('non-negative integer TTL required')
    with db:
        db.execute('DELETE FROM snapshots')
        for clock in ('as_of','event_only'):
            db.execute('INSERT INTO snapshots '+QUERY,dict(clock=clock,ttl=ttl))
    db.row_factory=sqlite3.Row
    rows=list(db.execute('SELECT * FROM snapshots ORDER BY cutoff,sid,clock'))
    result=[]
    for i in range(0,len(rows),2):
        safe, naive = map(dict,rows[i:i+2])
        result.append(dict(sid=safe['sid'],as_of=safe,event_only=naive,
                           future_revision=naive['available'] is not None and
                           naive['available']>naive['cutoff'],
                           changed=(safe['value'],safe['state'])!=(naive['value'],naive['state'])))
    return dict(ttl=ttl,rows=result,affected=sum(x['changed'] for x in result),
                future=sum(x['future_revision'] for x in result))


def demo(ttl, keep=False):
    # Only create new files inside this project. Never open an existing user database.
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
        if keep:
            with tempfile.NamedTemporaryFile(dir=Path(__file__).parent,prefix='demo-',
                                             suffix='.sqlite',delete=False) as f:
                path=Path(f.name)
        else:
            path=Path(tmp)/'demo.sqlite'
        with closing(sqlite3.connect(path)) as db:
            build(db)
            result=materialize(db,ttl)
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
            result['persisted']=db.execute('SELECT count(*) FROM snapshots').fetchone()[0]
        if keep:
            result['file']=path.name
        return result


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--ttl',type=int,choices=range(21),default=5)
    cli.add_argument('--json',action='store_true')
    cli.add_argument('--keep',action='store_true')
    options=cli.parse_args()
    out=demo(options.ttl,options.keep)
    if options.json:
        print(json.dumps(out,indent=2))
    else:
        print('sample     tick   as_of             event_only        future')
        for item in out['rows']:
            a,b=item['as_of'],item['event_only']
            print(item['sid'].ljust(10),str(a['cutoff']).ljust(6),
                  *(str(x['value'] if x['state']=='ready' else x['state']).ljust(17)
                    for x in (a,b)),item['future_revision'])
        print('future={future} changed={affected} persisted={persisted}'.format(**out))
        if options.keep:
            print(out['file'])
