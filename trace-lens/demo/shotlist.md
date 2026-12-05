# Demo 视频分镜（≤120 秒，逐帧可判定）

**主线**：十个模型，22 条答案，8 个事实。同一句过期建议被五个模型说出四种版本时，数票叫它四种意见，走图叫它「一个事实，五张嘴」。

**录制方式**：终端 + `docs/graph-explorer.html` + GitHub PR #1 + `docs/EVIDENCE.md`，全部为本轮真实产物。口播给英文版（国际评委）与中文版（可选），画面字幕用英文 hook。总时长 **1:50（110 秒）**。

**已生成的成片**：`demo/tracelens-demo.mp4`（1600×900、25fps、H.264、110 秒）——由 `python demo/make_video.py` 从本轮 verdict 文件与两张真实浏览器截图重建；帧上的数字全部从文件读取，不手写。英文口播逐字稿见下方各帧；当前成片为画面+字幕版本，投稿者可在上传前自行配音。

**本轮实测数字（禁用旧数字）**：8 个真实 OSV advisory / 8 条真实模型输出声明（6 个包）/ 111 条 Q6 变长路径（4–6 跳，含 Alias/Ref 身份链）/ 8 条 Q8 漂移 / 8 条 BLOCK_MERGE_TEXT；另有 9 条真实模型输出案例 + 5 条真实 SO 问答全拦截；Q9/Q10 合并 22 条答案、10 个模型；图 19/19、162/175、269/296 与 OSV 11,023/50,952；首个已过期跳点 4421.06 天；源文档早于 advisory 365 天；93,295 行评测 precision 1.0 / recall 0.8749 / FPR 0.0；全量 passport 27,162 advisory / 13,934 包；PR #1 真实拦截 GHSA-9hjg-9r4m-mvj7 / CVE-2024-47081 / pin 2.32.4；219 passed（以本轮日志为准）。

## 帧 1（0:00–0:12）钩子：十个模型，一个事实

- 口播 EN: "Ask ten models the same dependency question. You get twenty-two answers, four different pillow versions — every one of them wrong, every one inside the same advisory. The versions disagree; the advisory does not."
- 口播 CN: "把同一个依赖问题问十个模型：22 条答案，pillow 给出四种版本，每种都错，全都落在同一条公告的受影响区间里。版本在吵，事实只有一个。"
- 展示：`pillow 5 models / 5 answers / 4 versions → 13.0.0` 与 `flask 4 models / 7 answers / 7 versions → 3.1.1` 两行，全部由 `docs/convergence-verdict.json` 的 Q10 读出，不是字幕。
- 可判定验收点：屏幕上 `5/5/4` 与 `4/7/7` 可从该 JSON 逐字段核对；`2 cited by more than one model` 与 `8 advisories` 同屏。

## 帧 2（0:12–0:26）动作：表是从图里生成的

- 口播 EN: "One command, and the sheet is generated from the graph: twenty-two answers, ten models, seventeen rows, eight advisories — and only two of those eight were cited by more than one model. That is why a vote over version strings settles nothing."
- 口播 CN: "一条命令，表从图里长出来：22 条答案、10 个模型、17 行、8 条公告——其中只有 2 条被一个以上的模型提到。所以对版本字符串投票，什么也定不了。"
- 展示：`python -m tracelens.convergence --sheet docs/arbitration-sheet.md` 的终端输出定格（`answers: 22 / models: 10 / clusters: 17 / advisories: 8 / pill+flask 两个 fixed`），随后切 `docs/arbitration-sheet.md` 前 8 行。
- 可判定验收点：四个计数与 `docs/convergence-verdict.json` 一致；表存在且由该命令可重建。

## 帧 A（0:26–0:32）大规模实测：93,295 行，对照真实 OSV ranges

