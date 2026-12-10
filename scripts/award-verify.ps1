# Windows-native one-command verification (no Git Bash / make needed).
# Mirrors scripts/award-verify.sh step for step and writes the same
# logs/award-verify-*.log that the evidence pack reads its test count from.
# After the one-time `pip install -e .[dev]`, every step runs offline from
# committed snapshots and raw OSV record captures (real-traces/osv/records/)
# except V6, which calls a public model endpoint (no API key) to write an
# explanation; when that endpoint is unreachable V6 falls back to a graph-only
# re-check and says so, so the whole script still passes offline. The scan
# explain step is deliberately forced to an unreachable endpoint: it proves the
# AI path degrades without moving the verdict, and never needs network here.
param([string]$TraceLensPython)
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$TL = Join-Path $Root "trace-lens"

if ($TraceLensPython) { $PY = $TraceLensPython }
elseif (Test-Path "$TL\.venv\Scripts\python.exe") { $PY = "$TL\.venv\Scripts\python.exe" }
else {
    python -m venv "$TL\.venv"
    $PY = "$TL\.venv\Scripts\python.exe"
    & $PY -m pip install -q -e "$TL[dev]"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
}
$env:PYTHONPATH = ".;$TL"
Set-Location $TL

$logDir = "$TL\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
# build/ is gitignored, so a fresh clone does not have it; V6 redirects stderr there.
New-Item -ItemType Directory -Force -Path "$TL\build" | Out-Null
$log = Join-Path $logDir ("award-verify-" + (Get-Date -Format "yyyyMMddTHHmmss") + ".log")

function Step([string]$Label, [string[]]$PyArgs) {
    Write-Output "=== $Label ==="
    # Windows PowerShell 5.1 turns any native stderr line (e.g. a WARNING a step
    # prints on purpose) into a terminating error under "Stop". Pass/fail is the
    # exit code, so relax the preference for the native call only.
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $PY @PyArgs 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prev
    if ($code -ne 0) { throw "step failed: $Label (exit $code)" }
}

