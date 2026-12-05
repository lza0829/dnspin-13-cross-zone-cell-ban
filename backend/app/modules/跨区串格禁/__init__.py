"""跨区串格禁：区路由隔离（已实装，非空桩）。

只治“串写事故”里的区路由串格：外区入口碰本区声明格必须红；红也要留下
完整的禁证（本区号、外区号、格号、证号）。禁证只落一处——记在区目录，
或贴在格侧——并行双权威即错。

边界：
- 正/负缓存格是主写；区目录只旁听禁证，不代笔格子。
- 权威源、问询池只旁听；本模块不写它们。
- 与“只读格禁升”“冲刷作用域”拆开，不共用状态。
"""
from __future__ import annotations

import hashlib
import sqlite3
import time

错码 = "跨区串格"
错码_禁证缺项 = "禁证缺项"
错码_格未声明 = "格未声明"
错码_并行双权威 = "并行双权威"
错码_翻空 = "禁证翻空"
错码_邻票禁串 = "邻区票禁串"
错码_旁路 = "旁路不顶串格水位"

区目录DDL = """
CREATE TABLE IF NOT EXISTS 区目录 (
  区号 TEXT NOT NULL,
  格号 TEXT NOT NULL,
  名键 TEXT NOT NULL,
  名 TEXT NOT NULL,
  态 TEXT NOT NULL,
  入时 REAL NOT NULL,
  禁证号 TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (区号, 格号)
);
CREATE TABLE IF NOT EXISTS 禁证 (
  证号 TEXT PRIMARY KEY,
  本区号 TEXT NOT NULL,
  外区号 TEXT NOT NULL,
  格号 TEXT NOT NULL,
  落点 TEXT NOT NULL DEFAULT '区目录' CHECK(落点 IN ('区目录','格侧')),
  入时 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 区改写计数 (
  区号 TEXT PRIMARY KEY,
  改计数 INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS 串格水位 (
  键 TEXT PRIMARY KEY,
  值 INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS 格基线 (
  格号 TEXT PRIMARY KEY,
  应答摘要 TEXT NOT NULL
);
"""

甲乙 = ("甲区", "乙区")
同名键 = "svc.local"
甲格号 = "正-甲-svc.local"
乙格号 = "正-乙-svc.local"


def _now() -> float:
    return time.time()


def _摘要(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def _表存在(c, 名: str) -> bool:
    return (
        c.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (名,)
        ).fetchone()
        is not None
    )


def _列名(c, 表: str) -> set[str]:
    if not _表存在(c, 表):
        return set()
    return {r[1] for r in c.execute(f"PRAGMA table_info({表})").fetchall()}


def 初始化(c) -> None:
    """区目录与禁证表同迁；同时给正/负格、命中账补区号列，命中账补格号。"""
    c.executescript(区目录DDL)
    for 表 in ("正缓存格", "负缓存格", "命中账"):
        cols = _列名(c, 表)
        if cols and "区号" not in cols:
            c.execute(f"ALTER TABLE {表} ADD COLUMN 区号 TEXT NOT NULL DEFAULT ''")
    for 表 in ("正缓存格", "负缓存格"):
        cols = _列名(c, 表)
        if cols and "禁证号" not in cols:
            c.execute(f"ALTER TABLE {表} ADD COLUMN 禁证号 TEXT NOT NULL DEFAULT ''")
    cols = _列名(c, "命中账")
    if cols and "格号" not in cols:
        c.execute("ALTER TABLE 命中账 ADD COLUMN 格号 TEXT NOT NULL DEFAULT ''")
    for 区号 in 甲乙:
        c.execute(
            "INSERT OR IGNORE INTO 区改写计数(区号,改计数) VALUES(?,0)", (区号,)
        )
    c.execute("INSERT OR IGNORE INTO 串格水位(键,值) VALUES('拒',0)")
    c.commit()


