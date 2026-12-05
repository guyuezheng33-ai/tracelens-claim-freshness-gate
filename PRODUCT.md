# PRODUCT — 主题卡（冻结 2026-12-05）

主题：**One fact, ten sources** —— 把九个模型加一条人工问答收敛成你手里的事实
主角：同时用多个模型干活、要在评审会上拍板的人
一句话价值：9 个模型 + 1 条人工 Stack Overflow 问答的 22 条答案里其实只有 8 个事实；图告诉你哪几条是同一件事、哪条能进你的结论
物件：一张仲裁表（事实 / 各模型说法 / 证据链 / 建议采信 / 该 pin 的版本），一页纸
5 分钟能演的动作：跑一次 `python -m tracelens.convergence` → 17 簇收敛到 8 条公告 → 点开 flask 那一簇：7 条答案、4 个模型、7 个版本、同一个 GHSA，一次给出 3.1.1
审计位置：第 3 屏——证据路径与 advisory URL（附时间戳），约 120 字，不占首屏
分母：真实 22 答案 / 10 个来源（9 模型 + 1 human:stackoverflow）/ 8 条公告 / 17 簇；人工核对成本 22 × 6 分钟 ≈ 2.2 小时为 **synth**（未实测）
rubric 落点：Creativity 10 = 用图归并"同一事实"，指出多数投票会把 5 个同错算成共识；Relate 30 = 主线就是 Q9 fan-in / Q10 fan-out 的 Cypher 遍历，评委可复跑；Functionality 25 = store + 判定 + 导出已端到端；Usefulness 20 = 多模型并用是常态，数据是真 StackOverflow 答案 + 真 PinTrace 输出；Docs 15 = 一条命令 + 零安装 Pages

## 三条硬检

- a) 陌生人 20 秒能说出"它替谁做了什么决定" —— **过**（2026-12-05，盲读复述测试：每轮 8 位读者、4 走 qwen-plus / 4 走 deepseek-chat，只看首屏 737 字。**卡 a) 口径 56/56**，门槛 6/8。附加口径：机制读对 33/40 = 82.5%、"误读成投票/聚合器" 4/40 = 10%（上一版首屏是 10/16 = 62.5% 与 6/16 = 37.5%）。方法、两种口径、逐轮明细：`trace-lens/docs/restatement-test.md`）
- b) 结局是物件 —— 过（仲裁表可截图、可粘贴）
- c) 30% 那一维成立 —— 过（主线是一次 Cypher 走图，命令与 Pages 都可复跑）

## 冻结来源

`trace-lens/docs/convergence-verdict.json`（verdict=PASS）：Q9 17 簇 / Q10 8 条公告 / 22 答案 / 10 模型；
最大爆炸半径 flask GHSA-4grg-w6v8-c28g 7 答案 4 模型 7 版本，pillow GHSA-22hg-r758-rrw9 5 答案 5 模型。
