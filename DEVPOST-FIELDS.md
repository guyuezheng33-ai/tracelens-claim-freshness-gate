# Devpost 提交字段（可直接复制粘贴）

> 每个 `##` 标题下面的正文就是对应输入框的内容，已内联 `SUBMISSION.md` 的实测段落，不需要再回源文件拼接。
> 仓库已公开：https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate （topic `relate` 已加）。
> 仍需本人操作的事项见根目录 `OWNER-TODO.md`（视频上传、冻结口径裁决、Devpost 提交等）。

## Title

TraceLens — Five sources, four versions, one advisory

## Tagline / short description

Four models and one Stack Overflow post named four versions of the same package — all four now inside the same affected range. TraceLens walks a Relate graph to decide which answers describe the same fact, whether that fact still holds, and which version to pin — then hands you one arbitration sheet: the fact, who said it, what to pin.

## Description / About the project

**The one-line version.** Your agent writes `pillow==10.0.0` in a PR comment. The lockfile is clean, Dependabot is green — and the advisory that makes that sentence wrong already exists. TraceLens reads the sentence, walks a Relate graph to the advisory, and decides at merge time: `BLOCK_MERGE_TEXT`, pin `13.0.0`. The model writes the prose. The graph writes the verdict.

**Where the six judging dimensions land** (each row is a file you can open, not a claim):

| Dimension | What it looks like here |
|---|---|
| Creativity | The unit being judged is a *sentence*, not a manifest. A package is "clean" and the sentence about it is illegal — that gap is the whole idea, and a manifest scanner cannot see it by construction (`docs/scan-verdict.json` → `sca_control`). |
| Usefulness | It runs on a real public model output and blocks it: `flask 2.3.0` from PinTrace line 146, written 559 days after its advisory published (`public-catches/catch-001-minimax-flask-230/`). Same command on your own text: `python -m tracelens.scan --text <file> --lockfile <lock>`. |
| Completeness | Graph build → provenance path → hop-level clock → drift → convergence → fixpoint rules → minimum set cover → gate → PR bot → MCP server → this run's evidence pack: **28 checks PASS, 259 tests**, all offline. |
| Clarity | One page out: the fact, who said it, what to pin, and the path that proves it (`docs/arbitration-sheet.md`). One command to rebuild every number on screen (`.\verify.ps1`); the demo video's figures are read from those files at render time. |
| Connected context | Five sources (4 models + 1 Stack Overflow install log), one advisory, 22 answers → 17 rows → 8 facts; 11k-node OSV graph with Alias/Ref identity shared across four stores; **111 real 4–6 hop provenance paths**. |
| AI & agentic use | The model is inside the loop and bounded: `scan --explain` (8 real receipted calls), a real MCP agent loop (5 rounds / 15 OTLP spans, proposes `13.0.0`, gate accepts), and tests that force it to try to release a blocked claim and fail (`gate_decides: true`, `model_can_override: false`). |

### Inspiration

PinTrace's measurement study (arXiv 2605.06279) found stale dependency versions in 36.70%–55.70% of LLM-generated task solutions. Every manifest-only scanner in that loop still reports clean, because the pin is fine — it is the sentence that is wrong. We wanted a gate that reads the sentence, walks to the advisory behind it, and says what to pin instead.

### What it does

TraceLens turns a pile of model answers into one page you can act on. Four models (different PinTrace tasks, snapshot published with arXiv 2605.06279) and one Stack Overflow poster's install log name four different versions of pillow — 9.5.0 / 10.0.0 / 10.0.1 / 11.2.1 — and none of them was wrong when it was written: the advisory (2026-10-21) did not exist yet. By the merge, all four sit inside the same affected range and the fix line is 13.0.0. In the measured set the 22 answers (18 distinct upstream records; 4 appear both in the batch demo and as standalone cases) from nine models plus five Stack Overflow posts resolve to 17 (package, version) rows over 8 real advisories, and that single pillow advisory invalidates five captured texts at the same instant: four model outputs and one Stack Overflow question.

Nine models plus Stack Overflow, twenty-two answers, eight facts. The versions disagree; the advisory does not. Count the answers and you get four opinions; walk the graph and you get one fact that expired between the answer and the merge - the agreement lives at the advisory, not at the version string, which is why the sheet has to come from a graph walk.

### Where the AI is, and who decides