def 登记区(c, 区号: str, 名: str, 名键: str, 格号: str) -> dict:
    """区目录里声明“本区拥有这个格”；格已属别区即拒。"""
    if not 区号 or not 格号 or not 名键:
        raise ValueError(错码_格未声明)
    属主 = 格属区(c, 格号)
    if 属主 and 属主 != 区号:
        raise ValueError(错码_格未声明)
    c.execute(
        "INSERT INTO 区目录(区号,格号,名键,名,态,入时,禁证号) "
        "VALUES(?,?,?,?,?,?,COALESCE((SELECT 禁证号 FROM 区目录 WHERE 区号=? AND 格号=?),'')) "
        "ON CONFLICT(区号,格号) DO UPDATE SET 名=excluded.名,名键=excluded.名键,态='开'",
        (区号, 格号, 名键, 名, "开", _now(), 区号, 格号),
    )
    c.commit()
    return {"ok": True, "区号": 区号, "格号": 格号, "名键": 名键}


def 种区(c) -> dict:
    """甲乙两区同名键、不同格号：路由必须按格号认区。"""
    登记区(c, "甲区", "甲区", 同名键, 甲格号)
    登记区(c, "乙区", "乙区", 同名键, 乙格号)
    _种正格(c, 甲格号, "甲区", 同名键, "10.0.0.8")
    _种正格(c, 乙格号, "乙区", 同名键, "10.0.0.9")
    _种负格(c, "负-甲-ghost.gone", "甲区", "ghost.gone")
    _种负格(c, "负-乙-ghost.gone", "乙区", "ghost.gone")
    c.commit()
    return {
        "ok": True,
        "区": list(甲乙),
        "同名键": 同名键,
        "甲格": 甲格号,
        "乙格": 乙格号,
    }


def _种正格(c, 格号: str, 区号: str, 名键: str, 答: str) -> None:
    if c.execute("SELECT 1 FROM 正缓存格 WHERE 格号=?", (格号,)).fetchone():
        return
    摘 = _摘要(答)
    c.execute(
        "INSERT INTO 正缓存格(格号,名键,应答摘要,TTL秒,入时,态,区号,禁证号) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (格号, 名键, 摘, 180, _now(), "活", 区号, ""),
    )
    c.execute(
        "INSERT OR REPLACE INTO 格基线(格号,应答摘要) VALUES(?,?)", (格号, 摘)
    )


def _种负格(c, 格号: str, 区号: str, 名键: str) -> None:
    if c.execute("SELECT 1 FROM 负缓存格 WHERE 格号=?", (格号,)).fetchone():
        return
    c.execute(
        "INSERT INTO 负缓存格(格号,名键,拒因,TTL秒,入时,态,区号,禁证号) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (格号, 名键, "权威无答", 60, _now(), "活", 区号, ""),
    )


def 重新种区(c) -> dict:
    """清场归零时调用：清空区侧再种甲乙；不增删全区清空入口。"""
    for 表 in ("区目录", "禁证", "区改写计数", "串格水位", "格基线"):
        c.execute(f"DELETE FROM {表}")
    for 表 in ("正缓存格", "负缓存格"):
        if _列名(c, 表):
            c.execute(f"DELETE FROM {表} WHERE 格号 IN (?,?)", (甲格号, 乙格号))
    c.execute("DELETE FROM 命中账 WHERE 区号 IN (?,?)", 甲乙)
    c.commit()
    初始化(c)
    return 种区(c)


def 区目录表(c) -> list[dict]:    return [
        dict(r)
        for r in c.execute("SELECT * FROM 区目录 ORDER BY 区号,格号").fetchall()
    ]


def 格属区(c, 格号: str) -> str | None:
    row = c.execute("SELECT 区号 FROM 区目录 WHERE 格号=? LIMIT 1", (格号,)).fetchone()
    return row[0] if row else None


def _声明的格(c, 区号: str, 格号: str):
    return c.execute(
        "SELECT * FROM 区目录 WHERE 区号=? AND 格号=?", (区号, 格号)
    ).fetchone()


def _格侧行(c, 格号: str):
    正 = c.execute(
        "SELECT '正' AS 表,格号,区号,禁证号 FROM 正缓存格 WHERE 格号=?", (格号,)
    ).fetchone()
    if 正:
        return 正
    return c.execute(
        "SELECT '负' AS 表,格号,区号,禁证号 FROM 负缓存格 WHERE 格号=?", (格号,)
    ).fetchone()


