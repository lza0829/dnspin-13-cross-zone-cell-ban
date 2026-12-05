"""甲乙两区入口单测：甲乙各自独立，不复用同一入口。"""
from app.db import 连接, 库路径
from app.modules import 析钉栈, 跨区串格禁


def setup_function():
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    析钉栈.初始化(c)
    析钉栈.清场归零(c)
    c.close()


def _库():
    return 连接()


def test_甲区入口单独():
    c = _库()
    try:
        r = 跨区串格禁.改格(c, "甲区", 跨区串格禁.甲格号, "甲")
        assert r["区号"] == "甲区"
        乙 = c.execute(
            "SELECT 应答摘要 FROM 正缓存格 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()[0]
        乙基 = c.execute(
            "SELECT 应答摘要 FROM 格基线 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()[0]
        assert 乙 == 乙基, "甲区入口串到了乙格"
    finally:
        c.close()


def test_乙区入口单独():
    c = _库()
    try:
        r = 跨区串格禁.改格(c, "乙区", 跨区串格禁.乙格号, "乙")
        assert r["区号"] == "乙区"
        甲 = c.execute(
            "SELECT 应答摘要 FROM 正缓存格 WHERE 格号=?", (跨区串格禁.甲格号,)
        ).fetchone()[0]
        甲基 = c.execute(
            "SELECT 应答摘要 FROM 格基线 WHERE 格号=?", (跨区串格禁.甲格号,)
        ).fetchone()[0]
        assert 甲 == 甲基, "乙区入口串到了甲格"
    finally:
        c.close()
