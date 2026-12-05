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


def test_串格证砍半回空():
    """完整禁证有形；砍掉外区号与格号后必须回空，并清残。"""
    c = _库()
    try:
        证 = 跨区串格禁.发禁证(c, "乙区", "甲区", 跨区串格禁.乙格号, 落点="区目录")
        assert 证["有效"] is True
        assert 证["态"] == "有"
        assert 证["外区号"] == "甲区"
        assert 证["格号"] == 跨区串格禁.乙格号

        全 = dict(
            c.execute("SELECT * FROM 禁证 WHERE 证号=?", (证["证号"],)).fetchone()
        )
        半 = 跨区串格禁.砍半形(全)
        assert 半["有效"] is False
        assert 半["态"] == "回空"

        砍 = 跨区串格禁.砍半(c, 证["证号"])
        assert 砍["有效"] is False
        assert 砍["态"] == "回空"
        assert 跨区串格禁.验禁证(c, 证["证号"])["态"] == "回空"

        残 = 跨区串格禁.清残(c)
        assert 残["清残"] == 1
        assert 跨区串格禁.禁证表(c) == []
        assert 跨区串格禁.禁证落点校验(c)["齐"] is True
    finally:
        c.close()


def test_半截禁证不冒充完整证():
    """四号缺一，形验即回空——不许半截证冒充完整禁证。"""
    for 缺 in ("本区号", "外区号", "格号", "证号"):
        样 = 跨区串格禁.样张("ok")
        样[缺] = ""
        assert 跨区串格禁.验禁证形(样)["有效"] is False
    assert 跨区串格禁.验禁证形(跨区串格禁.样张("ok"))["有效"] is True