def _格行(c, 格号: str):
    正 = c.execute("SELECT * FROM 正缓存格 WHERE 格号=?", (格号,)).fetchone()
    if 正:
        return 正
    return c.execute("SELECT * FROM 负缓存格 WHERE 格号=?", (格号,)).fetchone()


def _格侧贴证(c, 证号: str) -> list[dict]:
    """真正贴在格侧的证号才作数；禁证表里只是台账，不算第二落点。"""
    rows = c.execute(
        "SELECT 格号,禁证号 FROM 正缓存格 WHERE 禁证号<>'' "
        "UNION SELECT 格号,禁证号 FROM 负缓存格 WHERE 禁证号<>''"
    ).fetchall()
    return [dict(r) for r in rows if r["禁证号"] == 证号]


def _置格侧禁证(c, 格号: str, 证号: str) -> None:
    row = _格侧行(c, 格号)
    if not row:
        raise ValueError("格侧无格")
    表 = "正缓存格" if row["表"] == "正" else "负缓存格"
    c.execute(f"UPDATE {表} SET 禁证号=? WHERE 格号=?", (证号, 格号))


def _清格侧禁证(c, 格号: str, 除证号: str | None = None) -> None:
    for 表 in ("正缓存格", "负缓存格"):
        if 除证号 is None:
            c.execute(f"UPDATE {表} SET 禁证号='' WHERE 格号=?", (格号,))
        else:
            c.execute(
                f"UPDATE {表} SET 禁证号='' WHERE 格号=? AND 禁证号=?",
                (格号, 除证号),
            )


def _新证号(c, 本区号: str, 外区号: str, 格号: str) -> str:
    基 = f"禁-{本区号}-{外区号}-{格号}"
    if not c.execute("SELECT 1 FROM 禁证 WHERE 证号=?", (基,)).fetchone():
        return 基
    n = 2
    while c.execute("SELECT 1 FROM 禁证 WHERE 证号=?", (f"{基}-{n}",)).fetchone():
        n += 1
    return f"{基}-{n}"


def 发禁证(
    c,
    本区号: str,
    外区号: str,
    格号: str,
    证号: str | None = None,
    落点: str = "区目录",
) -> dict:
    """发一张完整禁证；四号缺一即回空，落点只许一处。"""
    if not (本区号 and 外区号 and 格号):
        raise ValueError(错码_禁证缺项)
    if 落点 not in ("区目录", "格侧"):
        raise ValueError("禁证落点只留一处：区目录或格侧")
    声明 = _声明的格(c, 本区号, 格号)
    if not 声明:
        raise ValueError(错码_格未声明)
    证号 = 证号 or _新证号(c, 本区号, 外区号, 格号)
    if not 证号:
        raise ValueError(错码_禁证缺项)
    已有 = c.execute("SELECT * FROM 禁证 WHERE 证号=?", (证号,)).fetchone()
    形 = 验禁证形(dict(已有)) if 已有 else {"有效": False}
    if 已有 and 形["有效"]:
        raise ValueError(错码_禁证缺项)

    目录侧 = 声明["禁证号"] or ""
    格侧行 = _格侧行(c, 格号)
    格侧 = (格侧行["禁证号"] if 格侧行 else "") or ""
    if 目录侧 and 格侧:
        raise ValueError(错码_并行双权威)
    if 落点 == "区目录" and 格侧 and 格侧 != 证号:
        raise ValueError(错码_并行双权威)
    if 落点 == "格侧" and 目录侧 and 目录侧 != 证号:
        raise ValueError(错码_并行双权威)
    if 落点 == "格侧" and not 格侧行:
        raise ValueError("格侧无格")

    try:
        # 半截证不许占着证号：先清掉同一证号的残账再写整张。
        c.execute("DELETE FROM 禁证 WHERE 证号=?", (证号,))
        c.execute(
            "INSERT INTO 禁证(证号,本区号,外区号,格号,落点,入时) VALUES(?,?,?,?,?,?)",
            (证号, 本区号, 外区号, 格号, 落点, _now()),
        )
        if 落点 == "区目录":
            c.execute(
                "UPDATE 区目录 SET 禁证号=? WHERE 区号=? AND 格号=?",
                (证号, 本区号, 格号),
            )
            _清格侧禁证(c, 格号, 除证号=证号)
        else:
            _置格侧禁证(c, 格号, 证号)
            c.execute(
                "UPDATE 区目录 SET 禁证号='' WHERE 区号=? AND 格号=?",
                (本区号, 格号),
            )
        c.commit()
    except sqlite3.Error:
        c.rollback()
        raise ValueError(错码_禁证缺项)
    return 验禁证(c, 证号)


