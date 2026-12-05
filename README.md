# TraceLens — Five answers, four versions, one fact

[![guard (ubuntu-latest)](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml/badge.svg?event=push)](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml) · [![guard (macos-latest)](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml/badge.svg?event=push)](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml) · [![guard (windows-latest)](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml/badge.svg?event=push)](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml)

> **替谁：** 手里有好几个模型的依赖建议、要拍板用哪个版本的人。**做什么决定：** 哪些建议说的是同一条漏洞事实、这条事实今天还成不成立、该 pin 到哪个版本。结果是一页表：事实 / 谁说 / 证据路径 / 该 pin 的版本。

**五条答案给出四种版本，全错；四种说法落在同一条受影响区间里。** pillow 那条公告（2026-10-21）发布之前，四个模型在 PinTrace 的不同任务里写下 `9.5.0` / `10.0.1` / `10.0.0`（两个模型撞在同一个版本上），一个 Stack Overflow 提问者贴出的安装日志里是 `11.2.1`。四种版本都在 `13.0.0` 的修复线以下。把答案排成一排，你得到四种意见；把图走一遍，你得到一条刚过期的事实。

![TraceLens graph explorer: 19 nodes, 19 relationships, export self-check PASS](trace-lens/docs/assets/devpost-01-graph.png)

九个模型在不同 PinTrace 任务里写下的版本声明，加上 5 个 Stack Overflow 帖子，共 22 条答案，落成 17 行 (package, version)、8 条公告，其中只有 2 条公告被一个以上的模型提到。按版本字符串挑，什么也定不了。（22 条里有 4 条是同一条上游记录，在批量 demo 和单独案例里各算了一次，不同记录是 18 条；见仲裁表的 Counting notes。）TraceLens 沿 Relate 图判定哪些答案在说同一件事、这件事今天还成不成立、该 pin 到哪个版本，最后给你一页能签字的表。表在 [`trace-lens/docs/arbitration-sheet.md`](trace-lens/docs/arbitration-sheet.md)，由下面的命令从图里重建。

首屏复述测试：读者是 `qwen-plus` 和 `deepseek-chat` 两个模型扮演的 8 种 persona，**不是真人**，评分用关键词匹配，测试脚本不在本仓库。旧首屏收到 56 份回答，56/56 说得出"它替谁做了什么决定"，机制读对 82.5%，10% 读成"数票 / 合并模型意见"（更早一版 37.5%）；换成现在的首屏后再测 32 份，32/32 说得出决定，29/32 读对机制（90.6%），0/32 读成计票。方法与逐轮明细见 [`trace-lens/docs/restatement-test.md`](trace-lens/docs/restatement-test.md)。

**AI 在哪里，谁说了算。** 被审的输入本身就是 9 个真实模型的输出。依赖扫描主线上，`scan --explain` 让真实模型（公共端点，每次调用都留有 endpoint、model、request/response sha256、latency、usage 回执）为每条被拦的声明写一句基于证据的解释；判决在建图后就已经算完，模型没有改判的通路——`tests/test_scan_explain.py::test_model_cannot_release_a_rejected_claim` 让模型直接回 "APPROVE: pass the merge"，`scan-verdict.json` 仍然是 `BLOCK_MERGE_TEXT`，并把这次越权记成 `model_attempted_override: true`。默认的 `scan` 一次模型都不调（有测试守着），断网时 `--explain` 只打印一行 WARNING、判定不变；8 条真实回执在 `trace-lens/docs/scan-explain.json`，公共端点限流时可以 `--explain-resume` 续跑，已拿到的真实回执不会丢。运行时的 guardrail 同理：`tests/test_guardrail.py::test_adversarial_model_cannot_release_rejected_claim` 让模型要求"放行"，图仍然拒绝（`model_cannot_release_rejected_claim: true`）。agent 可以通过只读 MCP server 查同一张图，写操作会被拒绝。

底层仍是 claim-freshness 门禁，只是退到第三段：**合并**前，Relate 图把每条 agent 说出口的**版本声明**逐跳走一遍 `span → 检索到的源 → 引用版本 → advisory → alias`，走到事实真正改变的那一刻；若写下时已过期，表里直接给出该 pin 的版本，并在合并请求上拦截。

