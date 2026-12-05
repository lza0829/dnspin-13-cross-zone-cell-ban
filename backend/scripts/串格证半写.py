#!/usr/bin/env python3
"""串格证半写：故意把一张禁证写一半，再验必须回空，并清残。

工程袋与旁路袋分开放：本脚本只碰本区目录/禁证/格侧，不碰旁路状态。

用法（在 backend/ 下）：
    python scripts/串格证半写.py [--落点 区目录|格侧] [--库 临时库]
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

backend = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--落点", dest="落点", default="区目录", choices=["区目录", "格侧"])
    ap.add_argument("--库", dest="库", default="")
    a = ap.parse_args()
    os.environ["数据目录"] = a.库 or tempfile.mkdtemp(prefix="dnspin-半写-")

    from app.db import 连接
    from app.modules import 析钉栈, 跨区串格禁 as K

    c = 连接()
    析钉栈.初始化(c)
    析钉栈.清场归零(c)

    证 = K.发禁证(c, "乙区", "甲区", K.乙格号, 落点=a.落点)
    print(f"整证: 证号={证['证号']} 落点={证['落点']} 有效={证['有效']}")

    # 半写：抹掉外区号与格号。
    c.execute("UPDATE 禁证 SET 外区号='', 格号='' WHERE 证号=?", (证["证号"],))
    c.commit()
    半 = K.验禁证(c, 证["证号"])
    print(f"半写后: 态={半['态']} 有效={半['有效']}")
    if 半["有效"]:
        print("✗ 半截禁证冒充完整证")
        c.close()
        return 1

    # 半写后禁假已改：半截证还贴格侧就算假已改。
    try:
        K.半写后禁假已改(c)
        print("半写后禁假已改: 干净")
    except ValueError as e:
        print(f"半写后禁假已改: 已识破（{e}）")

    残 = K.清残(c)
    print(f"清残: {残['清残']} 张；余证={len(K.禁证表(c))} 张")
    落点 = K.禁证落点校验(c)
    余 = K.禁证表(c)
    print(f"落点校验: 齐={落点['齐']} 禁证数={落点['禁证数']}")
    c.close()
    ok = 残["清残"] == 1 and 落点["齐"] and not 余
    print("✓ 半写清残通过" if ok else "✗ 半写清残未通过")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