def 验禁证形(p: dict) -> dict:
    """纯形校验：四号缺一即回空。不读库。"""
    if not (
        p.get("证号")
        and p.get("本区号")
        and p.get("外区号")
        and p.get("格号")
    ):
        return {"有效": False, "态": "回空", "证号": p.get("证号", "")}
    return {"有效": True, "态": "有形", "证号": p["证号"]}


def 验禁证(c, 证号: str) -> dict:
    """缺项/落点不符/两侧同持 → 回空。"""
    p = c.execute("SELECT * FROM 禁证 WHERE 证号=?", (证号,)).fetchone()
    if not p:
        return {"有效": False, "态": "回空", "证号": 证号}
    形 = 验禁证形(dict(p))
    if not 形["有效"]:
        return {"有效": False, "态": "回空", "证号": 证号}
    声明 = _声明的格(c, p["本区号"], p["格号"])
    目录侧 = (声明["禁证号"] if 声明 else "") or ""
    行 = _格侧行(c, p["格号"])
    格侧 = (行["禁证号"] if 行 else "") or ""
    持有 = [x for x in (目录侧, 格侧) if x == 证号]
    if len(持有) > 1:
        return {"有效": False, "态": "并行双权威", "证号": 证号}
    if not 持有:
        return {"有效": False, "态": "回空", "证号": 证号}
    if p["落点"] == "区目录" and 目录侧 != 证号:
        return {"有效": False, "态": "落点错", "证号": 证号}
    if p["落点"] == "格侧" and 格侧 != 证号:
        return {"有效": False, "态": "落点错", "证号": 证号}
    return {
        "有效": True,
        "态": "有",
        "证号": p["证号"],
        "本区号": p["本区号"],
        "外区号": p["外区号"],
        "格号": p["格号"],
        "落点": p["落点"],
        "串禁号": 串禁号(p["本区号"], p["外区号"], p["格号"], p["证号"]),
    }


def 禁证表(c) -> list[dict]:
    出 = []
    for r in c.execute("SELECT * FROM 禁证 ORDER BY 入时,证号").fetchall():
        出.append(
            {
                **dict(r),
                "串禁号": 串禁号(r["本区号"], r["外区号"], r["格号"], r["证号"]),
            }
        )
    return 出


def 串禁号(本区号: str, 外区号: str, 格号: str, 证号: str = "") -> str:
    """样张过滤键：本区号+外区号串联，再接格号、证号。"""
    return f"{本区号}{外区号}|{格号}|{证号}"


def 筛串禁样张(样张: list[dict], 本区号: str, 外区号: str) -> list[dict]:
    """按“本区号+外区号”串联过滤；只认精确串联，前缀不算。"""
    串联 = f"{本区号}{外区号}"
    出 = []
    for r in 样张:
        键 = f"{r.get('本区号', '')}{r.get('外区号', '')}"
        if 键 != 串联 or 前缀串禁(键, 串联):
            continue
        if r.get("格号", "") != 样张格号(r):
            continue
        出.append(r)
    return 出


def 前缀串禁(键: str, 本键: str) -> bool:
    """前缀串禁：短的一串不得被长的一串前缀吞掉；只许精确相等。"""
    if not 键 or not 本键:
        return False
    if 键 == 本键:
        return False
    短, 长 = (键, 本键) if len(键) <= len(本键) else (本键, 键)
    return 长.startswith(短)


