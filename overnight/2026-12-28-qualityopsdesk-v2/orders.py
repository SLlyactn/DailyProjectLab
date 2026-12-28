"""Synthetic checkout. All monetary amounts are integer credits."""
import sqlite3


def price(qty, member, defect):
    if type(qty) is not int or not 1 <= qty <= 5:
        raise ValueError('quantity')
    gross = 25 * qty
    if not member:
        return gross
    threshold = 101 if defect else 100
    if gross >= threshold:
        return gross - 10
    return gross


class Orders:
    def __init__(self, defect):
        self.defect = defect
        self.db = sqlite3.connect(':memory:')
        self.db.executescript("""
            CREATE TABLE stock (units INTEGER NOT NULL CHECK(units >= 0));
            INSERT INTO stock VALUES (6);
            CREATE TABLE receipt (token TEXT PRIMARY KEY, qty INTEGER,
                                  member INTEGER, amount INTEGER);
        """)

    def place(self, token, qty, member):
        amount = price(qty, member, self.defect)
        with self.db:
            previous = self.db.execute(
                'SELECT qty,member,amount FROM receipt WHERE token=?', (token,)
            ).fetchone()
            if previous:
                if previous[:2] != (qty, member):
                    raise ValueError('conflict')
                return previous[2]
            self.db.execute('INSERT INTO receipt VALUES (?,?,?,?)',
                            (token, qty, member, amount))
            changed = self.db.execute(
                'UPDATE stock SET units=units-? WHERE units>=?', (qty, qty)
            )
            if changed.rowcount != 1:
                raise ValueError('sold out')
        return amount

    def snapshot(self):
        return self.db.execute(
            'SELECT units,(SELECT count(*) FROM receipt),'
            '(SELECT sum(amount) FROM receipt) FROM stock'
        ).fetchone()

    def close(self):
        self.db.close()
