"""Read-only MCP stdio server for TraceLens.

Model Context Protocol over stdio is newline-delimited JSON-RPC 2.0. No third
party package is required: this module implements the three methods an MCP
client needs (initialize / tools/list / tools/call) with the standard library,
so any MCP-capable agent can inspect a TraceLens store without write access.

Safety contract (R4): every tool is a read. ``tracelens_readonly_cypher``
rejects any statement whose vocabulary contains a write verb, and opens the
store with ``read_only=True`` as a second line of defence. A rejected query
returns isError=true and never reaches the database.

stdout carries protocol messages only. Diagnostics go to stderr / auditlog.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import relate

from .auditlog import log_event
from .judge import judge
from .paths import rel
from .querypacks import QUERIES, run_pack
from .schema import GraphMapper  # noqa: F401 - keeps the import surface explicit

PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "tracelens-readonly"

# Write verbs are rejected even inside a comment-like string: the tool is a
# read interface, not a sanitizer. False positives are acceptable here.
WRITE_RX = re.compile(
    r"\b(CREATE|MERGE|SET|DELETE|REMOVE|DROP|DETACH|CALL|LOAD\s+CSV|FOREACH|"
    r"INSERT|UPDATE|UPSERT|TRUNCATE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)
READ_START_RX = re.compile(r"^\s*(MATCH|OPTIONAL\s+MATCH|WITH|UNWIND|RETURN)\b", re.IGNORECASE)


def is_readonly(cypher: str) -> tuple[bool, str]:
    """Return (allowed, reason). Two independent gates: prefix and write verbs."""
    text = (cypher or "").strip()
    if not text:
        return False, "empty query"
    if not READ_START_RX.match(text):
        return False, "query must start with MATCH/OPTIONAL MATCH/WITH/UNWIND/RETURN"
    hit = WRITE_RX.search(text)
    if hit:
        return False, "write verb rejected: %s" % hit.group(0).upper()
    if ";" in text.rstrip(";"):
        return False, "multiple statements rejected"
    return True, ""


def tool_specs(include_scan: bool = False) -> list[dict]:
    specs: list[dict] = [
        {
            "name": "tracelens_query_pack",
            "description": (
                "Run one of the four graph-native diagnostic packs (Q1 path to "
                "evidence, Q2 convergence motif, Q3 unsupported claim, Q4 cost "
                "subtree) on the read-only TraceLens store. Returns JSON rows."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "pack": {"type": "string", "enum": ["Q1", "Q2", "Q3", "Q4"]},
                    "params": {"type": "object", "additionalProperties": True},
                },
                "required": ["pack"],
            },
        },
        {
            "name": "tracelens_judge",
            "description": (
                "Structure-derived verdict: does the graph localize the true "
                "cause while a global-lowest-score baseline misidentifies it? "
                "Returns checks, baseline pick, convergence causes, verdict."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {"threshold": {"type": "number"}},
                "required": [],
            },
        },
        {
            "name": "tracelens_graph_info",
            "description": "Node count, relationship count, labels and relationship types.",
            "inputSchema": {"type": "object", "properties": {}, "required": []},
        },
        {
            "name": "tracelens_readonly_cypher",
            "description": (
                "Run an arbitrary READ-ONLY Cypher query against the store. "
                "Write verbs and multi-statement input are rejected before execution."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {"cypher": {"type": "string"}},
                "required": ["cypher"],
            },
        },
    ]
    if include_scan:
        specs.extend(SCAN_TOOLS)
    return specs


SCAN_TOOLS: list[dict] = [
    {
        "name": "tracelens_scan_claim",
        "description": (
            "Look up one blocked dependency declaration from the committed scan "
            "verdict: package, cited version, pinned version, advisory id/aliases "
            "and public evidence URL. Read-only."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"claim_id": {"type": "string"}},
            "required": ["claim_id"],
        },
    },
    {
        "name": "tracelens_advisory",
        "description": (
            "List the real OSV advisories committed for a package, with the fix "
            "version each one names. Read-only."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"package": {"type": "string"}},
            "required": ["package"],
        },
    },
    {
        "name": "tracelens_gate_check",
        "description": (
            "Ask whether a package version would still be flagged by the "
            "committed advisory data (version < fixed). Advisory only: the merge "
            "verdict is computed by the gate, never by the caller."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"package": {"type": "string"}, "version": {"type": "string"}},
            "required": ["package", "version"],
        },
    },
]


class Session:
    def __init__(self, store: str | Path, verdict: str | Path | None = None,
                 passport: str | Path | None = None):
        self.store = str(store)
        self.verdict_path = str(verdict) if verdict else None
        self.passport_path = str(passport) if passport else None
        self._cache: dict[str, Any] = {}

    @property
    def scan_ready(self) -> bool:
        """The dependency tools need both a scan verdict and its OSV passport."""
        return bool(self.verdict_path and self.passport_path)

    def _json(self, path: str) -> dict:
        if path not in self._cache:
            self._cache[path] = json.loads(Path(path).read_text(encoding="utf-8"))
        return self._cache[path]

    def _claims(self) -> dict[str, dict]:
        """Blocked declarations from the scan verdict, keyed by the graph's claim id."""
        if "claims" not in self._cache:
            data = self._json(self.verdict_path)  # type: ignore[arg-type]
            actions = {str(a.get("cited_version")): a
                       for a in data.get("merge_actions") or []}
            claims: dict[str, dict] = {}
            for row in data.get("Q8_declaration_drift") or []:
                cid = str(row.get("claim_id"))
                act = actions.get(str(row.get("cited_version")), {})
                claims[cid] = {
                    "claim_id": cid,
                    "package": row.get("package"),
                    "cited_version": row.get("cited_version"),
                    "pinned_version": row.get("pinned_version"),
                    "advisory_id": row.get("advisory_id"),
                    "aliases": row.get("aliases") or [],
                    "public_evidence": row.get("advisory_url"),
                    "declaration": row.get("claim_text"),
                    "gate_action": act.get("action"),
                }
            self._cache["claims"] = claims
        return self._cache["claims"]

    def _advisories(self, package: str | None = None) -> list[dict]:
        data = self._json(self.passport_path)  # type: ignore[arg-type]
        rows = data.get("advisories") or []
        if package:
            want = str(package).strip().lower().replace("_", "-")
            rows = [r for r in rows
                    if str(r.get("package", "")).strip().lower().replace("_", "-") == want]
        return rows

    def _gate_check(self, package: str, version: str) -> dict:
        """Apply the same rule the scanner applies: below the fix line = affected.

        This is a read-only recommendation helper for the agent, not a verdict:
        it uses the committed real OSV range (a single `fixed` event per record)
        and never decides whether a merge may proceed.
        """
        from .expiry import parse_version, version_affected

        try:
            parse_version(version)
        except Exception:  # noqa: BLE001 - unparseable versions are a normal refusal
            return {"clean": False, "reason": "unparseable version %r" % version,
                    "package": package, "version": version}
        hits = []
        for adv in self._advisories(package):
            view = {"fixed": adv.get("fixed") or ""}
            if version_affected(view, version):
                hits.append({"advisory_id": adv.get("id"), "fixed": adv.get("fixed"),
                             "aliases": adv.get("aliases") or [],
                             "url": adv.get("url")})
        if hits:
            first = hits[0]
            return {
                "clean": False,
                "package": package,
                "version": version,
                "reason": "affected by %s (fixed %s)" % (first["advisory_id"], first["fixed"]),
                "hits": hits,
            }
        fixed = [a.get("fixed") for a in self._advisories(package) if a.get("fixed")]
        return {
            "clean": True,
            "package": package,
            "version": version,
            "reason": "not below any committed fix line for this package",
            "fix_lines": sorted(set(fixed)),
            "rule": "version < fixed",
        }

    def _db(self):
        return relate.Database(self.store, read_only=True)

    def call(self, name: str, args: dict) -> dict:
        if name == "tracelens_query_pack":
            pack = str(args.get("pack", ""))
            if pack not in QUERIES:
                return self._error("unknown pack %r" % pack)
            db = self._db()
            try:
                # Pass None when the caller gave no params: run_pack then
                # discovers parameters from graph structure. Passing {} here
                # used to suppress discovery and leave fixture-only defaults,
                # making Q1/Q3/Q4 return zero rows on a real store.
                explicit = args.get("params")
                rows = run_pack(db, pack, explicit if explicit else None)
            finally:
                db.close()
            log_event("mcp_tool", tool=name, pack=pack, rows=len(rows))
            return self._text(json.dumps(rows, ensure_ascii=False, default=str))

        if name == "tracelens_judge":
            threshold = float(args.get("threshold", 0.5))
            verdict = judge(self.store, threshold=threshold)
            log_event("mcp_tool", tool=name, verdict=verdict["verdict"])
            return self._text(json.dumps(verdict, ensure_ascii=False))

        if name == "tracelens_graph_info":
            db = self._db()
            try:
                info = {
                    "node_count": db.node_count(),
                    "relationship_count": db.relationship_count(),
                    "labels": db.labels(),
                    "relationship_types": db.relationship_types(),
                }
            finally:
                db.close()
            log_event("mcp_tool", tool=name)
            return self._text(json.dumps(info, ensure_ascii=False, default=str))

        if name == "tracelens_readonly_cypher":
            cypher = str(args.get("cypher", ""))
            ok, reason = is_readonly(cypher)
            if not ok:
                log_event("mcp_rejected", tool=name, reason=reason)
                return self._error(reason)
            db = self._db()
            try:
                rows = list(db.execute(cypher, {}).data)
            finally:
                db.close()
            log_event("mcp_tool", tool=name, rows=len(rows))
            return self._text(json.dumps(rows, ensure_ascii=False, default=str))

        if name == "tracelens_scan_claim":
            cid = str(args.get("claim_id", ""))
            claim = self._claims().get(cid)
            if not claim:
                return self._error("unknown claim_id %r (known: %s)"
                                   % (cid, ", ".join(sorted(self._claims())[:8])))
            log_event("mcp_tool", tool=name, claim=cid)
            return self._text(json.dumps(claim, ensure_ascii=False, default=str))

        if name == "tracelens_advisory":
            package = str(args.get("package", ""))
            rows = [{"advisory_id": a.get("id"), "fixed": a.get("fixed"),
                     "published": a.get("published"), "aliases": a.get("aliases") or [],
                     "url": a.get("url"), "summary": str(a.get("summary", ""))[:200]}
                    for a in self._advisories(package)]
            log_event("mcp_tool", tool=name, package=package, rows=len(rows))
            return self._text(json.dumps(rows, ensure_ascii=False, default=str))

        if name == "tracelens_gate_check":
            package = str(args.get("package", ""))
            version = str(args.get("version", ""))
            if not package or not version:
                return self._error("package and version are required")
            result = self._gate_check(package, version)
            log_event("mcp_tool", tool=name, package=package, version=version,
                      clean=bool(result.get("clean")))
            return self._text(json.dumps(result, ensure_ascii=False, default=str))

        return self._error("unknown tool %r" % name)

    @staticmethod
    def _text(payload: str) -> dict:
        return {"content": [{"type": "text", "text": payload}], "isError": False}

    @staticmethod
    def _error(message: str) -> dict:
        return {"content": [{"type": "text", "text": message}], "isError": True}