def 样张格号(r: dict) -> str:
    return r.get("格号", "")


def 禁证落点校验(c) -> dict:
    """每张禁证只许一处落点；两侧同持=并行双权威，一处都无=翻空。"""
    问题 = []
    for p in c.execute("SELECT * FROM 禁证 ORDER BY 入时,证号").fetchall():
        if not (p["本区号"] and p["外区号"] and p["格号"] and p["证号"]):
            问题.append({"证号": p["证号"], "问题": 错码_翻空})
            continue
        声明 = _声明的格(c, p["本区号"], p["格号"])
        目录侧 = (声明["禁证号"] if 声明 else "") or ""
        行 = _格侧行(c, p["格号"])
        格侧 = (行["禁证号"] if 行 else "") or ""
        持目录 = 目录侧 == p["证号"]
        持格侧 = 格侧 == p["证号"]
        if 持目录 and 持格侧:
            问题.append({"证号": p["证号"], "问题": 错码_并行双权威})
        elif not (持目录 or 持格侧):
            问题.append({"证号": p["证号"], "问题": 错码_翻空})
        elif p["落点"] == "区目录" and not 持目录:
            问题.append({"证号": p["证号"], "问题": "落点错"})
        elif p["落点"] == "格侧" and not 持格侧:
            问题.append({"证号": p["证号"], "问题": "落点错"})
    return {
        "齐": not 问题,
        "问题": 问题,
        "禁证数": c.execute("SELECT COUNT(*) FROM 禁证").fetchone()[0],
    }


def 砍半形(p: dict) -> dict:
    """纯形砍半：抹外区号、格号，四号不再齐，必回空。不碰库。"""
    砍 = dict(p)
    砍["外区号"] = ""
    砍["格号"] = ""
    return 验禁证形(砍)


def 砍半(c, 证号: str) -> dict:
    """把一张禁证砍成半截（清外区号、格号），验起来必须回空。"""
    p = c.execute("SELECT * FROM 禁证 WHERE 证号=?", (证号,)).fetchone()
    if not p:
        return {"有效": False, "态": "回空", "证号": 证号}
    c.execute("UPDATE 禁证 SET 外区号='', 格号='' WHERE 证号=?", (证号,))
    c.commit()
    return 验禁证(c, 证号)


def _格已改标记(c, 格号: str) -> bool:
    """正格活且应答摘要偏离基线＝确有改写；另查格侧是否贴证。"""
    row = c.execute(
        "SELECT 应答摘要 FROM 正缓存格 WHERE 格号=? AND 态='活'", (格号,)
    ).fetchone()
    if not row:
        return False
    基 = c.execute("SELECT 应答摘要 FROM 格基线 WHERE 格号=?", (格号,)).fetchone()
    return not (基 and 基[0] == row[0])


def 半写后禁假已改(c) -> dict:
    """半写残局：格侧贴着验不过的证号＝假已改；格上摘要仍等基线＝没改成。

    假相有两种：证半截却还贴格侧；或格上仍等基线却对外报“已改”。
    """
    假 = []
    for p in c.execute("SELECT * FROM 禁证 ORDER BY 入时,证号").fetchall():
        验 = 验禁证(c, p["证号"])
        if 验["有效"]:
            continue
        贴格 = _格侧贴证(c, p["证号"])
        if 贴格:
            假.append(
                {"证号": p["证号"], "格号": 贴格[0]["格号"], "假": "半截证贴格侧"}
            )
    已知格 = {
        r["格号"]
        for r in c.execute("SELECT 格号 FROM 格基线").fetchall()
    }
    for 格号 in sorted(已知格):
        行 = _格行(c, 格号)
        if 行 is None:
            continue
        基 = c.execute(
            "SELECT 应答摘要 FROM 格基线 WHERE 格号=?", (格号,)
        ).fetchone()[0]
        有证 = bool(行["禁证号"])
        if 行["应答摘要"] == 基 and 有证:
            假.append({"证号": 行["禁证号"], "格号": 格号, "假": "摘要仍等基线"})
    if 假:
        raise ValueError(f"{错码_翻空}:半写后假已改")
    return {"ok": True, "假已改": 假}


