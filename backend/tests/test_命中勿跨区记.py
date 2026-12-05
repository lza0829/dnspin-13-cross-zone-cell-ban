"""命中账勿把跨区改写记成本区命中；夹具 cross_zone_ok / cross_zone_torn。"""
import json
from pathlib import Path

from app.db import 连接, 库路径
from app.modules import 析钉栈, 跨区串格禁 as K

夹具 = Path(__file__).resolve().parent.parent.parent / "fixtures"


def setup_function():
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    析钉栈.初始化(c)
    析钉栈.清场归零(c)
    c.close()


def test_本区灌问询不串记命中():
    c = 连接()
    try:
        析钉栈.灌一撮问询(c, 2, "甲区")
        错 = c.execute(
            "SELECT COUNT(*) FROM 命中账 WHERE 区号='甲区' AND 格号 IN "
            "(SELECT 格号 FROM 区目录 WHERE 区号='乙区')"
        ).fetchone()[0]
        assert 错 == 0, "甲区命中账记到了乙区格"
        assert K.命中区校(c)["ok"] is True
        # 命中账每一行都带格号；已入区目录的格，属区必须与记账区一致
        for r in c.execute("SELECT 区号,格号 FROM 命中账").fetchall():
            assert r["格号"], "本区命中账缺格号"
            属 = K.格属区(c, r["格号"])
            if 属 is not None:
                assert 属 == r["区号"]
    finally:
        c.close()


def test_冒名命中区校拒():
    c = 连接()
    try:
        # 手工造一条“把乙格记成甲区命中”的错账
        c.execute(
            "INSERT INTO 命中账(账号,问号,名键,命中态,时,区号,格号) "
            "VALUES('账-冒名','问-冒名',?,?,?,?,?)",
            ("svc.local", "本区改写", 0.0, "甲区", K.乙格号),
        )
        c.commit()
        try:
            K.命中区校(c)
            raise AssertionError("冒名命中没被拒")
        except ValueError as e:
            assert K.错码 in str(e)
        assert K.核对(c)["核对位"] == "未齐"
    finally:
        c.close()


def test_夹具甲乙同名键不同格():
    ok = json.loads((夹具 / "cross_zone_ok.json").read_text())
    torn = json.loads((夹具 / "cross_zone_torn.json").read_text())
    assert ok["同名键"] == torn["同名键"] == "svc.local"
    assert ok["甲格号"] != ok["乙格号"]
    assert K.验禁证形(ok)["有效"] is True
    砍 = dict(torn)
    砍.update(torn["砍半后"])
    assert K.验禁证形(砍)["有效"] is False
    # 串联筛选：甲区→乙区只认自己那张
    assert K.筛串禁样张([ok], "甲区", "乙区") == [ok]
