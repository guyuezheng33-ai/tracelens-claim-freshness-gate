# TraceLens — Five sources, four versions, one advisory

[![guard: 259 tests, 3 OS](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml/badge.svg)](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/actions/workflows/tracelens.yml)

> **For whom:** the person holding dependency advice from several models who has to pick one version. **What decision:** which answers describe the same vulnerability fact, whether that fact still holds today, and which version to pin. The result is one page: fact / who said it / evidence path / version to pin.

**Sixty seconds, three links.** [Walk the 11k-node OSV graph in the browser](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/) · [read the bot blocking a real pull request](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1) · [watch the 1m43s narrated demo (v6.3)](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/tracelens-demo-v6.mp4). Everything below reproduces offline from committed data.

### A judge's 60-second tour

| Time | Open | What it shows |
|---|---|---|
| 0–10 s | [online graph explorer](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/) | the shipped 11k-node OSV graph plus the 19 / 162 / 269-node audit stores; click any node for its stored properties and edges |
| 10–25 s | [real PR #1](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1) | the bot blocking a born-stale claim: advisory, alias chain, the version to pin |
| 25–45 s | [1m43s narrated demo (v6.3)](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/tracelens-demo-v6.mp4) | narrated walkthrough with burned-in captions; every figure on screen is read from committed verdict files at render time, none typed by hand |
| 45–60 s | the metrics table below | 259 tests, 28 evidence checks, 93,295-row evaluation, receipted model calls, one OTLP agent trace |

**Four models and one Stack Overflow post named four versions of the same package; one advisory covers all four.** The four model outputs citing `9.5.0` / `10.0.1` / `10.0.0` come from the PinTrace snapshot published with arXiv 2605.06279 (May 2026), two models landing on the same version, and a Stack Overflow poster's install log shows `11.2.1`. pillow's advisory went public on 2026-10-21, after that snapshot. None of those four was wrong when it was written: the advisory did not exist yet. By the time those texts reach a merge, all four sit inside the affected range, and the fix line is `13.0.0`. Line the answers up and you get four opinions; walk the graph and you get one fact that expired while it travelled.

![TraceLens graph explorer: 19 nodes, 19 relationships, export self-check PASS](trace-lens/docs/assets/devpost-01-graph.png)

Nine models across different PinTrace tasks plus five Stack Overflow posts: twenty-two answers, resolving to 17 (package, version) rows over 8 advisories, and only 2 of those advisories are cited by more than one model. Four of the 22 answers are the same upstream record counted once in the batch demo and once as a standalone case, so the distinct upstream records are 18 (see the Counting notes in the arbitration sheet). Picking by version string decides nothing. TraceLens walks a Relate graph to decide which answers describe the same fact, whether that fact still holds, and which version to pin, then hands over one sheet you can sign. The sheet is [`trace-lens/docs/arbitration-sheet.md`](trace-lens/docs/arbitration-sheet.md), rebuilt from the graph by the command below.

First-screen restatement test: the readers are **eight personas played by two language models** (`qwen-plus`, `deepseek-chat`), **not humans**, scored by keyword matching, with the harness kept outside this repo. The shipped first screen scored 32/32 for naming the actor and the decision, 29/32 for reading the mechanism correctly, and 0/32 for filing it as a vote aggregator; the earlier copy opened with a negation and drew 37.5% vote-aggregator misreads. Method and per-panel detail: [`trace-lens/docs/restatement-test.md`](trace-lens/docs/restatement-test.md). **No human blind read has been run**, and none is claimed.

**Where the AI is, and who decides.** The audited input is itself the output of nine real models. Two places on the dependency mainline now run a real model, and neither lets it decide:

1. **`scan --explain`** makes one model call per blocked declaration (public endpoint; every call keeps `endpoint`, model id, `request_sha256`, `response_sha256`, `latency_ms`, usage). The verdict is computed before that call and copied through untouched: `tests/test_scan_explain.py::test_model_cannot_release_a_rejected_claim` feeds back "APPROVE: pass the merge", the verdict stays `BLOCK_MERGE_TEXT`, and the attempt is recorded as `model_attempted_override: true`. Default `scan` calls no model at all (a test fails if it does); offline, `--explain` prints one WARNING and keeps the identical verdict; the 8 real receipts are committed in `trace-lens/docs/scan-explain.json`, and `--explain-resume` reuses them when the public endpoint rate-limits a batch.
2. **The fix loop** (`python -m tracelens.fixloop`) gives a model the read-only MCP tools and one job: propose a version. In the recorded run the model called `tracelens_scan_claim` → `tracelens_advisory` → `tracelens_gate_check`, then proposed `13.0.0`; the gate re-checked it and accepted. A model that keeps proposing the vulnerable version gets `BLOCK_MERGE_TEXT`, not a merge (`tests/test_fixloop.py::test_model_proposal_cannot_release_a_rejected_claim`). Every step is an OpenTelemetry span with real nanosecond timestamps, exported as standard OTLP/JSON: **15 spans, one trace, 5 rounds** — `trace-lens/docs/agent-loop.otlp.json`, readable transcript in `trace-lens/docs/agent-loop.md`, per-turn model receipts in `trace-lens/docs/agent-loop-receipts.json`. Offline, `--mode replay` rebuilds each prompt and refuses to run if any prompt hash differs from the recorded turn, so `verify` proves the loop it shows is the loop that ran.

![One trace: 5 rounds, 15 spans, 3.48 s end to end](trace-lens/docs/assets/agent-loop-spans.png)

*Drawn from `docs/agent-loop.otlp.json` by `scripts/render-agent-loop.py`: depth, order and width come from the span tree, nothing is placed by hand. The model's five `llm.turn` spans are the wall clock; the tool calls and the gate check are sub-millisecond.*

The runtime guardrail enforces the same boundary (`tests/test_guardrail.py::test_adversarial_model_cannot_release_rejected_claim`). An agent can query the same graph through a read-only MCP server; writes are refused.

Two clocks, one gate. On the 2014 `PYSEC-2014-14` case the advisory precedes the answer by **4,421.06 days**, so that claim was born stale. On pillow the fact expired between answer and merge. Both are caught by the same traversal, and the verdict that decides is the one at merge time: the graph walks every version claim hop by hop, `span → retrieved source → cited version → advisory → alias`, to the moment the fact actually changed.

| Metric | Measured value (regenerated by this run, not remembered) |
|---|---|
| Regression tests | **259 passed** on a fresh public clone; three-OS CI matrix |
| AI on the mainline | 8/8 blocked declarations have a real model explanation + receipt (`docs/scan-explain.json`); the verdict does not move when the model asks to be released (`model_attempted_override`); one real agent loop (5 turns, 15 OTLP spans) reaches `13.0.0` and the gate accepts it; zero calls by default |
| Real OSV advisories | 8 in the batch, plus a full graph of 873 vulnerabilities (11,023 nodes / 50,952 edges) |
| One traversal | from "what it said" to "when it became true": 111 variable-length provenance paths (4–6 hops), rule fixpoint 40 facts / 2 iterations |
| Real input | 8 captured batch declarations + 9 real model outputs + 5 Stack Overflow questions, all `BLOCK_MERGE_TEXT` |
| Large-scale measurement | 93,295 PinTrace rows: on rows whose upstream label names a CVE, the real OSV ranges agree **87.49%** (recall 0.8749). Precision 1.0 / FPR 0.0 are not independently measured: the evaluator only checks advisories the upstream label names, so an unlabelled row cannot be predicted positive (`eval-verdict.json` → `decision_scope`). The label-free per-package cross-check is in `package_scope_check` |
| Coverage | full OSV PyPI passport: **27,162 advisories / 13,934 packages**, so any PyPI version claim can be judged offline |
| Online graph | [explore the 11k-node OSV graph in the browser](https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/) (zero install); offline copy by double-clicking `trace-lens/docs/graph-explorer.html` |

Three auditable rounds: 0.7647 (an absent version parsed as version zero, 3,228 phantom matches) → 0.6080 (fixed the rule, recovered 7 CVE aliases) → **0.8749** (added the real `resolved_version`, recovering 5,483 false negatives into true positives); precision stayed 1.0 and FPR 0.0 in all three, for the same structural reason. Per-bucket samples in `trace-lens/docs/eval-fn-samples.md`, per-round record in `trace-lens/docs/eval-history.json`.

中文版：[`README.zh-CN.md`](README.zh-CN.md)

## Three-step quickstart (clone → run → see the graph)

After the one-time `pip install`, everything is offline except the V6 model call, which degrades to a WARNING.

**No Python environment?** `python scripts/replay.py` prints the conclusions from the committed `trace-lens/docs/*.json` with the standard library only, and names the source file behind every number; no `relate` install needed.

```bash
git clone https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate.git
cd tracelens-claim-freshness-gate/trace-lens
python -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"   # POSIX: python3 -m venv .venv && .venv/bin/python -m pip install -e ".[dev]"
.venv/Scripts/python -m pytest tests -q        # 259 passed
.venv/Scripts/python -m tracelens.scan --text real-traces/scan/pr-answer.txt --lockfile real-traces/scan/requirements.lock --passport real-traces/scan/osv-batch-passport.json --store scan-preview.rl --out scan-preview-verdict.json --explain   # optional: the model writes the explanation, needs network; without --explain, zero model calls. Preview outputs only: the committed scan.rl / docs/scan-verdict.json stay untouched (the defaults would overwrite them).
start docs/graph-explorer.html                 # POSIX: xdg-open docs/graph-explorer.html
```

> Running the tests appends to the tracked `trace-lens/logs/tracelens.log`, so that file shows as modified after any test run — expected, not a regression. Windows PowerShell 5.1 has no `&&`: run the venv and pip commands on separate lines, or use Git Bash / PowerShell 7.

Windows one-liners: `.\verify.ps1` (all checks) + `.\scripts\graph.ps1` (see the graph). No server, no API key, no signup. Inside `verify`, only the V6 step goes online, asking a public model endpoint to write an explanation; when the network is down that step switches to a graph-only re-check, prints `WARNING: model endpoint unreachable`, keeps the committed model receipts, and the whole verify still passes.

> On Windows, if `python` is only the Store placeholder (`python --version` prints nothing, exit code 9009), install 3.11+ from python.org, or use `py -3 -m venv .venv`.

> Every `python -m tracelens.*` command below means the venv interpreter created above. Without the venv, spell it out as `.venv/Scripts/python` (POSIX: `.venv/bin/python`); the system `python` lacks the `relate` dependency.

**Reproduce the large-scale measurement in one command** (all 93,295 rows, ~2s): `cd trace-lens && .venv/Scripts/python -m tracelens.eval --out docs/eval-verdict.json` (POSIX: `.venv/bin/python -m tracelens.eval ...`). The result lands in `trace-lens/docs/eval-verdict.json`; if a number disagrees with a recomputation, `tests/test_eval.py` fails. What each metric means is in `decision_scope`.

![Batch 8-package scan graph: 8 declarations → 111 variable-length provenance paths (4–6 hops) → 8 BLOCK_MERGE_TEXT](trace-lens/docs/scan.svg)

*The figure above is rendered from every node and edge read back out of the persisted `scan.rl` with Cypher, rebuilt by each verification run — not a diagram.*

## Use case

**Who benefits.** Anyone who has to sign off on multi-model output: a tech lead picking which agent to attach to a team, a maintainer reconciling five agent answers in one thread, a student holding two models' advice and needing to pick one. The answers are the only artefact that survives into the next step, and they disagree.

**The exact failure (author-written scenario on a real advisory, `real-traces/provenance/scenario.json`).** The project's lockfile pins `requests==2.3.0`, so a manifest-only scanner (`pip-audit`, Dependabot, OSV-Scanner) reports **clean**. The agent's text still recommends `2.2.0`, which entered the real OSV advisory range in 2014. The scanner has no input surface for that sentence; the next agent that reads the PR does. TraceLens returns `BLOCK_MERGE_TEXT` with the public advisory URL and the version to pin instead.

**Why this is not another SCA.** SCA reads manifests, lockfiles, SBOMs and built artifacts (verified across Wiz, IBM, Safeguard and Brackets). TraceLens does not compete there: it audits the **natural-language claim** *before* it becomes a lockfile change, and judges it on a **fact clock** (when the claim's premise stopped being true) rather than on a version range. The category is **claim freshness**, not "SCA with AI": Q11's Datalog time rules and R5's minimum-repair solve operate on the claim→evidence→fact-change path, which a manifest scanner has no input surface for.

**Problem scale is external, not self-asserted.** PinTrace (arXiv 2605.06279, 1,000 Stack Overflow tasks × 10 LLMs × 267 PyPI libraries) measures that **36.70%–55.70%** of tasks specify a version with a known CVE, **62.75%–74.51%** of those are Critical/High, and **72.27%–91.37%** of the CVEs were public before the model's knowledge cutoff. It is a measurement study; TraceLens is the pre-merge graph tool that window needs.

## How it uses Relate

**A per-answer boolean gives you "these 8 each need blocking"; the graph gives you "cut the collection layer once, all 8 are blocked".** R5 solves a minimum set cover over the eight review chains (claim texts and advisories are real; the Span and Source layers are a template, disclosed in `scan-verdict.json` → `data_nature.spans_and_sources`): eight independent chains need eight cuts, the shared collector needs one. Two lines reproduce it, reading the graph verdicts from the same run, with or without `relate` installed:

```bash
python scripts/relate-vs-boolean.py
# per-answer cuts: 8    (answers 8, provenance paths 111, source docs/scan-verdict.json)
# shared-collector cuts: 1    (paths blocked 8, spans span:shared-ret, ...)
```

**Mode.** Persisted single-file Relate store, queried with Cypher through both a Python CLI and a read-only MCP stdio server. No Neo4j server, no cloud account, no API key.

**Why this mode.** The decisive evidence is a *path*, not a value: the claim lives in the answer text, its justification lives in a retrieved document (a template node when no real trace is supplied), the vulnerability clock lives in an OSV advisory, and the project's actual choice lives in a lockfile. Joining those four requires typed, variable-length graph traversal; a table join would lose the ordered evidence chain and the per-hop timestamps that make the explanation auditable.

**What the graph models.**

| Nodes | Relationships |
|---|---|
| `Run`, `Span`, `Source`, `Answer`, `Claim`, `PkgVersion`, `Lockfile`, `Advisory`, `Alias`, `Ref` | `CONTAINS`, `PARENT_OF`, `PRODUCED`, `ASSERTS`, `CITES`, `RETRIEVED_FROM`, `MENTIONS`, `PINS`, `AFFECTS`, `HAS_ALIAS`, `REFERENCES` |

`AFFECTS` edges are **derived from each real advisory's affected version ranges**, never hand-labelled. That is what makes the SCA control honest: a pinned version is clean because the advisory does not cover it, not because an edge was omitted. `Alias`/`Ref` nodes come verbatim from each real OSV record's `aliases`/`references` and use the **same keys as the full OSV graph** (`alias:<CVE/PYSEC>`, `Ref.url`), so the audit graph and the 11k-node vulnerability graph share node identity instead of being two disconnected models.

Six graph-native questions (Q6–Q8 return an ordered, explainable path; Q9/Q10 aggregate across answers; Q11 reasons to a fixpoint):

- **Q6 — provenance path.** `(Span)-[:PARENT_OF*0..8]->(Span)-[:RETRIEVED_FROM]->(Source)-[:MENTIONS]->(PkgVersion)<-[:AFFECTS]-(Advisory)-[:HAS_ALIAS*0..1]->(Alias)-[:REFERENCES*0..1]->(Ref)`: which evidence chain carried the stale version into the answer, continued through the advisory's public identity chain. Realized path lengths **vary with the real alias/reference data: 4, 5 and 6 hops in this run (111 paths over 8 declarations)**. The Span→Source prefix is the same two-span template for every scanned text, because PinTrace outputs carry no retrieval trace.
- **Q7 — hop-level time audit.** An `ALL()` predicate over `nodes(path)` plus per-hop `at_ns`: at which hop the version was already known-vulnerable. On the single-scenario store the first stale hop is **4421.06 days** after the real PYSEC-2014-14 publication, a case where the advisory genuinely precedes the answer. The batch run's answer clock is the scan's own wall clock (`--as-of`), which is why the pillow case is reported as "expired before the merge" rather than "born stale". The source document's `−365 days` is a template constant (`at_ns_origin` in `scenario.json`), not a measured document date.
- **Q8 — declaration drift.** Join the agent's cited version, the lockfile's pinned version and the advisory timeline, and resolve the advisory's CVE/PYSEC aliases in the same query — the reject action carries cross-database identifiers read from the graph. This is the decision a manifest-only scanner cannot make.
- **Q9 — cross-model convergence.** In one merged store of 22 captured answers, group distinct models around the same `PkgVersion` a real advisory `AFFECTS`: e.g. **claude-sonnet-4-6 and gemini-3.1-pro-preview independently cite pillow 10.0.0**. The PinTrace paper calls this systemic bias; here it is a fan-in query over captured outputs, not a quoted statistic.
- **Q10 — advisory blast radius.** Fan out from one `Advisory` node over `AFFECTS <- CITES <- ASSERTS`: the pillow advisory **GHSA-22hg-r758-rrw9 turns five captured texts stale at once: four model outputs and one Stack Overflow question whose install log shows pillow 11.2.1**. A per-file scanner has no cross-answer view at all.
- **Q11 — fixpoint rule reasoning → minimum repair.** Four Datalog-style rules derive born-stale from first principles rather than re-running the Q8 pattern: R1 a source predates the advisory → R2 a retriever pulls that stale advice after publication → R3 the stale advice propagates recursively along the span tree (data-downstream) → R4 the produced answer is born-stale **only for the advisory affecting the exact version it cites** (CITES guard, no cross-advisory product). The rules iterate to a **fixpoint (40 derived facts, 2 iterations)**, every fact carries its rule + premises, and the derived set is **cross-checked against the independent Cypher Q8 computation (agreement PASS)**. Then **R5 solves a minimum set cover over producer→stale-source paths** and **R6 verifies the plan blocks every derived answer**. On the 8 independent review chains (real claims and advisories, template spans and sources) that is 8 cuts, one per chain. On the **shared-collector counterfactual**, built from the same 8 real advisories and 8 template source documents behind one batch retriever, **a single cut covers all 8 answers** (`docs/reasoning-verdict.json`, `docs/reasoning-shared-verdict.json`). A per-answer boolean (Q8) cannot express "fix the collection layer once"; this is constrained optimisation on the graph, not a second derivation.

**Ask the store anything.** `python -m tracelens.ask --store <file.rl> --cypher "..."` is a read-only Cypher console (write clauses are refused), so a judge can run arbitrary queries against any persisted store, not just the guided highlights. This returns the eight captured claims straight from `scan.rl` — cited version ← real advisory → fix version — with no network and no key:

```bash
.venv/Scripts/python -m tracelens.ask --store real-traces/scan/scan.rl --cypher "MATCH (a:Answer)-[:ASSERTS]->(c:Claim)-[:CITES]->(v:PkgVersion)<-[:AFFECTS]-(ad:Advisory) RETURN a.answer_id AS answer, v.name AS package, v.version AS claimed, ad.id AS advisory, ad.fixed AS fixed_version"
# POSIX: .venv/bin/python -m tracelens.ask ...
```

It prints 8 rows, e.g. `pillow 10.0.0 → GHSA-22hg-r758-rrw9 → fix 13.0.0` and `requests 2.31.0 → GHSA-9hjg-9r4m-mvj7 → fix 2.32.4`.

**Falsifiable, not constant-true.** Holding the advisory and the version fixed and only moving the answer wall-clock (`--as-of`) flips the verdict: a 2013 answer is clean, a 2026 answer is born-stale. `docs/expiry-counterfactual.json` records the five checks. `fix_available_ns` is taken from data only; OSV's record-edit time is named `osv_modified_ns` and never passed off as a fix time.

**See the graph.** `docs/graph-explorer.html` is **committed to the repo — double-click it and the four graphs are there, no script, no install, no network**. The page is a self-contained render of **Cypher exports taken from the four persisted `.rl` stores at build time** (the exported JSON is inlined into the HTML; every node, property and edge comes from the `.rl` file, not a diagram) — it is **not** a Relate WebAssembly engine running Cypher in the browser. For live, arbitrary read-only Cypher against the real store, use `python -m tracelens.ask` above. Click a node to see all its stored properties and edges; highlight Q6–Q10 to walk the exact paths returned in this run. The **OSV full graph (11,023 nodes / 50,952 relationships)** opens in an interactive mode: search any node, walk its neighborhood by clicking, and query a path between any two nodes (≤8 hops) — all client-side, still offline. `make verify` / `.\verify.ps1` **already rebuilds all four exports and the explorer** as part of verification; `make graph` / `.\scripts\graph.ps1` is only a convenience when you want to re-open the explorer without re-running the tests.

```bash
cd trace-lens
python -m tracelens.graphexport --store real-traces/scan/scan.rl \
  --verdict docs/scan-verdict.json --out docs/graph-scan.json --title "Batch 8 packages · scan graph"
python -m tracelens.graphexplorer --graph docs/graph-convergence.json \
  --graph docs/graph-provenance.json --graph docs/graph-scan.json \
  --graph docs/graph-osv.json --out docs/graph-explorer.html
# or in one step: make graph (POSIX) / .\scripts\graph.ps1 (Windows)
```

## Use it in your own CI (one step, no fork)

The repo root is a composite GitHub Action, so the gate is a step rather than a repo to fork:

```yaml
- uses: guyuezheng33-ai/tracelens-claim-freshness-gate@main
  with:
    text: pr-body.txt                 # any text carrying version claims
    lockfile: requirements.lock       # the pins are the control
  # outputs: verdict (BLOCK_MERGE_TEXT | PASS | NO_MATCH), blocked, merge_actions
```

A born-stale claim fails the job and writes the advisory, the alias chain and the version to pin into the job summary. `.github/workflows/action-selftest.yml` runs this action twice on every change to it — once on a real public catch (must block), once on a clean text (must not) — so the reusable path is tested on CI, not asserted here.

## Setup and run

```bash
make verify     # POSIX: create trace-lens/.venv, install, rebuild every artefact, run all 259 tests, regenerate the evidence pack
make graph      # POSIX: rebuild the four graph exports and open the offline graph-explorer.html
```

```powershell
.\verify.ps1            # Windows native: step-for-step equivalent, no make / Git Bash needed
.\scripts\graph.ps1     # Windows native: see the graph in one step
```

`make verify` / `.\verify.ps1` is the single entry point; only the script itself creates `python -m venv` and runs `pip install -e .[dev]`, so a judge never fills in `TRACELENS_PYTHON`. `make graph` is the single entry point for looking at the graph, so nobody has to memorise export commands. The evidence pack reads its test count from **that run's log**, never from a remembered number. This run: **8 real advisories → 8 declarations → 111 variable-length provenance paths (4–6 hops) → 8 declaration drifts → 8 `BLOCK_MERGE_TEXT` actions**, with the SCA control clean on all 8 pins; **9 real model outputs (6 packages) and 5 real public Stack Overflow cases also blocked**; **Q9 finds cross-model convergence and Q10 measures advisory blast radius on 22 merged answers**; **259 tests passed**; graph exports **PASS** for all four stores. The persisted real OSV graph has **11,023 nodes / 50,952 relationships / 873 vulnerabilities**, and the batch audit graph shares its Alias/Ref identity keys, so the connected-context claim is measured on real graphs, not a toy demo. See `trace-lens/docs/EVIDENCE.md` (numbers generated by `python -m tracelens.evidence`).

Reproducibility, measured rather than asserted: two consecutive `verify` runs rebuild the four stores, and the `.rl` files come out byte-different (embedded store page layout is not canonical), while **every graph export's content is identical** — only `store_sha256` and `store_bytes` change. So the claim is: same rows, same verdicts, same counts on every rebuild; the container bytes are not a reproducibility signal and are not used as one. Checked 2026-12-05 on `docs/graph-convergence.json` and `docs/graph-scan.json`.

The real input surface is not a self-written demo: **the batch demo's 8 declarations are real model outputs** (`real-traces/scan/pr-answer.txt`, per-row provenance in `pr-answer-sources.json`, model and task id kept), and the lockfile pins are scenario configuration (set to each advisory's fixed release, i.e. "the version the project already pins"). The 9 main cases in `trace-lens/real-cases/cases.json` are likewise **real model outputs** from PinTrace's public evaluation data (covering flask / pillow / requests / django / numpy / jinja2); `trace-lens/real-cases/real-user/` holds 5 real Stack Overflow questions and answers (2 declare their version in the answer, 3 in the poster's environment, recorded per case in `source.json` → `declaration_where`). The upstream snapshot used for verbatim checking: PinTrace commit `ddea2aeb`, `direct_dependencies.jsonl` sha256 `09a11370…15ba` (upstream removed that file on 2026-11-25; the link is pinned to that commit). All 14 run to `BLOCK_MERGE_TEXT`; each case writes its own `scan-verdict.json` under `real-cases/real-agent/<case>/` or `real-cases/real-user/<case>/` (the batch `docs/scan-verdict.json` covers the 8 declarations), each with a Q6 path, a Q7 hop audit and a Q8 drift. Re-run any single case directly:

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
| `osv/osv-graph.rl` | OSV.dev real full graph, **11,023 nodes / 50,952 relationships / 873 vulnerabilities** |
| `expiry/expiry.rl`, `expiry/cf-before.rl`, `expiry/cf-after.rl` | Q5 born-stale and its time counterfactual |
| `store/demo-run.rl` | Q1–Q4 diagnostic demo for the MCP server |