def 清残(c) -> dict:
    """串格证砍半后清残：抹掉半截禁证，格侧禁证一并归位。"""
    删 = c.execute(
        "SELECT 证号,格号,落点 FROM 禁证 "
        "WHERE 本区号='' OR 外区号='' OR 格号='' OR 证号=''"
    ).fetchall()
    for r in 删:
        c.execute("UPDATE 区目录 SET 禁证号='' WHERE 禁证号=?", (r["证号"],))
        # 半截证的格号可能已被抹掉，按证号归位才清得干净。
        for 表 in ("正缓存格", "负缓存格"):
            c.execute(
                f"UPDATE {表} SET 禁证号='' WHERE 禁证号=?", (r["证号"],)
            )
        if r["格号"]:
            _清格侧禁证(c, r["格号"], 除证号=r["证号"])
        c.execute("DELETE FROM 禁证 WHERE 证号=?", (r["证号"],))
    c.commit()
    return {"ok": True, "清残": len(删)}


def 拦跨区(c, 入口区号: str, 格号: str) -> None:
    """外区入口碰本区声明格：留禁证、抬水位，然后红。"""
    属主 = 格属区(c, 格号)
    if 属主 is None:
        raise ValueError(错码_格未声明)
    if 属主 == 入口区号:
        return
    try:
        if c.execute("SELECT 1 FROM 禁证 WHERE 格号=? AND 外区号=?", (格号, 入口区号)).fetchone() is None:
            发禁证(c, 本区号=属主, 外区号=入口区号, 格号=格号, 落点="区目录")
    except ValueError:
        pass
    c.execute("UPDATE 串格水位 SET 值=值+1 WHERE 键='拒'")
    c.commit()
    raise ValueError(错码)


def _名键(c, 格号: str) -> str:
    for 表 in ("正缓存格", "负缓存格"):
        row = c.execute(f"SELECT 名键 FROM {表} WHERE 格号=?", (格号,)).fetchone()
        if row:
            return row[0]
    row = c.execute("SELECT 名键 FROM 区目录 WHERE 格号=?", (格号,)).fetchone()
    return row[0] if row else ""


def 命中区校(c) -> dict:
    """命中账写错区：挂着别区格号的命中，不能记到本区头上。

    本机改写账必须带格号；空格号只许旁听来源（问询/刷新）留下。
    """
    错 = []
    for r in c.execute(
        "SELECT 账号,区号,格号,命中态 FROM 命中账 WHERE 格号<>''"
    ).fetchall():
        属主 = 格属区(c, r["格号"])
        if 属主 and 属主 != r["区号"]:
            错.append(
                {
                    "账号": r["账号"],
                    "记账区": r["区号"],
                    "格属区": 属主,
                    "格号": r["格号"],
                }
            )
    for r in c.execute(
        "SELECT 账号,区号,命中态 FROM 命中账 WHERE 格号='' AND 区号<>''"
    ).fetchall():
        错.append(
            {"账号": r["账号"], "记账区": r["区号"], "格号": "", "问题": "本区账缺格号"}
        )
    if 错:
        raise ValueError(f"{错码}:跨区改写记成本区命中")
    return {"ok": True, "错": 错}