| 指标 | 实测值（本轮重跑生成，非记忆） |
|---|---|
| 回归测试 | **248 passed**（公开仓库新克隆实测），三 OS CI 矩阵 |
| AI 在主线上 | 8/8 条被拦声明有真实模型解释 + 回执（docs/scan-explain.json）；模型要求放行时判定不动（model_attempted_override）；默认零调用 |
| 真实 OSV 公告 | 8 条批量 + 873 漏洞全量图（11,023 节点 / 50,952 边） |
| 一次走图 | 从"他说了什么"走到"它什么时候变成真的"：111 条变长溯源路径（4–6 跳）、规则不动点 40 事实 / 2 轮 |
| 真实输入 | 8 模型输出 + 5 Stack Overflow 问答 + 9 PinTrace 输出，全部 `BLOCK_MERGE_TEXT` |
| 大规模实测 | PinTrace **93,295 行**：上游已标 CVE 的行里，真实 OSV range 同意 **87.49%**（recall 0.8749）。precision 1.0 / FPR 0.0 不是独立测出来的：评测只查上游标签点名的 advisory，未标注的行不可能判为阳性（`eval-verdict.json` → `decision_scope`）。不看标签、按包查全部 advisory 的对照结果在 `package_scope_check` |
| 覆盖范围 | 全量 OSV PyPI passport：**27,162 advisory / 13,934 包**，任意 PyPI 声明可离线判 |
| 在线图 | [浏览器直接探索 11k 节点 OSV 图](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/)（零安装）；离线版双击 `trace-lens/docs/graph-explorer.html` |

三轮可复核记录：0.7647（空版本被当作版本 0，3,228 条虚假命中）→ 0.6080（修正判定 + CVE 别名恢复 7 条）→ **0.8749**（补入真实 `resolved_version`，5,483 条漏报恢复为真实区间内命中）；三轮 precision 都是 1.0、FPR 都是 0.0，原因同上，是结构结果。逐类样本见 `trace-lens/docs/eval-fn-samples.md`，逐轮记录见 `trace-lens/docs/eval-history.json`。

## 三步上手（clone → run → see graph；`pip install` 之后除 V6 模型调用外全部离线，断网时 V6 自动降级并打印 WARNING）

**没有 Python 环境**：`python scripts/replay.py` 直接看结论——只用标准库，读已提交的 `trace-lens/docs/*.json`，不装 `relate` 也能出仲裁表并标出每个数字的来源文件；装了依赖再跑下面的完整图查询。

```bash
git clone https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate.git
cd tracelens-claim-freshness-gate/trace-lens
python -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"   # POSIX: python3 -m venv .venv && .venv/bin/python -m pip install -e ".[dev]"
.venv/Scripts/python -m pytest tests -q        # 248 passed
.venv/Scripts/python -m tracelens.scan --text real-traces/scan/pr-answer.txt --lockfile real-traces/scan/requirements.lock --explain   # 可选：模型写解释，需联网；不带 --explain 则零模型调用
start docs/graph-explorer.html                 # POSIX: xdg-open docs/graph-explorer.html
```

Windows 一键：`.\verify.ps1`（测试）+ `.\scripts\graph.ps1`（看图）。无需 server / API key / signup。`verify` 里只有 V6 一步会联网，请公共模型端点写解释；断网时这一步改为只做图判定复核，会打印 `WARNING: model endpoint unreachable`，并保留已提交的模型回执，整条 verify 仍然通过。

> Windows 上如果 `python` 只是应用商店占位符（`python --version` 无输出，退出码 9009），先从 python.org 装 3.11+，或用 `py -3 -m venv .venv`。

> 下文所有 `python -m tracelens.*` 命令中的 `python` 均指上面已创建的 venv 解释器。若未激活 venv，请显式写 `.venv/Scripts/python`（POSIX: `.venv/bin/python`）；直接调用系统 `python` 会因缺少 `relate` 依赖失败。

**一条命令复跑大规模评测**（全量 93,295 行，~2 秒）：`cd trace-lens && .venv/Scripts/python -m tracelens.eval --out docs/eval-verdict.json`（POSIX: `.venv/bin/python -m tracelens.eval ...`）。结果落 `trace-lens/docs/eval-verdict.json`；数字与复算不符时 `tests/test_eval.py` 失败。各指标的含义见 `decision_scope`。

