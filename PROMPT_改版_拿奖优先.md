# 改版总指令 · Relate by Neo4j Hackathon（拿奖优先）

> 整份粘贴给执行改版的 Agent。与 README / PRODUCT.md 冲突时以本文件为准，并同步改那两份。

## 0. 目标与权重

唯一目标：按 Neo4j Relate Hackathon 评分拿高分——**Creativity 10 / Relate 30 / Functionality 25 / Usefulness 20 / Docs 15**。

产品不改：**TraceLens —— 十个模型的 22 条答案，收敛成 8 条事实，出一张能签字的仲裁表。**
这轮只做"把已有的硬证据摆到评委看得见的地方"，**不新增功能、不改任何数字**。

## 1. 首屏第一句（所有材料统一）

> **五个模型给出四种版本，全错；四种说法落在同一条受影响区间里。**
> 把答案排一排，你得到四种意见；把图走一遍，你得到一个刚过期的事实。

不要用"十个模型的答案收敛成一张表"开头——那句话会被读成聚合器。

## 2. 六条硬约束

1. **不改任何数字**：219 tests、precision 1.0 / recall 0.8749 / FPR 0.0、11,023 节点 / 50,952 边、
   111 条 4–6 跳路径、40 事实 / 2 轮不动点、93,295 行评测。改一个字就要重跑并更新 `eval-verdict.json`。
2. **不新增功能**。缺的不是能力，是可读性。
3. **不弱化 Relate 部分**。Relate 30 是最大权重，任何"这段太长可以删"的建议一律不采纳。
4. **不隐藏弱项**：`restatement-test.md` 里 10% 误读比例保留，但必须同时写明修复动作与复测结果。
5. **提交包只含**：README、SUBMISSION.md、DEVPOST-FIELDS.md、`trace-lens/docs/` 里的仲裁表与三张 SVG、
   `public-catches/` 一个可离线复现的公开命中、demo 视频链接。
   `soldieros/`、`.forge_lock/`、`TraceLens*.docx`、`*_backup_*`、`relate-*.zip` 一律不进。
6. **零依赖兜底**：评委 clone 后若装不上 `relate`（Neo4j 官方包）导致跑不起来，直接判死。
   必须提供一条"不装依赖也能看到结论"的路径（见 3.4）。

## 3. 五个必做动作（按 rubric 权重排序）

### 3.1 视频（唯一阻塞项，先做）

`DEVPOST-FIELDS.md` 明写：只剩视频要本人上传。**这是提交的硬门槛，不是加分项。**
90 秒脚本，按这个顺序，别改：

| 秒 | 画面 | 话 |
|---|---|---|
| 0–10 | 五个模型四行版本 | 五个模型，四种版本，全错 |
| 10–25 | 同一受影响区间高亮 | 四种说法落在同一条区间里 |
| 25–45 | `convergence.svg` 走图 | 22 条答案 → 17 簇 → 8 条公告 |
| 45–65 | 仲裁表 | 事实 / 谁说 / 证据路径 / 决定 |
| 65–80 | `public-catches/` 命中 | 真实公开命中，可离线复现 |
| 80–90 | 一条命令 | 219 tests，一个命令重跑全部数字 |

结尾不要讲愿景，停在"这张表今天就能签"。

### 3.2 Relate 30：把"非图不可"写成一行可执行的反例

现在这个论证在正文第 4 段，位置太深。做法：在 `SUBMISSION.md` 与 README 的 Relate 小节开头加一句判断句，后接代码级反例：

> 逐条布尔判断只能给出"这 8 条各自该拦"；图给出"砍一处采集层，8 条同时拦"。
> R5 求最小覆盖集：8 条独立复核链需要 8 次切割，共享采集层只需 1 次。

附一个可跑的两行对照（同一份 `scan.rl`，一次按 answer 逐条判、一次跑 R5/R6），输出必须是 8 vs 1。
**这是 Relate 维最容易拿分的一处，评委能自己复跑。**

### 3.3 Creativity 10：砍掉一处"工程炫技"，换一处"判断"

评委只记得住一个判断。候选保留：**"跨模型的共识不在版本字符串上，在 advisory 上。"**
其余（fixpoint、最小覆盖、hop 级时钟）全部降级为支撑证据，不进首屏。
同时删掉首屏里所有"我们做了 X 个查询"的计数式表述。