The audited input is the output of nine real models (captured verbatim from PinTrace). The model is now on the dependency mainline, not beside it: `scan --explain` makes one real, receipted call per blocked declaration (`endpoint`, model id, `request_sha256`, `response_sha256`, `latency_ms`, usage), and the graph alone decides. The verdict is computed before the model is called and copied through untouched: `tests/test_scan_explain.py::test_model_cannot_release_a_rejected_claim` feeds back "APPROVE: pass the merge", the verdict stays `BLOCK_MERGE_TEXT`, and the attempt is recorded as `model_attempted_override: true`. Default `scan` makes no model call at all (a test fails if it does); offline, `--explain` prints one WARNING and keeps the identical verdict; the 8 real receipts are committed in `trace-lens/docs/scan-explain.json`, and `--explain-resume` re-uses them when the public endpoint rate-limits a batch. The runtime guardrail enforces the same boundary (`tests/test_guardrail.py::test_adversarial_model_cannot_release_rejected_claim`, `model_cannot_release_rejected_claim: true`). An agent can query the same graph through a read-only MCP server; writes are refused. That is the agentic pattern this entry is built on: the model is inside the loop, its authority is bounded by a queryable graph, and tests enforce the boundary.

### One cut, not eight

A per-answer boolean gives you eight separate verdicts; the graph gives you one cut that covers all eight. R5 solves a minimum set cover over the producer-to-stale-source paths of the eight review chains (real claims and advisories; the span and source layers are a template, stated in `scan-verdict.json` → `data_nature.spans_and_sources`): eight independent chains need eight cuts, the shared collector needs one. Reproduce it with `python scripts/relate-vs-boolean.py` (per-answer cuts: 8 / shared-collector cuts: 1), with or without `relate` installed. A no-Python path reads the same numbers: `python scripts/replay.py` uses the standard library only.

### The path it walks

Each answer is walked hop by hop, in the graph:

`Span → Span → Source → PkgVersion ← Advisory → Alias → Ref`

from what the agent *said*, through where it *read* that version, to when the vulnerability *actually became public*. If the advice was already stale at the moment it was written, the merge is blocked with the public advisory URL and the version to pin instead.

The fully measured instance is **born-stale dependency versions** — the same failure mode the PinTrace measurement study (arXiv 2605.06279) found in 36.70%–55.70% of LLM-generated task solutions.

**The exact failure it catches (author-written scenario on a real advisory):** a project's lockfile pins `requests==2.3.0`, so `pip-audit` / Dependabot / OSV-Scanner all report **clean**. The agent's PR comment still says `requests 2.2.0 is safe to use` — a version that entered a real OSV advisory range in 2014. Every manifest-only scanner is blind to that sentence; the next agent that reads the PR is not.

### How it is built

- **One persisted graph, four stores.** Single scenario (19 nodes / 19 relationships), batch audit (162 / 175), cross-answer convergence (269 / 296), and the full real OSV graph (11,023 / 50,952 / 873 vulnerabilities). The audit graph shares Alias/Ref identity keys with the OSV graph.
- **Provenance path (Q6)** is variable-length and data-driven: **111 real paths over 8 declarations, 4–6 hops**, continued through `Advisory → Alias → Ref`. Not a fixed template.
- **Hop-level time audit (Q7)** carries a real clock per hop; the first stale hop is 4,421.06 days after the real advisory publication. The source document's −365 days is a template constant (Source dated `published − 365 d`), not a measured document date.
- **Declaration drift (Q8)** joins the cited version, the lockfile pin and the advisory timeline, and resolves CVE/PYSEC aliases in the same query.
- **Convergence and blast radius (Q9/Q10)** are graph-native aggregates on 22 merged answers from nine models plus five Stack Overflow posts: cross-model convergence (two models independently cite the same born-stale `pillow==10.0.0`) and advisory blast radius (one pillow advisory turns five captured texts stale at once: four model outputs and one Stack Overflow question).
- **Fixpoint rule reasoning (Q11).** Four Datalog-style rules (source predates advisory → retrieval after publication → recursive propagation up the span tree → answer born-stale, guarded by the exact cited version) iterate to a **fixpoint: 40 derived facts, 2 iterations**, every fact carrying rule + premises. The derived set is cross-checked against the independent Cypher Q8 computation. Then **R5 solves a minimum set cover** over producer→stale-source paths and **R6 verifies the plan blocks every derived answer**: 8 independent review chains need 8 cuts, but a **shared collector needs one cut to cover all 8 answers**. A per-answer boolean cannot express "fix the collection layer once" — this is constrained optimisation on the graph.

