# PRODUCT — 主题卡（冻结 2026-12-05，口径校准 2026-12-05）

主题：**Five sources, four versions, one advisory**（五条来源、四个版本、一条公告）—— 把九个模型的答案和五条 Stack Overflow 帖子收敛成你手里的一条事实

（旧称 `One fact, ten sources` 于 2026-12-05 作废：那批答案的来源是 5 条/条公告，不是 10 条。）

主角：同时用多个模型干活、要在评审会上拍板的人

一句话价值：9 个模型 + 5 条 Stack Overflow 帖子的 22 个答案节点（18 条不同上游记录）里其实只有 8 个事实；图告诉你哪几条是同一件事、哪条能进你的结论。事实落在**公告**上，不在版本号上——四个模型给出三个版本，仍然全部落在同一条受影响区间里。

物件：一张仲裁表（事实 / 各来源说法 / 证据链 / 建议采信 / 该 pin 的版本），一页纸

5 分钟能演的动作：跑一次 `python -m tracelens.convergence` → 17 簇收敛到 8 条公告 → 点开 flask 那一簇：7 条答案、4 个模型、7 个版本、同一个 `GHSA-4grg-w6v8-c28g`，一次给出 `3.1.1`

审计位置：第 3 屏——证据路径与 advisory URL（附时间戳），约 120 字，不占首屏

分母：22 个答案节点 / 10 个来源（9 个模型 + 5 条 Stack Overflow 帖子）/ 8 条公告 / 17 个 (package, version) 行。22 条里有 4 条与批量 demo 记录重复，不同上游记录 18 条。人工核对成本 22 × 6 分钟 ≈ 2.2 小时为 **synth**（未实测）。

评分口径（2026-12-09 按官方 Rules §5 复核更正）：官方 Devpost Rules（https://relate.devpost.com/rules ，2026-11-24 更新 §5）为**五维加权 100 分**——Relate & connected context 30 / Functionality & completeness 25 / Usefulness 20 / Documentation & reproducibility 15 / Creativity 10，**无独立 AI-agentic 维度**（AI 内容并入 Functionality、Creativity、Connected context）。11-11 开赛博客的"六维等权"是旧公告表述，已被 Devpost 正式规则取代；此前"10/30/25/20/15 是内部作废自算口径"的记录有误——该权重正是现行官方权重，本卡据此更正。

## 三条硬检

- a) 陌生人 20 秒能说出"它替谁做了什么决定" —— **暂判过，证据是 LLM persona 盲读，不是真人**。做法：每轮 8 份，`qwen-plus` 与 `deepseek-chat` 各扮演 4 种 persona，只看首屏 737 字，关键词匹配评分，脚本不在本仓库。旧首屏 56 份回答 56/56 说得出决定，机制读对 33/40 = 82.5%，计票误读 4/40 = 10%；现首屏复测 32 份，32/32 说得出决定、29/32 读对机制（90.6%）、0/32 计票误读。**真人盲读尚未做**，此项不作对外声明。
- b) 结局是物件 —— 过（仲裁表可截图、可粘贴）
- c) 图这一维成立 —— 过（主线是一次 Cypher 走图，命令与 Pages 都可复跑）；但 Q6/Q7/Q11 的 Span 层级与"公告前 365 天"是构造场景，真实文档时间轴未接入，见 `CONTRACT.md §5` 第一条
- d) AI 在主线且无越权 —— 过：`scan --explain` 对每条被拦声明调一次真实模型写解释并留回执（8/8，`docs/scan-explain.json`），判决先算、模型改不了；默认 `scan` 零模型调用，断网只降级不改判（`tests/test_scan_explain.py`）

## 冻结来源

`trace-lens/docs/convergence-verdict.json`（verdict=PASS）：Q9 17 簇 / Q10 8 条公告 / 22 个答案节点 / 10 个来源（9 模型 + 5 条 SO 帖子）；
最大爆炸半径 flask `GHSA-4grg-w6v8-c28g` 7 答案 4 模型 7 版本；pillow `GHSA-22hg-r758-rrw9` 5 条文本：4 个模型给出 `9.5.0` / `10.0.0` / `10.0.1`，第 4 个版本 `11.2.1` 来自提问者贴出的安装日志（不是推荐，也不构成"第五条建议"）。