### 3.4 Functionality 25：补一条无依赖路径

现在 `pip install -e ".[dev]"` 依赖 `relate`。加一个 `scripts/replay.py`：

- 只读已提交的 `docs/*.json`（`convergence-verdict.json`、`scan-verdict.json`、`provenance-verdict.json`），
- 不 import `relate`，只用标准库，
- 一条命令重放出仲裁表，并打印每个数字的来源文件名。

README 三步入手里加第 0 步："**没有 Python 环境**：`python scripts/replay.py` 直接看结论；
装了依赖再跑完整图查询。"

### 3.5 Docs 15：把 20 秒盲读结果写进 README 第一屏下方

`PRODUCT.md` 已有 56/56 的盲读复述结果，但藏在内部文件里。搬到 README 第 8 行附近，一句话：

> 56 位陌生读者只看首屏 737 字：56/56 能说出"它替谁做了什么决定"；机制读对 82.5%，
> 误读成投票/聚合器 10%（上一版 37.5%）——修复动作与逐轮明细见 `docs/restatement-test.md`。

评委会把这句读成"作者知道自己的产品会被误读，并且测过"。

## 4. 三处口径修正（原文替换）

| 现在 | 改成 |
|---|---|
| 十个模型的答案收敛成一张表 | 五个模型四种版本全错，图给出同一个刚过期的事实 |
| 这是一个审计 / 校验工具 | 这是一张能签字的仲裁表（审计只在第 3 屏出现） |
| 我们做了 Q6–Q11 | 一次走图，从"他说了什么"走到"它什么时候变成真的" |

## 5. 文件级改动

| 文件 | 动作 |
|---|---|
| `README.md` | 首屏换第 1 节那句；加 3.5 的盲读结果；三步入手加"无依赖第 0 步" |
| `SUBMISSION.md` | Relate 小节前置 3.2 的判断句与 8 vs 1 反例；删计数式表述 |
| `DEVPOST-FIELDS.md` | 同步口径；补齐视频链接占位 |
| `PRODUCT.md` | 主题卡保留，但"审计位置"改写为"第 3 屏：证据路径与 advisory URL" |
| `docs/arbitration-sheet.md` | 不动（这是物件，越朴素越好） |
| `trace-lens/docs/restatement-test.md` | 补一段"本轮修复后复测"的结论句 |
| `scripts/replay.py` | 新增，标准库实现，见 3.4 |
| `scripts/relate-vs-boolean.py` | 新增，输出 8 vs 1，见 3.2 |
| `owner_work.json` | 视频上传后更新链接与状态 |

## 6. 验收门（全过才算完成）

- [ ] 视频已上传公开站，链接进 `DEVPOST-FIELDS.md`、`SUBMISSION.md`、`owner_work.json` 三处。
- [ ] `python scripts/replay.py` 在**未装任何第三方包**的环境里能跑出仲裁表与数字来源。
- [ ] `python scripts/relate-vs-boolean.py` 输出 `per-answer cuts: 8` / `shared-collector cuts: 1`。
- [ ] `pytest tests -q` 仍为 219 passed；`tracelens.eval` 重跑仍是 1.0 / 0.8749 / 0.0。
- [ ] README 前 200 字内出现"五个模型四种版本全错"，且不出现"聚合""投票"作为自称。
- [ ] 提交包不含 `soldieros/`、`.forge_lock/`、`*_backup_*`、`*.docx`、`relate-*.zip`。

## 7. 不许做

- 不许为了简洁删掉 111 条路径、fixpoint 40 事实、93,295 行评测中的任何一个——那是 Relate 与 Functionality 的分。
- 不许把 recall 0.8749 写成 0.87 或"约 87%"；2,571 条漏报的归因必须跟着这个数字走。
- 不许新增"我们也支持其他领域"的表述：现在只有依赖版本这一个被测量过的实例，扩领域会掉 Usefulness 的可信度。
- 不许改 `eval-verdict.json` 或任何已提交的 JSON 数字。
- 不许在提交材料里出现"商业价值""市场规模"。这个赛道不评这个。