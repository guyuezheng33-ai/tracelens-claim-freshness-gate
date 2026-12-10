# Devpost 提交字段（可直接复制粘贴）

> 每个 `##` 标题下面的正文就是对应输入框的内容，已内联全部实测段落，不需要再回源文件拼接。（仓库根目录的旧 `SUBMISSION.md` 草稿已在清理 commit 4d2998b 删除、不再被 git 跟踪，其 AI 披露并入本文件 "AI and third-party disclosure" 一节；`trace-lens/docs/SUBMISSION.md` 是被 `.gitignore` 忽略的本地旧草稿，不会推送、勿用勿提交，现行提交材料以本文件为准。）
> 仓库已公开：https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate （topic `relate` 已加）。
> 仍需本人操作的事项见根目录 `OWNER-TODO.md`（视频上传、冻结口径裁决、Devpost 提交等）。

## Title

TraceLens — Five sources, four versions, one advisory

## Tagline / short description

Four models and one Stack Overflow post named four versions of the same package — all four now inside the same affected range. TraceLens walks a Relate graph to decide which answers describe the same fact, whether that fact still holds, and which version to pin — then hands you one arbitration sheet: the fact, who said it, what to pin.

## Description / About the project

**The one-line version.** Your agent writes `pillow==10.0.0` in a PR comment. The lockfile is clean, Dependabot is green — and the advisory that makes that sentence wrong already exists. TraceLens reads the sentence, walks a Relate graph to the advisory, and decides at merge time: `BLOCK_MERGE_TEXT`, pin `13.0.0`. The model writes the prose. The graph writes the verdict.

### 60-second judge path

1. **Watch the 103-second demo** attached to this submission (the Devpost video field): real product screens, the real PR #1 block, and real graph walks — narrated in English with burned-in captions.
2. **Explore in the browser with zero install:** <https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/> — the shipped 11,023-node OSV graph plus the 19 / 162 / 269-node audit stores; click any node and use the Q6/Q9 highlight modes.
3. **Run the real Relate store yourself** — a read-only Cypher console over the persisted `.rl` file, using the same embedded Relate library the gate uses:

```bash
git clone https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate.git
cd tracelens-claim-freshness-gate/trace-lens
python -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"   # POSIX: .venv/bin/python
.venv/Scripts/python -m tracelens.ask --store real-traces/scan/scan.rl --cypher "MATCH (a:Answer)-[:ASSERTS]->(c:Claim)-[:CITES]->(v:PkgVersion)<-[:AFFECTS]-(ad:Advisory) RETURN a.answer_id AS answer, v.name AS package, v.version AS claimed, ad.id AS advisory, ad.fixed AS fixed_version"
```

The last query returns the eight captured agent claims straight from the store — flask 3.0.3 → GHSA-4grg-w6v8-c28g (fix 3.1.1), pillow 10.0.0 → GHSA-22hg-r758-rrw9 (fix 13.0.0), requests 2.31.0 → GHSA-9hjg-9r4m-mvj7 (fix 2.32.4), and five more — with no network and no key. `ask` opens the store `read_only=True` and refuses write clauses, so the evidence cannot be mutated.

> **What the browser page is (honest scope):** the online explorer is a self-contained render of **Cypher exports taken from the persisted Relate `.rl` stores at build time** (inlined JSON plus client-side filtering/highlighting). It is **not** a Relate WebAssembly engine computing Cypher in the browser. For live, arbitrary read-only Cypher against the real store, use `python -m tracelens.ask` above.

> **Real vs constructed, stated up front:** the OSV advisories (873 in the full graph), the 9 model outputs + 5 Stack Overflow posts (22 answers), the PinTrace public catch and the 93,295-row evaluation are real and committed. The **Span/Source layers and the "source published 365 days before the advisory" timestamp are a scenario template** (the PinTrace outputs carry no retrieval trace), and the **8-vs-1 minimum-cut topology is a constructed counterfactual**; the graph mechanisms themselves — variable-length paths, per-hop clock, set cover — are real and re-runnable. Details: `CONTRACT.md` §5 and `docs/scan-verdict.json` → `data_nature`.