- 口播 EN: "Not eight hand-picked cases: 93,295 real dependency rows, judged offline against real OSV affected ranges — precision 1.0, recall 0.8749, false-positive rate 0.0. One command reproduces it; the comparison is real ranges, not hand-labelled positives."
- 口播 CN: "不止 8 条挑选过的案例：93,295 行真实依赖记录，离线对照 OSV 真实受影响区间——precision 1.0、recall 0.8749、误报率 0.0。一条命令复跑，对照的是真实 ranges，不是人工标注。"
- 画面定格：`cd trace-lens && python -m tracelens.eval --out docs/eval-verdict.json` 的终端输出，与 `docs/eval-verdict.json` 中 `rows: 93295`、`metrics`、`fn_breakdown` 三行同屏。
- 可判定验收点：屏幕上同时可读 `93295`、`1.0`、`0.8749`、`0.0` 四个数字；文件为 `docs/eval-verdict.json`，非口播声称；`fn_breakdown` 三桶之和为 2571。

## 帧 3（0:32–0:46）图是推理主体，不是存储层

- 口播 EN: "The graph is the reasoning: one variable-length path from the agent's answer, through the retrieved document, to the version the sentence cites."
- 口播 CN: "图本身就是推理：一条变长路径，从 agent 的答案经过检索到的文档，走到那句话引用的版本。"
- 展示：打开 `docs/graph-explorer.html`，切到"批量 8 包 · scan 图"，点 **Q6 多跳溯源路径**；点击 `pv:requests:2.31.0` 节点，右侧显示它真实的 `name/version/node_id` 属性与进出边。再切"跨答案 · Q9/Q10 收敛图"，点 **Q9 跨模型收敛**：claude 与 gemini 独立引用同一个 pillow 10.0.0；点 **Q10 爆炸半径**：一条 pillow 公告波及 5 个模型的 5 条答案。
- 定格：162 节点 / 175 关系、111 条 Q6 路径（4–6 跳）全部解析成功；Q9/Q10 检查全绿。

## 帧 3b（0:46–0:50）从判定到修复方案：一刀修几条

- 口播 EN: "It doesn't just say 'stale'. It solves the repair: a minimum set cover over producer-to-source paths. Eight independent chains need eight cuts — but one shared collector needs a single cut to cover all eight answers."
- 口播 CN: "它不止说'过期'，还求解修复方案：在 producer→source 路径上做最小集合覆盖。8 条独立链要 8 刀；但若 8 个包由一个采集器统一服务，1 刀就覆盖全部 8 条答案。"
- 展示：`docs/reasoning-shared-verdict.json`，定格 `intervention_spans = ["span:shared-ret"]`、`repair_size = 1`、`derived_answer_count = 8`、`sound = true`；对照 `docs/reasoning-verdict.json` 的 8 条独立链 `repair_size = 8`。
- 一句边界：这是**共享采集层反事实拓扑**——8 个真实公告、8 份真实源文档原样复用，只改拓扑，不伪造数据。

## 帧 3c（0:50–0:56）表下面那层：同一个仓库，两个判定

- 口播 EN: "The sheet is only possible because of the layer underneath: the lockfile is clean, the sentence is not. A manifest scanner passes `requests==2.3.0`; the agent's sentence says `2.2.0 is safe`, and that sentence was already stale when it was written."
- 口播 CN: "这张表能成立，是因为下面那层：lockfile 是干净的，那句话不是。扫描器看到 2.3.0 放行，agent 说 2.2.0 安全——那句话出生时就已过期。"
- 展示：`CLEAN` 与 `BLOCK_MERGE_TEXT` 两行并排定格，配 `python -m tracelens.scan` 的真实输出（`verdict: BLOCK_MERGE_TEXT`、`sca_control: all pins clean`）。
- 可判定验收点：`docs/scan-verdict.json` 与画面一致；`sca_control` 全 clean，证明不是把 lockfile 当输入。

## 帧 4（0:56–1:08）逐跳时间审计 + 反证：不是恒真

