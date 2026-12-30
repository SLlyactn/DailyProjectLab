"""Three readers, one WAL writer and a fixed page boundary."""
import argparse
import hashlib
import hmac
import json
import secrets
import sqlite3
from contextlib import ExitStack, closing
from pathlib import Path
from tempfile import TemporaryDirectory

CASES = ('none', 'insert', 'delete', 'anchor', 'tail', 'unseen', 'mixed')
ORDER = ' ORDER BY stamp DESC, id DESC'


class Cursor:
    def __init__(self):
        self.key = secrets.token_bytes(32)

    def sign(self, body):
        return hmac.new(self.key, body.encode(), hashlib.sha256).hexdigest()

    def encode(self, row, size):
        body = json.dumps([1, 'feed-desc', size, *row], separators=(',', ':'))
        return body + '.' + self.sign(body)

    def decode(self, token, size):
        if not isinstance(token, str) or len(token) > 200 or not token.isascii():
            raise ValueError('invalid token')
        body, signature = token.rsplit('.', 1)
        if not hmac.compare_digest(signature, self.sign(body)):
            raise ValueError('invalid signature')
        version, scope, limit, stamp, uid = json.loads(body)
        if (version, scope, limit) != (1, 'feed-desc', size) or any(
                type(n) is not int or n < 1 for n in (stamp, uid)):
            raise ValueError('invalid cursor context')
        return stamp, uid


def mutate(db, case, anchor):
    with db:
        if case in ('insert','mixed'):
            db.execute('INSERT INTO feed VALUES (11,100)')
        if case in ('delete','mixed'):
            db.execute('DELETE FROM feed WHERE id=10')
        if case == 'anchor':
            db.execute('DELETE FROM feed WHERE id=?', (anchor,))
        if case == 'unseen':
            db.execute('DELETE FROM feed WHERE id=1')
        if case == 'tail':
            db.execute('INSERT INTO feed VALUES (12,1)')


def simulate(case='insert', size=3):
    if case not in CASES or type(size) is not int or size not in (2,3,4):
        raise ValueError('unsupported scenario')
    with TemporaryDirectory(dir='.') as folder, ExitStack() as stack:
        def connect():
            return stack.enter_context(closing(sqlite3.connect(Path(folder)/'feed.db')))
        writer = connect()
        if writer.execute('PRAGMA journal_mode=WAL').fetchone()[0] != 'wal':
            raise RuntimeError('WAL unavailable')
        with writer:
            writer.execute('CREATE TABLE feed(id INTEGER PRIMARY KEY, stamp INTEGER NOT NULL)')
            writer.executemany('INSERT INTO feed VALUES (?,?)', [(i,10+(i-1)//2) for i in range(1,11)])
            writer.execute('CREATE INDEX ordered ON feed(stamp DESC,id DESC)')
        readers = {key:connect() for key in ('offset','keyset','snapshot')}
        readers['snapshot'].execute('BEGIN')
        select = 'SELECT stamp,id FROM feed'
        initial = [row[1] for row in writer.execute(select+ORDER)]
        first = {k:db.execute(select+ORDER+' LIMIT ?', (size,)).fetchall() for k,db in readers.items()}
        anchor = first['keyset'][-1]
        mutate(writer, case, anchor[1])
        current = [row[1] for row in writer.execute(select+ORDER)]
        result = {}
        codec = Cursor()
        for strategy,db in readers.items():
            rows = first[strategy]
            pages = []
            while rows:
                pages.append([r[1] for r in rows])
                if strategy == 'offset':
                    rows = db.execute(select+ORDER+' LIMIT ? OFFSET ?', (size,size*len(pages))).fetchall()
                else:
                    key = codec.decode(codec.encode(rows[-1],size),size)
                    rows = db.execute(select+' WHERE (stamp,id)<(?,?)'+ORDER+' LIMIT ?', (*key,size)).fetchall()
            ids = sum(pages, [])
            result[strategy] = dict(pages=pages, duplicates=sorted({i for i in ids if ids.count(i)>1}),
                missed=sorted(set(initial)-set(ids)), extras=sorted(set(ids)-set(initial)),
                missed_survivors=sorted(set(initial).intersection(current)-set(ids)),
                exact=ids==initial)
        return dict(case=case, size=size, anchor=anchor, initial=initial, current=current, readers=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('case', nargs='?', choices=(*CASES,'all'), default='all')
    parser.add_argument('--size',type=int,choices=(2,3,4),default=3)
    parser.add_argument('--json',action='store_true')
    args = parser.parse_args()
    reports = [simulate(c,args.size) for c in CASES if args.case in (c,'all')]
    if args.json:
        print(json.dumps(reports,indent=2))
    else:
        for r in reports:
            print('\n',r['case'],'anchor',r['anchor'],'initial',r['initial'],'now',r['current'])
            for strategy,row in r['readers'].items():
                print(strategy, row)
