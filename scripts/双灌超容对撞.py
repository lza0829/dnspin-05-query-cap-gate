#!/usr/bin/env python3
"""双灌超容对撞：两线程抢第九发（05-query-cap-gate）。

真双线程对撞失败即闭（非零退出）：必须恰好一发落池、另一发固定拒
『问询池满』，末了已用不得越过上限。连点超灌不算容内双线程。
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根 / "backend"))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="qcap-对撞-"))

from app.db import 连接, 库路径  # noqa: E402
from app.modules import 析钉栈, 问询容量闸  # noqa: E402


def _备场() -> str:
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    析钉栈.初始化(c)
    问询容量闸.初始化(c)
    析钉栈.清场归零(c)
    问询容量闸.清场(c)
    # 灌到上限-1，只留一个「第九发」的缝。
    问询容量闸.灌满(c, 问询容量闸.默认池, 条数=问询容量闸.上限 - 1)
    c.close()
    return 问询容量闸.默认池


def main() -> int:
    池键 = _备场()
    出栏: list[dict] = []
    闸 = threading.Barrier(2)

    def 抢() -> None:
        c = 连接()
        try:
            闸.wait(2)  # 同时起跳
            出栏.append(问询容量闸.第九发(c, 池键))
        finally:
            c.close()

    线 = [threading.Thread(target=抢) for _ in range(2)]
    for t in 线:
        t.start()
    for t in 线:
        t.join()

    c = 连接()
    try:
        末了 = 问询容量闸.已用(c, 池键)
        拒行 = 问询容量闸.拒样(c, 池键)
    finally:
        c.close()

    成 = [r for r in 出栏 if r.get("ok")]
    拒 = [r for r in 出栏 if not r.get("ok")]

    判定 = (
        len(出栏) == 2
        and len(成) == 1
        and len(拒) == 1
        and 拒[0]["错码"] == 问询容量闸.错码池满
        and 末了 == 问询容量闸.上限
        and len(拒行) >= 1
    )
    print(f"出栏={出栏}")
    print(f"末了已用={末了} 上限={问询容量闸.上限} 拒行={拒行}")
    if not 判定:
        print("对撞失败：超容或两发皆成——闭。")
        return 1
    print("对撞通过：一发落池、一发问询池满，已用顶格不越。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
