#!/usr/bin/env python3
"""跨区改写对撞：甲乙两区入口真双线程各改一格。

两区入口同一窗口对撞时，失败必须闭：外区那条红、不改写、不发半截证；
本区那条绿。坏了一律非零退出。

用法（在 backend/ 下）：
    python scripts/跨区改写对撞.py [--轮 20] [--库 临时库]
默认用临时库，不碰开发库。
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import threading
from pathlib import Path

backend = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend))
def 跑(轮: int, 库目录: str) -> list[str]:
    os.environ["数据目录"] = 库目录
    from app.db import 连接
    from app.modules import 析钉栈, 跨区串格禁 as K

    c = 连接()
    析钉栈.初始化(c)
    析钉栈.清场归零(c)
    c.close()

    失败: list[str] = []
    锁 = threading.Lock()

    def 记(条: str) -> None:
        with 锁:
            失败.append(条)

    def 入口(区号: str, 本格: str, 他格: str, 轮号: int) -> None:
        # 每次各拿一条独立连接；SQLite 忙时等锁，超时即算失败闭。
        c = 连接()
        try:
            try:
                K.改格(c, 区号, 本格, f"{区号}-{轮号}")
            except ValueError as e:
                记(f"{区号} 本区改写被拒: {e}")
            try:
                K.改格(c, 区号, 他格, f"{区号}-串{轮号}")
                记(f"{区号} 外区改写没红")
            except ValueError as e:
                if str(e) != K.错码:
                    记(f"{区号} 外区错码不对: {e}")
        finally:
            c.close()

    for 轮号 in range(轮):
        a = threading.Thread(target=入口, args=("甲区", K.甲格号, K.乙格号, 轮号))
        b = threading.Thread(target=入口, args=("乙区", K.乙格号, K.甲格号, 轮号))
        a.start()
        b.start()
        a.join(10)
        b.join(10)
        if a.is_alive() or b.is_alive():
            记(f"第{轮号}轮 线程未按期收尾")

    c = 连接()
    try:
        # 两区各自只改自己的格：两格都仍活，且归属没串。
        for 区号, 格号 in (("甲区", K.甲格号), ("乙区", K.乙格号)):
            行 = c.execute(
                "SELECT 区号,态 FROM 正缓存格 WHERE 格号=?", (格号,)
            ).fetchone()
            if not 行 or 行["态"] != "活":
                记(f"{区号} 本格没活")
            elif 行["区号"] != 区号:
                记(f"{区号} 本格被串给 {行['区号']}")
        # 禁证只能整张，不许半截。
        for z in K.禁证表(c):
            if not (z["本区号"] and z["外区号"] and z["格号"] and z["证号"]):
                记(f"半截禁证漏出: {z['证号']}")
        落点 = K.禁证落点校验(c)
        if not 落点["齐"]:
            记(f"禁证落点不齐: {落点['问题']}")
        核对 = K.核对(c)
        if 核对["核对位"] != "通过":
            记(f"核对位未齐: {核对}")
    finally:
        c.close()
    return 失败


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--轮", dest="轮", type=int, default=20)
    ap.add_argument("--库", dest="库", default="")
    a = ap.parse_args()
    库目录 = a.库 or tempfile.mkdtemp(prefix="dnspin-对撞-")
    失败 = 跑(a.轮, 库目录)
    串格 = 0
    try:
        from app.db import 连接
        from app.modules import 跨区串格禁 as K

        c = 连接()
        串格 = K.串格水位(c)
        c.close()
    except Exception:
        pass
    print(f"库={库目录} 轮={a.轮} 失败条数={len(失败)} 串格水位={串格}")
    for 条 in 失败:
        print("  ✗", 条)
    return 0 if not 失败 else 1


if __name__ == "__main__":
    raise SystemExit(main())
