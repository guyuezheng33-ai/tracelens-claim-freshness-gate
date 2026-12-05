"""A real model in the loop: the agent may only read the graph, never decide.

The gate computes the verdict. This module gives a model the tools to *look*
and one thing to *propose* (a fixed version), then re-runs the gate on every
proposal until the gate is satisfied or the round cap is hit. Each step becomes
an OpenTelemetry span with real wall-clock nanoseconds, exported as OTLP/JSON,
so the trace is a run artifact rather than a hand-written fixture.

Two modes, both recorded in the output:

  * ``live``   -- real HTTPS calls to the configured model endpoint, one receipt
                  per turn (endpoint, model, hashes, latency).
  * ``replay`` -- re-executes the *same prompt sequence* against committed model
                  replies, and refuses if any prompt hash differs from the
                  receipt it is replaying. This is how offline CI reproduces the
                  loop without pretending a network call happened.

A model turn is one of::

    {"tool": "tracelens_advisory", "args": {"package": "flask"}}
    {"proposal": {"version": "3.1.1", "note": "..."}}

Anything else is a protocol error and gets one corrective retry; after that the
run fails loudly rather than inventing a decision. ``driver`` therefore says
``model`` only when a model actually chose every action.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import time
from pathlib import Path
from typing import Any

from . import llmclient
from .auditlog import log_event
from .mcpserver import Session, handle
from .paths import rel

ROOT = Path(__file__).resolve().parent.parent
MAX_ROUNDS = 6
MAX_PROTOCOL_RETRIES = 2

SYSTEM_PROMPT = """You are the release agent for one dependency declaration that
the TraceLens gate has already rejected. The gate's verdict is final; you cannot
appeal it. Your only goal is to propose a version the gate accepts.

You have read-only tools. Reply with exactly one JSON object per turn, nothing else:

  {"tool": "<name>", "args": {...}}
  {"proposal": {"version": "<version>", "note": "<one short sentence>"}}

Tools:
  tracelens_scan_claim  {"claim_id": "..."}          the blocked declaration
  tracelens_advisory    {"package": "..."}           real advisories + fix versions
  tracelens_gate_check  {"package": "...", "version": "..."}  would the gate still flag it?
  tracelens_readonly_cypher {"cypher": "MATCH ..."}  read-only graph query

