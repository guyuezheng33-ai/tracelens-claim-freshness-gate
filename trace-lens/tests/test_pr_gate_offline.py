"""The real PR #1 merge block must reproduce offline from committed fixtures."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "docs/pr-gate"


def _rerun(tmp_path: Path) -> dict:
    out = tmp_path / "pr-verdict.json"
    subprocess.run(
        [sys.executable, "-m", "tracelens.scan",
         "--text", str(GATE / "pr-body.txt"),
         "--lockfile", str(GATE / "pr.lock"),
         "--as-of", "2026-11-24T00:00:00Z",
         "--store", str(tmp_path / "pr.rl"),
         "--out", str(out)],
        cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8",
    )
    return json.loads(out.read_text(encoding="utf-8"))


def test_pr_gate_fixture_reproduces_block_merge_text(tmp_path: Path) -> None:
    recorded = json.loads((GATE / "pr-verdict.json").read_text(encoding="utf-8"))
    fresh = _rerun(tmp_path)
    assert fresh["verdict"] == recorded["verdict"] == "BLOCK_MERGE_TEXT"
    key = ("reject_text", "cited_version", "pinned_version", "advisory_id",
           "public_evidence", "aliases")
    assert [{k: a.get(k) for k in key} for a in fresh["merge_actions"]] == [
        {k: a.get(k) for k in key} for a in recorded["merge_actions"]
    ]


def test_comment_carries_real_advisory_identity_and_pin() -> None:
    comment = (GATE / "comment.md").read_text(encoding="utf-8")
    assert "https://github.com/psf/requests/security/advisories/GHSA-9hjg-9r4m-mvj7" in comment
    assert "CVE-2024-47081" in comment
    assert "PYSEC-2026-1872" in comment
    assert "2.32.4" in comment


def test_fixture_declares_author_written_text_and_real_osv_data() -> None:
    body = (GATE / "pr-body.txt").read_text(encoding="utf-8")
    assert "Fixture note: author-written scenario text; advisories are real OSV records." in body
    recorded = json.loads((GATE / "pr-verdict.json").read_text(encoding="utf-8"))
    nature = recorded["data_nature"]
    assert "real OSV records" in nature["advisories"]
    assert "caller-supplied text file" in nature["claim_text"]