def handle(msg: dict, session: Session) -> dict | None:
    """Handle one JSON-RPC message. Returns None for notifications."""
    method = msg.get("method")
    rid = msg.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0", "id": rid,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": "1.0.0"},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if method in ("notifications/initialized", "initialized"):
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid,
                "result": {"tools": tool_specs(session.scan_ready)}}
    if method == "tools/call":
        params = msg.get("params") or {}
        name = str(params.get("name", ""))
        args = params.get("arguments") or {}
        try:
            result = session.call(name, args)
        except Exception as exc:  # noqa: BLE001 - MCP must convert any tool error into a JSON-RPC error result
            result = Session._error("%s: %s" % (type(exc).__name__, exc))
        return {"jsonrpc": "2.0", "id": rid, "result": result}
    if rid is None:
        return None
    return {
        "jsonrpc": "2.0", "id": rid,
        "error": {"code": -32601, "message": "method not found: %s" % method},
    }


def serve(store: str | Path, verdict: str | Path | None = None,
          passport: str | Path | None = None) -> None:
    session = Session(store, verdict=verdict, passport=passport)
    log_event("mcp_server_start", store=rel(store), scan_tools=session.scan_ready)
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None,
                   "error": {"code": -32700, "message": "parse error"}}
        else:
            out = handle(msg, session)
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m tracelens.mcpserver")
    p.add_argument("--store", required=True, help="read-only .rl store to expose")
    p.add_argument("--verdict", default=None,
                   help="scan verdict json; with --passport it enables the three "
                        "dependency tools (claim / advisory / gate check)")
    p.add_argument("--passport", default=None, help="OSV passport json paired with --verdict")
    args = p.parse_args(argv)
    serve(args.store, args.verdict, args.passport)


if __name__ == "__main__":
    main()
