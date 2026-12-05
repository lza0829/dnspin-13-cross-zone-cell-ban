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


def test_本区改写绿():
    """本区入口改本区格＝绿；甲乙两区入口各走一遍。"""
    c = _库()
    try:
        for 区号, 格号 in (
            ("甲区", 跨区串格禁.甲格号),
            ("乙区", 跨区串格禁.乙格号),
        ):
            r = 跨区串格禁.改格(c, 区号, 格号, f"{区号}-应答")
            assert r["ok"] is True
            assert r["区号"] == 区号
            assert r["格号"] == 格号
            行 = c.execute(
                "SELECT 应答摘要,区号 FROM 正缓存格 WHERE 格号=?", (格号,)
            ).fetchone()
            assert 行["区号"] == 区号
            assert 行["应答摘要"] == f"{区号}-应答"
        assert c.execute(
            "SELECT COUNT(*) FROM 禁证"
        ).fetchone()[0] == 0, "本区绿不该发禁证"
        assert 跨区串格禁.串格水位(c) == 0
        assert 跨区串格禁.核对(c)["核对位"] == "通过"
    finally:
        c.close()


def test_同名键不同格不串写():
    """甲乙同名键 svc.local，改甲格不动乙格。"""
    c = _库()
    try:
        跨区串格禁.改格(c, "甲区", 跨区串格禁.甲格号, "甲改")
        乙 = c.execute(
            "SELECT 应答摘要 FROM 正缓存格 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()[0]
        乙基 = c.execute(
            "SELECT 应答摘要 FROM 格基线 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()[0]
        assert 乙 == 乙基
    finally:
        c.close()