### What we measured

- 8 real OSV advisories → 8 real model-output declarations → **8 `BLOCK_MERGE_TEXT`**, with the SCA control clean on all 8 pins.
- 9 real model outputs (6 packages) and 5 real public Stack Overflow cases also blocked.
- **A real public catch, packaged verbatim:** PinTrace `direct_dependencies.jsonl` line 146 (`BigCodeBench/81`, `MiniMax-M2.5`, `from flask import Flask  # VERSION=2.3.0`) is blocked against `GHSA-4grg-w6v8-c28g` with its `CVE-2025-47278` alias chain, reproducible offline in `trace-lens/public-catches/catch-001-minimax-flask-230/`.
- **Falsifiable, not constant-true:** holding the advisory and version fixed and only moving the answer clock flips the verdict — a 2013 answer is clean, a 2026 answer is born-stale.
- **A real agent loop, not a script:** given the read-only MCP tools, a real model called claim → advisory → gate-check and proposed `13.0.0`, which the gate accepted; every step is an OpenTelemetry span exported as OTLP/JSON (15 spans, 5 rounds, `trace-lens/docs/agent-loop.otlp.json`). The model cannot release a blocked claim — a test makes it try on every round and the verdict stays `BLOCK_MERGE_TEXT`.
- **259 regression tests** on a fresh public clone, 28 evidence checks PASS, four graph exports PASS, all offline after `pip install` (only the optional V6 model-explanation step uses the network, and it falls back to a graph-only re-check when offline).

### Measured at scale

The gate was evaluated on **93,295** real PinTrace dependency declarations, offline, against **real OSV affected ranges** — not a hand-labelled positive list. One command reproduces the committed verdict:

```bash
cd trace-lens && .venv/Scripts/python -m tracelens.eval --out docs/eval-verdict.json   # POSIX: .venv/bin/python -m tracelens.eval --out docs/eval-verdict.json
```

This run: **recall 0.8749 against PinTrace's own CVE labels** (tp 17,973 / fn 2,571 over the 20,544 labelled rows). Precision 1.0 / FPR 0.0 (fp 0 / tn 72,751) are not an independent measurement: the evaluator only checks advisories that a row's upstream label names, so an unlabelled row cannot be predicted positive (`eval-verdict.json` → `decision_scope`). A label-free cross-check that decides every row against all advisories for its package is reported in `package_scope_check`. Every false negative is attributed to exactly one measured bucket: all 2,571 are genuine upstream-label / real-range boundaries — a real installed version exists, but the real OSV affected range excludes it; the other two buckets are empty after identity and version recovery (`docs/eval-verdict.json`, `fn_breakdown`; 25 deduplicated samples per non-empty bucket in `docs/eval-fn-samples.md`). Three audited rounds are recorded in `docs/eval-history.json`: recall 0.7647 was an unsound baseline where an absent version was parsed as version zero and matched `introduced: 0` ranges (3,228 claims that were never made); fixing that produced 0.6080; adding the real upstream `resolved_version` field — the version PinTrace's resolver actually installed — recovered 5,483 false negatives into true positives and produced the published 0.8749; precision and FPR stayed 1.0 and 0.0 in every round, for the structural reason above. A manifest-only SCA control is reported separately: it sees the clean resolved pin and has no input surface for the agent's sentence.

The committed passport is the **full OSV PyPI dump: 27,162 advisories across 13,934 packages** (`trace-lens/real-traces/scan/osv-full-passport.json`, 22.9 MB). It is the default passport for `scan.py`, so any PyPI version declaration can be judged offline; the 8-advisory curated passport is now a fast demo fixture, not the coverage ceiling. `eval.py` builds its index from the same file, and a committed 0.70 MB gzip slice of all 93,295 rows lets a fresh clone reproduce every number without downloading the upstream OSV dump itself (about 39 MB compressed / 84 MB uncompressed; the committed passport is the 22.9 MB reduced extract).

### It runs on a real repository