**Where the five official judging criteria land** (Devpost Rules §5, updated 2026-11-24; each row is a file you can open, not a claim):

| Official criterion (points) | What it looks like here |
|---|---|
| **Relate & connected context (30)** | The main use case is a graph walk, not a table join: `Answer → Claim → PkgVersion ← Advisory → Alias → Ref`, with **111 real 4–6 hop provenance paths** over 8 declarations, shared Alias/Ref identity across the four stores and the **11,023-node / 50,952-edge real OSV graph (873 vulnerabilities)**. Judges can follow the instructions, run the project and explore it with Relate working as described — the 60-second path above runs the real embedded store, and the online explorer renders the same persisted data. |
| **Functionality & completeness (25)** | The full loop works offline: graph build → provenance → hop clock → drift → convergence → fixpoint rules → minimum set cover → merge gate → PR bot → read-only MCP server → evidence pack. **28 evidence checks PASS, 259 tests**, four graph exports PASS; **8/8 captured declarations BLOCK**, plus 9 real model outputs and 5 real Stack Overflow cases. A real agent loop (5 rounds / 15 OTLP spans) proposes `13.0.0` and the gate accepts, while tests force the model to try to release a blocked claim and fail (`gate_decides: true`, `model_can_override: false`). |
| **Usefulness (20)** | It blocks a real public model output — `flask 2.3.0` from PinTrace line 146, written 559 days after its advisory (`public-catches/catch-001-minimax-flask-230/`) — and the live PR #1 bot blocks `requests 2.28.2` → pin `2.32.4` against GHSA-9hjg-9r4m-mvj7. The intended user is anyone signing off on multi-model dependency advice; the output is one arbitration sheet — fact, who said it, evidence path, version to pin (`docs/arbitration-sheet.md`). Run it on your own text: `python -m tracelens.scan --text <file> --lockfile <lock>`. |
| **Documentation & reproducibility (15)** | One command rebuilds every number (`.\verify.ps1` / `make verify`); demo-video figures are read from committed verdict files at render time. A fresh public clone runs `pytest` (259 passed) and the scan/eval/ask commands offline; the 93,295-row evaluation is reproducible from a committed 0.70 MB slice, and every headline number is regenerated by committed code. |
| **Creativity (10)** | The unit being judged is a *sentence*, not a manifest: a package is "clean" while the agent's sentence about it is already illegal — a gap a manifest scanner cannot see by construction (`docs/scan-verdict.json` → `sca_control`). The graph turns 22 disagreeing answers into one advisory-backed fact and solves "cut the shared collector once" (8 vs 1) as minimum set cover. |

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

