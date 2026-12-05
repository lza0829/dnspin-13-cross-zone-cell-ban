# 析钉 Dnspin

查询入池 → 正/负缓存 → TTL 扫废 → 权威刷新回填 → 命中对拍。

- 前端 http://127.0.0.1:7900
- 接口 http://127.0.0.1:12900

## 区隔离（跨区串格禁）

只治串写事故里的区路由串格：外区入口碰本区声明格必须红；禁证要带
本区号、外区号、格号、证号；落点只留一处（区目录或格侧）。

- `fixtures/cross_zone_ok.json` / `fixtures/cross_zone_torn.json`：甲乙同名键不同格号；整证 / 砍半证。
- `backend/tests/test_跨区改写红.py`、`test_本区改写绿.py`、`test_串格证砍半回空.py`、`test_邻区票禁串.py` 等按区拆测。
- `backend/scripts/跨区改写对撞.py`：甲乙两区入口真双线程对撞，失败闭。
- `backend/scripts/串格证半写.py`：故意半写禁证，验回空并清残。

单测（在 `backend/` 下）：`python -m pytest tests -q`
