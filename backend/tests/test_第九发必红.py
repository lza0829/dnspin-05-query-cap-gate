"""第九发必红：仪表顶格再灌一发，固定拒『问询池满』（05-query-cap-gate）。"""
from pathlib import Path
import json

from app.db import 连接, 库路径
from app.modules import 析钉栈, 问询容量闸

夹具路径 = Path(__file__).resolve().parents[2] / "fixtures" / "qcap_over.json"


def _夹具() -> dict:
    return json.loads(夹具路径.read_text(encoding="utf-8"))


def setup_function():
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    析钉栈.初始化(c)
    问询容量闸.初始化(c)
    析钉栈.清场归零(c)
    问询容量闸.清场(c)
    c.close()


def test_第九发必红():
    f = _夹具()
    assert f["主键"] == 问询容量闸.主键
    池键 = f["池键"]
    c = 连接()
    问询容量闸.灌满(c, 池键, 条数=f["已用"])
    前 = 问询容量闸.已用(c, 池键)
    assert 前 == f["上限"] == f["已用"], "夹具应已顶格"
    r = 问询容量闸.第九发(c, 池键)
    assert not r["ok"], r
    assert r["错码"] == 问询容量闸.错码池满, "第九发回包必须固定问询池满"
    assert r["已用"] == f["上限"], "超容灌不得抬已用"
    assert 问询容量闸.已用(c, 池键) == f["上限"], "第九发不得照涨"

    # 超容拒行样张可回翻，字节摘要不得漂。
    样 = 问询容量闸.样张()
    assert 样["主键"] == 问询容量闸.主键
    assert 样["前缀"] == 问询容量闸.前缀
    assert 样["错码"] == 问询容量闸.错码池满
    assert 样["摘要"] == "23475f5919a5e63e089a28230d1aa13d17631231964197d4844e1a74d090aa74"
    c.close()
