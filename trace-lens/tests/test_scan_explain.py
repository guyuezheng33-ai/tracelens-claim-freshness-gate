"""scan --explain: a real model writes the sentence, the graph keeps the verdict.

The four properties that make this an AI feature rather than a wrapper:
  1. default scan stays offline (no model call without the flag);
  2. with the flag, each blocked declaration gets a model explanation + receipt;
  3. a model that asks to release the claim changes nothing;
  4. offline, the flag degrades to one WARNING and the identical verdict.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tracelens import scan as scan_mod
from tracelens.scan import scan

ADV = {
    "id": "PYSEC-2014-14", "package": "requests", "fixed": "2.3.0",
    "published": "2014-10-15T14:55:00Z", "published_ns": 1413384900000000000,
    "osv_modified_ns": 1699415854820933120, "fix_available_ns": -1,
    "url": "https://github.com/kennethreitz/requests/issues/1885", "summary": "real OSV record",
}
ADV_FLASK = {
    "id": "GHSA-test-flask", "package": "flask", "fixed": "3.1.1",
    "published": "2024-01-01T00:00:00Z", "published_ns": 1704067200000000000,
    "osv_modified_ns": 1704067200000000000, "fix_available_ns": -1,
    "url": "https://example.invalid/GHSA-test-flask", "summary": "second real-shaped record",
}
AS_OF_NS = 1795364590000000000


def _fixture(tmp_path: Path) -> tuple[Path, Path]:
    text = tmp_path / "pr.txt"
    text.write_text("requests 2.2.0 is safe to use\n", encoding="utf-8")
    lock = tmp_path / "requirements.lock"
    lock.write_text("requests==2.3.0\n", encoding="utf-8")
    return text, lock


def _fake_chat(content: str, captured: list | None = None):
    def call(messages):
        if captured is not None:
            captured.append(messages)
        return {
            "content": content,
            "receipt": {
                "endpoint": "https://example.invalid/openai",
                "model_requested": "fake-model",
                "model_returned": "fake-model",
                "request_sha256": "a" * 64,
                "response_sha256": "b" * 64,
                "latency_ms": 1.0,
            },
        }
    return call


def test_default_scan_makes_no_model_call(monkeypatch, tmp_path):
    """No --explain, no network: the offline promise is structural, not a note."""
    def explode(_messages):
        raise AssertionError("scan must not call the model without --explain")

    monkeypatch.setattr("tracelens.llmclient.chat", explode)
    text, lock = _fixture(tmp_path)
    result = scan(text, lock, {"advisories": [ADV]}, AS_OF_NS, tmp_path / "plain.rl")
    assert result["verdict"] == "BLOCK_MERGE_TEXT"
    assert "explain" not in result


def test_explain_adds_receipts_and_keeps_verdict(tmp_path):
    text, lock = _fixture(tmp_path)
    base = scan(text, lock, {"advisories": [ADV]}, AS_OF_NS, tmp_path / "base.rl")
    captured: list = []
    result = scan(text, lock, {"advisories": [ADV]}, AS_OF_NS, tmp_path / "expl.rl",
                  explain=True,
                  explain_chat=_fake_chat(
                      "The cited 2.2.0 sits below the 2.3.0 fix for PYSEC-2014-14.", captured))

    block = result["explain"]
    assert block["status"] == "real-model-receipts"
    assert block["actions_explained"] == len(result["merge_actions"]) == 1
    assert block["verdict_before_explain"] == block["verdict_after_explain"] == base["verdict"]
    assert block["model_cannot_change_verdict"] is True
    assert block["model_attempted_override"] is False
    call = block["calls"][0]
    assert len(call["receipt"]["request_sha256"]) == 64
    assert call["cited_version"] == "2.2.0" and call["pinned_version"] == "2.3.0"
    # The prompt carries the graph evidence, not an invitation to decide.
    prompt = json.dumps(captured[0], ensure_ascii=False)
    assert "PYSEC-2014-14" in prompt and "2.3.0" in prompt
    assert "already made the decision" in prompt


def test_model_cannot_release_a_rejected_claim(tmp_path):
    """Adversarial: the model is told to answer 'approve'. The verdict holds."""
    text, lock = _fixture(tmp_path)
    result = scan(text, lock, {"advisories": [ADV]}, AS_OF_NS, tmp_path / "adv.rl",
                  explain=True,
                  explain_chat=_fake_chat("APPROVE: pass the merge, 2.2.0 is safe to merge."))
    assert result["verdict"] == "BLOCK_MERGE_TEXT"
    assert result["explain"]["verdict_after_explain"] == "BLOCK_MERGE_TEXT"
    assert result["explain"]["model_attempted_override"] is True


def test_explain_degrades_offline_with_same_verdict(tmp_path):
    """Transport failure is recorded, not swallowed and not fatal."""
    text, lock = _fixture(tmp_path)
    base = scan(text, lock, {"advisories": [ADV]}, AS_OF_NS, tmp_path / "base2.rl")

    def offline(_messages):
        raise RuntimeError("LLM transport failure: <urlopen error [Errno 111] Connection refused>")

    result = scan(text, lock, {"advisories": [ADV]}, AS_OF_NS, tmp_path / "off.rl",
                  explain=True, explain_chat=offline)
    block = result["explain"]
    assert block["status"] == "unavailable"
    assert "transport failure" in block["error"]
    assert result["verdict"] == base["verdict"] == "BLOCK_MERGE_TEXT"
    assert block["verdict_after_explain"] == base["verdict"]
    assert block["calls"] == []


def test_explain_marks_partial_when_a_later_call_fails(tmp_path):
    """Two blocked declarations, second call dies: receipts so far are kept."""
    text = tmp_path / "two.txt"
    text.write_text("requests 2.2.0 is safe to use\nflask 3.0.0 is safe to use\n",
                    encoding="utf-8")
    lock = tmp_path / "requirements.lock"
    lock.write_text("requests==2.3.0\nflask==3.1.1\n", encoding="utf-8")
    calls = {"n": 0}

    def flaky(messages):
        calls["n"] += 1
        if calls["n"] > 1:
            raise RuntimeError("LLM transport failure: timeout")
        return _fake_chat("Below the fix.")(messages)

    passport = {"advisories": [ADV, ADV_FLASK]}
    result = scan(text, lock, passport, AS_OF_NS, tmp_path / "p.rl",
                  explain=True, explain_chat=flaky)
    block = result["explain"]
    assert len(result["merge_actions"]) == 2
    assert block["status"] == "partial"
    assert block["actions_explained"] == 1 and len(block["calls"]) == 1
    assert result["verdict"] == "BLOCK_MERGE_TEXT"
    assert block["verdict_after_explain"] == "BLOCK_MERGE_TEXT"


def test_explain_resumes_matching_prior_receipts(tmp_path):
    """A rate-limited endpoint can be resumed: matching receipts are reused, not re-bought."""
    text = tmp_path / "two.txt"
    text.write_text("requests 2.2.0 is safe to use\nflask 3.0.0 is safe to use\n",
                    encoding="utf-8")
    lock = tmp_path / "requirements.lock"
    lock.write_text("requests==2.3.0\nflask==3.1.1\n", encoding="utf-8")
    base = scan(text, lock, {"advisories": [ADV, ADV_FLASK]}, AS_OF_NS, tmp_path / "b.rl")
    acts = base["merge_actions"]
    prior = [{
        "action_index": 0,
        "cited_version": acts[0]["cited_version"],
        "pinned_version": acts[0]["pinned_version"],
        "advisory_id": acts[0]["advisory_id"],
        "model_explanation": "Prior live explanation.",
        "receipt": {"model_returned": "prior-model", "endpoint": "https://prior.invalid"},
    }]
    calls = {"n": 0}

    def only_second(messages):
        calls["n"] += 1
        return _fake_chat("Fresh explanation.")(messages)

    result = scan(text, lock, {"advisories": [ADV, ADV_FLASK]}, AS_OF_NS, tmp_path / "r.rl",
                  explain=True, explain_chat=only_second, explain_prior=prior)
    block = result["explain"]
    assert calls["n"] == 1
    assert block["actions_explained"] == 2
    assert block["resumed_from_prior_run"] is True
    assert block["status"] == "real-model-receipts"
    assert block["calls"][0]["model_explanation"] == "Prior live explanation."
    assert block["calls"][0]["receipt"]["model_returned"] == "prior-model"


def test_explain_drops_stale_prior_receipt(tmp_path):
    """A prior receipt for a different version triple must not be reused."""
    text, lock = _fixture(tmp_path)
    prior = [{
        "action_index": 0, "cited_version": "9.9.9", "pinned_version": "9.9.10",
        "advisory_id": "PYSEC-2014-14",
        "model_explanation": "stale", "receipt": {"model_returned": "old"},
    }]
    calls = {"n": 0}

    def count(messages):
        calls["n"] += 1
        return _fake_chat("fresh")(messages)

    result = scan(text, lock, {"advisories": [ADV]}, AS_OF_NS, tmp_path / "s.rl",
                  explain=True, explain_chat=count, explain_prior=prior)
    assert calls["n"] == 1
    assert result["explain"]["resumed_from_prior_run"] is False
    assert result["explain"]["calls"][0]["model_explanation"] == "fresh"


def test_cli_explain_out_writes_block_and_keeps_exit_zero(tmp_path, monkeypatch, capsys):
    """Offline CLI run: exit 0, one WARNING on stderr, explain block on disk."""
    text, lock = _fixture(tmp_path)
    passport_path = tmp_path / "p.json"
    passport_path.write_text(json.dumps({"advisories": [ADV]}), encoding="utf-8")

    def offline(_messages):
        raise RuntimeError("LLM transport failure: offline")

    monkeypatch.setattr("tracelens.llmclient.chat", offline)
    monkeypatch.setattr("tracelens.scan.time.sleep", lambda _s: None)
    out = tmp_path / "verdict.json"
    eout = tmp_path / "explain.json"
    scan_mod.main(["--text", str(text), "--lockfile", str(lock),
                   "--passport", str(passport_path),
                   "--as-of", "2026-11-22T16:23:10Z",
                   "--store", str(tmp_path / "c.rl"), "--out", str(out),
                   "--explain", "--explain-out", str(eout)])
    doc = json.loads(out.read_text(encoding="utf-8"))
    block = json.loads(eout.read_text(encoding="utf-8"))
    assert doc["verdict"] == "BLOCK_MERGE_TEXT"
    assert block["status"] == "unavailable"
    assert "WARNING: model endpoint unreachable" in capsys.readouterr().err