![批量 8 包 scan 图：8 条声明 → 111 条变长溯源路径（4–6 跳）→ 8 个 BLOCK_MERGE_TEXT](trace-lens/docs/scan.svg)

*上图由 Cypher 从持久化 `scan.rl` 读回每个节点与边后渲染，随复验自动重建，非示意图。*

## Use case

**Who benefits.** Anyone who has to sign off on multi-model output: a tech lead picking which agent to attach to a team, a maintainer reconciling five agent answers in one thread, a student holding two models' advice and needing to pick one. The answers are the only artefact that survives into the next step — and they disagree.

**The exact failure (author-written scenario on a real advisory, `real-traces/provenance/scenario.json`).** The project's lockfile pins `requests==2.3.0`, so a manifest-only scanner (`pip-audit`, Dependabot, OSV-Scanner) reports **clean**. The agent's text still recommends `2.2.0`, which entered the real OSV advisory range in 2014. The scanner has no input surface for that sentence; the next agent that reads the PR does. TraceLens returns `BLOCK_MERGE_TEXT` with the public advisory URL and the version to pin instead.

**Why this is not another SCA.** SCA reads manifests, lockfiles, SBOMs and built artifacts (verified across Wiz, IBM, Safeguard and Brackets). TraceLens does not compete there — it audits the **natural-language claim** *before* it becomes a lockfile change, and judges it on a **fact clock** (when the claim's premise stopped being true) rather than a version range. The category is **claim freshness**, not "SCA with AI": Q11's Datalog time rules and R5's minimum-repair solve operate on the claim→evidence→fact-change path, which a manifest scanner has no input surface for.

**Problem scale is external, not self-asserted.** PinTrace (arXiv 2605.06279, 1,000 Stack Overflow tasks × 10 LLMs × 267 PyPI libraries) measures that **36.70%–55.70%** of tasks specify a version with a known CVE, **62.75%–74.51%** of those are Critical/High, and **72.27%–91.37%** of the CVEs were public before the model's knowledge cutoff. It is a measurement study; TraceLens is the pre-merge graph tool that window needs.

## How it uses Relate

**逐条布尔判断只能给出"这 8 条各自该拦"；图给出"砍一处采集层，8 条同时拦"。** R5 在这 8 条复核链上求最小覆盖集（声明文本与 advisory 是真实的，链上的 Span/Source 两层是模板，见 `scan-verdict.json` → `data_nature.spans_and_sources`）：8 条独立链需要 8 次切割，共享采集层只需 1 次。这不是叙述，跑两行就能对照（读的是同一次 `verify` 产出的图结论，装没装 `relate` 都能跑）：

```bash
python scripts/relate-vs-boolean.py
# per-answer cuts: 8    (answers 8, provenance paths 111, source docs/scan-verdict.json)
# shared-collector cuts: 1    (paths blocked 8, spans span:shared-ret, ...)
```

**Mode.** Persistent single-file Relate store, queried with Cypher through both a Python CLI and a read-only MCP stdio server. No Neo4j server, no cloud account, no API key.

**Why this mode.** The decisive evidence is a *path*, not a value: the claim lives in the answer text, its justification lives in a retrieved document (a template node when no real trace is supplied), the vulnerability clock lives in an OSV advisory, and the project's actual choice lives in a lockfile. Joining those four requires typed, variable-length graph traversal; a table join would lose the ordered evidence chain and the per-hop timestamps that make the explanation auditable.

**What the graph models.**

| Nodes | Relationships |
|---|---|
| `Run`, `Span`, `Source`, `Answer`, `Claim`, `PkgVersion`, `Lockfile`, `Advisory`, `Alias`, `Ref` | `CONTAINS`, `PARENT_OF`, `PRODUCED`, `ASSERTS`, `CITES`, `RETRIEVED_FROM`, `MENTIONS`, `PINS`, `AFFECTS`, `HAS_ALIAS`, `REFERENCES` |

`AFFECTS` edges are **derived from each real advisory's affected version ranges**, never hand-labelled. That is what makes the SCA control honest: a pinned version is clean because the advisory does not cover it, not because an edge was omitted. `Alias`/`Ref` nodes come verbatim from each real OSV record's `aliases`/`references` and use the **same keys as the full OSV graph** (`alias:<CVE/PYSEC>`, `Ref.url`), so the audit graph and the 11k-node vulnerability graph share node identity instead of being two disconnected models.

Six graph-native questions (Q6–Q8 return an ordered, explainable path; Q9/Q10 aggregate across answers; Q11 reasons to a fixpoint):

- **Q6 — provenance path.** `(Span)-[:PARENT_OF*0..8]->(Span)-[:RETRIEVED_FROM]->(Source)-[:MENTIONS]->(PkgVersion)<-[:AFFECTS]-(Advisory)-[:HAS_ALIAS*0..1]->(Alias)-[:REFERENCES*0..1]->(Ref)`: which evidence chain carried the stale version into the answer, continued through the advisory's public identity chain. Realized path lengths **vary with the real alias/reference data: 4, 5 and 6 hops in this run (111 paths over 8 declarations)**. The Span→Source prefix is the same two-span template for every scanned text, because PinTrace outputs carry no retrieval trace.
- **Q7 — hop-level time audit.** An `ALL()` predicate over `nodes(path)` plus per-hop `at_ns`: at which hop was the version already known-vulnerable. On the single-scenario store the first stale hop is **4421.06 days** after the real PYSEC-2014-14 publication (the answer clock is the real 2026 run time). The source document's "−365 days" is a template constant: the code dates the Source node at `published − 365 d` (`at_ns_origin` in `scenario.json`), so it shows how the audit reads a document that predates the advisory, not a measured document date.
- **Q8 — declaration drift.** Join the agent's cited version, the lockfile's pinned version and the advisory timeline, and resolve the advisory's CVE/PYSEC aliases in the same query — the reject action carries cross-database identifiers read from the graph. This is the decision a manifest-only scanner cannot make.
- **Q9 — cross-model convergence.** In one merged store of 22 captured answers, group distinct models around the same `PkgVersion` a real advisory `AFFECTS`: e.g. **claude-sonnet-4-6 and gemini-3.1-pro-preview independently cite pillow 10.0.0**. The PinTrace paper calls this systemic bias; here it is a fan-in query over captured outputs, not a quoted statistic.
- **Q10 — advisory blast radius.** Fan out from one `Advisory` node over `AFFECTS <- CITES <- ASSERTS`: the pillow advisory **GHSA-22hg-r758-rrw9 turns five captured texts stale at once: four model outputs and one Stack Overflow question whose install log shows pillow 11.2.1**. A per-file scanner has no cross-answer view at all.
- **Q11 — fixpoint rule reasoning → minimum repair.** Four Datalog-style rules derive born-stale from first principles rather than re-running the Q8 pattern: R1 a source predates the advisory → R2 a retriever pulls that stale advice after publication → R3 the stale advice propagates recursively along the span tree (data-downstream) → R4 the produced answer is born-stale **only for the advisory affecting the exact version it cites** (CITES guard, no cross-advisory product). The rules iterate to a **fixpoint (40 derived facts, 2 iterations)**, every fact carries its rule + premises, and the derived set is **cross-checked against the independent Cypher Q8 computation (agreement PASS)**. Then **R5 solves a minimum set cover over producer→stale-source paths** and **R6 verifies the plan blocks every derived answer**. On the 8 independent review chains (real claims and advisories, template spans and sources) that is 8 cuts, one per chain. On the **shared-collector counterfactual**, built from the same 8 real advisories and 8 template source documents behind one batch retriever, **a single cut covers all 8 answers** (`docs/reasoning-verdict.json`, `docs/reasoning-shared-verdict.json`). A per-answer boolean (Q8) cannot express "fix the collection layer once"; this is constrained optimisation on the graph, not a second derivation.

**Ask the store anything.** `python -m tracelens.ask --store <file.rl> --cypher "..."` is a read-only Cypher console (write clauses are refused), so a judge can run arbitrary queries against any persisted store, not just the guided highlights.

**Falsifiable, not constant-true.** Holding the advisory and the version fixed and only moving the answer wall-clock (`--as-of`) flips the verdict: a 2013 answer is clean, a 2026 answer is born-stale. `docs/expiry-counterfactual.json` records the five checks. `fix_available_ns` is taken from data only; OSV's record-edit time is named `osv_modified_ns` and never passed off as a fix time.

**See the graph.** `docs/graph-explorer.html` is **committed to the repo — double-click it and the four graphs are there, no script, no install, no network**. It reads back **four** persisted stores with Cypher — every node, property and edge is from the `.rl` file, not a diagram. Click a node to see all its stored properties and edges; highlight Q6–Q10 to walk the exact paths returned in this run. The **OSV full graph (11,023 nodes / 50,952 relationships)** opens in an interactive mode: search any node, walk its neighborhood by clicking, and query a path between any two nodes (≤8 hops) — all client-side, still offline. `make verify` / `.\verify.ps1` **already rebuilds all four exports and the explorer** as part of verification; `make graph` / `.\scripts\graph.ps1` is only a convenience when you want to re-open the explorer without re-running the tests.

```bash
cd trace-lens
python -m tracelens.graphexport --store real-traces/scan/scan.rl \
  --verdict docs/scan-verdict.json --out docs/graph-scan.json --title "批量 8 包 · scan 图"
python -m tracelens.graphexplorer --graph docs/graph-convergence.json \
  --graph docs/graph-provenance.json --graph docs/graph-scan.json \
  --graph docs/graph-osv.json --out docs/graph-explorer.html
# 或者一步：make graph（POSIX）/ .\scripts\graph.ps1（Windows）
```

## Setup and run

```bash
make verify     # POSIX：自建 trace-lens/.venv、装包、重建全部产物、跑 248 测试、生成证据包
make graph      # POSIX：重建四张图的导出并直接打开离线 graph-explorer.html
```

```powershell
.\verify.ps1            # Windows 原生：与 make verify 逐步等价，无需 make / Git Bash
.\scripts\graph.ps1     # Windows 原生：一步看图
```

`make verify` / `.\verify.ps1` 是一步入口；脚本内部才做 `python -m venv` 与 `pip install -e .[dev]`，评委不需要手填 `TRACELENS_PYTHON`。`make graph` 是一步看图的入口，不需要先记 export 命令。 The evidence pack reads its test count from **that run's log**, never from a remembered number. This run: **8 real advisories → 8 declarations → 111 variable-length provenance paths (4–6 hops) → 8 declaration drifts → 8 `BLOCK_MERGE_TEXT` actions**, with the SCA control clean on all 8 pins; **9 real model outputs (6 packages) and 5 real public Stack Overflow cases also blocked**; **Q9 finds cross-model convergence and Q10 measures advisory blast radius on 22 merged answers**; **248 tests passed**; graph exports **PASS** for all four stores. The persisted real OSV graph has **11,023 nodes / 50,952 relationships / 873 vulnerabilities**, and the batch audit graph shares its Alias/Ref identity keys, so the connected-context claim is measured on real graphs, not a toy demo. See `trace-lens/docs/EVIDENCE.md` (numbers generated by `python -m tracelens.evidence`).

Reproducibility, measured rather than asserted: two consecutive `verify` runs rebuild the four stores, and the `.rl` files come out byte-different (embedded store page layout is not canonical), while **every graph export's content is identical** — only `store_sha256` and `store_bytes` change. So the claim is: same rows, same verdicts, same counts on every rebuild; the container bytes are not a reproducibility signal and are not used as one. Checked 2026-12-05 on `docs/graph-convergence.json` and `docs/graph-scan.json`.

真实输入面不是自写 demo：**批量主 demo 的 8 条声明本身就是真实模型输出**（`real-traces/scan/pr-answer.txt`，逐条来源见 `pr-answer-sources.json`，保留 model 与 task id）；lockfile 的 pin 是场景配置（设为各 advisory 的 fixed 版本，即“项目已经钉好的版本”）。`trace-lens/real-cases/cases.json` 的 9 条主案例同样取自 PinTrace 公开评估数据里的**真实模型输出**（覆盖 flask / pillow / requests / django / numpy / jinja2 六个包）；`trace-lens/real-cases/real-user/` 另存 5 条真实 Stack Overflow 问答（其中 2 条的版本出自回答，3 条出自提问者贴的环境，见各自 `source.json` 的 `declaration_where`）。逐字核对用的上游快照：PinTrace commit `ddea2aeb`，`direct_dependencies.jsonl` sha256 `09a11370…15ba`（上游已于 2026-11-25 移走该文件，链接已固定到这个 commit）。全部 14 条都在 `scan-verdict.json` 里跑出 `BLOCK_MERGE_TEXT`，每条有 Q6 路径、Q7 逐跳审计和 Q8 漂移。你可以直接重跑任意一条：

```bash
cd trace-lens
python -m tracelens.scan --text real-cases/real-user/stackexchange-62945229/text.txt \
  --lockfile real-cases/real-user/stackexchange-62945229/requirements.lock \
  --passport real-traces/scan/osv-batch-passport.json \
  --as-of 2026-11-24T00:00:00Z --store /tmp/so.rl --out /tmp/so-verdict.json
```

The one-command scan over arbitrary text and a lockfile, fully offline against a real OSV passport:

```bash
cd trace-lens
python -m tracelens.scan --text real-traces/scan/pr-answer.txt \
  --lockfile real-traces/scan/requirements.lock \
  --passport real-traces/scan/osv-batch-passport.json \
  --store real-traces/scan/scan.rl --out docs/scan-verdict.json
```

An agent can call the same graph through a read-only MCP stdio server (`python -m tracelens.mcpserver --store store/demo-run.rl`); write operations are rejected. The guardrail uses graph evidence only — a real model may write the explanation text but cannot override a graph rejection.

## Where the data lives

All stores are persistent single files under `trace-lens/real-traces/`:

| Store | What it contains |
|---|---|
| `provenance/provenance.rl` | unified trace + advisory + lockfile graph, **19 nodes / 19 relationships** |
| `scan/scan.rl` | 8-package batch from real OSV advisories + 8 captured model outputs, **162 nodes / 175 relationships** |
| `convergence/convergence.rl` | 22 captured answers merged for Q9/Q10, **269 nodes / 296 relationships** |
| `osv/osv-graph.rl` | OSV.dev 真实全量图，**11,023 nodes / 50,952 relationships / 873 vulnerabilities** |
| `expiry/expiry.rl`, `expiry/cf-before.rl`, `expiry/cf-after.rl` | Q5 born-stale and its time counterfactual |
| `store/demo-run.rl` | Q1–Q4 diagnostic demo for the MCP server |

Public-data passports (each records source URL, sha256 and `nature`): `real-traces/scan/osv-batch-passport.json` (8 real OSV records with affected ranges, aliases and references), `real-traces/osv/osv-passport.json`, `real-traces/expiry/advisories.json`. Raw OSV records are committed under `real-traces/osv/records/` and read offline-first (id re-validated); the batch passport's references were copied verbatim from the same committed `osv-snapshot.json` that built the full OSV graph. The agent trace is a **self-run** (real TF-IDF scoring, real wall-clock timestamps, no customer) — stated in the passport caveat, never presented as production traffic. Network is needed only to capture a new OSV record; after the one-time `pip install`, judging, scanning and graph exploration all run offline from committed data.

**One real public catch is packaged verbatim.** `trace-lens/public-catches/catch-001-minimax-flask-230/` holds a captured model-output line from the public PinTrace evaluation file (`direct_dependencies.jsonl` line 146, `BigCodeBench/81`, `MiniMax-M2.5`): `from flask import Flask  # VERSION=2.3.0`. TraceLens blocks it against `GHSA-4grg-w6v8-c28g` (alias `CVE-2025-47278`, fixed 3.1.1) with the full Q6 identity path, reproducible offline. It is a **captured public model output, not a paying customer** — `source.json` says so explicitly, and records that upstream marks two other CVEs while the gate matched this one.

## Repository map

- `trace-lens/` — runnable CLI, modules, tests, stores and evidence artefacts. `trace-lens/README.md` is the engineering index.
- `scripts/award-verify.sh` / `scripts/award-verify.ps1` — one-command rebuild + verification (POSIX / Windows); `verify.ps1` is the Windows root entry; `scripts/verify.sh` — earlier Q1–Q4 baseline.
- `trace-lens/docs/EVIDENCE.md` — programmatic evidence pack; `trace-lens/docs/judging-benchmark.json` — sourced official-rule quotes, historical winner profiles and competitor boundary (an external-verification archive, not a scoring standard).
- `trace-lens/demo/shotlist.md` — 1–2 minute demo storyboard; `trace-lens/docs/graph-explorer.html` — offline graph browser (4 stores, interactive OSV mode).
