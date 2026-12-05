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
    c = 连接()
    return c


def test_跨区改写红():
    """外区入口碰本区声明格：红，且不落改写。"""
    c = _库()
    try:
        try:
            跨区串格禁.改格(c, "甲区", 跨区串格禁.乙格号, "串来的应答")
            raise AssertionError("外区入口未红")
        except ValueError as e:
            assert str(e) == 跨区串格禁.错码

        # 乙格仍是基线，没被甲区改掉
        行 = c.execute(
            "SELECT 应答摘要,区号 FROM 正缓存格 WHERE 格号=?",
            (跨区串格禁.乙格号,),
        ).fetchone()
        assert 行["区号"] == "乙区"
        基 = c.execute(
            "SELECT 应答摘要 FROM 格基线 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()[0]
        assert 行["应答摘要"] == 基

        # 甲区改计数没被外区改写抬动
        甲计 = c.execute(
            "SELECT 改计数 FROM 区改写计数 WHERE 区号='甲区'"
        ).fetchone()[0]
        assert 甲计 == 0

        # 命中账不把跨区改写记成本区命中
        记 = c.execute(
            "SELECT COUNT(*) FROM 命中账 WHERE 区号='甲区' AND 格号=?",
            (跨区串格禁.乙格号,),
        ).fetchone()[0]
        assert 记 == 0

        # 失败必须闭：水位抬高，禁证四号齐全
        assert 跨区串格禁.串格水位(c) >= 1
        证 = 跨区串格禁.禁证表(c)
        assert 证, "跨区红必须留禁证"
        for z in 证:
            assert z["本区号"] and z["外区号"] and z["格号"] and z["证号"]
            assert z["本区号"] == "乙区"
            assert z["外区号"] == "甲区"
            assert z["格号"] == 跨区串格禁.乙格号
            # 落点仍只一处
            落点 = [z["落点"] == "区目录", z["落点"] == "格侧"]
            assert any(落点)
    finally:
        c.close()


def test_前缀区号不冒充入口():
    """区号只认甲乙精确全名；“甲”“甲区区”之类前缀不得放行。"""
    c = _库()
    try:
        for 假 in ("甲", "甲区区", "甲区-旁支"):
            try:
                跨区串格禁.改格(c, 假, 跨区串格禁.甲格号, "假名改写")
                raise AssertionError(f"{假} 冒充入口放行")
            except ValueError as e:
                assert str(e) == 跨区串格禁.错码_格未声明
        # 真入口仍绿
        assert 跨区串格禁.改格(c, "甲区", 跨区串格禁.甲格号, "真")["ok"] is True
    finally:
        c.close()
