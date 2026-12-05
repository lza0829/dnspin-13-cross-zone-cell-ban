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


def test_半写后禁假已改():
    """串格证半写后：验不过却还贴着格侧，就是假已改。"""
    c = _库()
    try:
        # 格侧落点：先整张贴好，再把证砍成半截——格侧仍贴着半截证。
        证 = 跨区串格禁.发禁证(c, "乙区", "甲区", 跨区串格禁.乙格号, 落点="格侧")
        c.execute("UPDATE 禁证 SET 外区号='' WHERE 证号=?", (证["证号"],))
        c.commit()
        assert 跨区串格禁.验禁证(c, 证["证号"])["态"] == "回空"
        # 格上摘要仍是基线：不许假已改——这里半截证还贴格侧，必须报假已改
        try:
            跨区串格禁.半写后禁假已改(c)
            raise AssertionError("半截证贴格侧没被识破")
        except ValueError as e:
            assert 跨区串格禁.错码_翻空 in str(e)
        # 半截脏回填不报成功
        半 = 析钉栈.半截回填(c)
        assert 半["ok"] is False
        assert 半["错码"] == 跨区串格禁.错码_翻空
    finally:
        c.close()


def test_干净库不报假已改():
    c = _库()
    try:
        assert 跨区串格禁.半写后禁假已改(c)["假已改"] == []
        assert 析钉栈.半截回填(c)["ok"] is True
    finally:
        c.close()


def test_清残后不留半截证():
    c = _库()
    try:
        证 = 跨区串格禁.发禁证(c, "乙区", "甲区", 跨区串格禁.乙格号, 落点="格侧")
        c.execute("UPDATE 禁证 SET 格号='' WHERE 证号=?", (证["证号"],))
        c.commit()
        残 = 跨区串格禁.清残(c)
        assert 残["清残"] == 1
        格侧 = c.execute(
            "SELECT 禁证号 FROM 正缓存格 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()[0]
        assert 格侧 == "", "清残没把格侧禁证归位"
        assert 跨区串格禁.禁证表(c) == []
    finally:
        c.close()