**当前推荐成片（v6.3 pageis 修复版，2026-12-10 晚；文件名仍为 tracelens-demo-v6.mp4；线上 YouTube Unlisted：<https://youtu.be/r3bhrClsV1g>）：`trace-lens/demo/tracelens-demo-v6.mp4`（103.2 秒 / 25 fps / 1600×900 / H.264 yuv420p + AAC 48 kHz 立体声 / 6,136,778 字节 ≈ 5.85 MB，SHA256 `76118C73405206E424323C367E2213983859C643BD0F3DC39E935F4B410AC3BF`；v6.3 仅修复 Export self-check 信任锚两处 “pageis” 粘连错别字：s2-home 改用修复后真实重截的 `assets/home-fixed.mp4`（tab0 convergence，0–13s 沿用旧录屏顶部、13–18s 切修复静态帧），s6 改用官方脚本重截的 `assets/ui-scan-selfcheck.png`（tab2 scan，store hash 9d21dc…36f4 不变）；旁白/字幕/时长/时间轴/音轨与 v6.2 完全一致，音轨直接复用 v6.2 AAC 流；14 段云端神经 TTS 英文旁白 + 12 条逐 cue 对齐烧录英文字幕；v6.2 仅修正结尾复现卡 S7 的两条命令（clone 后正确进入 `tracelens-claim-freshness-gate/trace-lens` 再建 venv；安装改用 `.[dev]` 以包含 pytest），并新增仓库根零依赖 `demo_summary.py` 使 S4 终端里的 `python demo_summary.py scan <verdict.json>` 可真实复跑；画面、旁白、字幕、时长与时间轴与 v6.1 完全一致，音轨直接复用 v6.1 的 AAC 流；v6.1 曾把三处证据静态图改为固定机位以消除逐帧抖动、并把 PR 段与自检段各拆成两个静态剪辑片段，总时长与 14 段旁白窗口不变；真源 `demo/v4/vo_script_v6.json`，渲染器 `demo/v4/build_video_v6.py`，混音 `demo/v4/make_voiceover_v6.py`）。** v6 以**真实产品画面为主体**，不是字幕页：Playwright 驱动系统 Chrome 对同一 graph explorer 的英文本地构建（`docs/graph-explorer.html`，由 `tracelens/graphexplorer.py` 从持久化 Relate `.rl` store 渲染、file:// 打开；英文 UI 已于 2026-12-09 随 commit 29017e6 推送并由 GitHub Pages 部署上线（在线版与本地录屏数据/交互一致；push 后 CI 在 Ubuntu/macOS/Windows 三 OS 全绿））做真实点击/滚动录屏（S2/S3/S5），真实 GitHub PR #1 截图用两个固定机位（S1a 声明 / S1b Bot 拦截，静态无运镜），真实 CLI 输出高保真重绘（S4，画面内标注 "real output re-rendered for readability"，命令与数字均来自实跑），真实“导出自检 7/7 PASS + sha256”面板截图用两个固定机位（S6a 七项 PASS / S6b sha256 校验，硬切），结尾复现命令卡片（S7）。渲染器（Pillow + ffmpeg rawvideo 管道，逐帧叠加底部字幕栏）、混音脚本、全部真实素材（`demo/v4/assets/`：record-ui.mp4、scan-sample.mp4、ui-*.png）、录屏脚本（`record_ui.js`）、TTS 真源与云端 URL（`vo_script_v6.json` / `vo_urls_v6.json`）均已归档，可从仓库重新合成；每个数字仍来自已提交判定文件/实跑输出，不手写、不改图。八个内容段落时间轴（全局；其中 ①② 与 ⑦ 各由两个固定机位剪辑片段构成，共 9 个渲染片段，时间边界不变）：① 0:00.0–0:06.4 真实 PR #1 里 agent 声明 "requests 2.28.2 is safe to use"；② 0:06.4–0:15.4 github-actions Bot 拦截（2.28.2 落在脆弱区间→pin 2.32.4，GHSA-9hjg-9r4m-mvj7 / CVE-2024-47081 / PYSEC-2026-1872）；③ 0:15.4–0:33.4 英文 graph 首屏指标（93,295 行 / recall 0.8749 vs PinTrace / precision 1.0、FPR 0.0 label-scoped / 27,162 advisories / 13,934 packages）→ 269 节点 296 关系收敛图；④ 0:33.4–0:47.2 Q6 单场景多跳溯源（provenance 大图→6 跳高亮路径卡→节点属性与 Connections 面板；Q6=111 条 provenance 路径，hops 分布 {4:8,5:89,6:14}）；⑤ 0:47.2–0:58.1 真实 scan 终端（8 条 merge_actions、Q6=111、红色 BLOCK_MERGE_TEXT；该镜头无烧录字幕以保护终端文字，仅旁白）；⑥ 0:58.1–1:18.1 Q9 跨模型收敛（pillow 10.0.0→GHSA-22hg-r758-rrw9 fixed 13.0.0、django 4.2.7→GHSA-2mcm-79hx-8fxw fixed 6.0.2、jinja2 3.1.2→GHSA-cpwx-vrp4-4pq7 fixed 3.1.6）；⑦ 1:18.1–1:31.7 导出自检（S6a 1:18.1–1:23.5 七项 PASS；S6b 1:23.5–1:31.7 sha256 与磁盘 Relate store 一致、259 tests、Ubuntu/macOS/Windows）；⑧ 1:31.7–1:43.2 复现命令卡片（clone/venv/pytest/scan/verify + slogan + URL；该镜头无烧录字幕，仅旁白）。YouTube 标题/描述/23 标签/7 章节与上传设置以线上视频 <https://youtu.be/r3bhrClsV1g> 为准（Unlisted；描述含完整章节、数字、链接、复现命令与 AI 披露，可在 YouTube Studio 编辑页复制）；v6.2 旧片 <https://youtu.be/Co5KB2pZLKc> 含 pageis 缺陷，确认 v6.3 可播后设为私有或删除。

