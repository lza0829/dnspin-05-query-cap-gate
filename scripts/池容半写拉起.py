#!/usr/bin/env python3
"""池容半写拉起：清残后已用停灌前水位，不得假涨（05-query-cap-gate）。

造一笔半截脏（半行 + 半截证），再模拟进程拉起：重开连接、初始化、清残。
已用必须回到灌前水位，池容证须钉住真实已用。
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根 / "backend"))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="qcap-半写-"))

from app.db import 连接, 库路径  # noqa: E402
from app.modules import 析钉栈, 问询容量闸  # noqa: E402


def _备场() -> tuple[str, int]:
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    析钉栈.初始化(c)
    问询容量闸.初始化(c)
    析钉栈.清场归零(c)
    问询容量闸.清场(c)
    问询容量闸.灌满(c, 问询容量闸.默认池, 条数=6)
    水位 = 问询容量闸.已用(c, 问询容量闸.默认池)
    c.close()
    return 问询容量闸.默认池, 水位


def main() -> int:
    池键, 灌前水位 = _备场()

    # 一、真半写未提交：占写锁、插一行，随即崩掉（连接关闭即回滚），永不落库。
    c = 连接()
    c.execute("BEGIN IMMEDIATE")
    c.execute(
        "INSERT INTO 问询池(问号,名键,态,入时,池键) VALUES(?,?,?,?,?)",
        ("崩-未提交", "svc.local", "待", 0.0, 池键),
    )
    c.close()  # 未 commit，回滚

    # 二、落库的半截残：一条半行 + 一张半截证（供清残真正干活）。
    c = 连接()
    c.execute(
        "INSERT INTO 问询池(问号,名键,态,入时,池键) VALUES(?,?,?,?,?)",
        ("残-半", "svc.local", "半", 0.0, 池键),
    )
    c.execute(
        "INSERT OR REPLACE INTO 池容证(证号,池键,上限,已用,态,开时) "
        "VALUES(?,?,?,?,?,?)",
        ("证-半截", 池键, 问询容量闸.上限, 问询容量闸.上限, "半截", 0.0),
    )
    c.commit()
    c.close()

    # 三、模拟拉起。
    c = 连接()
    try:
        析钉栈.初始化(c)
        问询容量闸.初始化(c)
        r = 问询容量闸.清残(c, 池键)
        拉起后 = 问询容量闸.已用(c, 池键)
        钉中 = 问询容量闸.钉中已用(c, 池键)
    finally:
        c.close()

    判定 = (
        r["ok"]
        and 拉起后 == 灌前水位
        and 钉中 == 灌前水位
        and 拉起后 <= 问询容量闸.上限
    )
    print(f"灌前水位={灌前水位} 清残={r} 拉起后已用={拉起后} 钉中已用={钉中}")
    if not 判定:
        print("半截拉起失败：已用假涨或池容证未对齐——闭。")
        return 1
    print("半截拉起通过：已用停在灌前水位，池容证对齐。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
