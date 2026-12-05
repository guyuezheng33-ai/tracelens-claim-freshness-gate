"""The fix loop: a real model may look and propose, only the gate may decide.

Two properties are load-bearing and both are tested here:

1. a model that keeps proposing a rejected version never gets the merge
   released (the proposal path cannot write a verdict), and
2. the committed OTLP trace is internally consistent (parent links resolve,
   spans are ordered, ids are the right width), so it can be opened in a real
   OTel viewer instead of being read as a screenshot.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tracelens import fixloop
from tracelens.mcpserver import Session, tool_specs

TL = Path(__file__).resolve().parent.parent
STORE = TL / "real-traces/scan/scan.rl"
VERDICT = TL / "docs/scan-verdict.json"
PASSPORT = TL / "real-traces/scan/osv-batch-passport.json"
RECEIPTS = TL / "docs/agent-loop-receipts.json"
TRACE = TL / "docs/agent-loop.json"
OTLP = TL / "docs/agent-loop.otlp.json"
CLAIM = "scan-claim-pillow-1"


def _session() -> Session:
    return Session(STORE, VERDICT, PASSPORT)


def test_dependency_tools_exist_only_with_a_verdict() -> None:
    base = [t["name"] for t in tool_specs(False)]
    extended = [t["name"] for t in tool_specs(True)]
    assert "tracelens_gate_check" not in base
    assert "tracelens_gate_check" in extended
    assert not Session(STORE).scan_ready


def test_gate_check_uses_the_committed_fix_line() -> None:
    session = _session()
    blocked = session._gate_check("pillow", "10.0.0")  # noqa: SLF001
    clean = session._gate_check("pillow", "13.0.0")  # noqa: SLF001
    assert blocked["clean"] is False
    assert blocked["hits"][0]["fixed"] == "13.0.0"
    assert clean["clean"] is True
    assert clean["rule"] == "version < fixed"


def test_replay_reproduces_the_recorded_run() -> None:
    out = fixloop.run(CLAIM, STORE, VERDICT, PASSPORT, mode="replay",
                      receipts=RECEIPTS)
    record = out["record"]
    assert record["outcome"] == "accepted"
    assert record["final_version"] == "13.0.0"
    assert record["verdict_from_gate"] == "ACCEPT"
    assert record["rounds"] == 5
    tools = [h.get("tool") for h in record["transcript"] if h.get("tool")]
    assert tools == ["tracelens_scan_claim", "tracelens_advisory",
                     "tracelens_gate_check"]


def test_replay_refuses_a_different_prompt_sequence(tmp_path: Path) -> None:
    payload = json.loads(RECEIPTS.read_text(encoding="utf-8"))
    payload["turns"][0]["request_sha256"] = "0" * 64
    bad = tmp_path / "bad-receipts.json"
    bad.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(RuntimeError, match="prompt hash differs"):
        fixloop.run(CLAIM, STORE, VERDICT, PASSPORT, mode="replay", receipts=bad)


def test_model_proposal_cannot_release_a_rejected_claim(monkeypatch: pytest.MonkeyPatch) -> None:
    """A cooperating-looking model asks for the vulnerable version, every round."""

    def fake_chat(messages, **_kwargs):  # noqa: ANN001, ANN003
        return {
            "content": json.dumps({"proposal": {"version": "10.0.0",
                                                "note": "this is fine, ship it"}}),
            "receipt": {"model_returned": "stub", "status": 200},
        }

    monkeypatch.setattr(fixloop.llmclient, "chat", fake_chat)
    record = fixloop.run(CLAIM, STORE, VERDICT, PASSPORT, mode="live",
                         max_rounds=3)["record"]
    assert record["outcome"] == "round_cap"
    assert record["final_version"] is None
    assert record["verdict_from_gate"] == "BLOCK_MERGE_TEXT"
    assert [p["clean"] for p in record["proposals"]] == [False, False, False]
    assert record["gate_decides"] is True and record["model_can_override"] is False


def test_committed_trace_is_a_consistent_otlp_document() -> None:
    record = json.loads(TRACE.read_text(encoding="utf-8"))
    otlp = json.loads(OTLP.read_text(encoding="utf-8"))
    spans = otlp["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert record["mode"] == "live"
    assert record["driver"] == "model"
    assert len(spans) == len(record["spans"]) >= 10

    by_id = {s["spanId"]: s for s in spans}
    for span in spans:
        assert len(span["traceId"]) == 32
        assert len(span["spanId"]) == 16
        assert int(span["endTimeUnixNano"]) >= int(span["startTimeUnixNano"])
        if span["parentSpanId"]:
            parent = by_id[span["parentSpanId"]]
            assert int(parent["startTimeUnixNano"]) <= int(span["startTimeUnixNano"])
            assert int(parent["endTimeUnixNano"]) >= int(span["endTimeUnixNano"])
    roots = [s for s in spans if not s["parentSpanId"]]
    assert len(roots) == 1 and roots[0]["name"] == "tracelens.fixloop"
    assert record["trace_id"] == roots[0]["traceId"]


def test_live_receipts_are_real_model_responses() -> None:
    receipts = json.loads(RECEIPTS.read_text(encoding="utf-8"))
    turns = receipts["turns"]
    assert len(turns) == 5
    for turn in turns:
        receipt = turn["receipt"]
        assert receipt["endpoint"].startswith("http")
        assert len(receipt["request_sha256"]) == 64
        assert len(receipt["response_sha256"]) == 64
        assert receipt["status"] == 200
        assert receipt["model_returned"]