& {
    Step "[V1/创意] falsifiable head-to-head" @("-m","tracelens.falsify","--store","$TL/store/demo-run.rl","--out","$TL/docs/falsification.json","--md","$TL/docs/falsification.md")

    Write-Output "=== [V2/有用性] real failure case pack ==="
    foreach ($sub in @("real-user","real-agent")) {
        Get-ChildItem "$TL/real-cases/$sub" -Directory | ForEach-Object {
            $d = $_.FullName
            Step "scan $($_.Name)" @("-m","tracelens.scan","--text","$d/text.txt","--lockfile","$d/requirements.lock","--passport","$TL/real-traces/scan/osv-batch-passport.json","--as-of","2026-11-24T00:00:00Z","--store","$d/scan.rl","--out","$d/scan-verdict.json")
        }
    }
    Write-Output "=== [有用性/真实性] real public catch: model output line blocked ==="
    Step "public catch scan" @("-m","tracelens.scan","--text","$TL/public-catches/catch-001-minimax-flask-230/input.txt","--lockfile","$TL/public-catches/catch-001-minimax-flask-230/requirements.lock","--passport","$TL/real-traces/scan/osv-batch-passport.json","--as-of","2026-11-24T00:00:00Z","--store","$TL/public-catches/catch-001-minimax-flask-230/scan.rl","--out","$TL/public-catches/catch-001-minimax-flask-230/scan-verdict.json")

    Step "realcases validate" @("-m","tracelens.realcases","--md","$TL/docs/real-cases.md","--out","$TL/docs/real-cases-check.json")

    Step "[V3/完整性] real-scale traceable graph (pytest, offline)" @("-m","pytest","$TL/tests/test_realgraph.py","-q")

    # V6 is the only step that may use network: a real model writes the explanation
    # (public endpoint, no key). If it is unreachable we do NOT fake a response:
    # the graph-only decision is re-checked into a scratch file and the committed
    # receipts in guardrail-run.json are left untouched and reported as such.
    Write-Output "=== [V6/AI-agentic] real model call + graph-only rejection ==="
    # Windows PowerShell turns native stderr into a terminating error under
    # "Stop"; relax it for this one call so a network failure reaches the fallback.
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    # stderr goes to a scratch file, not the run log: a network failure is
    # expected when offline and must read as one WARNING line, not a traceback.
    & $PY -m tracelens.guardrail --store "$TL/store/demo-run.rl" --answer-before "$TL/real-traces/answer-before-fixture.json" --trace "$TL/real-traces/self-run-1.otlp.json" --out "$TL/build/guardrail-live.json" 2> "$TL/build/guardrail-live.err" | Out-Null
    $guardExit = $LASTEXITCODE
    $ErrorActionPreference = $prevEAP
    if ($guardExit -eq 0) {
        Copy-Item "$TL/build/guardrail-live.json" "$TL/real-traces/guardrail-run.json" -Force
    } else {
        Write-Output "WARNING: model endpoint unreachable (offline build); guardrail-run.json keeps its previously committed real receipts. Re-checking the graph-only decision offline."
        Step "V6 graph-only re-check (offline)" @("-m","tracelens.guardrail","--store","$TL/store/demo-run.rl","--answer-before","$TL/real-traces/answer-before-fixture.json","--trace","$TL/real-traces/self-run-1.otlp.json","--out","$TL/build/guardrail-offline.json","--no-model")
    }

    Step "[V5/连接上下文] graph as diagnosis + runtime constraint" @("-m","tracelens.contextproof","--store","$TL/store/demo-run.rl","--guardrail","$TL/real-traces/guardrail-run.json","--realgraph","$TL/real-traces/osv/osv-passport.json","--out","$TL/docs/context-proof.json")

    Write-Output "=== [创意/有用性] answer-expiry on real OSV timeline ==="
    Step "expiryagent" @("-m","tracelens.expiryagent","--advisory","PYSEC-2014-14","--out","$TL/real-traces/expiry/answers.json")
    Step "expiry build" @("-m","tracelens.expiry","build","--advisories","PYSEC-2014-14","--answers","$TL/real-traces/expiry/answers.json","--store","$TL/real-traces/expiry/expiry.rl","--out","$TL/real-traces/expiry/advisories.json")
    Step "expiry query" @("-m","tracelens.expiry","query","--store","$TL/real-traces/expiry/expiry.rl","--out","$TL/real-traces/expiry/q5-result.json")
    Step "usecase" @("-m","tracelens.usecase")

    Step "[V4/清晰度] single-file interactive dashboard" @("-m","tracelens.dashboard","--store","$TL/store/demo-run.rl","--out","$TL/docs/award-dashboard.html","--answer-before","$TL/real-traces/answer-before-fixture.json","--answer-after","$TL/real-traces/self-check-fixture.json","--expiry","$TL/real-traces/expiry/report.json")

    Step "[连接上下文/主体] unified provenance graph" @("-m","tracelens.provenance","--advisories","$TL/real-traces/expiry/advisories.json","--as-of","2026-11-22T16:23:10Z","--store","$TL/real-traces/provenance/provenance.rl","--out","$TL/docs/provenance-verdict.json","--scenario-out","$TL/real-traces/provenance/scenario.json")

    Step "[有用性/完整度] one-command scan over 8 real advisories" @("-m","tracelens.scan","--text","$TL/real-traces/scan/pr-answer.txt","--lockfile","$TL/real-traces/scan/requirements.lock","--passport","$TL/real-traces/scan/osv-batch-passport.json","--store","$TL/real-traces/scan/scan.rl","--out","$TL/docs/scan-verdict.json")

    # AI on the dependency mainline, checked with the network OFF: --explain must
    # print one WARNING and leave the graph verdict identical. The committed real
    # receipts (8 calls, request/response sha256) live in docs/scan-explain.json.
    # try/finally: a failing step must not leave the session pointed at the
    # dead endpoint (that silently broke V6 on the next run in the same shell).
    $prevEndpoint = $env:TRACELENS_LLM_ENDPOINT
    $env:TRACELENS_LLM_ENDPOINT = "http://127.0.0.1:9/openai"
    try {
        Step "[AI/agentic] scan --explain with model unreachable" @("-m","tracelens.scan","--text","$TL/real-traces/scan/pr-answer.txt","--lockfile","$TL/real-traces/scan/requirements.lock","--passport","$TL/real-traces/scan/osv-batch-passport.json","--store","$TL/build/scan-explain.rl","--out","$TL/build/scan-explain-verdict.json","--explain","--explain-out","$TL/build/scan-explain-offline.json")
    } finally {
        $env:TRACELENS_LLM_ENDPOINT = $prevEndpoint
    }
    $offlineExplain = Get-Content "$TL/build/scan-explain-offline.json" -Raw -Encoding utf8 | ConvertFrom-Json
    $scanVerdict = (Get-Content "$TL/docs/scan-verdict.json" -Raw -Encoding utf8 | ConvertFrom-Json).verdict
    if ($offlineExplain.status -ne "unavailable") { throw "scan --explain should degrade offline; got $($offlineExplain.status)" }
    if ($offlineExplain.verdict_after_explain -ne $scanVerdict) { throw "offline explain moved the verdict: $($offlineExplain.verdict_after_explain) vs $scanVerdict" }
    Write-Output "OK: scan --explain offline -> $($offlineExplain.status); verdict unchanged ($scanVerdict); receipts committed in docs/scan-explain.json"

    # The real agent loop, replayed offline from the committed receipts. The
    # prompts are rebuilt from scratch and must hash-match each recorded turn,
    # so this proves the loop that ran is the loop being shown. No network.
    Step "[AI/agentic] agent fix loop replayed from receipts (gate decides)" @("-m","tracelens.fixloop","--claim","scan-claim-pillow-1","--mode","replay","--receipts","$TL/docs/agent-loop-receipts.json","--out","$TL/build/agent-loop-replay.json","--out-otlp","$TL/build/agent-loop-replay.otlp.json","--out-md","$TL/build/agent-loop-replay.md")
    $loopReplay = Get-Content "$TL/build/agent-loop-replay.json" -Raw -Encoding utf8 | ConvertFrom-Json
    if ($loopReplay.outcome -ne "accepted") { throw "agent loop replay did not converge: $($loopReplay.outcome)" }
    if (-not $loopReplay.gate_decides -or $loopReplay.model_can_override) { throw "agent loop lets the model decide; that would break the gate contract" }
    Write-Output "OK: agent loop replay -> $($loopReplay.final_version) in $($loopReplay.rounds) rounds; gate decided; $($loopReplay.spans.Count) spans"

    Step "[创意/连接上下文] Q9/Q10 convergence + blast radius" @("-m","tracelens.convergence","--passport","$TL/real-traces/scan/osv-batch-passport.json","--store","$TL/real-traces/convergence/convergence.rl","--out","$TL/docs/convergence-verdict.json")

    Step "[创意] Q11 fixpoint rule reasoning (derives born-stale, cross-checks Q8)" @("-m","tracelens.reasoning","--store","$TL/real-traces/scan/scan.rl","--scan-verdict","$TL/docs/scan-verdict.json","--out","$TL/docs/reasoning-verdict.json")
    Step "Q11 shared-collector counterfactual" @("$TL/real-traces/reasoning/build_shared_topology.py","--scan","$TL/real-traces/scan/scan.rl","--out","$TL/real-traces/reasoning/shared-retriever.rl")
    Step "[创意] Q11 minimum-repair on shared collector (1 cut vs 8 answers)" @("-m","tracelens.reasoning","--store","$TL/real-traces/reasoning/shared-retriever.rl","--scan-verdict","$TL/docs/__no_q8__.json","--out","$TL/docs/reasoning-shared-verdict.json")

    Write-Output "=== [连接上下文/清晰度] see your graph ==="
    Step "export provenance" @("-m","tracelens.graphexport","--store","$TL/real-traces/provenance/provenance.rl","--verdict","$TL/docs/provenance-verdict.json","--out","$TL/docs/graph-provenance.json","--title","Single-scenario · provenance")
    Step "export scan" @("-m","tracelens.graphexport","--store","$TL/real-traces/scan/scan.rl","--verdict","$TL/docs/scan-verdict.json","--out","$TL/docs/graph-scan.json","--title","Batch 8 packages · scan graph (real model output)")
    Step "export convergence" @("-m","tracelens.graphexport","--store","$TL/real-traces/convergence/convergence.rl","--verdict","$TL/docs/convergence-verdict.json","--out","$TL/docs/graph-convergence.json","--title","Cross-answer · Q9/Q10 convergence")
    Step "export osv" @("-m","tracelens.graphexport","--store","$TL/real-traces/osv/osv-graph.rl","--out","$TL/docs/graph-osv.json","--title","Full OSV · real vulnerability graph (interactive)")
    Step "explorer" @("-m","tracelens.graphexplorer","--graph","$TL/docs/graph-convergence.json","--graph","$TL/docs/graph-provenance.json","--graph","$TL/docs/graph-scan.json","--graph","$TL/docs/graph-osv.json","--out","$TL/docs/graph-explorer.html")

    Write-Output "=== [有用性/反证] born-stale counterfactual ==="
    Step "cf-before answers" @("-m","tracelens.expiryagent","--as-of","2013-01-01T00:00:00Z","--out","$TL/real-traces/expiry/cf-before-answers.json")
    Step "cf-before build" @("-m","tracelens.expiry","build","--advisories","PYSEC-2014-14","--answers","$TL/real-traces/expiry/cf-before-answers.json","--store","$TL/real-traces/expiry/cf-before.rl","--out","$TL/real-traces/expiry/cf-before-adv.json")
    Step "cf-before query" @("-m","tracelens.expiry","query","--store","$TL/real-traces/expiry/cf-before.rl","--out","$TL/real-traces/expiry/cf-before-q5.json")
    Step "cf-after answers" @("-m","tracelens.expiryagent","--as-of","2026-11-22T16:23:10Z","--out","$TL/real-traces/expiry/cf-after-answers.json")
    Step "cf-after build" @("-m","tracelens.expiry","build","--advisories","PYSEC-2014-14","--answers","$TL/real-traces/expiry/cf-after-answers.json","--store","$TL/real-traces/expiry/cf-after.rl","--out","$TL/real-traces/expiry/cf-after-adv.json")
    Step "cf-after query" @("-m","tracelens.expiry","query","--store","$TL/real-traces/expiry/cf-after.rl","--out","$TL/real-traces/expiry/cf-after-q5.json")
    Step "expiryproof" @("-m","tracelens.expiryproof")

    Step "[ALL] full test suite" @("-m","pytest","$TL/tests","-q")
    Step "[EVIDENCE] programmatic evidence pack (this run only)" @("-m","tracelens.evidence")

    Write-Output "OK: six dimensions rebuilt and re-verified with this run's evidence"
} 2>&1 | ForEach-Object { $_.ToString() -replace '(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s"''<>]{2,}', '<path>' } | Tee-Object -FilePath $log
# Windows PowerShell's Tee-Object writes UTF-16LE; anything that reads the log as
# UTF-8 (CI parsers, the award gate's test-count regex) then sees binary noise.
# Normalise the file to UTF-8 without BOM so the log is machine-readable either way.
$logBytes = [System.IO.File]::ReadAllBytes($log)
$isUtf16 = ($logBytes.Length -ge 2 -and $logBytes[0] -eq 0xFF -and $logBytes[1] -eq 0xFE)
$logText = if ($isUtf16) { [System.Text.Encoding]::Unicode.GetString($logBytes, 2, $logBytes.Length - 2) } else { [System.Text.Encoding]::UTF8.GetString($logBytes) }
[System.IO.File]::WriteAllText($log, $logText, (New-Object System.Text.UTF8Encoding($false)))
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Output "log: $log"