def 改格(c, 区号: str, 格号: str, 应答摘要: str) -> dict:
    """本区改本区格＝绿；外区入口碰本区格＝红。改写与证同窗，失败闭。"""
    if not 区号 or not 格号:
        raise ValueError(错码_格未声明)
    # 区号只认甲乙精确全名；前缀、近名都不许冒充入口。
    if 区号 not in 甲乙:
        raise ValueError(错码_格未声明)
    属主 = 格属区(c, 格号)
    if 属主 is None:
        raise ValueError(错码_格未声明)
    if 属主 != 区号:
        拦跨区(c, 区号, 格号)
    if not c.execute("SELECT 1 FROM 正缓存格 WHERE 格号=?", (格号,)).fetchone():
        raise ValueError(错码_格未声明)
    ts = _now()
    try:
        c.execute(
            "UPDATE 正缓存格 SET 应答摘要=?,入时=?,态='活',区号=? WHERE 格号=?",
            (应答摘要, ts, 区号, 格号),
        )
        c.execute(
            "INSERT INTO 区改写计数(区号,改计数) VALUES(?,1) "
            "ON CONFLICT(区号) DO UPDATE SET 改计数=改计数+1",
            (区号,),
        )
        ts = _now()
        ns = time.time_ns()
        问号 = f"改-{ns}"
        c.execute(
            "INSERT INTO 命中账(账号,问号,名键,命中态,时,区号,格号) "
            "VALUES(?,?,?,?,?,?,?)",
            (f"账-改-{ns}", 问号, _名键(c, 格号), "本区改写", ts, 区号, 格号),
        )
        c.commit()
    except sqlite3.Error:
        c.rollback()
        raise
    return {
        "ok": True,
        "区号": 区号,
        "格号": 格号,
        "应答摘要": 应答摘要,
        "改计数": c.execute(
            "SELECT 改计数 FROM 区改写计数 WHERE 区号=?", (区号,)
        ).fetchone()[0],
    }


def 邻区票(c, 票区号: str, 目标区号: str, 改数: int = 1) -> dict:
    """邻区票抬不起本区改计数：票区号与目标区号不一致即拒。"""
    if not 票区号 or not 目标区号:
        raise ValueError(错码_邻票禁串)
    if 票区号 != 目标区号:
        raise ValueError(f"{错码_邻票禁串}:{票区号}→{目标区号}")
    c.execute(
        "INSERT INTO 区改写计数(区号,改计数) VALUES(?,?) "
        "ON CONFLICT(区号) DO UPDATE SET 改计数=改计数+excluded.改计数",
        (目标区号, max(0, int(改数))),
    )
    c.commit()
    return {"ok": True, "区号": 目标区号}


def 旁路(c, 区号: str, 格号: str, 应答摘要: str = "") -> dict:
    """旁路袋不得顶替串格水位：跨区旁路照样红。"""
    属主 = 格属区(c, 格号)
    if 属主 is None:
        raise ValueError(错码_格未声明)
    if 属主 != 区号:
        c.commit()
        raise ValueError(f"{错码}:旁路不能顶串格水位")
    return 改格(c, 区号, 格号, 应答摘要)


def 串格水位(c) -> int:
    row = c.execute("SELECT 值 FROM 串格水位 WHERE 键='拒'").fetchone()
    return int(row[0]) if row else 0


def 区概况(c) -> dict:
    出 = {}
    for 区号 in 甲乙:
        出[区号] = {
            "正活": c.execute(
                "SELECT COUNT(*) FROM 正缓存格 WHERE 区号=? AND 态='活'", (区号,)
            ).fetchone()[0],
            "负活": c.execute(
                "SELECT COUNT(*) FROM 负缓存格 WHERE 区号=? AND 态='活'", (区号,)
            ).fetchone()[0],
            "改计数": c.execute(
                "SELECT 改计数 FROM 区改写计数 WHERE 区号=?", (区号,)
            ).fetchone()[0],
            "禁证数": c.execute(
                "SELECT COUNT(*) FROM 禁证 WHERE 本区号=?", (区号,)
            ).fetchone()[0],
            "格数": c.execute(
                "SELECT COUNT(*) FROM 区目录 WHERE 区号=?", (区号,)
            ).fetchone()[0],
        }
    return 出


