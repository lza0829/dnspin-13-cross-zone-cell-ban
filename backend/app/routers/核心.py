from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import 连接
from app.modules import 析钉栈, 跨区串格禁

api = APIRouter()


class 窗体(BaseModel):
    条数: int = Field(default=3, ge=1, le=8)
    名键: str = "svc.local"
    区号: str = "甲区"
    现在: float | None = None


class 改格窗(BaseModel):
    入口区号: str
    格号: str
    应答摘要: str = ""


class 禁证窗(BaseModel):
    本区号: str
    外区号: str
    格号: str
    证号: str | None = None
    落点: str = "区目录"


class 邻票窗(BaseModel):
    票区号: str
    目标区号: str
    改数: int = Field(default=1, ge=0)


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
    return _run(析钉栈.灌一撮问询, body.条数, body.区号)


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


@api.get("/api/区目录")
def 区目录():
    return _run(跨区串格禁.区目录表)


@api.get("/api/禁证表")
def 禁证表():
    return _run(跨区串格禁.禁证表)


@api.get("/api/区概况")
def 区概况():
    return _run(跨区串格禁.区概况)


@api.get("/api/点验")
def 点验():
    return _run(跨区串格禁.点验)


@api.post("/api/改格")
def 改格(body: 改格窗):
    return _run(跨区串格禁.改格, body.入口区号, body.格号, body.应答摘要)


@api.post("/api/发禁证")
def 发禁证(body: 禁证窗):
    return _run(
        跨区串格禁.发禁证, body.本区号, body.外区号, body.格号, body.证号, body.落点
    )


@api.post("/api/邻区票")
def 邻区票(body: 邻票窗):
    return _run(跨区串格禁.邻区票, body.票区号, body.目标区号, body.改数)