- 口播 EN: "Each hop carries its own clock. The document was written before the advisory — it was right then. The 2026 agent that retrieved it was 4421 days late. Move only the answer clock: before publication, clean."
- 口播 CN: "每一跳都带自己的墙钟。文档写在漏洞公开之前，当时它是对的；2026 年检索它的 agent 晚了 4421 天。只改答案时间：公开前就干净。"
- 展示：点 **Q7 逐跳时间审计**，定格 `src:stale-doc.md = -365 天` 与首个 `Span = +4421.06 天`；再切 `docs/expiry-counterfactual.json` 五项全绿。

## 帧 B（1:08–1:16）真实仓库上真实发生的拦截

- 口播 EN: "This is a real block on a real repository: PR number one said 'requests 2.28.2 is safe to use'. The bot cited the live advisory, its CVE and PYSEC aliases, and the version to pin. It reads PR text only — it never executes PR code."
- 口播 CN: "这是真实仓库上真实发生的拦截：PR #1 写了'requests 2.28.2 is safe to use'。机器人贴出真实公告、CVE/PYSEC 别名和应钉版本。它只读 PR 文本，从不执行 PR 代码。"
- 画面定格：浏览器打开 https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1 ，滚到 `github-actions[bot]` 评论，同屏可读 `requests 2.28.2`、`GHSA-9hjg-9r4m-mvj7`、`CVE-2024-47081`、应 pin `2.32.4`。
- 可判定验收点：URL 栏为真实 GitHub PR 页面；评论者标注为 bot；四个字符串全部在同一帧可见；离线副本见 `docs/pr-gate/comment.md`。

## 帧 5（1:16–1:30）可复现、可探索

- 口播 EN: "Clone, run one command, open one offline file: four graphs are there, every node and edge read back from the persisted store."
- 口播 CN: "clone 后一条命令复跑，一个离线文件打开：四张图就在那里，每个节点和边都从持久化 store 读回。"
- 展示：`.\verify.ps1`（或 `bash scripts/award-verify.sh`）尾部 `219 passed` 与 `evidence verdict PASS`；回"导出自检"显示四张 store 的 sha256。
- 结尾字幕：**TraceLens · Claim Freshness Gate · The lockfile is clean. The sentence is not.**

## 帧 C（1:30–1:48）零安装：评委现在就能自己走图

- 口播 EN: "No install, no network for the viewer: the online graph is live. Search a node, click its neighborhood, query a path between any two points — judges can verify the graph themselves, right now."
- 口播 CN: "评委端零安装、零网络：在线图已经上线。搜索节点、点邻域、查任意两点路径——现在就能自己走这张图。"
- 画面定格：浏览器打开 https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/ ，在搜索框输入 `GHSA-4grg`，点一个节点展开属性，再执行一次两点路径查询；同屏显示顶部面板的 93,295 / 27,162 / PR#1 / 三 OS badge。
- 可判定验收点：URL 为 Pages 域名而非本地文件；搜索与路径查询各产生一次可见结果；首屏四个数字与 `docs/eval-verdict.json` 一致。

## 提交前一致性检查（避免旧数字回流）

- 测试数写本轮日志值（当前 219）；图写 19/19、162/175、269/296 与 11,023/50,952；批量写 8 包、真实文本写 14 条（9 模型输出 + 5 SO）。
- 评测三指标写 `docs/eval-verdict.json`：93,295 / 1.0 / 0.8749 / 0.0；覆盖写 27,162 / 13,934；PR 写 `GHSA-9hjg-9r4m-mvj7` / `CVE-2024-47081` / `2.32.4`。
- 官方 ideas 库 385 篇（非 180）。
- 全片只使用上方主线口径，不出现任何早期定位措辞。
- 不声称"原创 SCA"；只声称合并前的声明窗口与图多跳判定。
- 时间轴合计 110 秒 ≤ 120 秒。