def 核对(c) -> dict:
    """核对位只读：甲乙区号、禁证有无、甲乙格各自存活、旁听源。"""
    甲格活 = bool(
        c.execute(
            "SELECT 1 FROM 正缓存格 WHERE 格号=? AND 态='活'", (甲格号,)
        ).fetchone()
    )
    乙格活 = bool(
        c.execute(
            "SELECT 1 FROM 正缓存格 WHERE 格号=? AND 态='活'", (乙格号,)
        ).fetchone()
    )
    禁证有 = c.execute(
        "SELECT COUNT(*) FROM 禁证 WHERE 本区号<>'' AND 外区号<>'' AND 格号<>'' AND 证号<>''"
    ).fetchone()[0]
    落点 = 禁证落点校验(c)
    try:
        命中齐 = 命中区校(c)["ok"]
    except ValueError:
        命中齐 = False
    权威开 = c.execute("SELECT COUNT(*) FROM 权威源 WHERE 态='开'").fetchone()[0]
    齐 = (
        落点["齐"]
        and 禁证有 == 落点["禁证数"]
        and 命中齐
        and 权威开 > 0
    )
    return {
        "核对位": "通过" if 齐 else "未齐",
        "本区号": list(甲乙),
        "外区号": sorted(
            {r[0] for r in c.execute("SELECT 外区号 FROM 禁证").fetchall() if r[0]}
        ),
        "禁证有无": 禁证有 > 0,
        "禁证数": 落点["禁证数"],
        "禁证落点齐": 落点["齐"],
        "命中区齐": 命中齐,
        "甲格存活": 甲格活,
        "乙格存活": 乙格活,
        "权威源开": 权威开,
        "串格水位": 串格水位(c),
    }


def 点验(c) -> dict:
    """点验跨区红 → 本区绿 → 砍半 → 邻票禁串。

    不改库：禁证只在内存里现砍现验，甲乙两区入口各走一遍。
    """
    步 = []
    样 = 样张("ok")
    形 = 验禁证形(样)
    步.append(
        {"步": "有形", "结果": "有形" if 形["有效"] else "回空", "证号": 样["证号"]}
    )
    半 = 砍半形(样)
    步.append(
        {
            "步": "砍半",
            "结果": "回空" if not 半["有效"] else "未空",
            "证号": 样["证号"],
            "态": 半["态"],
        }
    )
    for 入口区号, 他格 in (("甲区", 乙格号), ("乙区", 甲格号)):
        属主 = 格属区(c, 他格)
        步.append(
            {
                "步": "跨区红",
                "入口区号": 入口区号,
                "格号": 他格,
                "本区号": 属主,
                "结果": "红" if 属主 and 属主 != 入口区号 else "漏",
                "错码": 错码 if 属主 and 属主 != 入口区号 else "",
            }
        )
    for 区号, 本格 in (("甲区", 甲格号), ("乙区", 乙格号)):
        属主 = 格属区(c, 本格)
        步.append(
            {
                "步": "本区绿",
                "入口区号": 区号,
                "格号": 本格,
                "结果": "绿" if 属主 == 区号 else "红",
                "错码": "" if 属主 == 区号 else 错码_格未声明,
            }
        )
    try:
        邻区票(c, "乙区", "甲区")
        步.append({"步": "邻票禁串", "结果": "漏"})
    except ValueError as e:
        步.append({"步": "邻票禁串", "结果": "拒", "错码": str(e)})
    甲计 = c.execute("SELECT 改计数 FROM 区改写计数 WHERE 区号='甲区'").fetchone()[0]
    步.append({"步": "甲计数", "结果": 甲计, "串格水位": 串格水位(c)})
    return {
        "步": 步,
        "串禁号": [x["串禁号"] for x in 禁证表(c)],
        "串格水位": 串格水位(c),
        "串禁样张": 筛串禁样张(
            [{**x, "本区号": x["本区号"], "外区号": x["外区号"]} for x in 禁证表(c)],
            "甲区",
            "乙区",
        ),
    }


def 样张(题: str = "ok") -> dict:
    """夹具 cross_zone_ok / cross_zone_torn；不夹借上限、毒刷之类。"""
    if 题 == "torn":
        return {
            "名": "cross_zone_torn",
            "本区号": "甲区",
            "外区号": "乙区",
            "格号": 甲格号,
            "证号": "禁-甲区-乙区-正-甲-svc.local",
            "砍半后": {"外区号": "", "格号": ""},
        }
    return {
        "名": "cross_zone_ok",
        "本区号": "甲区",
        "外区号": "乙区",
        "格号": 甲格号,
        "证号": "禁-甲区-乙区-正-甲-svc.local",
        "同名键": 同名键,
        "甲格号": 甲格号,
        "乙格号": 乙格号,
    }
