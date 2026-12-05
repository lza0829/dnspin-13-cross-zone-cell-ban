"""区隔离专治：串写事故里的区路由串格；与只读格禁升、冲刷作用域分开。"""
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


def test_区目录与禁证同迁():
    """区目录与禁证表同迁：在空库上只调区模块，也能一次补齐两表。"""
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    try:
        跨区串格禁.初始化(c)
        表 = {r[0] for r in c.execute("SELECT name FROM sqlite_master").fetchall()}
        assert "区目录" in 表
        assert "禁证" in 表
        assert 跨区串格禁.区目录表(c) == []
        assert 跨区串格禁.禁证表(c) == []
    finally:
        c.close()


def test_只留一处落点():
    """禁证落点只留一处：区目录或格侧；并行双权威即错。"""
    c = _库()
    try:
        证 = 跨区串格禁.发禁证(
            c, "乙区", "甲区", 跨区串格禁.乙格号, "证-目录", 落点="区目录"
        )
        assert 证["落点"] == "区目录"
        声明 = c.execute(
            "SELECT 禁证号 FROM 区目录 WHERE 区号='乙区' AND 格号=?",
            (跨区串格禁.乙格号,),
        ).fetchone()[0]
        assert 声明 == "证-目录"
        格侧 = c.execute(
            "SELECT 禁证号 FROM 正缓存格 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()[0]
        assert 格侧 == "", "区目录落点不该再贴格侧"

        # 已在格侧/区目录后再发另一处 → 并行双权威
        try:
            跨区串格禁.发禁证(
                c, "乙区", "甲区", 跨区串格禁.乙格号, "证-侧", 落点="格侧"
            )
            raise AssertionError("并行双权威没被拒")
        except ValueError as e:
            assert 跨区串格禁.错码_并行双权威 in str(e)

        assert 跨区串格禁.禁证落点校验(c)["齐"] is True
    finally:
        c.close()


def test_区目录只旁听禁证():
    """区目录只管声明与禁证旁听；不代写正格。"""
    c = _库()
    try:
        行 = c.execute(
            "SELECT 禁证号,区号 FROM 正缓存格 WHERE 格号=?", (跨区串格禁.乙格号,)
        ).fetchone()
        assert 行["禁证号"] == ""
        assert 行["区号"] == "乙区"
    finally:
        c.close()
