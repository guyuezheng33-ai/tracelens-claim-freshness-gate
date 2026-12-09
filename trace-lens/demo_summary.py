#!/usr/bin/env python3
"""Render a scan verdict JSON as the short terminal summary shown in the demo
video (demo/v4/assets/scan-sample.mp4, the S4 terminal shot).

The video terminal is a high-fidelity re-render of real output for readability
(its on-screen subtitle says so). This file is the real, dependency-free
summary generator behind that shot: it reads a verdict JSON produced by
``python -m tracelens.scan ... --out <file>`` (or the committed
``docs/scan-verdict.json``) and prints the same headline numbers.

Usage (from the trace-lens/ directory):
    python demo_summary.py scan scan-preview-verdict.json
    python demo_summary.py scan docs/scan-verdict.json
    python demo_summary.py scan            # defaults to scan-preview-verdict.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

DEFAULT_VERDICT = "scan-preview-verdict.json"


def _hops_distribution(paths: list[dict]) -> dict[int, int]:
    return dict(sorted(Counter(int(p.get("hops", 0)) for p in paths).items()))


def _pillow_path(paths: list[dict]) -> dict | None:
    pillow = [p for p in paths if p.get("package") == "pillow"]
    if not pillow:
        return None
    # The headline pillow walk is the longest one (most nodes / hops).
    return max(pillow, key=lambda p: (len(p.get("path", [])), int(p.get("hops", 0))))


def render(verdict: dict) -> str:
    lines: list[str] = []
    actions = verdict.get("merge_actions", []) or []
    n_decl = verdict.get("declarations_found", len(actions))

    lines.append(f"declarations_found : {n_decl}")
    lines.append(f"graph_verdict      : {verdict.get('graph_verdict', '?')}")
    lines.append(f"verdict            : {verdict.get('verdict', '?')}")
    lines.append(f"merge_actions      : {len(actions)}")

    for ma in actions:
        lines.append(f"  reject: {ma.get('reject_text', '')}")
        lines.append(
            f"    cited {ma.get('cited_version', '?')} -> pin "
            f"{ma.get('pinned_version', '?')} | {ma.get('advisory_id', '?')}"
        )

    paths = verdict.get("Q6_provenance", []) or []
    q6_count = verdict.get("Q6_provenance_paths")
    if not isinstance(q6_count, int):
        q6_count = len(paths)
    lines.append(f"Q6 provenance paths: {q6_count}")

    if paths:
        dist = _hops_distribution(paths)
        dist_str = "{" + ", ".join(f"{k}: {v}" for k, v in dist.items()) + "}"
        lines.append(f"hops distribution  : {dist_str}")
        pillow = _pillow_path(paths)
        if pillow is not None:
            lines.append(
                "pillow path        : "
                f"{len(pillow.get('path', []))} nodes / {pillow.get('hops')} hops / "
                f"{len(pillow.get('rels', []))} rels"
            )

    verdict_text = verdict.get("verdict", "?")
    lines.append("")
    lines.append(f"=> MERGE DECISION: {verdict_text}")
    lines.append(
        f"   {len(actions)} stale declarations blocked. The model may explain the "
        "graph decision; it cannot change the verdict."
    )
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    # Accept both `demo_summary.py scan <file>` (the video command) and
    # `demo_summary.py <file>`; the leading segment word is ignored.
    args = [a for a in argv[1:] if a not in ("scan", "catch")]
    path = Path(args[0]) if args else Path(DEFAULT_VERDICT)

    if not path.exists():
        print(f"demo_summary: verdict file not found: {path}", file=sys.stderr)
        print(
            "Generate it first, e.g.:\n"
            "  .venv/Scripts/python -m tracelens.scan "
            "--text real-traces/scan/pr-answer.txt "
            "--lockfile real-traces/scan/requirements.lock "
            "--passport real-traces/scan/osv-batch-passport.json "
            "--store scan-preview.rl --out scan-preview-verdict.json",
            file=sys.stderr,
        )
        return 2

    verdict = json.loads(path.read_text(encoding="utf-8"))
    print(render(verdict))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
