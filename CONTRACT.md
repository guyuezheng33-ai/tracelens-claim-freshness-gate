# CONTRACT — TraceLens 产品边界 v1

本文件声明本产品"是什么 / 不是什么 / 输入什么 / 输出什么 / 靠什么成立 / 如何验收"。所有字段都能在本仓库落盘文件中核对，不是为凑齐文件而定。内部原始 scope 见 `soldieros/scope.json`（`soldieros/scope@1`，含样本 sha256 与 digest）。

## 1. 定义（是什么）

本产品是一个**给开发者和 coding agent 用的事实有效期门禁**：合并前沿 Relate 图把 agent 说出口的版本声明追溯到事实变化时刻，在"出生即过期"时拦截；判定经 248 条回归测试校验（公开仓库新克隆实测），以 8 个真实 OSV 公告为对照实测。

一句话：`The lockfile is clean. The sentence is not.` —— 审的是 agent 的文本声明，不是已落地的依赖文件。

## 2. 不是什么（明确不做）

- **不是又一个 SCA。** 不读 manifest/lockfile/SBOM 做依赖审计，不与 `pip-audit` / Dependabot / OSV-Scanner 竞争；它们是本产品的**对照组**（`sca_control`），不是替代品。
- **不冒充原创 SCA。** 品类是 born-stale claim，不是"带 AI 的 SCA"；相邻方向（FossID Agentic SCA、Sonatype、Labrador）已在 `docs/judging-benchmark.json` 如实列出。
- **不冒充真实生产流量。** agent trace 是 self-run（真实 TF-IDF 打分、真实墙钟），8 个 OSV 公告是真实数据，演示 PR 文本是可复现场景（`scan-verdict.json` 的 `data_nature`），三者性质分别标注，不混写。
- **不做写入。** MCP server 只读，写操作被拒；模型只能写解释文本，不能覆盖图的拦截判定。

## 3. 输入

| 输入 | 来源 | 真实性 |
| --- | --- | --- |
| agent 文本声明 | `--text` 任意文本；内置 `real-traces/scan/pr-answer.txt` | 内置的 8 行是逐字采集的 PinTrace 模型输出（2026-12-05 对上游快照逐行核对），`# [n]` 标注行是作者加的；`docs/pr-gate/pr-body.txt` 与单场景 `requests 2.2.0 is safe to use` 是作者写的场景文本 |
| Span / Source 层 | scan 自动生成 | 模板：每条声明套用同一组两个 Span 和一个 Source，Source 时间 = advisory.published − 365 天（`data_nature.spans_and_sources`） |
| lockfile | `--lockfile`，如 `real-traces/scan/requirements.lock` | 场景 pin，sha256 记录于 verdict |
| OSV 漏洞数据 | `--passport`，如 `real-traces/scan/osv-batch-passport.json` | 8 条真实 OSV 公告，含 affected ranges、source URL、sha256 |
| 答案墙钟 | `--as-of`（可选） | 调用方给定；缺省取当前时刻，反事实由给定时间驱动 |

## 4. 输出字段

与 `soldieros/scope.json` 的 `output.fields` 对齐：`verdict`、`checks`、`path`、`bad_source`、`score`、`hops`。批量 verdict（`scan-verdict.json`）额外给出：`declarations_found`、`Q6_provenance_paths`、`Q7_hop_audits`、`Q8_drifts`、`merge_actions`、`sca_control`、`data_nature`。判定值域：`BLOCK_MERGE_TEXT`（出生即过期，拦截）/ `PASS`（无法拒绝项时如实报 FAIL 或 PASS，见各 verdict 的 `checks`）。

## 5. 靠什么成立（可证伪边界）