**v3（历史版本，已被 v4 取代，勿上传；2026-12-09）：`trace-lens/demo/tracelens-demo-v3.mp4`（112.56 秒 / 2814 帧 / 25 fps / 1600×900 / H.264 / 约 5.8 MB，无音轨）。** 十个场景由 `python demo/make_video.py` 逐帧渲染，每个数字在渲染时从已提交的判定文件读出（不手写、不改图），顺序为：① hook：五个模型对 pillow 给出四个版本，全部 `stale at merge`；② 真实离线 `scan` 终端：一条命令扫描 8 条捕获声明，给出 `graph_verdict=PASS`、8 条 merge_actions 与红色 `BLOCK_MERGE_TEXT`（PIL/yaml/flask 三条 reject）；③ 一条真实 Q6 路径：pillow 10.0.0 的 7 节点 / 6 跳（hops 按边数计，与全文 "4–6 hops" 口径一致）Span→Span→Source→PkgVersion→Advisory→Alias→Ref，边类型真实；④ 在线 Relate 收敛图真实页面（269 节点 / 296 关系 / 8 公告，Ken Burns 运镜）；⑤ 四个版本同处一个 affected range、fix 13.0.0；⑥ 一张仲裁表（22 answers → 17 clusters → 8 advisories，多模型行高亮）；⑦ 真实 PR #1 页面，github-actions Bot 贴出 requests 2.28.2→2.32.4 的拦截评论；⑧ `scan --explain` 的 8 份真实模型回执（含端点把 `gpt-oss-20b` 换成 `gpt-6-luna-classic`、`model_cannot_change_verdict=true`）；⑨ 公开命中 catch-001（flask 2.3.0，公告发布后 559 天才写下，SCA 干净 pin 与句子过期的对比）；⑩ 一条命令离线重建全部数字（259 tests、per-answer cuts 8 vs shared-collector 1、22→17→8）。

**上传状态（owner 本人操作，助手不代传）：** **当前线上提交版为 v6.3（pageis 修复版）：<https://youtu.be/r3bhrClsV1g>，Unlisted，2026-12-10 上传，103.2s / 7 章节 / 23 标签 / Science & Technology / English / 允许嵌入；已在 YouTube 在线版真机复验（下载 720p 转码抽帧：0:30 与 1:28 蓝框均为正确 “page is”，AAC 音轨与音量正常，全片无黑帧花屏）。** 历史上传：v6.2 <https://youtu.be/Co5KB2pZLKc>（含 pageis 缺陷，确认 v6.3 可播后设私有/删除）；v1 <https://youtu.be/uTmiJV90OK0>（120 秒 / 8 场景无声旧版，2026-12-08，仅历史保留）。YouTube 不能替换已上传文件，故 v6.3 为全新视频；v3/v4/v5 均为历史版本，勿传（v4 无声 79.2s 已被 v6 取代）。v6.3 上传物料（标题 / 描述 / 7 个 YouTube 章节 / 23 标签 / 上传设置）以线上视频 <https://youtu.be/r3bhrClsV1g> 为准，可在 YouTube Studio 编辑页复制；v6 的 12 条英文字幕已烧录在画面内（旁白与字幕同源 `vo_script_v6.json`，逐 cue 对齐），无需额外上传 SRT；旁白为 14 段云端神经 TTS（通用合成音色，非真人录音、非真人声纹克隆，Devpost AI 披露已如实写明）。官方明确 "a screen share is fine"，v6 的 graph 段即真实浏览器 screen-share 录屏（本地英文构建）。

