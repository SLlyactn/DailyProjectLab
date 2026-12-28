"""Durable local attempts and a separate synthetic provider."""
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def transaction(path, write=True):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            if not write:
                db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
    finally:
        db.close()


class Lab:
    def __init__(self, folder):
        self.local = Path(folder) / "jobs.sqlite3"
        self.provider = Path(folder) / "provider.sqlite3"
        with transaction(self.local) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS jobs(
                intent TEXT, attempt INTEGER, clip TEXT NOT NULL,
                status TEXT NOT NULL, receipt INTEGER UNIQUE,
                PRIMARY KEY(intent,attempt))""")
        with transaction(self.provider) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS receipts(
                id INTEGER PRIMARY KEY, intent TEXT, attempt INTEGER,
                clip TEXT NOT NULL, units INTEGER NOT NULL DEFAULT 1,
                UNIQUE(intent,attempt))""")

    @staticmethod
    def validate(intent, attempt):
        if not isinstance(intent, str) or not re.fullmatch("[a-z0-9-]{1,40}", intent):
            raise ValueError("意图键无效")
        if type(attempt) is not int or not 1 <= attempt <= 999:
            raise ValueError("尝试序号无效")

    def submit(self, intent, clip, *, timeout=False, attempt=1):
        self.validate(intent, attempt)
        if clip not in ("moon", "lake"):
            raise ValueError("未知片段")
        key = (intent, attempt)
        # Claim before delivery. Duplicate callers never contact the provider.
        with transaction(self.local) as db:
            old = db.execute("SELECT clip FROM jobs WHERE intent=?", (intent,)).fetchone()
            if old and old["clip"] != clip:
                raise ValueError("同一意图不能更换片段")
            if attempt > 1 and not db.execute(
                "SELECT 1 FROM jobs WHERE intent=? AND attempt=? AND status='failed'",
                (intent, attempt - 1)
            ).fetchone():
                raise ValueError("仅确认失败后可新建下一次尝试")
            created = db.execute(
                "INSERT INTO jobs VALUES(?,?,?,'unknown',NULL) ON CONFLICT DO NOTHING",
                (*key, clip)
            ).rowcount
        if not created:
            return "重复请求，沿用已有记录"
        with transaction(self.provider) as db:
            db.execute("INSERT INTO receipts(intent,attempt,clip) VALUES(?,?,?) "
                       "ON CONFLICT(intent,attempt) DO NOTHING", (*key, clip))
        if timeout:
            return "模拟响应超时，请按原键对账"
        return self.recover(*key)

    def recover(self, intent, attempt):
        self.validate(intent, attempt)
        key = (intent, attempt)
        with transaction(self.provider, False) as db:
            receipt = db.execute("SELECT * FROM receipts WHERE intent=? AND attempt=?", key).fetchone()
        if not receipt:
            return "未找到回执，保持原状，不自动重投"
        with transaction(self.local) as db:
            changed = db.execute(
                "UPDATE jobs SET receipt=?,status='accepted' WHERE intent=? AND attempt=? "
                "AND clip=? AND status='unknown'", (receipt["id"], *key, receipt["clip"])
            ).rowcount
        return "已关联回执" if changed else "无需变更或片段不匹配"

    def finish(self, intent, attempt, result):
        self.validate(intent, attempt)
        if result not in ("failed", "done"):
            raise ValueError("结果无效")
        with transaction(self.local) as db:
            if not db.execute(
                "UPDATE jobs SET status=? WHERE intent=? AND attempt=? AND status='accepted'",
                (result, intent, attempt)
            ).rowcount:
                raise ValueError("仅可结算已关联且尚未结束的尝试")
        return "已模拟完成" if result == "done" else "已模拟确认失败"

    def poll(self, intent):
        self.validate(intent, 1)
        data = {}
        for name, path, table in [("jobs", self.local, "jobs"),
                                  ("receipts", self.provider, "receipts")]:
            with transaction(path, False) as db:
                rows = db.execute(f"SELECT * FROM {table} WHERE intent=? ORDER BY attempt", (intent,))
                data[name] = [dict(row) for row in rows]
        data["units"] = sum(r["units"] for r in data["receipts"])
        return data