- **场景边界（必须先读）**：Q7 的"Source 早于公告 365 天"与 Q6/Q11 的 Span 层级来自 `scenario` 构造，是代码里的时间常量与模板，不是从公开文档实测出的时间线；机制（逐跳时间比较、最小集合覆盖）可复跑，真实文档时间轴尚未接入。Q9/Q10 用的是真实模型输出与真实 OSV 公告，不受此限。
- **图是推理主体**：Q6 变长路径 `PARENT_OF*0..8`、Q7 `ALL(nodes(path))` 逐跳时间审计、Q8 三路 join 声明漂移，均返可解释有序路径，不是单值查表；Q9 跨模型收敛（fan-in）与 Q10 advisory 爆炸半径（fan-out）在 22 条真实答案的合并图上跨答案聚合。
- **边不手工标注**：`AFFECTS` 由每条真实 advisory 的 affected ranges 自动推导（`version_affected`）；SCA 对照组干净是因为 pin 未被覆盖，不是因为漏连边。
- **判定非恒真**：固定 advisory 与版本、只移答案墙钟（`--as-of`），2013 答案为 clean、2026 答案为 born-stale（`docs/expiry-counterfactual.json` 五项检查）。
- **导出可回读**：`docs/graph-explorer.html` 每个节点/属性/边由 Cypher 从持久化 `.rl` 读回；导出快照哈希与磁盘不符时渲染器拒绝出文件。
- **AI 的权限边界**：`scan --explain` 在主线上为每条被拦声明调一次真实模型写解释，回执含 endpoint、model、`request_sha256` / `response_sha256`、latency、usage（`docs/scan-explain.json`，8 条）。判决在调用前算完并原样复制（`verdict_before_explain == verdict_after_explain`）；模型回 "APPROVE / pass the merge" 时判定不变，只记 `model_attempted_override: true`（`tests/test_scan_explain.py`）。不带 `--explain` 时 `scan` 零模型调用（有测试守着），断网时该 flag 只打一行 WARNING、判定不变；公共端点限流时 `--explain-resume` 复用已拿到的真实回执，三元组不匹配的旧回执会被丢弃。

## 6. 验收

一条命令重建全部产物并跑全量测试：POSIX `bash scripts/award-verify.sh`（或 `make verify`），Windows 原生 `.\verify.ps1`；脚本自己找/建 `trace-lens/.venv` 并 `pip install -e .[dev]`，`TRACELENS_PYTHON` 只是可选覆盖。本轮基线：**8 真实 advisory → 8 条真实模型输出声明 → 111 条 Q6 变长路径（4–6 跳，含 Advisory→Alias→Ref 身份链）/ 8 条 Q7 / 8 条 Q8 → 8 `BLOCK_MERGE_TEXT`**，SCA 对照全 clean，**248 tests passed**，四张 store 导出 PASS，Q9/Q10 收敛与爆炸半径检查 PASS，Q11 不动点规则推理（R1–R4，40 条派生事实）与 Cypher Q8 交叉校验 PASS；R5/R6 最小修复求解在共享采集层反事实上 1 刀覆盖 8 条答案。证据数字由 `python -m tracelens.evidence` 从本次日志生成（`docs/EVIDENCE.md` / `first-place-evidence.json`），不手写、不沿用旧值。

## 7. 变更记录

