# TraceLens demo — 120 s, eight frames（与 `demo/make_video.py` 一一对应）

成片：`demo/tracelens-demo.mp4`（120 s，1600×900，H.264，8 帧，**无音轨**，由 `python demo/make_video.py` 从本轮真实产物重建）。
每一帧的数字都从 `docs/*.json` 或本轮日志读出；帧标题和说明文字是写在 `make_video.py` 里的固定文案。重建会先清空 `build/video-frames/`，不会残留旧帧。
口播稿只是稿子，成片里没有声音。要配音，需要本人录制后再合成（见根目录 `OWNER-TODO.md`）。`demo/voiceover.srt` 与下表逐秒对齐，可直接作为 YouTube 字幕上传，也可对着它念。

| 帧 | 时间 | 画面来源 | 屏幕上必须可读 |
|---|---|---|---|
| 1 | 0:00–0:10 | `convergence-verdict.json` Q10 pillow + `graph-convergence.json` CITES 边 + `real-cases/real-user/*/source.json` 的 `declaration_where` | 五个来源（4 个模型输出 + 1 个 Stack Overflow 提问）、四个版本、五行 `stale at merge` |
| 2 | 0:10–0:25 | Q10 `fixed` / `published` / `versions` | `GHSA-22hg-r758-rrw9`、四个版本框、`the fix 13.0.0` |
| 3 | 0:25–0:45 | Q10 / Q9 计数 | `22 answers`、`17 clusters`、`8 advisories`、`only 2 of 8 … more than one model` |
| 4 | 0:45–1:05 | Q10 全表 | 8 行 fact / pin / advisory / models / answers |
| 5 | 1:05–1:20 | `public-catches/catch-001-minimax-flask-230/scan-verdict.json` | `declarations_found: 1`、`Q8_drifts: 1`、`BLOCK_MERGE_TEXT`、`GHSA-4grg-w6v8-c28g` |
| 6 | 1:20–1:35 | `docs/scan-explain.json`（8 条真实模型回执） | `calls: 8`、`request_sha256`、`model_attempted_override: false`、`verdict BLOCK_MERGE_TEXT` |
| 7 | 1:35–1:50 | `docs/agent-loop.json`（5 轮 / 15 spans 实录） | `rounds: 5`、`spans: 15`、`model proposed: 13.0.0  gate: accepted`、`gate_decides: true`、`model_can_override: false`、三个工具名 |
| 8 | 1:50–2:00 | 本轮 `logs/award-verify-*.log` + 两个脚本 | `tests: 259 passed`、`per-answer cuts: 8  shared-collector cuts: 1`、`22 answers -> 17 rows -> 8 advisories` |

## 口播（英文逐字，中文对照）

**帧 1** — "Five sources, four versions, one advisory. Four model outputs and one Stack Overflow install log name 9.5.0, 10.0.0, 10.0.1 and 11.2.1 — all below the fix, and none of them wrong when it was written."
／pillow 的五条真实文本：四个模型输出，加一个 Stack Overflow 提问里的安装日志。四种版本，全都低于修复版本；写下时都还没错，公告当时不存在。

**帧 2** — "All four sit inside the same affected range. The fix is 13.0.0, published 2026-10-21. Four opinions, one range."
／四种说法全落在同一条受影响区间里，修复版本 13.0.0。四种意见，一条区间。

**帧 3** — "Twenty-two answers, seventeen clusters, eight advisories. Only two of the eight were cited by more than one model. The agreement is not in the version strings."
／22 条答案、17 个簇、8 条公告；8 条里只有 2 条被一个以上模型提到。意见一致不在版本字符串上。

**帧 4** — "So here is the sheet: the fact, who said it, the evidence path, the decision. One command generates it from the graph."
／于是有了这张表：事实、谁说、证据路径、决定。一条命令从图里生成。

**帧 5** — "A real public catch: MiniMax wrote flask 2.3.0 into its code. The advisory's range covers 2.3.0. Reproducible offline, in the repo."
／真实公开命中：MiniMax 在代码里写了 flask 2.3.0，公告的受影响区间覆盖 2.3.0。可离线复现，就在仓库里。

**帧 6** — "The model writes the sentence; the graph writes the verdict. Eight explanations, eight receipts, and an offline run that changes nothing."
／模型写句子，图写判决。八条解释、八份回执；断网跑一遍，判决不动。

**帧 7** — "Now the model is in the loop, not on the side. Five rounds, fifteen spans: it reads the claim, the advisory, the gate, then proposes 13.0.0 — and the gate accepts. It cannot write a verdict. Replay rebuilds every prompt hash and refuses to run if one changed."
／现在模型在回路里，不在旁边。五轮、十五个 span：它依次读 claim、读公告、查闸门，然后提 13.0.0，闸门接受。它写不了判决。replay 会重建每条 prompt 的哈希，有一条变了就拒跑。

**帧 8** — "One command rebuilds every number here: 259 tests, eight versus one, and the same sheet."
／一条命令重建这里每个数字：259 个测试、8 比 1、同一张表。

## 提交前一致性检查

- 帧里出现的每个数字都要能在 `docs/convergence-verdict.json`、`docs/scan-verdict.json`、
  `docs/agent-loop.json`、`public-catches/.../scan-verdict.json` 或本轮 `logs/award-verify-*.log` 里找到；改数字必须重跑 `verify`。
- 不出现"投票 / 聚合器"自称：首屏与视频第一帧只讲"四种版本、一条区间"。
- 时长固定 120 s（10+15+20+20+15+15+15+10）；改时长要同步 `demo/voiceover.srt`、`DEVPOST-FIELDS.md` 与 `owner_work.json` 的 Demo video 描述。
