# TraceLens — 五条来源，四个版本，一条公告

> English 版：[`README.md`](README.md)。本页是中文版，数字与英文版同一次验证生成；若两页有出入，以英文版为准。

> **替谁：** 手里有好几个模型的依赖建议、要拍板用哪个版本的人。**做什么决定：** 哪些建议说的是同一条漏洞事实、这条事实今天还成不成立、该 pin 到哪个版本。结果是一页表：事实 / 谁说 / 证据路径 / 该 pin 的版本。

**六十秒，三个链接。** [在浏览器里走 11k 节点的 OSV 图](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/) · [看 bot 拦下一个真实 PR](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1) · [看 1分43秒有声演示（v6.2）](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/tracelens-demo-v6.mp4)。下面每一个数字都能用仓库里的数据离线复跑。

### 评委六十秒走法

| 时间 | 打开什么 | 看到什么 |
|---|---|---|
| 0–10 秒 | [在线图浏览器](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/) | 11k 节点 OSV 图 + 19 / 162 / 269 节点三张审计 store；点任意节点看存下的属性和边 |
| 10–25 秒 | [真实 PR #1](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1) | bot 拦截一条过期声明：公告、别名链、该钉的版本 |
| 25–45 秒 | [1分43秒有声演示（v6.2）](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/tracelens-demo-v6.mp4) | 旁白讲解 + 烧录字幕；屏幕上每个数字都是渲染时从已提交判定文件读出，没有手写 |
| 45–60 秒 | 下面的指标表 | 259 测试、28 项证据检查、93,295 行评测、带哈希回执的模型调用、一条 OTLP agent trace |

**四个模型加一条 Stack Overflow 帖子，说出同一个包的四个版本；一条公告把它们全盖住了。** 给出 `9.5.0` / `10.0.1` / `10.0.0` 的四条模型输出来自随 arXiv 2605.06279（2026 年 5 月）发布的 PinTrace 快照，两个模型撞在同一个版本上；一个 Stack Overflow 提问者贴出的安装日志里是 `11.2.1`。pillow 那条公告在 2026-10-21 公开，晚于这个快照。**这四条写下时都还没错——公告当时不存在。** 等这些文本走到合并那一步，四种版本全都落在受影响区间里，修复线是 `13.0.0`。把答案排成一排，你得到四种意见；把图走一遍，你得到一条在传递途中过期的事实。

![TraceLens 图浏览器：19 节点、19 关系、导出自检 PASS](trace-lens/docs/assets/devpost-01-graph.png)

九个模型在不同 PinTrace 任务里写下的版本声明，加上 5 个 Stack Overflow 帖子，共 22 条答案，落成 17 行 (package, version)、8 条公告，其中只有 2 条公告被一个以上的模型提到。按版本字符串挑，什么也定不了。（22 条里有 4 条是同一条上游记录，在批量 demo 和单独案例里各算了一次，不同上游记录是 18 条；见仲裁表的 Counting notes。）TraceLens 沿 Relate 图判定哪些答案在说同一件事、这件事今天还成不成立、该 pin 到哪个版本，最后给你一页能签字的表。表在 [`trace-lens/docs/arbitration-sheet.md`](trace-lens/docs/arbitration-sheet.md)，由下面的命令从图里重建。

首屏复述测试：受试者是**两个语言模型扮演的八个 persona**（`qwen-plus`、`deepseek-chat`），**不是真人**，按关键词匹配打分，测试台不在本仓。当前首屏 32/32 说对了"替谁、做什么决定"，29/32 读对了机制，0/32 把它当投票聚合器；改前的旧文案以否定句开头，招来 37.5% 的"投票聚合器"误读。方法与逐组明细：[`trace-lens/docs/restatement-test.md`](trace-lens/docs/restatement-test.md)。**没有做过真人盲读，也没有声称做过。**

**AI 在哪，谁做决定。** 被审的输入本身就是九个真实模型的输出。依赖主线上现在有两处跑真实模型，两处都不让它做决定：

1. **`scan --explain`** 对每条被拦的声明做一次真实模型调用（公共端点；每次调用都留 `endpoint`、模型 id、`request_sha256`、`response_sha256`、`latency_ms`、用量）。判定在调用之前就算完，之后原样拷贝透过：`tests/test_scan_explain.py::test_model_cannot_release_a_rejected_claim` 把"APPROVE: pass the merge"喂回去，判定仍是 `BLOCK_MERGE_TEXT`，并记下 `model_attempted_override: true`。默认的 `scan` 一次模型都不调（有测试盯着）；断网时 `--explain` 打一行 WARNING、判定不变；8 条真实回执提交在 `trace-lens/docs/scan-explain.json`，`--explain-resume` 在公共端点限流时复用它们。
2. **修正回路**（`python -m tracelens.fixloop`）把只读 MCP 工具交给模型，只让它做一件事：提一个版本。录下来的那一轮里，模型依次调用 `tracelens_scan_claim` → `tracelens_advisory` → `tracelens_gate_check`，然后提出 `13.0.0`；闸门复核后接受。一直提漏洞版本的模型只会拿到 `BLOCK_MERGE_TEXT`，拿不到合并（`tests/test_fixloop.py::test_model_proposal_cannot_release_a_rejected_claim`）。每一步都是一个带真实纳秒时间戳的 OpenTelemetry span，导出为标准 OTLP/JSON：**15 个 span、一条 trace、5 轮**——`trace-lens/docs/agent-loop.otlp.json`，人能读的转录在 `trace-lens/docs/agent-loop.md`，逐轮模型回执在 `trace-lens/docs/agent-loop-receipts.json`。离线 `--mode replay` 会重建每条 prompt，prompt 哈希与录制不符就拒绝运行，所以 `verify` 证明了它演示的回路就是跑过的回路。

运行时 guardrail 守同一条边界（`tests/test_guardrail.py::test_adversarial_model_cannot_release_rejected_claim`）。agent 可以经只读 MCP server 查同一张图，写操作被拒。

两个时钟，一道闸门。2014 年那条 `PYSEC-2014-14` 案例里，公告早于答案 **4,421.06 天**，属于**生下来就过期（born stale）**；pillow 这条是**在途过期**：答案写下时是对的，合并前公告落地。两种情况由同一次遍历抓住，而真正拍板的判定是合并时刻：图沿 `span → 检索到的来源 → 引用的版本 → 公告 → 别名` 逐跳走，走到事实真正改变的那一刻。

| 指标 | 本次运行重新生成的值（不是记忆里的数） |
|---|---|
| 回归测试 | 公开新克隆上 **259 passed**；CI 三 OS 矩阵 |
| 主线上的 AI | 8/8 条被拦声明都有真实模型解释 + 回执（`docs/scan-explain.json`）；模型要求放行时判定不动（`model_attempted_override`）；一条真实 agent 回路（5 轮、15 个 OTLP span）走到 `13.0.0` 并被闸门接受；默认零调用 |
| 真实 OSV 公告 | 批量 8 条，另有整图 873 条漏洞（11,023 节点 / 50,952 边） |
| 一次遍历 | 从"它说了什么"到"事实何时成立"：111 条不定长溯源路径（4–6 跳），规则不动点 40 事实 / 2 轮 |
| 真实输入 | 8 条捕获的批量声明 + 9 条真实模型输出 + 5 条 Stack Overflow 提问，全部 `BLOCK_MERGE_TEXT` |
| 大规模测量 | 93,295 行 PinTrace：在上游标签点名 CVE 的行上，真实 OSV 区间与之一致率 **87.49%**（recall 0.8749）。precision 1.0 / FPR 0.0 **没有独立测过**：评测只检查上游标签点名的公告，未标注的行无法被判为阳性（`eval-verdict.json` → `decision_scope`）。不依赖标签的逐包交叉核对见 `package_scope_check` |
| 覆盖面 | 完整 OSV PyPI passport：**27,162 条公告 / 13,934 个包**，任何 PyPI 版本声明都能离线判 |
| 在线图 | [浏览器里走 11k 节点 OSV 图](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/)（零安装）；离线版双击 `trace-lens/docs/graph-explorer.html` |

三轮可审的迭代：0.7647（缺失版本被当成 0 版，3,228 个幻影命中）→ 0.6080（修规则、找回 7 个 CVE 别名）→ **0.8749**（补上真实 `resolved_version`，5,483 个假阴性变真阳性）；三轮 precision 都是 1.0、FPR 0.0，原因同一个，是结构性的。分桶样本见 `trace-lens/docs/eval-fn-samples.md`，逐轮记录见 `trace-lens/docs/eval-history.json`。

## 三步快速开始（克隆 → 跑 → 看图）

一次性的 `pip install` 之后，除 V6 那次模型调用外全部离线；V6 断网只降级为一行 WARNING。

**没有 Python 环境？** `python scripts/replay.py` 只用标准库，打印已提交的 `trace-lens/docs/*.json` 里的结论，并标出每个数字来自哪个文件；不需要装 `relate`。

```bash
git clone https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate.git
cd tracelens-claim-freshness-gate/trace-lens
python -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"   # POSIX: python3 -m venv .venv && .venv/bin/python -m pip install -e ".[dev]"
.venv/Scripts/python -m pytest tests -q        # 259 passed
.venv/Scripts/python -m tracelens.scan --text real-traces/scan/pr-answer.txt --lockfile real-traces/scan/requirements.lock --passport real-traces/scan/osv-batch-passport.json --store scan-preview.rl --out scan-preview-verdict.json --explain   # 可选：模型写解释，需要联网；不加 --explain 则零模型调用。只写预览副本：已提交的 scan.rl / docs/scan-verdict.json 不受影响（默认值会覆盖它们）。
start docs/graph-explorer.html                 # POSIX: xdg-open docs/graph-explorer.html
```

> 跑测试会向已跟踪的 `trace-lens/logs/tracelens.log` 追加行，跑完 `git status` 显示该文件被修改属预期，不是回归。Windows PowerShell 5.1 不支持 `&&`：把建 venv 与 pip 两条命令分行执行，或改用 Git Bash / PowerShell 7。

Windows 一行命令：`.\verify.ps1`（全部检查）+ `.\scripts\graph.ps1`（看图）。不需要服务器、不需要 API key、不需要注册。`verify` 里只有 V6 那一步联网，请公共模型端点写一段解释；断网时该步转成只查图的复核，打一行 `WARNING: model endpoint unreachable`，沿用已提交的模型回执，整条 verify 仍然通过。

> Windows 上如果 `python` 只是 Microsoft Store 的占位符（`python --version` 无输出、退出码 9009），去 python.org 装 3.11+，或用 `py -3 -m venv .venv`。

> 下文所有 `python -m tracelens.*` 都指上面建好的 venv 解释器（`.venv/Scripts/python`，POSIX 为 `.venv/bin/python`）；系统 `python` 没有 `relate` 依赖。

**一条命令重跑大规模测量**（全部 93,295 行，约 2 秒）：`cd trace-lens && .venv/Scripts/python -m tracelens.eval --out docs/eval-verdict.json`。结果写进 `trace-lens/docs/eval-verdict.json`；哪个数字与重算不符，`tests/test_eval.py` 就红。各指标的含义见 `decision_scope`。

![批量 8 包扫描图：8 条声明 → 111 条不定长溯源路径（4–6 跳）→ 8 条 BLOCK_MERGE_TEXT](trace-lens/docs/scan.svg)

*上图是从持久化的 `scan.rl` 里用 Cypher 读回每个节点和边渲染出来的，每次验证都会重建——不是示意图。*

## 用在什么地方

**谁受益。** 任何要给多个模型的输出签字的人：挑 agent 上生产的技术负责人、在一个帖子里核对五个 agent 答案的维护者、手里握着两个模型建议要选一个的学生。答案会活到下一步，而它们互相矛盾。

**具体失效（作者基于真实公告写的场景，`real-traces/provenance/scenario.json`）。** 项目 lockfile 钉的是 `requests==2.3.0`，只读 manifest 的扫描器（`pip-audit`、Dependabot、OSV-Scanner）报**干净**。而 agent 的文本仍在推荐 `2.2.0`——它在 2014 年就进了真实 OSV 的受影响区间。扫描器没有接收这句话的入口；下一个读到 PR 的 agent 有。TraceLens 返回 `BLOCK_MERGE_TEXT`，附公开公告 URL 和应当改 pin 的版本。

**为什么不是又一个 SCA。** SCA 读 manifest、lockfile、SBOM 和构建产物（已核对 Wiz、IBM、Safeguard、Brackets）。TraceLens 不在那里竞争：它审的是**自然语言声明**——在它变成 lockfile 改动**之前**——并且用**事实时钟**（前提何时不再成立）而不是版本区间来判。品类是**声明新鲜度（claim freshness）**，不是"加了 AI 的 SCA"：Q11 的 Datalog 时间规则和 R5 的最小修复集都跑在"声明 → 证据 → 事实改变"这条路径上，只读 manifest 的扫描器根本没有这个输入面。

**问题规模是外部测出来的，不是自说自话。** PinTrace（arXiv 2605.06279，1,000 个 Stack Overflow 任务 × 10 个 LLM × 267 个 PyPI 库）测得**36.70%–55.70%** 的任务给出带已知 CVE 的版本，其中 **62.75%–74.51%** 是 Critical/High，**72.27%–91.37%** 的 CVE 在模型知识截止之前就已公开。它是一项测量研究；TraceLens 是这个窗口需要的合并前图工具。

## 怎么用 Relate

**逐答案布尔的结论是"这 8 条各要拦"；图给的结论是"把采集层剪一次，8 条全拦"。** R5 在八条评审链上求最小覆盖集（声明文本与公告是真的；Span 与 Source 两层是模板，已在 `scan-verdict.json` → `data_nature.spans_and_sources` 里说明）：八条独立链要剪八刀，共享的采集器只要一刀。两行复现，读的是同一次运行的图判定，装不装 `relate` 都能跑：

```bash
python scripts/relate-vs-boolean.py
# per-answer cuts: 8    (answers 8, provenance paths 111, source docs/scan-verdict.json)
# shared-collector cuts: 1    (paths blocked 8, spans span:shared-ret, ...)
```

**形态。** 持久化的单文件 Relate store，用 Cypher 查，同时提供 Python CLI 和只读 MCP stdio server。没有 Neo4j 服务器、没有云账号、没有 API key。

**为什么是这个形态。** 决定性证据是**一条路径**，不是一个值：声明在答案文本里，依据在检索到的文档里（没有真实 trace 时是模板节点），漏洞时钟在 OSV 公告里，项目实际的选择在 lockfile 里。把这四者连起来需要带类型的、不定长的图遍历；表连接会丢掉有序的证据链和逐跳时间戳，而恰恰是这两样让解释可审。

**图建了什么。**

| 节点 | 关系 |
|---|---|
| `Run`、`Span`、`Source`、`Answer`、`Claim`、`PkgVersion`、`Lockfile`、`Advisory`、`Alias`、`Ref` | `CONTAINS`、`PARENT_OF`、`PRODUCED`、`ASSERTS`、`CITES`、`RETRIEVED_FROM`、`MENTIONS`、`PINS`、`AFFECTS`、`HAS_ALIAS`、`REFERENCES` |

`AFFECTS` 边**由每条真实公告的受影响版本区间推导**，从不手工标注。这正是 SCA 对照可信的原因：钉住的版本干净，是因为公告不覆盖它，而不是因为少画了一条边。`Alias`/`Ref` 节点逐字来自每条真实 OSV 记录的 `aliases`/`references`，**键与完整 OSV 图相同**（`alias:<CVE/PYSEC>`、`Ref.url`），因此审计图和 11k 节点漏洞图共享节点身份，不是两套互不相干的模型。

六个图原生问题（Q6–Q8 返回有序、可解释的路径；Q9/Q10 跨答案聚合；Q11 推理到不动点）：

- **Q6 溯源路径。** `(Span)-[:PARENT_OF*0..8]->(Span)-[:RETRIEVED_FROM]->(Source)-[:MENTIONS]->(PkgVersion)<-[:AFFECTS]-(Advisory)-[:HAS_ALIAS*0..1]->(Alias)-[:REFERENCES*0..1]->(Ref)`：哪条证据链把过期版本带进了答案，并沿公告的公开身份链继续。实测路径长度**随真实别名/引用数据变化：本轮 4、5、6 跳（8 条声明共 111 条路径）**。Span→Source 这段前缀对每段被扫文本都是同样的两 span 模板，因为 PinTrace 输出不带检索 trace。
- **Q7 逐跳时间审计。** 对 `nodes(path)` 加逐跳 `at_ns` 施 `ALL()` 谓词：到第几跳时该版本已被知道有漏洞。单场景 store 上第一处过期跳出现在真实 PYSEC-2014-14 发布后 **4421.06 天**——这是公告确实早于答案的案例。批量运行里答案时钟用的是扫描自身的墙钟（`--as-of`），所以 pillow 那条被报成"合并前过期"而不是"生下来就过期"。源文档里的 `−365 days` 是模板常数（`scenario.json` 的 `at_ns_origin`），不是实测的文档日期。
- **Q8 声明漂移。** 把 agent 引用的版本、lockfile 钉住的版本和公告时间线连起来，并在同一条查询里解析公告的 CVE/PYSEC 别名——拒绝动作带的是从图里读出的跨库标识。这是只读 manifest 的扫描器做不了的判定。
- **Q9 跨模型收敛。** 在 22 条捕获答案合并成的一个 store 里，把不同模型围着同一条真实公告 `AFFECTS` 的 `PkgVersion` 分组：例如 **claude-sonnet-4-6 与 gemini-3.1-pro-preview 各自独立引用了 pillow 10.0.0**。PinTrace 论文称之为系统性偏差；在这里它是捕获输出上的一个扇入查询，不是引用的统计量。
- **Q10 公告爆炸半径。** 从一个 `Advisory` 节点沿 `AFFECTS <- CITES <- ASSERTS` 扇出：pillow 公告 **GHSA-22hg-r758-rrw9 一次让五条捕获文本同时过期：四条模型输出，加一条安装日志显示 pillow 11.2.1 的 Stack Overflow 提问**。逐文件扫描器完全没有跨答案视角。
- **Q11 不动点规则推理 → 最小修复。** 四条 Datalog 式规则从第一原理推出"生下来就过期"，而不是重跑 Q8 的图模式：R1 来源早于公告 → R2 检索者在公告发布后仍拉取那条过期建议 → R3 过期建议沿 span 树递归传播 → R4 产出的答案只对**影响它所引用那个确切版本**的公告才算过期（CITES 守卫，不做跨公告相乘）。规则迭代到**不动点（40 条推导事实，2 轮）**，每条事实带规则和前提，推导集**与独立的 Cypher Q8 计算交叉核对（一致 PASS）**。随后 **R5 在"生产者→过期来源"路径上求最小覆盖集**，**R6 验证该方案拦住每一条推导出的答案**。在八条独立评审链上（真实声明与公告，模板 span 与 source）是 8 刀，一链一刀。在**共享采集器反事实**里——同样 8 条真实公告和 8 份模板源文档放在一个批量检索器后面——**一刀覆盖全部 8 条答案**（`docs/reasoning-verdict.json`、`docs/reasoning-shared-verdict.json`）。逐答案布尔（Q8）表达不出"把采集层修一次"；这是在图上做约束优化，不是第二套推导。

**随便问这个 store。** `python -m tracelens.ask --store <file.rl> --cypher "..."` 是只读 Cypher 控制台（写子句被拒），评委可以对任意持久化 store 跑任意查询，不只是准备好的那几屏。下面这条直接从 `scan.rl` 读出 8 条捕获声明——引用版本 ← 真实公告 → 修复版本，无需联网、无需 key：

```bash
.venv/Scripts/python -m tracelens.ask --store real-traces/scan/scan.rl --cypher "MATCH (a:Answer)-[:ASSERTS]->(c:Claim)-[:CITES]->(v:PkgVersion)<-[:AFFECTS]-(ad:Advisory) RETURN a.answer_id AS answer, v.name AS package, v.version AS claimed, ad.id AS advisory, ad.fixed AS fixed_version"
# POSIX: .venv/bin/python -m tracelens.ask ...
```

返回 8 行，例如 `pillow 10.0.0 → GHSA-22hg-r758-rrw9 → 修复 13.0.0`、`requests 2.31.0 → GHSA-9hjg-9r4m-mvj7 → 修复 2.32.4`。

**可证伪，不是恒真。** 固定公告和版本，只挪答案的墙钟（`--as-of`），判定就翻转：2013 年的答案干净，2026 年的答案生下来就过期。`docs/expiry-counterfactual.json` 记着这五项检查。`fix_available_ns` 只从数据取；OSV 记录的修改时间叫 `osv_modified_ns`，绝不冒充修复时间。

**看图。** `docs/graph-explorer.html` **已提交进仓库——双击就打开四张图，不用脚本、不用安装、不用联网**。页面是**构建期用 Cypher 从四个持久化 `.rl` store 导出的快照**（导出的 JSON 内联进 HTML，每个节点、属性、边都来自 `.rl` 文件，不是示意图）——它**不是**在浏览器里跑 Cypher 的 Relate WebAssembly 引擎；要对真实 store 跑实时、任意的只读 Cypher，用上面的 `python -m tracelens.ask`。点节点看它全部存储属性和边；高亮 Q6–Q10 可走出本轮返回的确切路径。**OSV 整图（11,023 节点 / 50,952 关系）**能进入交互模式：搜任意节点、点击扩展邻域、查任意两点间的路径（≤8 跳），全部在客户端完成，仍然离线。`make verify` / `.\verify.ps1` **本身就会重建四个导出和 explorer**；`make graph` / `.\scripts\graph.ps1` 只是不想重跑测试时重开浏览器的便捷入口。

```bash
cd trace-lens
python -m tracelens.graphexport --store real-traces/scan/scan.rl \
  --verdict docs/scan-verdict.json --out docs/graph-scan.json --title "Batch 8 packages · scan graph"
python -m tracelens.graphexplorer --graph docs/graph-convergence.json \
  --graph docs/graph-provenance.json --graph docs/graph-scan.json \
  --graph docs/graph-osv.json --out docs/graph-explorer.html
# 或一步：make graph（POSIX）/ .\scripts\graph.ps1（Windows）
```

## 安装与运行

```bash
make verify     # POSIX：建 trace-lens/.venv、安装、重建全部产物、跑 259 个测试、重生成证据包
make graph      # POSIX：重建四个图导出并打开离线 graph-explorer.html
```

```powershell
.\verify.ps1            # Windows 原生：逐步等价，不需要 make / Git Bash
.\scripts\graph.ps1     # Windows 原生：一行看图
```

`make verify` / `.\verify.ps1` 是唯一入口；只有脚本自己在内部建 `python -m venv`、跑 `pip install -e .[dev]`，评委不用手填 `TRACELENS_PYTHON`。证据包的测试数从**那一次运行的日志**读，从不从记忆里取。本轮：**8 条真实公告 → 8 条声明 → 111 条不定长溯源路径（4–6 跳）→ 8 条声明漂移 → 8 个 `BLOCK_MERGE_TEXT` 动作**，同时 SCA 对照在 8 个 pin 上全部干净；**9 条真实模型输出（6 个包）和 5 个真实公开 Stack Overflow 案例也全部被拦**；**Q9 找到跨模型收敛、Q10 在 22 条合并答案上量出公告爆炸半径**；**259 tests passed**；四个 store 的图导出全部 **PASS**。持久化的真实 OSV 图有 **11,023 节点 / 50,952 关系 / 873 条漏洞**，批量审计图与它共享 Alias/Ref 身份键，所以"连接的上下文"这个说法是在真实图上量出来的，不是玩具 demo。见 `trace-lens/docs/EVIDENCE.md`（数字由 `python -m tracelens.evidence` 生成）。

可复现性，是量出来的不是声明的：连续两次 `verify` 重建四个 store，`.rl` 文件字节不同（store 内嵌页布局不是规范化的），但**每个图导出的内容完全一致**——只有 `store_sha256` 和 `store_bytes` 变。所以结论是：每次重建，同样的行、同样的判定、同样的计数；容器字节不是可复现性信号，也没被当成信号。2026-12-05 在 `docs/graph-convergence.json` 和 `docs/graph-scan.json` 上核对过。

真实输入面不是自写 demo：**批量 demo 的 8 条声明是真实模型输出**（`real-traces/scan/pr-answer.txt`，逐行来源在 `pr-answer-sources.json`，保留模型与任务 id），lockfile 的 pin 是场景配置（设为每条公告的修复版本，即"项目已经钉住的版本"）。`trace-lens/real-cases/cases.json` 里 9 个主案例同样是 PinTrace 公开评测数据里的**真实模型输出**（覆盖 flask / pillow / requests / django / numpy / jinja2）；`trace-lens/real-cases/real-user/` 里是 5 个真实 Stack Overflow 提问与回答（2 条在回答里声明版本，3 条在提问者的环境里，逐案例记在 `source.json` → `declaration_where`）。逐字核对用的上游快照：PinTrace commit `ddea2aeb`，`direct_dependencies.jsonl` sha256 `09a11370…15ba`（上游 2026-11-25 删了该文件；链接钉在那个 commit 上）。14 个案例全部跑到 `BLOCK_MERGE_TEXT`；每个案例在 `real-cases/real-agent/<案例>/` 或 `real-cases/real-user/<案例>/` 下写自己的 `scan-verdict.json`（批量的 `docs/scan-verdict.json` 只覆盖 8 条批量声明），各自带 Q6 路径、Q7 逐跳审计、Q8 漂移。单独重跑任一案例：

```bash
cd trace-lens
python -m tracelens.scan --text real-cases/real-user/stackexchange-62945229/text.txt \
  --lockfile real-cases/real-user/stackexchange-62945229/requirements.lock \
  --passport real-traces/scan/osv-batch-passport.json \
  --as-of 2026-11-24T00:00:00Z --store /tmp/so.rl --out /tmp/so-verdict.json
```

对任意文本 + lockfile 的一键扫描，靠真实 OSV passport 完全离线：

```bash
cd trace-lens
python -m tracelens.scan --text real-traces/scan/pr-answer.txt \
  --lockfile real-traces/scan/requirements.lock \
  --passport real-traces/scan/osv-batch-passport.json \
  --store real-traces/scan/scan.rl --out docs/scan-verdict.json
```

agent 可以通过只读 MCP stdio server 调同一张图（`python -m tracelens.mcpserver --store store/demo-run.rl`），写操作被拒。guardrail 只用图证据——真实模型可以写解释文本，但改不了图的拒绝。

## 数据在哪

所有 store 都是 `trace-lens/real-traces/` 下的持久化单文件：

| Store | 内容 |
|---|---|
| `provenance/provenance.rl` | trace + 公告 + lockfile 的统一图，**19 节点 / 19 关系** |
| `scan/scan.rl` | 8 包批量，真实 OSV 公告 + 8 条捕获的模型输出，**162 节点 / 175 关系** |
| `convergence/convergence.rl` | 22 条捕获答案合并，供 Q9/Q10，**269 节点 / 296 关系** |
| `osv/osv-graph.rl` | OSV.dev 真实整图，**11,023 节点 / 50,952 关系 / 873 条漏洞** |
| `expiry/expiry.rl`、`expiry/cf-before.rl`、`expiry/cf-after.rl` | Q5 生下来就过期及其时间反事实 |
| `store/demo-run.rl` | 给 MCP server 用的 Q1–Q4 诊断 demo |

公开数据 passport（每条都记来源 URL、sha256 和 `nature`）：`real-traces/scan/osv-batch-passport.json`（8 条真实 OSV 记录，含受影响区间、别名、引用）、`real-traces/osv/osv-passport.json`、`real-traces/expiry/advisories.json`。原始 OSV 记录提交在 `real-traces/osv/records/` 下，离线优先读取（id 重新校验）；批量 passport 里的 references 逐字拷自构建整图用的同一份已提交 `osv-snapshot.json`。agent trace 是**自己跑的**（真实 TF-IDF 打分、真实墙钟时间戳、无客户），已写进 passport 的 caveat，从不当作生产流量。

**一个真实公开命中，原样打包。** `trace-lens/public-catches/catch-001-minimax-flask-230/` 存着 PinTrace 公开评测文件里捕获的一行模型输出（`direct_dependencies.jsonl` 第 146 行，`BigCodeBench/81`，`MiniMax-M2.5`）：`from flask import Flask  # VERSION=2.3.0`。TraceLens 用完整 Q6 身份路径、离线可复现地把这条拦在 `GHSA-4grg-w6v8-c28g`（别名 `CVE-2025-47278`，修复于 3.1.1）上。它是**捕获的公开模型输出，不是付费客户**——`source.json` 明说，并记录了上游另标出两条 CVE，而闸门匹配的是这一条。

## 仓库地图

- `trace-lens/` —— 可运行的 CLI、模块、测试、store 与证据产物。`trace-lens/README.md` 是工程索引。
- `scripts/award-verify.sh` / `scripts/award-verify.ps1` —— 一键重建 + 验证（POSIX / Windows）；`verify.ps1` 是 Windows 根入口；`scripts/verify.sh` —— 早先的 Q1–Q4 基线。
- `trace-lens/docs/EVIDENCE.md` —— 程序化证据包；`trace-lens/docs/judging-benchmark.json` —— 有出处的官方规则引文、历届获奖者画像与竞品边界（外部核查档案，不是评分标准）。
- `trace-lens/demo/shotlist.md` —— 1–2 分钟演示分镜（八场景，逐场标注数据来源）；`trace-lens/docs/graph-explorer.html` —— 离线图浏览器（4 个 store，可交互 OSV 模式）。
- `action.yml` —— 把 `tracelens.scan` 包成 composite Action，别的仓库一行 `uses:` 就能用；`LICENSE` —— Apache-2.0。