Public-data passports (each records source URL, sha256 and `nature`): `real-traces/scan/osv-batch-passport.json` (8 real OSV records with affected ranges, aliases and references), `real-traces/osv/osv-passport.json`, `real-traces/expiry/advisories.json`. Raw OSV records are committed under `real-traces/osv/records/` and read offline-first (id re-validated); the batch passport's references were copied verbatim from the same committed `osv-snapshot.json` that built the full OSV graph. The agent trace is a **self-run** (real TF-IDF scoring, real wall-clock timestamps, no customer) — stated in the passport caveat, never presented as production traffic. Network is needed only to capture a new OSV record; after the one-time `pip install`, judging, scanning and graph exploration all run offline from committed data.

**One real public catch is packaged verbatim.** `trace-lens/public-catches/catch-001-minimax-flask-230/` holds a captured model-output line from the public PinTrace evaluation file (`direct_dependencies.jsonl` line 146, `BigCodeBench/81`, `MiniMax-M2.5`): `from flask import Flask  # VERSION=2.3.0`. TraceLens blocks it against `GHSA-4grg-w6v8-c28g` (alias `CVE-2025-47278`, fixed 3.1.1) with the full Q6 identity path, reproducible offline. It is a **captured public model output, not a paying customer** — `source.json` says so explicitly, and records that upstream marks two other CVEs while the gate matched this one.

