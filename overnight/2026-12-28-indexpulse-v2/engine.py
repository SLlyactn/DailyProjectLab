"""A local, document-granular incremental index. All line numbers are 1-based."""
from collections import Counter
import difflib
import hashlib
import json
import math
import re
import sqlite3

SEED = {
    "harbor.md": "# 潮汐港\n夜航通行证在东塔领取，有效期为 7 天。\n\n## 航线\n蓝线夜航从 19:00 开始，每小时一班。",
    "beacon.txt": "灯塔巡检由白班负责。每周二校准信号。\n\n雾天暂停夜航，请向东塔确认复航时间。",
    "cargo.md": "# 补给站\n淡水补给在三号码头。\n\n冷链箱需登记入库，保留 30 天签收记录。",
    "old.txt": "旧渡口仅支持纸质船票。"
}
NEXT = {k: v.replace("7 天", "14 天") for k, v in SEED.items() if k != "old.txt"}
NEXT["pier.md"] = "# 西栈桥\n夜航通行证可在西栈桥自助续期。"


def connect(path):
    db = sqlite3.connect(path, timeout=4)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
      CREATE TABLE IF NOT EXISTS docs(
        id TEXT PRIMARY KEY, digest TEXT NOT NULL, body TEXT NOT NULL, updated INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS chunks(
        doc TEXT REFERENCES docs(id) ON DELETE CASCADE,
        num INTEGER, lo INTEGER, hi INTEGER, body TEXT, terms TEXT, PRIMARY KEY(doc,num));
      CREATE TABLE IF NOT EXISTS history(
        rev INTEGER PRIMARY KEY, snapshot TEXT NOT NULL, report TEXT NOT NULL);
    """)
    return db


def digest(body):
    return hashlib.sha256(body.encode()).hexdigest()


def validate(data):
    if not isinstance(data, list) or len(data) > 40:
        raise ValueError("最多提交 40 篇文档")
    result = {}
    for d in data:
        if not isinstance(d, dict):
            raise ValueError("文档格式错误")
        key, body = d.get("id"), d.get("body")
        if not isinstance(key, str) or not re.fullmatch(r"[\w-][\w.-]{0,58}\.(md|txt)", key):
            raise ValueError("ID 请使用短文件名，以 .md 或 .txt 结尾")
        if key in result:
            raise ValueError("ID 重复 · " + key)
        if not isinstance(body, str) or not body.strip() or len(body) > 5000 or "\0" in body:
            raise ValueError(key + " 正文须为 1–5000 字且非空")
        result[key] = body.replace("\r\n", "\n").replace("\r", "\n")
    return result


def tokens(text):
    # Chinese unigrams + adjacent bigrams, alphanumeric words for Latin text.
    for word in re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", text.lower()):
        if word.isascii():
            yield word
        else:
            yield from word
            for i in range(len(word)-1):
                yield word[i:i+2]


def build(key, body):
    lines = body.split("\n") + [""]
    start, num = None, 0
    for i, line in enumerate(lines):
        if line.strip():
            if start is None:
                start = i
        elif start is not None:
            num += 1
            part = "\n".join(lines[start:i])
            yield (key, num, start+1, i, part, json.dumps(Counter(tokens(part)), sort_keys=True))
            start = None


def revision(db):
    return db.execute("SELECT coalesce(max(rev),0) FROM history").fetchone()[0]


def snapshot(db, rev):
    if type(rev) is not int or rev < 0:
        raise ValueError("版本号无效")
    if rev == 0:
        return {}
    row = db.execute("SELECT snapshot FROM history WHERE rev=?", (rev,)).fetchone()
    if not row:
        raise ValueError("找不到版本")
    return json.loads(row[0])


def compare(a, b):
    result = []
    for key in sorted(a.keys() | b.keys()):
        if a.get(key) == b.get(key):
            continue
        kind = "新增" if key not in a else "删除" if key not in b else "修改"
        delta = difflib.unified_diff(a.get(key, "").split("\n") if key in a else [],
                                      b.get(key, "").split("\n") if key in b else [],
                                      n=1, lineterm="")
        result.append(dict(id=key, kind=kind, lines=list(delta)[2:]))
    return result


def audit(db):
    issues = ["孤儿引用 " + str(row[1]) for row in db.execute("PRAGMA foreign_key_check")]
    for (key,) in db.execute("SELECT id FROM docs WHERE NOT EXISTS "
                             "(SELECT 1 FROM chunks WHERE doc=id)"):
        issues.append("缺少块 " + key)
    return issues


def refresh(db, data, expected, fault=False):
    """Serialize writers and publish data + checkpoint together or neither."""
    new = validate(data)
    with db:
        db.execute("BEGIN IMMEDIATE")
        rev = revision(db)
        if type(expected) is not int or rev != expected:
            raise ValueError("索引版本已改变，重新载入后再提交")
        old = dict(db.execute("SELECT id,digest FROM docs"))
        changed = sorted(k for k in new if old.get(k) != digest(new[k]))
        removed = sorted(old.keys() - new.keys())
        write = bool(changed or removed)
        db.executemany("DELETE FROM docs WHERE id=?", [(k,) for k in removed + changed])
        count = 0
        for key in changed:
            db.execute("INSERT INTO docs VALUES (?,?,?,?)",
                       (key, digest(new[key]), new[key], rev+1))
            rows = list(build(key, new[key]))
            count += len(rows)
            db.executemany("INSERT INTO chunks VALUES (?,?,?,?,?,?)", rows)
        if fault:
            raise ValueError("模拟提交前中断，事务已回滚。草稿保留，可重试。")
        # Isolated full-build oracle. Never use it to populate the incremental path.
        full = [row for key in sorted(new) for row in build(key, new[key])]
        live = db.execute("SELECT * FROM chunks ORDER BY doc,num").fetchall()
        if audit(db) or full != live:
            raise ValueError("引用或重建校验失败，已回滚")
        report = dict(recomputed=count, full=len(full), reused=len(full)-count,
                      added=len(new.keys()-old.keys()), updated=len(changed)-len(new.keys()-old.keys()),
                      removed=len(removed), unchanged=len(new)-len(changed), rev=rev+int(write))
        if write:
            db.execute("INSERT INTO history VALUES(?,?,?)",
                       (rev+1, json.dumps(new), json.dumps(report)))
    return report


def documents(mapping):
    return [dict(id=k, body=v) for k, v in mapping.items()]


def state(db):
    rev = revision(db)
    docs = [dict(id=k, body=b, sha=h, updated=v, count=n) for k,b,h,v,n in db.execute(
        "SELECT id,body,digest,updated,(SELECT count(*) FROM chunks WHERE doc=id) FROM docs ORDER BY id")]
    row = db.execute("SELECT report FROM history WHERE rev=?", (rev,)).fetchone()
    return dict(rev=rev, docs=docs, report=json.loads(row[0]) if row else None,
                issues=audit(db), seed=documents(SEED), demo=documents(NEXT))


def search(db, query):
    return retrieve(db, query)["hits"]


def retrieve(db, query, mode="loose"):
    if mode not in ("loose", "evidence"):
        raise ValueError("检索模式无效")
    strict = mode == "evidence"
    if not isinstance(query, str) or len(query) > 100 or not (terms := sorted(set(tokens(query)))):
        raise ValueError("请输入 1–100 字，包含中文、英文字母或数字")
    # In evidence mode, re-derive blocks from the committed source before scoring.
    # A damaged block must not influence either document frequency or top-k.
    rejected = 0
    verified = {}
    if strict:
        rev = revision(db)
        sources = snapshot(db, rev)
        for key, body, sha, updated in db.execute("SELECT id,body,digest,updated FROM docs"):
            if sources.get(key) == body and digest(body) == sha and 1 <= updated <= rev:
                verified[key] = {row[1]: row for row in build(key, body)}
    rows = []
    for k,n,lo,hi,b,t,h,v in db.execute(
            "SELECT doc,num,lo,hi,chunks.body,terms,digest,updated FROM chunks LEFT JOIN docs ON doc=id"):
        if strict and verified.get(k, {}).get(n) != (k,n,lo,hi,b,t):
            rejected += 1
            continue
        if h is not None:
            rows.append((k,n,lo,hi,b,json.loads(t),h,v))
    phrase = query.strip().lower()
    partial = 0
    freq = Counter(t for row in rows for t in row[5] if t in terms)
    results = []
    for k,n,lo,hi,b,counts,h,v in rows:
        parts = {t: (1+math.log(counts[t])) * (1+math.log((1+len(rows))/(1+freq[t])))
                 for t in terms if t in counts}
        if parts:
            if strict:
                line = next((lo+i for i, text in enumerate(b.split("\n"))
                             if phrase in text.lower()), None)
                if line is None:
                    partial += 1
                    continue
            results.append(dict(id=k, chunk=n, lo=lo, hi=hi, body=b, sha=h, updated=v,
                                score=sum(parts.values()), weights=parts))
            if strict:
                results[-1]["evidenceLine"] = line
    ranked = sorted(results, key=lambda r: (-r["score"], r["id"], r["chunk"]))
    return dict(mode=mode, hits=ranked[:10], eligible=len(ranked), partial=partial,
                rejected=rejected, scanned=len(rows)+rejected)
