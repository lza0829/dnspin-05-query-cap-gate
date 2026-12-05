"""容内灌成功须见已用上抬，容量核对通过（05-query-cap-gate）。"""
from pathlib import Path
import json

from app.db import 连接, 库路径
from app.modules import 析钉栈, 问询容量闸

夹具路径 = Path(__file__).resolve().parents[2] / "fixtures" / "qcap_ok.json"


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


def test_池内容满可绿():
    f = _夹具()
    assert f["主键"] == 问询容量闸.主键
    池键 = f["池键"]
    c = 连接()
    问询容量闸.灌满(c, 池键, 条数=f["已用"])
    前 = 问询容量闸.已用(c, 池键)
    assert 前 == f["已用"]
    r = 问询容量闸.灌容内(c, 1, 池键)
    assert r["ok"], r
    assert r["已用前"] == f["已用"]
    assert r["已用"] == f["上限"], r
    assert r["上抬"] >= 1, "容内灌成功必须见已用上抬"
    k = 问询容量闸.容量核对(c, 池键)
    assert k["核对点"] == "通过", k
    assert k["钉中已用"] == k["已用"]
    assert k["容量齐"] and k["钉齐"]
    c.close()