## Repository map

- `trace-lens/` — runnable CLI, modules, tests, stores and evidence artefacts. `trace-lens/README.md` is the engineering index.
- `scripts/award-verify.sh` / `scripts/award-verify.ps1` — one-command rebuild + verification (POSIX / Windows); `verify.ps1` is the Windows root entry; `scripts/verify.sh` — earlier Q1–Q4 baseline.
- `trace-lens/docs/EVIDENCE.md` — programmatic evidence pack; `trace-lens/docs/judging-benchmark.json` — sourced official-rule quotes, historical winner profiles and competitor boundary (an external-verification archive, not a scoring standard).
- `trace-lens/demo/shotlist.md` — 1–2 minute demo storyboard (eight scenes, per-scene data sources); `trace-lens/docs/graph-explorer.html` — offline graph browser (4 stores, interactive OSV mode).
- `action.yml` — composite Action wrapping `tracelens.scan` for other repositories; `LICENSE` — Apache-2.0.

## Compliance, disclosure and provenance (hackathon checklist)

A single place for the official Relate by Neo4j Hackathon checklist; every statement is backed by a committed file or a live public page.

### Relate version and run mode

- Tested with **Relate `relate-db==1.2.0`** on **Python 3.11+**. The version is pinned in `trace-lens/pyproject.toml` (`dependencies = ["relate-db==1.2.0"]`) and `trace-lens/requirements.txt`, so `pip install -e ".[dev]"` installs the tested build automatically.
- The store is a **persisted single-file Relate store** (`trace-lens/real-traces/**/*.rl`; the submitted scan store is `trace-lens/real-traces/scan/scan.rl`), queried with Cypher through the Python CLI and a read-only MCP stdio server. No Relate server, cloud account or API key is required for the core path.

