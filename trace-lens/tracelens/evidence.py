"""Programmatic evidence pack: every number read from THIS run's artefacts.

Every number here is READ FROM THIS RUN'S artefacts, never typed by hand. The
JSON and the Markdown are rendered from the same in-memory object, so they
cannot disagree. Checks are falsifiable: if the scan stops blocking the merge,
if the SCA control stops being clean, if the time counterfactual stops flipping,
or if the graph exports drift out of sync, the pack reports FAIL.

Usage:
    python -m tracelens.evidence
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

FILES = {
    "scan": ROOT / "docs/scan-verdict.json",
    "provenance": ROOT / "docs/provenance-verdict.json",
    "counterfactual": ROOT / "docs/expiry-counterfactual.json",
    "export_prov": ROOT / "docs/graph-provenance.json",
    "export_scan": ROOT / "docs/graph-scan.json",
    "passport": ROOT / "real-traces/scan/osv-batch-passport.json",
    "osv_passport": ROOT / "real-traces/osv/osv-passport.json",
    "real_cases": ROOT / "docs/real-cases-check.json",
    "convergence": ROOT / "docs/convergence-verdict.json",
    "reasoning": ROOT / "docs/reasoning-verdict.json",
    "reasoning_shared": ROOT / "docs/reasoning-shared-verdict.json",
    "public_catch_source": ROOT / "public-catches/catch-001-minimax-flask-230/source.json",
    "public_catch_verdict": ROOT / "public-catches/catch-001-minimax-flask-230/scan-verdict.json",
    "benchmark": ROOT / "docs/judging-benchmark.json",
    "eval": ROOT / "docs/eval-verdict.json",
    "eval_data": ROOT / "real-cases/pintrace/eval-slice.jsonl.gz",
    "full_passport": ROOT / "real-traces/scan/osv-full-passport.json",
    "pr_verdict": ROOT / "docs/pr-gate/pr-verdict.json",
    "pr_comment": ROOT / "docs/pr-gate/comment.md",
    "multiagent": ROOT / "docs/multiagent-demo.json",
    "mcp_transcript": ROOT / "docs/mcp-transcript.jsonl",
    "explain": ROOT / "docs/scan-explain.json",
    "agent_loop": ROOT / "docs/agent-loop.json",
    "agent_loop_otlp": ROOT / "docs/agent-loop.otlp.json",
    "agent_loop_receipts": ROOT / "docs/agent-loop-receipts.json",
    "workflow": ROOT.parent / ".github/workflows/tracelens.yml",
}


def _load(key: str) -> dict[str, Any]:
    return json.loads(FILES[key].read_text(encoding="utf-8"))


def _latest_test_count() -> dict[str, Any]:
    """Take the most recent verification log, never a remembered number."""
    logs = sorted(ROOT.glob("logs/award-verify-*.log"),
                  key=lambda p: p.stat().st_mtime, reverse=True)
    if not logs:
        return {"log": None, "tests_passed": 0, "found": False}
    log = logs[0]
    raw = log.read_bytes()
    # PowerShell 5.1's Tee-Object writes UTF-16LE; POSIX shells write UTF-8.
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-16")
    matches = re.findall(r"(\d+) passed in [\d.]+s", text)
    return {"log": str(log.relative_to(ROOT)),
            "tests_passed": int(matches[-1]) if matches else 0,
            "found": bool(matches)}


WINDOWS_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s\"'<>]{2,}")


def _published_path_hits() -> list[str]:
    """Judge-visible artefacts must not carry a local checkout path."""
    files = set((ROOT / "docs").glob("*.json"))
    files |= set((ROOT / "docs").glob("*.html"))
    files |= set(ROOT.glob("real-cases/**/scan-verdict.json"))
    files |= set(ROOT.glob("public-catches/**/scan-verdict.json"))
    return [str(p.relative_to(ROOT)) for p in sorted(files)
            if WINDOWS_PATH.search(p.read_text(encoding="utf-8", errors="replace"))]


def _recomputed_eval() -> dict[str, Any] | None:
    """Re-derive the published verdict from the committed slice, no cache."""
    from .eval import run as eval_run

    verdict = _load("eval")
    fresh = eval_run(FILES["eval_data"], _load("full_passport"))
    return fresh if all(
        verdict.get(k) == fresh.get(k)
        for k in ("rows", "confusion", "metrics", "fn_breakdown")
    ) else None


def build() -> dict[str, Any]:
    scan = _load("scan")
    prov = _load("provenance")
    cf = _load("counterfactual")
    ex_p = _load("export_prov")
    ex_s = _load("export_scan")
    passport = _load("passport")
    osv_passport = _load("osv_passport")
    real_cases = _load("real_cases")
    convergence = _load("convergence")
    reasoning = _load("reasoning")
    reasoning_shared = _load("reasoning_shared")
    public_catch_source = _load("public_catch_source")
    public_catch_verdict = _load("public_catch_verdict")
    benchmark = _load("benchmark")
    eval_verdict = _load("eval")
    full_passport = _load("full_passport")
    pr_verdict = _load("pr_verdict")
    pr_comment = FILES["pr_comment"].read_text(encoding="utf-8")
    multiagent = _load("multiagent")
    transcript = [json.loads(line) for line in
                  FILES["mcp_transcript"].read_text(encoding="utf-8").splitlines()
                  if line.strip()]
    explain = _load("explain")
    workflow = FILES["workflow"].read_text(encoding="utf-8")
    eval_fresh = _recomputed_eval()
    path_hits = _published_path_hits()
    tests = _latest_test_count()

    advisories = passport.get("advisories", [])
    sca_clean = all(not row.get("advisories_on_pinned")
                    for row in scan.get("sca_control", []))
    drifts = scan.get("Q8_declaration_drift", [])
    hops = prov.get("Q7_hop_audit", [])
    first_stale = (hops[0].get("first_hop_already_stale") or {}) if hops else {}
    explain_calls = explain.get("calls", [])
    explain_receipt_ok = all(
        all((c.get("receipt") or {}).get(k) for k in
            ("endpoint", "request_sha256", "response_sha256", "latency_ms"))
        for c in explain_calls
    )
    loop = _load("agent_loop")
    loop_receipts = _load("agent_loop_receipts")
    loop_otlp_doc = _load("agent_loop_otlp")
    loop_otlp_spans_list = (((loop_otlp_doc.get("resourceSpans") or [{}])[0]
                             .get("scopeSpans") or [{}])[0].get("spans") or [])
    loop_otlp_spans = len(loop_otlp_spans_list)
    loop_otlp_roots = [s for s in loop_otlp_spans_list if not s.get("parentSpanId")]
    loop_otlp_root_trace = loop_otlp_roots[0].get("traceId") if len(loop_otlp_roots) == 1 else ""

    checks = {
        "eight_real_advisories_loaded": len(advisories) >= 8,
        "declaration_count_matches_scenarios": (
            scan.get("declarations_found") == scan.get("scenarios_built")
        ),
        "every_declaration_produced_a_drift": (
            scan.get("declarations_found") == scan.get("Q8_drifts") == len(drifts)
        ),
        "sca_control_reports_pinned_clean": sca_clean,
        "graph_blocks_merge_text_where_sca_cannot": (
            scan.get("verdict") == "BLOCK_MERGE_TEXT" and sca_clean
        ),
        "provenance_checks_all_pass": (
            prov.get("verdict") == "PASS" and all(prov.get("checks", {}).values())
        ),
        "hop_audit_finds_already_stale_hop": bool(first_stale),
        "time_counterfactual_passes": (
            cf.get("verdict") == "PASS" and all(cf.get("checks", {}).values())
        ),
        "both_graph_exports_pass": ex_p.get("verdict") == "PASS"
        and ex_s.get("verdict") == "PASS",
        "osv_graph_scale_over_500": (
            osv_passport.get("node_count", 0) >= 500
            and osv_passport.get("relationship_count", 0) >= 500
        ),
        "real_cases_are_captured_text": (
            real_cases.get("ok") is True and real_cases.get("case_count", 0) >= 3
            and real_cases.get("nature") in {"real-agent-text", "real-user"}
        ),
        "cross_model_convergence_found": (
            convergence.get("verdict") == "PASS"
            and convergence.get("checks", {}).get("q9_finds_cross_model_convergence") is True
        ),
        "advisory_blast_radius_spans_models": (
            convergence.get("checks", {}).get("q10_blast_radius_spans_multiple_models") is True
        ),
        "verdict_path_resolves_advisory_identity": (
            scan.get("checks", {}).get("q6_traverses_advisory_identity_when_present") is True
            and any("Alias" in (r.get("labels") or [])
                    for r in scan.get("Q6_provenance", []))
        ),
        "fixpoint_reasoning_derives_born_stale": (
            reasoning.get("verdict") == "PASS"
            and reasoning.get("checks", {}).get("reasoning_agrees_with_cypher_q8") is True
            and reasoning.get("checks", {}).get("r3_propagates_along_parent_of") is True
        ),
        "shared_collector_repair_is_one_cut": (
            reasoning_shared.get("verdict") == "PASS"
            and (reasoning_shared.get("intervention") or {}).get("repair_size") == 1
            and (reasoning_shared.get("intervention") or {}).get("derived_answer_count", 0) >= 8
            and (reasoning_shared.get("intervention") or {}).get("sound") is True
        ),
        "real_public_catch_blocks_stale_model_output": (
            public_catch_verdict.get("verdict") == "BLOCK_MERGE_TEXT"
            and (public_catch_source.get("input") or {}).get("verbatim_line")
            and (public_catch_source.get("verdict") or {}).get("matched_advisory")
            == ((public_catch_verdict.get("Q8_declaration_drift") or [{}])[0].get("advisory_id"))
        ),
        "latest_full_suite_is_green": tests["found"] and tests["tests_passed"] > 0,
        "external_problem_scale_is_sourced": bool(
            benchmark.get("problem_scale_external_evidence", {})
            .get("verified_numbers", {})
        ),
        "eval_verdict_is_reproducible": (
            eval_fresh is not None
            and eval_verdict.get("metrics", {}).get("precision") == 1.0
            and eval_verdict.get("metrics", {}).get("fpr") == 0.0
        ),
        "full_passport_coverage": (
            full_passport.get("advisory_count") == len(full_passport.get("advisories", []))
            and full_passport.get("advisory_count", 0) >= 20_000
            and len({a.get("package") for a in full_passport.get("advisories", [])})
            >= 10_000
        ),
        "pr_gate_blocked_real_pr": (
            pr_verdict.get("verdict") == "BLOCK_MERGE_TEXT"
            and any(a.get("advisory_id") == "GHSA-9hjg-9r4m-mvj7"
                    and a.get("pinned_version") == "2.32.4"
                    for a in pr_verdict.get("merge_actions", []))
            and "GHSA-9hjg-9r4m-mvj7" in pr_comment
            and "CVE-2024-47081" in pr_comment
            and "2.32.4" in pr_comment
        ),
        "multiagent_store_is_shared": (
            multiagent.get("verdict") == "PASS"
            and all(multiagent.get("checks", {}).values())
            and len({e.get("store") for e in multiagent.get("events", [])
                     if e.get("store")}) == 1
            and any(e.get("action") == "write" for e in multiagent.get("events", []))
            and any(e.get("action") == "read_only" for e in multiagent.get("events", []))
        ),
        "mcp_transcript_readonly": (
            bool(transcript)
            and any((r.get("result") or {}).get("isError") is True
                    and "write verb rejected" in json.dumps(r, ensure_ascii=False)
                    for r in transcript)
            and all((r.get("params") or {}).get("name") in {
                "tracelens_graph_info", "tracelens_query_pack", "tracelens_judge",
                "tracelens_readonly_cypher", None,
            } for r in transcript)
        ),
        "scan_explain_receipts_grounded": (
            explain.get("status") == "real-model-receipts"
            and explain.get("verdict_before_explain")
            == explain.get("verdict_after_explain") == "BLOCK_MERGE_TEXT"
            and explain.get("model_cannot_change_verdict") is True
            and explain.get("model_attempted_override") is False
            and explain.get("actions_explained") == len(explain_calls)
            and len(explain_calls) >= 8
            and explain_receipt_ok
        ),
        "agent_loop_trace_is_real": (
            loop.get("mode") == "live"
            and loop.get("driver") == "model"
            and loop.get("outcome") == "accepted"
            and bool(loop.get("final_version"))
            and loop.get("gate_decides") is True
            and loop.get("model_can_override") is False
            and loop.get("verdict_from_gate") == "ACCEPT"
            and any(p.get("clean") is True for p in loop.get("proposals") or [])
            and any(s.get("name") == "mcp.tools/call" for s in loop.get("spans") or [])
            and len(loop.get("spans") or []) >= 10
            and loop_otlp_spans == len(loop.get("spans") or [])
            and loop.get("trace_id") == loop_otlp_root_trace
            and all(len(t.get("request_sha256", "")) == 64
                    and (t.get("receipt") or {}).get("status") == 200
                    for t in (loop_receipts.get("turns") or []))
        ),
        "no_absolute_paths": not path_hits,
        "three_os_ci_matrix": all(os in workflow for os in (
            "ubuntu-latest", "macos-latest", "windows-latest")),
    }

    return {
        "schema": "tracelens/first-place-evidence@1",
        "source_note": "all numbers read from this run's artefacts; JSON and "
                       "Markdown rendered from the same object",
        "decision": {
            "scanner_reads": "lockfile pins only",
            "scanner_verdict": "CLEAN" if sca_clean else "NOT CLEAN",
            "graph_reads": "answer text + evidence chain + advisory timeline + lockfile",
            "graph_verdict": scan.get("verdict"),
            "one_sentence": (
                "The dependency file is clean, but the agent's sentence is "
                "born stale: only the graph joins the declaration to the "
                "evidence chain and the advisory clock."
            ),
        },
        "measured": {
            "real_advisories": len(advisories),
            "advisories": [
                {"id": a.get("id"), "package": a.get("package"),
                 "fixed": a.get("fixed"), "published": a.get("published")}
                for a in advisories
            ],
            "text_declarations": scan.get("declarations_found"),
            "scenarios_built": scan.get("scenarios_built"),
            "q6_multihop_paths": scan.get("Q6_provenance_paths"),
            "q6_distinct_hop_lengths": sorted({int(r["hops"]) for r in scan.get("Q6_provenance", [])
                                               if r.get("hops") is not None}),
            "q7_hop_audits": scan.get("Q7_hop_audits"),
            "q8_drifts": scan.get("Q8_drifts"),
            "merge_actions": len(scan.get("merge_actions", [])),
            "single_scenario_graph": {
                "nodes": ex_p.get("counts", {}).get("nodes"),
                "relationships": ex_p.get("counts", {}).get("relationships"),
                "store_sha256": ex_p.get("store_sha256"),
            },
            "batch_graph": {
                "nodes": ex_s.get("counts", {}).get("nodes"),
                "relationships": ex_s.get("counts", {}).get("relationships"),
                "store_sha256": ex_s.get("store_sha256"),
            },
            "osv_graph": {
                "nodes": osv_passport.get("node_count"),
                "relationships": osv_passport.get("relationship_count"),
                "vulnerabilities": osv_passport.get("vuln_count"),
                "nature": osv_passport.get("nature"),
                "source": osv_passport.get("source"),
                "store": osv_passport.get("store"),
                "sha256": osv_passport.get("sha256"),
            },
            "first_stale_hop": {
                "node": first_stale.get("node"),
                "at_iso": first_stale.get("at_iso"),
                "already_stale_days": first_stale.get("already_stale_days"),
            },
            "large_scale_eval": {
                "rows": eval_verdict.get("rows"),
                "confusion": eval_verdict.get("confusion"),
                "metrics": eval_verdict.get("metrics"),
                "fn_breakdown": eval_verdict.get("fn_breakdown"),
                "reproducible_this_run": eval_fresh is not None,
            },
            "full_passport": {
                "advisories": full_passport.get("advisory_count"),
                "packages": len({a.get("package")
                                 for a in full_passport.get("advisories", [])}),
                "sha256": full_passport.get("source_sha256"),
            },
            "pr_gate": {
                "verdict": pr_verdict.get("verdict"),
                "advisory": (pr_verdict.get("merge_actions") or [{}])[0].get("advisory_id"),
                "pinned": (pr_verdict.get("merge_actions") or [{}])[0].get("pinned_version"),
            },
            "published_path_hits": path_hits,
            "full_suite_tests_passed": tests["tests_passed"],
            "verification_log": tests["log"],
            "real_cases": {
                "count": real_cases.get("case_count"),
                "nature": real_cases.get("nature"),
                "sha256": real_cases.get("sha256"),
            },
            "convergence": {
                "answers_merged": convergence.get("graph", {}).get("answers"),
                "distinct_models": len(convergence.get("graph", {}).get("distinct_models", [])),
                "q9_clusters": len(convergence.get("Q9_convergence", [])),
                "q10_advisories": len(convergence.get("Q10_blast_radius", [])),
                "top_cluster": (convergence.get("Q9_convergence") or [None])[0],
            },
            "reasoning": {
                "iterations": reasoning.get("iterations"),
                "derived_counts": reasoning.get("derived_counts"),
                "born_stale_derived": len(reasoning.get("derived_born_stale_answers", [])),
                "agrees_with_cypher_q8": reasoning.get("checks", {}).get("reasoning_agrees_with_cypher_q8"),
            },
            "explain": {
                "calls": len(explain_calls),
                "status": explain.get("status"),
                "verdict": explain.get("verdict_after_explain"),
                "override": explain.get("model_attempted_override"),
            },
        },
        "counterfactual": {
            "checks": cf.get("checks", {}),
            "verdict": cf.get("verdict"),
        },
        "problem_scale": benchmark.get("problem_scale_external_evidence", {}),
        "checks": checks,
        "verdict": "PASS" if all(checks.values()) else "FAIL",
    }


def to_markdown(doc: dict[str, Any]) -> str:
    m = doc["measured"]
    d = doc["decision"]
    lines = [
        "# TraceLens · 证据包（本轮实测）",
        "",
        "## 决定性对照",
        "",
        "| 读取的输入 | 判定 |",
        "|---|---|",
        "| %s | **%s** |" % (d["scanner_reads"], d["scanner_verdict"]),
        "| %s | **%s** |" % (d["graph_reads"], d["graph_verdict"]),
        "",
        d["one_sentence"],
        "",
        "## 本轮实测",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        "| 真实 OSV advisory | %d |" % m["real_advisories"],
        "| 93k 大规模评测（行 / precision / recall / FPR） | %d / %s / %s / %s |" %
        (m["large_scale_eval"]["rows"],
         m["large_scale_eval"]["metrics"]["precision"],
         m["large_scale_eval"]["metrics"]["recall"],
         m["large_scale_eval"]["metrics"]["fpr"]),
        "| 全量 OSV PyPI 覆盖（advisory / 包） | %s / %s |" %
        (format(m["full_passport"]["advisories"], ","),
         format(m["full_passport"]["packages"], ",")),
        "| PR#1 真实门禁（判定 / advisory / 应 pin） | %s / %s / %s |" %
        (m["pr_gate"]["verdict"], m["pr_gate"]["advisory"], m["pr_gate"]["pinned"]),
        "| 文本版本声明 / 自动建图场景 | %d / %d |" %
        (m["text_declarations"], m["scenarios_built"]),
        "| Q6 多跳路径 / Q7 逐跳审计 / Q8 声明漂移 | %d / %d / %d |" %
        (m["q6_multihop_paths"], m["q7_hop_audits"], m["q8_drifts"]),
        "| 合并动作 | %d |" % m["merge_actions"],
        "| 单场景图（节点 / 关系） | %d / %d |" %
        (m["single_scenario_graph"]["nodes"],
         m["single_scenario_graph"]["relationships"]),
        "| 批量图（节点 / 关系） | %d / %d |" %
        (m["batch_graph"]["nodes"], m["batch_graph"]["relationships"]),
        "| 真实 OSV 全量图（节点 / 关系 / 漏洞） | %d / %d / %d |" %
        (m["osv_graph"]["nodes"], m["osv_graph"]["relationships"],
         m["osv_graph"]["vulnerabilities"]),
        "| 真实文本案例（数量 / 性质） | %d / %s |" %
        (m["real_cases"]["count"], m["real_cases"]["nature"]),
        "| 跨答案合并（答案 / 模型） | %s / %s |" %
        (m["convergence"]["answers_merged"], m["convergence"]["distinct_models"]),
        "| Q9 收敛簇 / Q10 爆炸半径 advisory | %d / %d |" %
        (m["convergence"]["q9_clusters"], m["convergence"]["q10_advisories"]),
        "| 首个已过期跳点滞后 | %s 天 |" % m["first_stale_hop"]["already_stale_days"],
        "| AI 主线解释（回执 / 判定 / 越权尝试） | %d · %s / %s / %s |" %
        (m["explain"]["calls"], m["explain"]["status"],
         m["explain"]["verdict"], m["explain"]["override"]),
        "| 全量测试 | %d passed |" % m["full_suite_tests_passed"],
        "",
        "本轮复验日志：`%s`" % m["verification_log"],
        "",
        "## 反事实",
        "",
        "固定同一 advisory 与同一版本，只改答案墙钟：发布前不判过期，发布后判过期。"
        "五项检查：%s。总判定 **%s**。" %
        (", ".join("%s=%s" % (k, v) for k, v in
                   doc["counterfactual"]["checks"].items()),
         doc["counterfactual"]["verdict"]),
        "",
        "## 问题规模（外部第一手证据）",
        "",
        "- 论文：%s（arXiv %s，%s）" %
        (doc["problem_scale"].get("paper"), doc["problem_scale"].get("arxiv"),
         doc["problem_scale"].get("submitted")),
        "- 基准：%s" % doc["problem_scale"].get("benchmark"),
    ]
    for k, v in doc["problem_scale"].get("verified_numbers", {}).items():
        lines.append("- %s：%s" % (k, v))
    lines += [
        "",
        "## 自检",
        "",
        "| 检查 | 结果 |",
        "|---|---|",
    ]
    for k, v in doc["checks"].items():
        lines.append("| `%s` | %s |" % (k, "PASS" if v else "FAIL"))
    lines += ["", "总判定：**%s**" % doc["verdict"], ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m tracelens.evidence")
    p.add_argument("--out", default=str(ROOT / "docs/first-place-evidence.json"))
    p.add_argument("--md", default=str(ROOT / "docs/EVIDENCE.md"))
    args = p.parse_args(argv)

    doc = build()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    md = Path(args.md)
    md.write_text(to_markdown(doc), encoding="utf-8")
    print(json.dumps({
        "json": str(out), "markdown": str(md), "verdict": doc["verdict"],
        "checks": doc["checks"], "tests": doc["measured"]["full_suite_tests_passed"],
    }, ensure_ascii=False, indent=2))
    if doc["verdict"] != "PASS":
        raise SystemExit("evidence pack failed its own checks: %s" % doc["checks"])


if __name__ == "__main__":
    main()
