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


def test_邻区票禁串():
    """邻区票抬不起本区改计数。"""
    c = _库()
    try:
        跨区串格禁.改格(c, "甲区", 跨区串格禁.甲格号, "甲改")
        甲前 = c.execute(
            "SELECT 改计数 FROM 区改写计数 WHERE 区号='甲区'"
        ).fetchone()[0]
        assert 甲前 == 1
        for 票, 目 in (("乙区", "甲区"), ("甲区", "乙区")):
            try:
                跨区串格禁.邻区票(c, 票, 目)
                raise AssertionError("邻区票没被拒")
            except ValueError as e:
                assert 跨区串格禁.错码_邻票禁串 in str(e)
        甲后 = c.execute(
            "SELECT 改计数 FROM 区改写计数 WHERE 区号='甲区'"
        ).fetchone()[0]
        assert 甲后 == 甲前, "邻区票抬了本区计数"
        乙计 = c.execute(
            "SELECT 改计数 FROM 区改写计数 WHERE 区号='乙区'"
        ).fetchone()[0]
        assert 乙计 == 0
    finally:
        c.close()


def test_旁路不顶串格水位():
    """旁路袋不能顶替串格水位：跨区旁路照样红。"""
    c = _库()
    try:
        try:
            跨区串格禁.旁路(c, "甲区", 跨区串格禁.乙格号, "旁路应答")
            raise AssertionError("旁路跨区没红")
        except ValueError as e:
            assert 跨区串格禁.错码 in str(e)
        assert 跨区串格禁.串格水位(c) == 0, "旁路不该动正经水位"
    finally:
        c.close()