### AI tools, third-party tools, data and media

- **AI coding assistants were used substantially** to implement, test, document and draft this submission. The human author reviewed, ran and corrected every committed command and result; every reported number is produced by executing the committed code, not generated by a model.
- **Runtime model calls are bounded and never decide.** The audited input is the output of nine real models (captured verbatim from PinTrace) plus five Stack Overflow answers. The gate makes **no model call by default** — `scan`, `eval`, graph queries and the offline explorer run with no API key and no network, and a test fails if `scan` calls a model without `--explain`. The only model calls are the optional `scan --explain` explanation step and the recorded fix loop. They call the public, **keyless** OpenAI-compatible endpoint `https://text.pollinations.ai/openai` (requested model `gpt-oss-20b`; the model that actually answered is recorded as `model_returned` in each receipt, because the public endpoint may route to another model and rate-limits bursts with HTTP 402). **No API key or sign-up is needed.** To point these optional steps at another OpenAI-compatible service, set `TRACELENS_LLM_ENDPOINT` and `TRACELENS_LLM_MODEL`; the default endpoint is keyless and the client is built for that keyless public endpoint. Every call keeps a receipt (`endpoint`, `model_requested`, `model_returned`, request/response SHA-256, latency, usage); the verdict is computed before the call and cannot be changed by the model (`model_cannot_change_verdict: true`), and offline the step prints one WARNING, falls back to a graph-only re-check and keeps the committed receipts (`trace-lens/docs/scan-explain.json`, `trace-lens/docs/agent-loop-receipts.json`).
- **Third-party tools and data.** Relate / `relate-db` (embedded single-file store, Cypher, read-only MCP) is Apache-2.0. OSV advisories, the PinTrace evaluation snapshot (arXiv 2605.06279, upstream commit `ddea2aeb`) and Stack Overflow answers are public research data used under their public availability; every upstream URL and content hash is recorded in the per-case `source.json` and the OSV passports. All other dependencies are standard open-source packages pinned in `trace-lens/pyproject.toml`. No paid image, video or music asset is used.
- **Demo video and media.** The 103.2-second demo (`https://youtu.be/r3bhrClsV1g`, Unlisted; the identical master is served from GitHub Pages as `tracelens-demo-v6.mp4`, 6,136,778 bytes) is the author's own work: real product screen recordings, real screenshots and re-renders of committed output. It contains **no stock footage, no music and no third-party media**; the narration is a generic cloud text-to-speech synthetic voice (not a human recording and not a clone of any real person's voice), with burned-in English captions.

### Prior work and contest-period provenance

All TraceLens code was written during the Contest Period (**2026-11-11 18:00 PST – 2026-12-11 18:00 PST**). The first git commit is `83542a7` on **2026-11-25 14:43 SGT**, and `git log --until='2026-11-12 02:00'` (the contest start expressed in SGT) returns no commit. **No code written before the Contest Period was reused.** The only external code is the open-source dependencies pinned in `trace-lens/pyproject.toml` (notably `relate-db==1.2.0`) and the public research data cited above. A local, git-ignored workbench scaffold (`soldieros/`, ignored by `.gitignore` line 4) is not part of this submission and is not committed.
