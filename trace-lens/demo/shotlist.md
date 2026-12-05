# TraceLens demo — 90 s, six frames（与 `demo/make_video.py` 一一对应）

成片：`demo/tracelens-demo.mp4`（90 s，1600×900，H.264，6 帧，由 `python demo/make_video.py` 从本轮真实产物重建）。
每一帧的数字都从 `docs/*.json` 或本轮日志读出，没有一句是手写的；重建会先清空 `build/video-frames/`，不会残留旧帧。

| 帧 | 时间 | 画面来源 | 屏幕上必须可读 |
|---|---|---|---|
| 1 | 0:00–0:10 | `convergence-verdict.json` Q10 pillow + `graph-convergence.json` CITES 边 | 五个答案来源（4 模型 + 1 人工）、四个版本、五行 `stale` |
| 2 | 0:10–0:25 | Q10 `fixed` / `published` / `versions` | `GHSA-22hg-r758-rrw9`、四个版本框、`the fix 13.0.0` |
| 3 | 0:25–0:45 | Q10 / Q9 计数 | `22 answers`、`17 clusters`、`8 advisories`、`only 2 of 8 … more than one model` |
| 4 | 0:45–1:05 | Q10 全表 | 8 行 fact / pin / advisory / models / answers |
| 5 | 1:05–1:20 | `public-catches/catch-001-minimax-flask-230/scan-verdict.json` | `declarations_found: 1`、`Q8_drifts: 1`、`BLOCK_MERGE_TEXT`、`GHSA-4grg-w6v8-c28g` |
| 6 | 1:20–1:30 | 本轮 `logs/award-verify-*.log` + 两个新脚本 | `223 passed`、`per-answer cuts: 8  shared-collector cuts: 1`、`22 answers -> 17 rows -> 8 advisories` |

## 口播（英文逐字，中文对照）

**帧 1** — "Five answers about pillow — four models and one human. Four different versions: 9.5.0, 10.0.0, 10.0.1, 11.2.1. Every one of them wrong."
／同一个 pillow 依赖，四个模型加一条人工回答：给出四种版本，每一种都错。

**帧 2** — "All four sit inside the same affected range. The fix is 13.0.0, published 2026-10-21. Four opinions, one range."
／四种说法全落在同一条受影响区间里，修复版本 13.0.0。四种意见，一条区间。

**帧 3** — "Twenty-two answers, seventeen clusters, eight advisories. Only two of the eight were cited by more than one model — the agreement is not in the version strings."
／22 条答案、17 个簇、8 条公告；8 条里只有 2 条被一个以上模型提到——意见一致不在版本字符串上。

**帧 4** — "So here is the sheet: the fact, who said it, the evidence path, the decision. One command generates it from the graph."
／于是有了这张表：事实、谁说、证据路径、决定。一条命令从图里生成。

**帧 5** — "A real public catch: MiniMax said flask 2.3.0 was fine. The advisory says otherwise. Reproducible offline, in the repo."
／真实公开命中：MiniMax 说 flask 2.3.0 没问题，公告说不是。可离线复现，就在仓库里。

**帧 6** — "One command rebuilds every number here: 223 tests, eight versus one, and the same sheet. The sheet is ready to sign today."
／一条命令重建这里每个数字：219 个测试、8 比 1、同一张表。这张表今天就能签。

## 提交前一致性检查

- 帧里出现的每个数字都要能在 `docs/convergence-verdict.json`、`docs/scan-verdict.json`、
  `public-catches/.../scan-verdict.json` 或本轮 `logs/award-verify-*.log` 里找到；改数字必须重跑 `verify`。
- 不出现"投票 / 聚合器"自称：首屏与视频第一帧只讲"四种版本、一条区间"。
- 时长固定 90 s（10+15+20+20+15+10）；改时长要同步 `DEVPOST-FIELDS.md` 的 Demo video 描述。