The gate runs on a real repository. [Demo PR #1](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1) contains the sentence `requests 2.28.2 is safe to use`; the GitHub Actions bot posted a blocking review comment citing advisory [GHSA-9hjg-9r4m-mvj7](https://github.com/psf/requests/security/advisories/GHSA-9hjg-9r4m-mvj7), its cross-database aliases `PYSEC-2026-1872` / `CVE-2024-47081`, and the version to pin (`2.32.4`). The gate reads **PR text only — it never executes PR code**. The offline fixture in `trace-lens/docs/pr-gate/` reproduces the same block with one command.

### Challenges we ran into

- **A green check that proved nothing.** Our own Windows verification script lost its UTF-8 BOM in a refactor, so Windows PowerShell 5.1 on a non-English machine could not parse it — while the outer script still exited 0. A stranger's first run would have printed "pass" having executed nothing. The BOM is restored, a test fails if it disappears again, and the outer script now exits 1 when no inner step ran.
- **An endpoint that answers as a different model.** The public endpoint behind the optional explanation step returns `gpt-6-luna-classic` when asked for `gpt-oss-20b`, and rate-limits bursts with HTTP 402. Receipts therefore record the model that actually answered rather than the one requested, and the backoff retries transport and rate limits only — it never invents a reply.
- **A model that does not keep the protocol.** In one recorded round the model returned two JSON objects back to back. That is a protocol error with one corrective retry, and the round stays visible in `docs/agent-loop.md` instead of being quietly repaired.
- **A replay that could lie.** An offline replay that trusts its own fixtures proves nothing, so `--mode replay` rebuilds every prompt and compares `request_sha256`: change one character and it raises instead of passing.

### What we learned

The agreement between models was never in the version strings — it is in the advisory, which is why the sheet has to come from a graph walk rather than a vote. The clean precision number is structural, not evidence: an evaluator that only checks the advisories a row's label names cannot predict positive on an unlabelled row, so it is reported with its scope instead of as a headline. And once a model is inside the loop, its authority has to be bounded by tests that make it try to break the boundary, not by wording in the prompt.

### Honest boundaries

- The cases are captured real model outputs, not paying customers; the lockfile pins are scenario configuration (set to each advisory's fixed version). This is stated in the evidence pack rather than papered over.
- Award readiness requires real calibration against the same cohort; that is not claimed until the official results are published.

### What's next

- Extend the freshness clock from dependency versions to other agent-claimed facts (API contracts, config defaults) on the same graph machinery.
- Ship the gate as a reusable PR-review action beyond this demonstration repository.

## How it uses Relate

- **One persisted graph, four stores.** Single scenario (19 nodes / 19 relationships), batch audit (162 / 175), cross-answer convergence (269 / 296), and the full real OSV graph (11,023 / 50,952 / 873 vulnerabilities). The audit graph shares Alias/Ref identity keys with the OSV graph.
- **Provenance path (Q6)** is variable-length and data-driven: **111 real paths over 8 declarations, 4–6 hops**, continued through `Advisory → Alias → Ref`. Not a fixed template.
- **Hop-level time audit (Q7)** carries a real clock per hop; the first stale hop is 4,421.06 days after the real advisory publication. The source document's −365 days is a template constant (Source dated `published − 365 d`), not a measured document date.
- **Declaration drift (Q8)** joins the cited version, the lockfile pin and the advisory timeline, and resolves CVE/PYSEC aliases in the same query.
- **Convergence and blast radius (Q9/Q10)** are graph-native aggregates on 22 merged answers from nine models plus five Stack Overflow posts: cross-model convergence (two models independently cite the same born-stale `pillow==10.0.0`) and advisory blast radius (one pillow advisory turns five captured texts stale at once: four model outputs and one Stack Overflow question).
- **Fixpoint rule reasoning (Q11).** Four Datalog-style rules (source predates advisory → retrieval after publication → recursive propagation up the span tree → answer born-stale, guarded by the exact cited version) iterate to a **fixpoint: 40 derived facts, 2 iterations**, every fact carrying rule + premises. The derived set is cross-checked against the independent Cypher Q8 computation. Then **R5 solves a minimum set cover** over producer→stale-source paths and **R6 verifies the plan blocks every derived answer**: 8 independent review chains need 8 cuts, but a **shared collector needs one cut to cover all 8 answers**. A per-answer boolean cannot express "fix the collection layer once" — this is constrained optimisation on the graph.

## Setup and run（贴在 Description 末尾或 "Try it out" 说明里）

> 下文 `python -m tracelens.*` 的 `python` 指上面创建的 venv 解释器；未激活 venv 时显式写 `.venv/Scripts/python`（POSIX: `.venv/bin/python`），系统 `python` 缺少 `relate` 依赖。

```bash
git clone https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate.git
cd tracelens-claim-freshness-gate/trace-lens
python -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"   # POSIX: python3 -m venv .venv && .venv/bin/python -m pip install -e ".[dev]"
.venv/Scripts/python -m tracelens.scan --text real-traces/scan/pr-answer.txt --lockfile real-traces/scan/requirements.lock --passport real-traces/scan/osv-batch-passport.json --store real-traces/scan/scan.rl --out docs/scan-verdict.json
.venv/Scripts/python -m tracelens.eval --out docs/eval-verdict.json
```

零安装在线图：https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/
离线副本：双击 `trace-lens/docs/graph-explorer.html`，四张持久化 store 直接在浏览器里查；无服务器、无 API key、无注册。

## Demo video

视频文件已生成：`trace-lens/demo/tracelens-demo.mp4`（**120 秒 / 3000 帧 / 25 fps / 1600×900 / H.264，无音轨**）。八个场景由 `python demo/make_video.py` 逐帧渲染，每个数字在渲染时从已提交的判定文件读出（不手写、不改图）：① 五个来源 → 四个版本，全部 `stale at merge`；② 四个版本落在同一受影响区间，修复版本 13.0.0 在区间外；③ 22 条答案 → 17 行 → 8 条公告，只有 2 条被一个以上模型提到；④ 一张仲裁表（事实 / 钉到哪个版本 / 公告 / 几个模型 / 几条答案），多模型行高亮；⑤ 公开命中 catch-001（flask 2.3.0，公告发布后 559 天才写下，`BLOCK_MERGE_TEXT`）；⑥ `scan --explain` 的 8 份真实模型回执（含端点把 `gpt-oss-20b` 换成 `gpt-6-luna-classic` 的如实记录）；⑦ 5 轮 / 15 span 的 OTLP 瀑布，按纳秒起止真实绘制，模型提议 13.0.0、闸门接受；⑧ 一条命令离线重建全部数字（259 tests）。
**已上传（YouTube Unlisted，2026-12-08）：https://youtu.be/uTmiJV90OK0** —— 仅持链接者可看，可随时改为 Private 或删除；标题、描述、8 个时间戳章节、观众设置（非儿童内容）与 AI 披露（未使用生成式 AI）均已按本文件填好，描述内含离线复现命令与实测数字；视频无音轨，屏幕文字即全部信息。英文逐字口播稿在 `trace-lens/demo/shotlist.md`（可选配音后重传）。上传向导没有 Tags 字段，发布后在 YouTube Studio 视频编辑页 → 显示更多 → Tags 粘贴以下 23 个标签（逗号分隔）：TraceLens, Neo4j, Relate, Relate by Neo4j Hackathon, hackathon, AI agent, agentic AI, dependency security, software supply chain security, supply chain security, OSV, vulnerability management, LLM security, graph database, Cypher, GitHub Action, pull request review, Python, PyPI, claim freshness, DevSecOps, OpenTelemetry, MCP

## GitHub URL

https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate

## Built With

Python, Neo4j, Relate (embedded single-file store), Cypher, MCP (Model Context Protocol), OpenTelemetry (OTLP/JSON), Datalog-style rule reasoning, pytest, Ruff

## AI and third-party disclosure

Required by Official Rules Sections 3 and 4. Stated plainly so judges can verify it.

- **AI coding tools** were used substantially for implementation, tests, documentation and submission copy. The human author reviewed, ran and corrected every committed command and result; all reported numbers were produced by executing the committed code, not generated by a model.
- **The model outputs analysed by TraceLens are research data, not generated submission content.** They are captured verbatim from public sources (PinTrace `direct_dependencies.jsonl` and Stack Overflow) and are the *input* the tool audits. Each is attributed to its source package/model in `trace-lens/real-cases/` and `trace-lens/public-catches/`.
- **Licensing.** Third-party data: OSV advisories and PinTrace outputs are used under their public availability; the full list of upstream URLs is in each case's `source.json`. Relate and its platform package are Apache-2.0. No paid image, video or music assets are used.
- **No runtime AI call in the gate.** **The default path makes no AI call**: `scan`, `eval`, graph queries and the explorer run offline with no API key and no model call, and a test fails if `scan` calls a model without `--explain`. With `--explain`, explanation text is a **real model call** on the dependency mainline (public endpoint; receipt with `request_sha256`, `response_sha256`, `latency_ms`, model id and status): 8 receipts for 8 blocked declarations in `trace-lens/docs/scan-explain.json`. The verdict is computed before the call, so the model cannot change it; offline the flag prints one WARNING and the verdict is unchanged (checked on every `verify` run). The MCP JSON-RPC transcript (`trace-lens/docs/mcp-transcript.jsonl`) is a scripted client calling the real read-only server; no model drives it. A model may write the explanation; it cannot override a graph rejection: `scan-explain.json` records `model_cannot_change_verdict: true`, and `tests/test_guardrail.py::test_adversarial_model_cannot_release_rejected_claim` forces the same attempt through the read-only MCP guardrail (the regenerated guardrail receipt carries `model_cannot_release_rejected_claim: true`).
- **Demo video** is generated by the committed `demo/make_video.py`: every frame is drawn at render time from committed verdict files (`docs/convergence-verdict.json`, `docs/arbitration-sheet.md` source, `docs/scan-explain.json`, `docs/agent-loop.otlp.json`, `public-catches/.../scan-verdict.json`) and this run's `verify` log, so no figure on screen is typed by hand. No screen recording, no stock footage, no cloned voice, no third-party media; the narration script is in `demo/shotlist.md` and the matching caption track in `demo/voiceover.srt`. The agent-loop waterfall is drawn from the exported OTLP span timestamps, not from a layout sketch.

## Screenshots / assets（Devpost 图集，按此顺序上传）

六个文件都在仓库里，全部是本轮实跑产出的真实截图，没有示意图（第 2 张的瀑布图是脚本从 OTLP 数据画的，不是截图）：

1. `trace-lens/docs/assets/devpost-thumbnail.png`（1200×630 缩略图，三个真实计数：27,162 advisory / 93,295 声明 / recall vs labels 0.8749）
2. `trace-lens/docs/assets/agent-loop-spans.png`（**建议放第二个**：5 轮 / 15 spans 的 OTLP 瀑布，深度与宽度都从 span 树读，不手摆）
3. `trace-lens/docs/assets/devpost-01-graph.png`（在线图页首屏：19 节点 19 关系 + 导出自检 PASS）
4. `trace-lens/docs/assets/devpost-02-pr-block.png`（真实 PR #1：bot 贴出 advisory、别名链与要 pin 的版本）
5. `trace-lens/docs/assets/devpost-03-one-cut.png`（最小集合覆盖：`repair_size: 1`、`derived_answer_count: 8`）
6. `trace-lens/docs/assets/clean-vs-block.png`（同一项目：SCA CLEAN vs TraceLens BLOCK）

Devpost 图集一般只放前 5 张，按上面顺序取前 5 张即可，`clean-vs-block.png` 留作备用或贴进正文。

其他可用素材：`trace-lens/docs/scan.svg`（8 包批量 scan：声明→路径→拦截）、`trace-lens/docs/assets/q6-path.gif`（真实路径逐跳点亮）、`trace-lens/demo/tracelens-demo.mp4`（120 秒成片）。

以上资产由 `python -m tracelens.assets` 与 `python demo/make_video.py` 从已提交的 verdict 文件生成。

## 提交前自检（官方 Requirements 逐条）

- [x] 项目描述写了 use case 和"什么连接什么"（见上方 Description 全文）
- [x] Public GitHub repo + README（已建并推送）
- [x] topic `relate`（已加；`relate-neo4j-hackathon` 被 GitHub topic 目录拒绝，官方仅建议非必需）
- [x] 持久化 Relate store 在仓库里（`trace-lens/real-traces/**/*.rl`，已入仓）
- [x] 可运行代码，Relate 真的在跑（新克隆 259 测试 + scan CLI；三 OS CI 状态以仓库 Actions 页为准）
- [x] 1–2 分钟演示视频（120.0 s / 3000 帧 / 25 fps / 8 场景；已上传 YouTube Unlisted：https://youtu.be/uTmiJV90OK0，2026-12-08）
- [x] AI 使用申报（已写好，上方全文可直接粘贴）
- [x] 许可证（Apache-2.0，根目录 `LICENSE`）与可复用 composite Action（根目录 `action.yml`，自测 workflow 已在 CI 跑绿）