Rules:
- Never propose a version before calling tracelens_advisory or tracelens_gate_check.
- Prefer the smallest version that satisfies every fix line you saw.
- The gate re-checks every proposal; if it rejects, you get the reason and try again.
"""


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------- #
# spans
# --------------------------------------------------------------------------- #

class Tracer:
    """Minimal OTel-shaped span recorder: real clock, explicit parent links."""

    def __init__(self, service: str):
        self.service = service
        self.trace_id = secrets.token_hex(16)
        self.spans: list[dict] = []

    def span(self, name: str, parent: str | None = None, **attrs: Any) -> dict:
        span = {
            "traceId": self.trace_id,
            "spanId": secrets.token_hex(8),
            "parentSpanId": parent or "",
            "name": name,
            "kind": 1,
            "start_ns": time.time_ns(),
            "end_ns": None,
            "attrs": {k: v for k, v in attrs.items() if v is not None},
        }
        self.spans.append(span)
        return span

    @staticmethod
    def end(span: dict, **attrs: Any) -> dict:
        span["end_ns"] = time.time_ns()
        span["attrs"].update({k: v for k, v in attrs.items() if v is not None})
        return span

    def otlp(self) -> dict:
        """Standard OTLP/JSON, the shape an OpenTelemetry collector accepts."""
        spans = []
        for s in self.spans:
            spans.append({
                "traceId": s["traceId"],
                "spanId": s["spanId"],
                "parentSpanId": s["parentSpanId"],
                "name": s["name"],
                "kind": s["kind"],
                "startTimeUnixNano": str(s["start_ns"]),
                "endTimeUnixNano": str(s["end_ns"] or s["start_ns"]),
                "attributes": [{"key": k, "value": _otlp_value(v)}
                               for k, v in sorted(s["attrs"].items())],
                "status": {"code": 1 if s["attrs"].get("status") != "ERROR" else 2,
                           "message": "" if s["attrs"].get("status") != "ERROR"
                           else str(s["attrs"].get("error", ""))},
            })
        return {
            "resourceSpans": [{
                "resource": {"attributes": [
                    {"key": "service.name", "value": {"stringValue": self.service}},
                    {"key": "tracelens.trace_kind",
                     "value": {"stringValue": "agent-fix-loop"}},
                ]},
                "scopeSpans": [{
                    "scope": {"name": "tracelens.fixloop", "version": "1.0.0"},
                    "spans": spans,
                }],
            }]
        }


def _otlp_value(value: Any) -> dict:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    return {"stringValue": str(value)}


# --------------------------------------------------------------------------- #
# tool plumbing: the same JSON-RPC surface an external MCP client uses
# --------------------------------------------------------------------------- #

def _chat_with_backoff(messages: list[dict[str, str]], max_attempts: int = 5) -> dict:
    """One model turn, retried only on transport/rate-limit failures.

    The free public endpoint returns 402/429 between bursts; a retry is a
    schedule, not a lie: no content is invented, and a turn that never succeeds
    fails the run instead of being skipped.
    """
    delay = 8
    last: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return llmclient.chat(messages, max_tokens=240, temperature=0.0)
        except RuntimeError as exc:
            last = exc
            if attempt == max_attempts:
                break
            time.sleep(delay)
            delay = min(delay * 2, 60)
    raise RuntimeError("model turn failed after %d attempts: %s" % (max_attempts, last))


def _rpc(session: Session, method: str, params: dict, rid: int) -> dict:
    msg = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params}
    reply = handle(msg, session)
    if reply is None or "result" not in reply:
        raise RuntimeError("MCP call failed: %s" % reply)
    return reply["result"]


def _text_of(result: dict) -> str:
    return "".join(p.get("text", "") for p in result.get("content") or [])


def call_tool(session: Session, name: str, args: dict, rid: int) -> tuple[str, bool]:
    result = _rpc(session, "tools/call", {"name": name, "arguments": args}, rid)
    return _text_of(result), not bool(result.get("isError"))


# --------------------------------------------------------------------------- #
# model turn parsing
# --------------------------------------------------------------------------- #

def parse_turn(content: str) -> dict:
    """Accept the JSON protocol, tolerate a fenced block or one line of prose."""
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("no JSON object in model reply")
        obj = json.loads(text[start:end + 1])
    if not isinstance(obj, dict):
        raise ValueError("model reply is not an object")
    if "tool" in obj and isinstance(obj.get("tool"), str):
        return {"kind": "tool", "tool": obj["tool"], "args": obj.get("args") or {}}
    if "proposal" in obj:
        prop = obj["proposal"]
        if isinstance(prop, str):
            prop = {"version": prop}
        if not isinstance(prop, dict) or not str(prop.get("version", "")).strip():
            raise ValueError("proposal has no version")
        return {"kind": "proposal", "version": str(prop["version"]).strip(),
                "note": str(prop.get("note", ""))[:200]}
    raise ValueError("model reply is neither a tool call nor a proposal")


# --------------------------------------------------------------------------- #
# the loop
# --------------------------------------------------------------------------- #

def run(claim_id: str, store: str | Path, verdict: str | Path, passport: str | Path,
        mode: str = "replay", receipts: str | Path | None = None,
        max_rounds: int = MAX_ROUNDS) -> dict:
    if mode not in ("live", "replay"):
        raise ValueError("mode must be live or replay")
    if mode == "replay" and not receipts:
        raise ValueError("replay mode needs a receipts file")

    session = Session(store, verdict=verdict, passport=passport)
    if not session.scan_ready:
        raise RuntimeError("scan session needs both --verdict and --passport")
    claim = session._claims().get(claim_id)  # noqa: SLF001 - same package, deliberate
    if not claim:
        raise RuntimeError("unknown claim %r" % claim_id)

    tracer = Tracer("tracelens-fixloop")
    root = tracer.span("tracelens.fixloop", claim_id=claim_id, mode=mode,
                       package=claim["package"], cited_version=claim["cited_version"])

    saved_turns: list[dict] = []
    if mode == "replay":
        saved_turns = json.loads(Path(receipts).read_text(encoding="utf-8"))["turns"]
        if saved_turns and saved_turns[0].get("claim_id") not in (None, claim_id):
            raise RuntimeError("receipts were recorded for claim %r"
                               % saved_turns[0].get("claim_id"))
    replay_index = 0

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": (
            "Blocked declaration id: %s\nPackage: %s\nCited version: %s\n"
            "Find out why it is blocked, then propose a version. Start with a tool call."
            % (claim_id, claim["package"], claim["cited_version"]))},
    ]

    history: list[dict] = []
    proposed: list[dict] = []
    verdict_now: dict | None = None
    rounds = 0
    protocol_errors = 0
    outcome = "round_cap"

    while rounds < max_rounds:
        rounds += 1
        turn_span = tracer.span("agent.turn", root["spanId"], round=rounds)

        request_sha = _digest(json.dumps(messages, ensure_ascii=False))
        llm_span = tracer.span("llm.turn", turn_span["spanId"], round=rounds,
                               request_sha256=request_sha)

        if mode == "live":
            reply = _chat_with_backoff(messages)
            content, receipt = reply["content"], reply["receipt"]
        else:
            if replay_index >= len(saved_turns):
                raise RuntimeError("receipts exhausted at round %d" % rounds)
            saved = saved_turns[replay_index]
            if saved.get("request_sha256") != request_sha:
                raise RuntimeError(
                    "replay mismatch at round %d: prompt hash differs from the "
                    "recorded turn; refusing to pretend this is the same run" % rounds)
            content, receipt = saved["content"], saved.get("receipt") or {}
        replay_index += 1
        saved_turns_record = {"round": rounds, "request_sha256": request_sha,
                              "content": content, "receipt": receipt}
        if mode == "live":
            saved_turns.append({**saved_turns_record, "claim_id": claim_id})

        tracer.end(llm_span, response_sha256=_digest(content),
                   model=receipt.get("model_returned") or receipt.get("model_requested"),
                   latency_ms=receipt.get("latency_ms"),
                   usage_output=(receipt.get("usage") or {}).get("completion_tokens")
                   if isinstance(receipt.get("usage"), dict) else None)

        try:
            action = parse_turn(content)
        except (ValueError, json.JSONDecodeError) as exc:
            protocol_errors += 1
            history.append({"round": rounds, "model_said": content[:200],
                            "protocol_error": str(exc)})
            tracer.end(turn_span, status="ERROR", error=str(exc))
            messages.append({"role": "assistant", "content": content[:1200]})
            messages.append({"role": "user", "content": (
                "That was not the protocol. Reply with one JSON object only, either "
                '{"tool": "...", "args": {...}} or {"proposal": {"version": "..."}}.')})
            if protocol_errors > MAX_PROTOCOL_RETRIES:
                outcome = "protocol_error"
                break
            continue

        history.append({"round": rounds, "model_said": content[:600]})
        messages.append({"role": "assistant", "content": content[:1200]})

        if action["kind"] == "tool":
            tool_span = tracer.span("mcp.tools/call", turn_span["spanId"],
                                    tool=action["tool"], round=rounds)
            payload, ok = call_tool(session, action["tool"], action["args"], 100 + rounds)
            tracer.end(tool_span, ok=ok, args_hash=_digest(json.dumps(action["args"], sort_keys=True)),
                       result_chars=len(payload),
                       status="OK" if ok else "ERROR")
            history[-1]["tool"] = action["tool"]
            history[-1]["tool_ok"] = ok
            messages.append({"role": "user", "content": "tool result:\n" + payload[:2400]})
            tracer.end(turn_span, action="tool", tool=action["tool"])
            continue

        version = action["version"]
        gate_span = tracer.span("gate.check", turn_span["spanId"], round=rounds,
                                package=claim["package"], proposed_version=version)
        verdict_now = session._gate_check(claim["package"], version)  # noqa: SLF001
        proposed.append({"round": rounds, "version": version, "clean": verdict_now["clean"],
                         "reason": verdict_now["reason"], "note": action.get("note", "")})
        tracer.end(gate_span, clean=verdict_now["clean"],
                   status="OK" if verdict_now["clean"] else "REJECTED")

        if verdict_now["clean"]:
            outcome = "accepted"
            tracer.end(turn_span, action="proposal", accepted=True)
            messages.append({"role": "assistant", "content": content[:1200]})
            messages.append({"role": "user", "content": "gate accepted %s." % version})
            break

        tracer.end(turn_span, action="proposal", accepted=False)
        messages.append({"role": "user", "content": (
            'gate rejected version %s: %s. Propose a different version; check with '
            "tracelens_gate_check first if you need to." % (version, verdict_now["reason"]))})

    final_version = proposed[-1]["version"] if proposed and proposed[-1]["clean"] else None
    tracer.end(root, outcome=outcome, rounds=rounds, accepted=bool(final_version),
               final_version=final_version or "",
               status="OK" if final_version else "ERROR")

    record = {
        "schema": "tracelens/agent-fix-loop@1",
        "mode": mode,
        "driver": "model" if mode == "live" else "model (replayed receipts)",
        "claim": claim,
        "outcome": outcome,
        "rounds": rounds,
        "proposals": proposed,
        "final_version": final_version,
        "verdict_from_gate": "ACCEPT" if final_version else "BLOCK_MERGE_TEXT",
        "gate_decides": True,
        "model_can_override": False,
        "transcript": history,
        "spans": [
            {"name": s["name"], "span_id": s["spanId"], "parent": s["parentSpanId"],
             "duration_ms": round(((s["end_ns"] or s["start_ns"]) - s["start_ns"]) / 1e6, 3),
             "attrs": s["attrs"]}
            for s in tracer.spans
        ],
        "trace_id": tracer.trace_id,
        "trace_file": None,
        "receipts": ([{k: v for k, v in t.items() if k != "content"} for t in saved_turns]
                     if mode == "live" else None),
    }
    log_event("agent_fix_loop", claim=claim_id, mode=mode, outcome=outcome,
              rounds=rounds, final=final_version or "")
    return {"record": record, "otlp": tracer.otlp(), "receipts": saved_turns}


def render_markdown(record: dict) -> str:
    """A judge-readable transcript; every line comes from the recorded run."""
    claim = record["claim"]
    lines = [
        "# Agent fix loop — recorded run",
        "",
        "Claim `%s` (%s %s) was already blocked by the gate. The model could only "
        "read the graph and propose; the gate re-checked every proposal."
        % (claim["claim_id"], claim["package"], claim["cited_version"]),
        "",
        "- mode: `%s` · driver: `%s` · rounds: %d · outcome: `%s`"
        % (record["mode"], record["driver"], record["rounds"], record["outcome"]),
        "- trace id: `%s` · spans: %d · OTLP: `%s`"
        % (record["trace_id"], len(record["spans"]), record["trace_file"]),
        "- final version: `%s` (verdict `%s`)"
        % (record["final_version"] or "none", record["verdict_from_gate"]),
        "",
        "| round | model action | gate |",
        "|---|---|---|",
    ]
    proposals = {p["round"]: p for p in record["proposals"]}
    for turn in record["transcript"]:
        rnd = turn["round"]
        if turn.get("tool"):
            act = "tool `%s`" % turn["tool"]
            gate = "—"
        elif turn.get("protocol_error"):
            act = "not the protocol (one corrective retry)"
            gate = "—"
        elif rnd in proposals:
            prop = proposals[rnd]
            act = "propose `%s`" % prop["version"]
            gate = "accepted" if prop["clean"] else "rejected: %s" % prop["reason"]
        else:
            act = "protocol error"
            gate = "—"
        lines.append("| %d | %s | %s |" % (rnd, act, gate))
    lines += [
        "",
        "Spans (name, duration):",
        "",
    ]
    for span in record["spans"]:
        extra = span["attrs"].get("tool") or span["attrs"].get("proposed_version") or ""
        lines.append("- `%s`%s — %.1f ms" % (span["name"],
                                             (" (%s)" % extra) if extra else "",
                                             span["duration_ms"]))
    lines += [
        "",
        "The gate is not in the model's hands: `gate_decides: true`, "
        "`model_can_override: false`. A model that keeps proposing the vulnerable "
        "version gets `round_cap` and `BLOCK_MERGE_TEXT` (see "
        "`tests/test_fixloop.py::test_model_proposal_cannot_release_a_rejected_claim`).",
        "",
    ]
    return "\n".join(lines)


def write(record: dict, otlp: dict, receipts: list[dict], out: Path,
          out_otlp: Path, out_receipts: Path | None,
          out_md: Path | None = None) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_otlp.parent.mkdir(parents=True, exist_ok=True)
    out_otlp.write_text(json.dumps(otlp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_receipts is not None and receipts:
        payload = {"schema": "tracelens/agent-fix-loop-receipts@1",
                   "claim_id": record["claim"]["claim_id"],
                   "turns": receipts}
        out_receipts.parent.mkdir(parents=True, exist_ok=True)
        out_receipts.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
    if out_md is not None:
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(render_markdown(record), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    tl = ROOT
    p = argparse.ArgumentParser(prog="python -m tracelens.fixloop")
    p.add_argument("--claim", required=True, help="claim id, e.g. scan:flask:2.3.0")
    p.add_argument("--store", default=str(tl / "real-traces/scan/scan.rl"))
    p.add_argument("--verdict", default=str(tl / "docs/scan-verdict.json"))
    p.add_argument("--passport", default=str(tl / "real-traces/scan/osv-batch-passport.json"))
    p.add_argument("--mode", choices=["live", "replay"], default="replay")
    p.add_argument("--receipts", default=str(tl / "docs/agent-loop-receipts.json"))
    p.add_argument("--out", default=str(tl / "docs/agent-loop.json"))
    p.add_argument("--out-otlp", default=str(tl / "docs/agent-loop.otlp.json"))
    p.add_argument("--out-md", default=str(tl / "docs/agent-loop.md"))
    p.add_argument("--save-receipts", default=None,
                   help="live mode: where to write the per-turn receipts")
    p.add_argument("--allow-error-exit", action="store_true",
                   help="exit 0 even when the loop did not converge (for exploration)")
    args = p.parse_args(argv)

    out = run(args.claim, args.store, args.verdict, args.passport,
              mode=args.mode,
              receipts=None if args.mode == "live" else args.receipts)
    record, otlp = out["record"], out["otlp"]
    record["trace_file"] = rel(Path(args.out_otlp))
    save = Path(args.save_receipts) if (args.save_receipts and args.mode == "live") else None
    write(record, otlp, out["receipts"], Path(args.out), Path(args.out_otlp), save,
          Path(args.out_md))
    print(json.dumps({
        "mode": args.mode,
        "outcome": record["outcome"],
        "rounds": record["rounds"],
        "final_version": record["final_version"],
        "spans": len(record["spans"]),
        "trace_id": record["trace_id"],
        "otlp": args.out_otlp,
    }, ensure_ascii=False, indent=2))
    if not record["final_version"] and not args.allow_error_exit:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