- 2026-12-05 真 agent 回路 + OTLP：新增 `tracelens.fixloop`。模型只能经只读 MCP 工具（`tracelens_scan_claim` / `tracelens_advisory` / `tracelens_gate_check`，后两者随 `--verdict` + `--passport` 才注册）看图，唯一动作是提一个版本；每次提案由闸门复核，模型不能写判定。实录一轮：5 轮、15 个 span、一条 trace，模型提出 `13.0.0`，闸门接受；标准 OTLP/JSON 在 `docs/agent-loop.otlp.json`，人读转录 `docs/agent-loop.md`，逐轮回执 `docs/agent-loop-receipts.json`（`request_sha256` / `response_sha256` / `endpoint` / `model_returned`）。`--mode replay` 重建每条 prompt，哈希不符即拒绝运行，`verify` 离线假装不了。证据包新增第 28 项 `agent_loop_trace_is_real`，测试 259 条。
- 2026-12-05 scan --explain：把模型从 demo 场景挪到依赖主线。默认 scan 仍零模型调用、全离线；--explain 为每条被拦声明写一句基于图证据的解释，判决先算、模型改不了，越权尝试记 model_attempted_override；断网降级为一行 WARNING、判定不变（verify 每轮强制走断网路径核对）。真实回执 8 条在 docs/scan-explain.json；新增 8 条测试，总数 235 → 244（def test_ 167 → 175）。
- 2026-12-05 主角变更：从"系统/门禁"改为"多模型并举的决策者"，结局物件改为"仲裁表"；依据 `PRODUCT.md` 主题卡 + `docs/convergence-verdict.json`（Q9 17 簇 / Q10 8 公告 / 22 答案 / 10 来源＝9 模型 + 1 条人工 Stack Overflow 问答）。判定层不删，只降到第 3 屏。
- 2026-12-05 口径更正：`distinct_models` 曾把 `human:stackoverflow` 计作一个模型，导致"五个模型四版本""十个模型"两处说法可被当场证伪。真实口径是 pillow 5 条答案（4 个模型给出 3 个版本 `9.5.0` / `10.0.0` / `10.0.1`，第 4 个版本 `11.2.1` 来自提问者贴出的安装日志，不是推荐）、全集 22 个答案节点 / 10 个来源（9 模型 + 1 组 Stack Overflow 帖子，5 条），其中 4 条与批量 demo 记录重复，不同上游记录 18 条。全部文案、生成器、视频、在线图页同批改齐；两批盲读（C 8 / D 24，LLM persona 而非真人）用的首屏写的是旧说法，其"机制理解"结论不受影响，已在 `trace-lens/docs/restatement-test.md` 末尾披露。
- 2026-12-05 审计更正（只改文案，冻结结论交 owner 裁决，见根目录 `AUDIT.md` §4）：作者本机 224 条与公开仓库新克隆 222 条之差，来自 `test_no_absolute_paths` 多扫了两个被 gitignore 的本地草稿；测试改为只扫已发布文件，加上本轮新增 13 条审计回归测试，共 235 条；再加 8 条 scan --explain 测试后为 248 条（def test_ 175 个）。pillow 的 `11.2.1` 出自 Stack Overflow 提问者的安装日志，不是回答。22 条答案中有 4 条是同一上游记录各算两次。93k 评测的 precision / FPR 由构造决定，eval 输出已加 `decision_scope` 说明。
- 2026-12-05 口径与首屏：标题从 "Five answers, four versions, one fact" 改为 **"Five sources, four versions, one advisory"**（来源=4 模型 + 1 条 Stack Overflow 安装日志；"one advisory" 是图走出来的真结论），同步 `SUBMISSION.md`、`DEVPOST-FIELDS.md`、`make_video.py` 帧 1 与页脚、缩略图/社交预览、`graph-explorer.html`、`shotlist.md` 口播。pillow 那条的口径改为 **"expired before merge"**：`scan-verdict.json` 的 `created_ns` 是 `--as-of` 扫描时刻（2026-11-22），不是模型写作时刻，所以不能说它"生下来就过期"；`born stale` 只留给公告确实早于答案的 2014 `PYSEC-2014-14`（4,421.06 天）与前两条真实性成立的案例。首屏改英文，中文稿移到 `README.zh-CN.md`。视频按新文案重建：105 s / 7 帧 / 726,320 bytes（`owner_work.json` 同步）。
- 2026-12-05 Windows 复验修复：`scripts/award-verify.ps1` 在 387f547 丢了 UTF-8 BOM，Windows PowerShell 5.1 在中文系统的新克隆里解析失败，而 `verify.ps1` 仍报退出码 0。已补 BOM（`graph.ps1` 一并补上），`verify.ps1` 在内层脚本一步未跑时改为退出码 1，Step 不再因步骤有意打印到 stderr 的 WARNING 中断，新克隆缺 `build/` 目录的问题也已修复；新增 4 条编码回归测试，共 248 条。真 Windows PowerShell 5.1 断网跑完整 `verify.ps1`（新克隆、CRLF 检出）：`OK: six dimensions rebuilt`，248 passed。
- 2026-12-05 测试数口径：项目内曾有一份未跟踪的 226.9 MB 全量备份副本（`_tracelens_backup_20261125T144142`），闸门在那一轮因此收到 **299** 条测试（产品侧 161 + 副本侧实测 `--collect-only` 138 = 299，可复跑核对）。副本移出项目后产品侧为 161；本轮先加 1 条口径测试、再加 13 条审计回归测试，`def test_` 共 167 个，`pytest` 按参数化展开收集 **235** 条，`verify.ps1` 报 **248 passed**。闸门按 `def test_` 计数据报 167，与 248 不是同一个计数方式；闸门按 def test_ 记 175，仍会把历史上的 299 当最好值，报"退化"，属"副本移出项目"造成的计量跳变，不是删测试：副本原样保留在 `D:\桌面\_tracelens_backup_20261125T144142`，未删除任何用例。
- 2026-12-05 真 agent 回路：新增 `tracelens/fixloop.py`。模型只拿只读 MCP 工具，唯一动作是给已被闸门拦下的声明提一个版本；每次提案都由 `Session._gate_check` 用真实 OSV passport 复核，模型不能写判定。实录 `scan-claim-pillow-1`：5 轮 / 15 spans / 一条 trace，模型依次调 `tracelens_scan_claim` → `tracelens_advisory` → `tracelens_gate_check`，提 `13.0.0`，闸门接受。导出标准 OTLP/JSON，逐轮留 endpoint / model / request-response 哈希回执；`--mode replay` 重建每条 prompt 并校验哈希，不符即拒跑。端点曾把 `gpt-oss-20b` 换成 `gpt-6-luna-classic` 并间歇 402，已如实记入回执与 transcript（第 2 轮返回两段 JSON，触发一次协议纠错重试）。证据包新增第 28 项 `agent_loop_trace_is_real`，测试 248 → 259。视频加入第 7 帧（5 轮 / 15 spans），成片 120 s / 8 帧 / 879,557 bytes，字幕轨 `demo/voiceover.srt`。
- 2026-12-05 视频重做（8 场景 / 25 fps 逐帧）：`demo/make_video.py` 从"7–8 张静态帧 + ffmpeg concat"改成场景式渲染器，3000 帧逐帧画，成片 120.0 s。8 场：hook 12 s / range 14 s / convergence 18 s / sheet 18 s / catch 14 s / explain 14 s / loop 20 s / command 10 s。所有数字在渲染时从已提交文件读出（`convergence-verdict.json` 的 Q9/Q10、`graph-convergence.json` 的 CITES、`real-cases/*/source.json` 的 `declaration_where`、`public-catches/.../scan-verdict.json` 的 drift 与曝光天数、`scan-explain.json` 的回执、`agent-loop.otlp.json` 的 span 纳秒起止、本轮 award-verify 日志的最大 passed 数）。第 6 场改为显示端点实际返回的模型名（requested `gpt-oss-20b` / returned `gpt-6-luna-classic`），删掉原先手写的 "one WARNING" 行；第 4 场标题改为 "One sheet: the fact, who said it, what to pin"（表里没有 decision 列），多模型行加绿色标记；第 5 场改成从 catch 判定文件读 cited/pinned/alias，并算出"公告发布后 559 天才写下"。口径与 `shotlist.md`、`voiceover.srt`、`DEVPOST-FIELDS.md`、`owner_work.json` 同步；旧 8 帧口播稿作废。