**v1 历史上传信息（保留）：** 标题、描述、8 个时间戳章节、观众设置（非儿童内容）与 AI 披露（未使用生成式 AI）均已按物料填好；上传向导没有 Tags 字段，发布后在 YouTube Studio 视频编辑页 → 显示更多 → Tags 粘贴以下 23 个标签（逗号分隔）：TraceLens, Neo4j, Relate, Relate by Neo4j Hackathon, hackathon, AI agent, agentic AI, dependency security, software supply chain security, supply chain security, OSV, vulnerability management, LLM security, graph database, Cypher, GitHub Action, pull request review, Python, PyPI, claim freshness, DevSecOps, OpenTelemetry, MCP

## GitHub URL

https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate

## Built With

Python, Neo4j, Relate (embedded single-file store), Cypher, MCP (Model Context Protocol), OpenTelemetry (OTLP/JSON), Datalog-style rule reasoning, pytest, Ruff

## AI and third-party disclosure

Required by Official Rules Sections 3 and 4. Stated plainly so judges can verify it.

- **AI coding tools** were used substantially for implementation, tests, documentation and submission copy. The human author reviewed, ran and corrected every committed command and result; all reported numbers were produced by executing the committed code, not generated by a model.
- **The model outputs analysed by TraceLens are research data, not generated submission content.** They are captured verbatim from public sources (PinTrace `direct_dependencies.jsonl` and Stack Overflow) and are the *input* the tool audits. Each is attributed to its source package/model in `trace-lens/real-cases/` and `trace-lens/public-catches/`.
- **Licensing.** Third-party data: OSV advisories and PinTrace outputs are used under their public availability; the full list of upstream URLs is in each case's `source.json`. Relate and its platform package are Apache-2.0. No paid image, video or music assets are used.
- **No runtime AI call in the gate.** **The default path makes no AI call**: `scan`, `eval`, graph queries and the explorer run offline with no API key and no model call, and a test fails if `scan` calls a model without `--explain`. With `--explain`, explanation text is a **real model call** on the dependency mainline to the public OpenAI-compatible endpoint `https://text.pollinations.ai/openai` (requested model `gpt-oss-20b`; the model actually answered is recorded per receipt as `model_returned`, because the public endpoint may route to a different model and rate-limits bursts with HTTP 402). The default endpoint needs no API key and the merge gate itself makes no model call; to point the optional model steps at another OpenAI-compatible service, set `TRACELENS_LLM_ENDPOINT` and `TRACELENS_LLM_MODEL` (the client reads both; the default public endpoint is keyless). Each call carries a receipt with `endpoint`, `model_requested`, `model_returned`, `request_sha256`, `response_sha256`, `latency_ms`, model id and status: 8 receipts for 8 blocked declarations in `trace-lens/docs/scan-explain.json`. The verdict is computed before the call, so the model cannot change it; offline the flag prints one WARNING and the verdict is unchanged (checked on every `verify` run). The MCP JSON-RPC transcript (`trace-lens/docs/mcp-transcript.jsonl`) is a scripted client calling the real read-only server; no model drives it. A model may write the explanation; it cannot override a graph rejection: `scan-explain.json` records `model_cannot_change_verdict: true`, and `tests/test_guardrail.py::test_adversarial_model_cannot_release_rejected_claim` forces the same attempt through the read-only MCP guardrail (the regenerated guardrail receipt carries `model_cannot_release_rejected_claim: true`).
- **Demo video (v6.3, current pageis-fixed cut; live: https://youtu.be/r3bhrClsV1g)** is a real-product walkthrough, not a slideshow. The graph shots (S2/S3/S5) are a real Playwright-driven Chrome screen recording of the English build of the same explorer (`trace-lens/docs/graph-explorer.html`, rendered by `tracelens/graphexplorer.py` from the persisted Relate `.rl` stores, with the 7/7 export self-check visible); it is opened locally via `file://`; the English UI was pushed in commit 29017e6 and deployed to GitHub Pages on 2026-12-09 (CI green on Ubuntu/macOS/Windows), so the live explorer and this recording carry the same data and interactions. The recording performs real clicks on the Q6/Q9 mode buttons and the node inspector; only the bottom caption bar, chapter tag and — for image scenes — a browser frame are overlaid, so no product pixels or data are changed. The PR section (S1) uses two locked-off static framings of the real PR #1 screenshot `docs/assets/devpost-02-pr-block.png` (S1a the agent claim, S1b the bot block comment; a fixed crop pasted identically on every frame, so there is no Ken Burns jitter). The terminal shot (S4) is a high-fidelity re-render of the real `scan` output (commands and figures from this run's committed verdict files / real outputs; labelled on screen "real output re-rendered for readability"). The self-check section (S6) uses two locked-off static framings of the real explorer self-check screenshot (S6a the seven PASS rows, S6b the sha256 match box), hard-cut on the narration. The compositor `demo/v4/build_video_v6.py`, the real footage under `demo/v4/assets/`, the recording script `demo/v4/record_ui.js` and the SRT generator `demo/v4/gen_srt.py` are all archived in the repo and re-renderable (verified: scripts compile, all assets resolve, a scene renders end-to-end, and the regenerated SRT is byte-identical to `demo/voiceover.srt`). The current cut is **v6.3** (`demo/tracelens-demo-v6.mp4`, 103.2 s, 6,136,778 bytes, SHA256 `76118C73405206E424323C367E2213983859C643BD0F3DC39E935F4B410AC3BF`, 8 content sections rendered as 9 clips; the PR and self-check sections each use two locked-off static framings; v6.3 re-captures the two Export self-check frames that had a glued "pageis" typo, with narration/captions/timeline/audio unchanged): it carries 14 segments of **cloud neural-TTS narration** (a generic synthetic voice chosen by the owner; it is **not** a human recording and **not** a clone of any real person's voice), with 12 burned-in English captions generated from the same per-cue script so voice, subtitle and picture are aligned shot by shot; the terminal shot and the closing card use voice only so their own dense on-screen text is never covered. There is no stock footage, no music and no third-party media; every visual is a real product screen recording, a real screenshot or a re-render of real output. The silent v4 cut (`demo/tracelens-demo-v4.mp4`, 79.2 s) remains archived. The earlier v3 (`demo/make_video.py`, PIL-rendered cards/charts from committed verdict files) and v1 (which additionally drew the agent-loop waterfall from `docs/agent-loop.otlp.json`) remain in the repo as history; the OTLP data and the agent loop remain in the repo.

## Screenshots / assets（Devpost 图集，按此顺序上传）

六个文件都在仓库里，全部是本轮实跑产出的真实截图，没有示意图（第 2 张的瀑布图是脚本从 OTLP 数据画的，不是截图）：

1. `trace-lens/docs/assets/devpost-thumbnail.png`（1200×630 缩略图，三个真实计数：27,162 advisory / 93,295 声明 / recall vs labels 0.8749）
2. `trace-lens/docs/assets/agent-loop-spans.png`（**建议放第二个**：5 轮 / 15 spans 的 OTLP 瀑布，深度与宽度都从 span 树读，不手摆）
3. `trace-lens/docs/assets/devpost-01-graph.png`（在线图页首屏：19 节点 19 关系 + 导出自检 PASS）
4. `trace-lens/docs/assets/devpost-02-pr-block.png`（真实 PR #1：bot 贴出 advisory、别名链与要 pin 的版本）
5. `trace-lens/docs/assets/devpost-03-one-cut.png`（最小集合覆盖：`repair_size: 1`、`derived_answer_count: 8`）
6. `trace-lens/docs/assets/clean-vs-block.png`（同一项目：SCA CLEAN vs TraceLens BLOCK）

Devpost 图集一般只放前 5 张，按上面顺序取前 5 张即可，`clean-vs-block.png` 留作备用或贴进正文。

其他可用素材：`trace-lens/docs/scan.svg`（8 包批量 scan：声明→路径→拦截）、`trace-lens/docs/assets/q6-path.gif`（真实路径逐跳点亮）、`trace-lens/demo/tracelens-demo-v6.mp4`（**当前推荐 v6.3（pageis 修复版，线上 <https://youtu.be/r3bhrClsV1g>），103.2 秒 / 8 内容段（9 剪辑片段，PR 与自检各两个静态机位），全英文界面 + 14 段神经 TTS 旁白 + 逐 cue 对齐烧录字幕，静态画面无抖动，6,136,778 B / SHA256 `76118C73…AC3BF`**，合成器/真源脚本/素材在 `trace-lens/demo/v4/`，真源 `vo_script_v6.json`）、`trace-lens/demo/tracelens-demo-v4.mp4`（v4 无声定稿，79.20 秒 / 7 段真实产品镜头，归档）、`trace-lens/demo/tracelens-demo-v3.mp4`（v3，112.56 秒 / 10 场景，历史版本，勿上传）、`trace-lens/demo/tracelens-demo.mp4`（v1，120 秒 / 8 场景，曾上传为 https://youtu.be/uTmiJV90OK0，现已被 v6.3 取代，仅历史保留）、`trace-lens/demo/tracelens-demo-v2.mp4`（v2，117 秒，未上传）。

以上资产由 `python -m tracelens.assets` 与 `python demo/make_video.py` 从已提交的 verdict 文件生成。

## 提交前自检（官方 Requirements 逐条）

- [x] 项目描述写了 use case 和"什么连接什么"（见上方 Description 全文）
- [x] Public GitHub repo + README（已建并推送）
- [x] topic `relate`（官方必需，已加）+ `relate-neo4j-hackathon`（官方推荐；2026-12-11 经 GitHub REST API `PUT /repos/guyuezheng33-ai/tracelens-claim-freshness-gate/topics` 全量替换成功并匿名复查 `topics=relate, relate-neo4j-hackathon`、`visibility=public`；早期“被 topic 目录拒绝”为误判，现已生效）
- [x] 持久化 Relate store 在仓库里（`trace-lens/real-traces/**/*.rl`，已入仓）
- [x] 可运行代码，Relate 真的在跑（新克隆 259 测试 + scan CLI；三 OS CI 状态以仓库 Actions 页为准）
- [x] 1–2 分钟演示视频（**v6.3 当前推荐（pageis 修复版，文件名不变）：103.2 s / 25 fps / 1600×900 / 8 内容段（9 剪辑片段，PR 与自检各两个固定机位），全英文界面 + 14 段神经 TTS 旁白 + 12 条逐 cue 对齐烧录字幕，静态画面无抖动，本地 `trace-lens/demo/tracelens-demo-v6.mp4`（6,136,778 B / SHA256 76118C73…AC3BF），真源/渲染器/混音/素材已归档 `trace-lens/demo/v4/`**；线上 YouTube Unlisted 已上传 v6.3：https://youtu.be/r3bhrClsV1g（2026-12-10，7 章节 / 23 标签，在线版真机复验 pageis 已修、音轨正常）；旧版 v6.2 https://youtu.be/Co5KB2pZLKc 含 pageis 缺陷、v1 https://youtu.be/uTmiJV90OK0 为无声历史版，均勿用于 Devpost）
- [x] AI 使用申报（已写好，上方全文可直接粘贴）
- [x] 许可证（Apache-2.0，根目录 `LICENSE`）与可复用 composite Action（根目录 `action.yml`，自测 workflow 已在 CI 跑绿）