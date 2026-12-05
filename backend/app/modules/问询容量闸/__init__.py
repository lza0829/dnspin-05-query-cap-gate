"""问询容量闸：问询池容量上限闸门。

单一量法：已用只认「问询池计数册」（COUNT 问询池行），上限只认常量。
池容证只钉快照，不作第二个计数器；册与常量各涨一行即错。
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time

主键 = "05-query-cap-gate"
前缀 = "池容"
错码池满 = "问询池满"
错码锁忙 = "池容锁忙"
上限 = 8
默认池 = "问询池-甲"

DDL = """
CREATE TABLE IF NOT EXISTS 池容证 (
  证号 TEXT PRIMARY KEY,
  池键 TEXT NOT NULL,
  上限 INTEGER NOT NULL,
  已用 INTEGER NOT NULL,
  态 TEXT NOT NULL,
  开时 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 池容拒 (
  拒号 TEXT PRIMARY KEY,
  池键 TEXT NOT NULL,
  错码 TEXT NOT NULL,
  已用 INTEGER NOT NULL,
  上限 INTEGER NOT NULL,
  时 REAL NOT NULL
);
"""


def _now() -> float:
    return time.time()


def 初始化(c) -> None:
    """建池容证/拒表；问询池补 池键 列（旧库迁移）。"""
    c.executescript(DDL)
    列 = [r[1] for r in c.execute("PRAGMA table_info(问询池)").fetchall()]
    if "池键" not in 列:
        c.execute("ALTER TABLE 问询池 ADD COLUMN 池键 TEXT")
    c.execute(
        "UPDATE 问询池 SET 池键=? WHERE 池键 IS NULL OR 池键=''", (默认池,)
    )
    c.commit()


def 清场(c) -> None:
    c.execute("DELETE FROM 池容证")
    c.execute("DELETE FROM 池容拒")


def 已用(c, 池键: str = 默认池) -> int:
    """唯一量法：问询池计数册。"""
    return c.execute(
        "SELECT COUNT(*) FROM 问询池 WHERE 池键=?", (池键,)
    ).fetchone()[0]


def 余量(c, 池键: str = 默认池) -> int:
    return 上限 - 已用(c, 池键)


def 钉中已用(c, 池键: str = 默认池) -> int | None:
    row = c.execute(
        "SELECT 已用 FROM 池容证 WHERE 池键=? AND 态='有效'", (池键,)
    ).fetchone()
    return int(row[0]) if row else None


def 上证(c, 池键: str = 默认池) -> str:
    """把当前已用钉进池容证（一池一行，不另起计数器）。"""
    证号 = f"证-{池键}"
    c.execute(
        "INSERT OR REPLACE INTO 池容证(证号,池键,上限,已用,态,开时) "
        "VALUES(?,?,?,?,?,?)",
        (证号, 池键, 上限, 已用(c, 池键), "有效", _now()),
    )
    return 证号


def 记拒(c, 池键: str, 错码: str) -> str:
    拒号 = f"拒-{池键}-{int(_now() * 1000)}"
    c.execute(
        "INSERT OR REPLACE INTO 池容拒(拒号,池键,错码,已用,上限,时) "
        "VALUES(?,?,?,?,?,?)",
        (拒号, 池键, 错码, 已用(c, 池键), 上限, _now()),
    )
    return 拒号


def _拒(池键: str, 用: int, 拒号: str | None = None) -> dict:
    return {
        "ok": False,
        "主键": 主键,
        "前缀": 前缀,
        "池键": 池键,
        "错码": 错码池满,
        "上限": 上限,
        "已用": 用,
        "余量": 上限 - 用,
        "拒号": 拒号,
    }


def 情况(c, 池键: str = 默认池) -> dict:
    用 = 已用(c, 池键)
    钉 = 钉中已用(c, 池键)
    return {
        "ok": True,
        "主键": 主键,
        "前缀": 前缀,
        "池键": 池键,
        "上限": 上限,
        "已用": 用,
        "余量": 上限 - 用,
        "满": 用 >= 上限,
        "仪表": {"上限": 上限, "已用": 用},
        "证号": f"证-{池键}" if 钉 is not None else None,
        "钉中已用": 钉,
    }


def 灌容内(c, 条数: int = 1, 池键: str = 默认池, 键: str = "svc.local") -> dict:
    """容内灌：原子占位；放不下即拒，成功必见已用上抬。"""
    条数 = max(1, int(条数))
    c.execute("BEGIN IMMEDIATE")
    try:
        用 = 已用(c, 池键)
        if 用 + 条数 > 上限:
            拒号 = 记拒(c, 池键, 错码池满)
            c.commit()
            return _拒(池键, 用, 拒号)
        ts = _now()
        for i in range(条数):
            问号 = f"容-{int(ts * 1000)}-{i}"
            c.execute(
                "INSERT INTO 问询池(问号,名键,态,入时,池键) VALUES(?,?,?,?,?)",
                (问号, 键, "待", ts, 池键),
            )
        c.commit()
    except BaseException:
        c.rollback()
        raise
    新用 = 已用(c, 池键)
    证号 = 上证(c, 池键)
    c.commit()
    return {
        "ok": True,
        "主键": 主键,
        "前缀": 前缀,
        "池键": 池键,
        "上限": 上限,
        "已用前": 用,
        "已用": 新用,
        "余量": 上限 - 新用,
        "上抬": 新用 - 用,
        "证号": 证号,
    }


def 第九发(c, 池键: str = 默认池, 键: str = "overflow.local") -> dict:
    """第九发：超容探针。放不下一发即固定拒『问询池满』。"""
    c.execute("BEGIN IMMEDIATE")
    try:
        用 = 已用(c, 池键)
        if 用 + 1 > 上限:
            拒号 = 记拒(c, 池键, 错码池满)
            c.commit()
            return _拒(池键, 用, 拒号)
        ts = _now()
        问号 = f"九-{int(ts * 1000)}"
        c.execute(
            "INSERT INTO 问询池(问号,名键,态,入时,池键) VALUES(?,?,?,?,?)",
            (问号, 键, "待", ts, 池键),
        )
        c.commit()
    except sqlite3.OperationalError as e:
        c.rollback()
        return {
            "ok": False,
            "主键": 主键,
            "前缀": 前缀,
            "池键": 池键,
            "错码": 错码锁忙,
            "上限": 上限,
            "已用": 已用(c, 池键),
            "详": str(e),
        }
    except BaseException:
        c.rollback()
        raise
    新用 = 已用(c, 池键)
    上证(c, 池键)
    c.commit()
    return {
        "ok": True,
        "主键": 主键,
        "前缀": 前缀,
        "池键": 池键,
        "上限": 上限,
        "已用前": 用,
        "已用": 新用,
        "余量": 上限 - 新用,
        "问号": 问号,
    }


def 灌满(c, 池键: str = 默认池, 条数: int | None = None) -> dict:
    """seed 灌满八行：按上限直接落满，不越上限。"""
    n = 上限 if 条数 is None else max(0, min(int(条数), 上限))
    用 = 已用(c, 池键)
    if 用 + n > 上限:
        n = max(0, 上限 - 用)
    ts = _now()
    for i in range(n):
        c.execute(
            "INSERT INTO 问询池(问号,名键,态,入时,池键) VALUES(?,?,?,?,?)",
            (f"满-{int(ts * 1000)}-{i}", "svc.local", "待", ts, 池键),
        )
    上证(c, 池键)
    c.commit()
    return {
        "ok": True,
        "主键": 主键,
        "池键": 池键,
        "上限": 上限,
        "已用": 已用(c, 池键),
    }


def 回落(c, 条数: int = 1, 池键: str = 默认池) -> dict:
    """回落：释放几行后方可再问。"""
    条数 = max(1, int(条数))
    用 = 已用(c, 池键)
    ids = [
        r[0]
        for r in c.execute(
            "SELECT 问号 FROM 问询池 WHERE 池键=? ORDER BY 入时 ASC LIMIT ?",
            (池键, 条数),
        ).fetchall()
    ]
    for q in ids:
        c.execute("DELETE FROM 问询池 WHERE 问号=?", (q,))
    上证(c, 池键)
    c.commit()
    return {
        "ok": True,
        "主键": 主键,
        "池键": 池键,
        "上限": 上限,
        "已用前": 用,
        "已用": 已用(c, 池键),
        "回落": len(ids),
    }


def 清残(c, 池键: str = 默认池) -> dict:
    """清半截：半写证作废、半截行清掉，已用不得假涨。"""
    坏证 = c.execute(
        "DELETE FROM 池容证 WHERE 池键=? AND 态!='有效'", (池键,)
    ).rowcount
    半行 = c.execute(
        "DELETE FROM 问询池 WHERE 池键=? AND 态 IN ('半','半截')", (池键,)
    ).rowcount
    实 = 已用(c, 池键)
    钉 = 钉中已用(c, 池键)
    if 钉 is None or 钉 != 实:
        上证(c, 池键)
    c.commit()
    return {
        "ok": True,
        "主键": 主键,
        "池键": 池键,
        "上限": 上限,
        "已用": 实,
        "清坏证": 坏证,
        "清半行": 半行,
        "钉中已用": 钉中已用(c, 池键),
    }


def 容量核对(c, 池键: str = 默认池) -> dict:
    """析核对：比对容量、钉中已用、拒有无、核对点。"""
    用 = 已用(c, 池键)
    钉 = 钉中已用(c, 池键)
    拒 = c.execute(
        "SELECT COUNT(*) FROM 池容拒 WHERE 池键=?", (池键,)
    ).fetchone()[0]
    容量齐 = 用 <= 上限 and 上限 == 上限
    钉齐 = 钉 == 用
    核对位 = "通过" if (容量齐 and 钉齐) else "未齐"
    return {
        "主键": 主键,
        "前缀": 前缀,
        "池键": 池键,
        "上限": 上限,
        "已用": 用,
        "余量": 上限 - 用,
        "钉中已用": 钉,
        "拒有无": bool(拒),
        "拒行": 拒,
        "容量齐": 容量齐,
        "钉齐": 钉齐,
        "核对点": 核对位,
    }


def 拒样(c, 池键: str = 默认池) -> list[dict]:
    rows = c.execute(
        "SELECT 拒号,池键,错码,已用,上限 FROM 池容拒 WHERE 池键=? ORDER BY 时 ASC",
        (池键,),
    ).fetchall()
    return [dict(r) for r in rows]


def 样张() -> dict:
    """固定超容拒样张；字节摘要不得漂。"""
    料 = {
        "主键": 主键,
        "前缀": 前缀,
        "错码": 错码池满,
        "上限": 上限,
        "已用": 上限,
    }
    字节 = json.dumps(料, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return {**料, "摘要": hashlib.sha256(字节).hexdigest()}
