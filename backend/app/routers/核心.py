from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import 连接
from app.modules import 析钉栈, 问询容量闸

api = APIRouter()


class 窗体(BaseModel):
    条数: int = Field(default=3, ge=1, le=8)
    名键: str = "svc.local"
    现在: float | None = None


class 池窗体(BaseModel):
    池键: str = 问询容量闸.默认池
    条数: int = Field(default=1, ge=1, le=8)


def _run(fn, *a, **kw):
    c = 连接()
    try:
        return fn(c, *a, **kw)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.get("/api/健康")
def 健康():
    return {"ok": True, "名": "析钉"}


@api.get("/api/情概况")
def 情概况():
    return _run(析钉栈.情概况)


@api.get("/api/列表/{name}")
def 列表(name: str):
    return _run(析钉栈.列表, name)


@api.post("/api/清场归零")
def 清场归零():
    return _run(析钉栈.清场归零)


@api.post("/api/灌一撮问询")
def 灌一撮问询(body: 窗体):
    return _run(析钉栈.灌一撮问询, body.条数)


@api.post("/api/扫废到期")
def 扫废到期(body: 窗体):
    return _run(析钉栈.扫废到期, body.现在)


@api.post("/api/权威刷新回填")
def 权威刷新回填(body: 窗体):
    return _run(析钉栈.权威刷新回填, body.名键)


@api.post("/api/半截回填")
def 半截回填(body: 窗体):
    return _run(析钉栈.半截回填, body.名键)


@api.get("/api/析核对")
def 析核对():
    return _run(析钉栈.析核对)


@api.get("/api/池容量")
def 池容量(池键: str = 问询容量闸.默认池):
    return _run(问询容量闸.情况, 池键)


@api.post("/api/池容灌内")
def 池容灌内(body: 池窗体):
    return _run(问询容量闸.灌容内, body.条数, body.池键)


@api.post("/api/池容第九发")
def 池容第九发(body: 池窗体):
    return _run(问询容量闸.第九发, body.池键)


@api.post("/api/池容回落")
def 池容回落(body: 池窗体):
    return _run(问询容量闸.回落, body.条数, body.池键)


@api.get("/api/池容核对")
def 池容核对(池键: str = 问询容量闸.默认池):
    return _run(问询容量闸.容量核对, 池键)


@api.get("/api/池容拒样")
def 池容拒样(池键: str = 问询容量闸.默认池):
    return {"主键": 问询容量闸.主键, "前缀": 问询容量闸.前缀, "行": _run(问询容量闸.拒样, 池键)}
