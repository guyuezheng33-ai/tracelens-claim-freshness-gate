"""P2 artefacts must be real, reproducible and falsifiable."""

from __future__ import annotations

import json
from pathlib import Path

from tracelens.agenttranscript import build_transcript
from tracelens.multiagent import run_demo

ROOT = Path(__file__).resolve().parent.parent


def test_mcp_transcript_reflects_real_tools_and_refuses_writes(tmp_path):
    rows = build_transcript(ROOT / "store/demo-run.rl")
    assert any(r.get("method") == "tools/list" for r in rows)
    assert any(r.get("method") == "initialize" for r in rows)
    texts = [str(c.get("text", "")) for r in rows
             if r.get("direction") == "server->client"
             for c in (r.get("result", {}).get("content") or [])]
    assert any("reject" in t.lower() or "readonly" in t.lower() for t in texts), \
        "a write attempt must appear as refused in the transcript"
    # A real query tool must return content, not an error.
    assert any(r.get("direction") == "server->client" and "result" in r for r in rows)


def test_multiagent_shared_store_demo_passes(tmp_path):
    result = run_demo(tmp_path / "demo.json")
    assert result["verdict"] == "PASS"
    assert all(result["checks"].values())
    assert [e["action"] for e in result["events"]] == ["write", "write", "commit", "read_only"]
    assert result["events"][-1]["Q8_drifts"] == 2
    assert result["checks"]["reader_isolated_until_commit"] is True
    assert result["checks"]["both_committed_runs_visible_to_gate"] is True


def test_relate_transaction_isolation_and_commit_visibility(tmp_path):
    """The store really blocks readers mid-transaction and publishes on commit."""
    import relate

    store = tmp_path / "tx.rl"
    writer = relate.Database(str(store))
    assert writer.supports_transactions() is True
    writer.begin_transaction()
    assert writer.transaction_active() is True
    writer.execute("MERGE (n:T {id:'x'}) SET n.v=1", {})
    writer.flush()
    try:
        relate.Database(str(store), read_only=True)
        isolated = False
    except Exception:  # noqa: BLE001 - the lock IS the isolation guarantee
        isolated = True
    assert isolated is True, "a reader must not see an uncommitted half of the pair"
    writer.commit_transaction()
    assert writer.transaction_active() is False
    writer.close()
    reader = relate.Database(str(store), read_only=True)
    assert reader.node_count() == 1
    reader.close()

    writer2 = relate.Database(str(store))
    writer2.begin_transaction()
    writer2.execute("MERGE (n:T {id:'y'}) SET n.v=2", {})
    writer2.flush()
    writer2.rollback_transaction()
    writer2.close()
    reader2 = relate.Database(str(store), read_only=True)
    assert reader2.node_count() == 1, "rollback must not publish the extra node"
    reader2.close()


def test_p2_assets_exist_and_reference_real_numbers():
    assets = ROOT / "docs/assets"
    for name in ("github-social-preview.png", "devpost-thumbnail.png",
                 "clean-vs-block.png", "q6-path.gif"):
        assert (assets / name).exists(), name
        assert (assets / name).stat().st_size > 1000
    # The numbers the assets print come from these verdicts; assert they are real.
    scan = json.loads((ROOT / "docs/scan-verdict.json").read_text(encoding="utf-8"))
    ev = json.loads((ROOT / "docs/eval-verdict.json").read_text(encoding="utf-8"))
    assert scan["Q6_provenance_paths"] == 111
    assert ev["rows"] == 93295 and ev["metrics"]["precision"] == 1.0
