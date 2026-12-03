"""Record a real MCP client/server transcript against a persisted Relate store.

This is not a mock: every line below is produced by calling mcpserver.handle()
on a real Session backed by a committed .rl file. Used as the video's
tool-call evidence and as an offline, replayable artefact.

    python -m tracelens.agenttranscript --out docs/mcp-transcript.jsonl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .mcpserver import Session, handle

ROOT = Path(__file__).resolve().parent.parent


def build_transcript(store: Path) -> list[dict[str, Any]]:
    session = Session(store)
    calls: list[tuple[str, dict[str, Any]]] = [
        ("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "tracelens-transcript", "version": "1.0"}}),
        ("notifications/initialized", {}),
        ("tools/list", {}),
        ("tools/call", {"name": "tracelens_graph_info", "arguments": {}}),
        ("tools/call", {"name": "tracelens_query_pack",
                        "arguments": {"pack": "Q1"}}),
        ("tools/call", {"name": "tracelens_judge", "arguments": {}}),
        ("tools/call", {"name": "tracelens_readonly_cypher",
                        "arguments": {"cypher": "MATCH (n) RETURN labels(n) AS labels, count(*) AS n "
                                                "ORDER BY n DESC LIMIT 5"}}),
        # A write attempt MUST be refused by the read-only guard.
        ("tools/call", {"name": "tracelens_readonly_cypher",
                        "arguments": {"cypher": "CREATE (n:Probe) RETURN n"}}),
        ("tools/call", {"name": "tracelens_readonly_cypher",
                        "arguments": {"cypher": "MATCH (n) DELETE n"}}),
    ]
    out: list[dict[str, Any]] = []
    for i, (method, params) in enumerate(calls, 1):
        request = {"jsonrpc": "2.0", "id": i, "method": method, "params": params}
        response = handle(request, session)
        out.append({"direction": "client->server", **request})
        if response is not None:
            out.append({"direction": "server->client", **response})
    return out


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m tracelens.agenttranscript")
    p.add_argument("--store", type=Path, default=ROOT / "store/demo-run.rl")
    p.add_argument("--out", type=Path, default=ROOT / "docs/mcp-transcript.jsonl")
    args = p.parse_args(argv)
    transcript = build_transcript(args.store)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in transcript) + "\n",
                        encoding="utf-8")
    writes_refused = sum(1 for x in transcript
                         if x.get("direction") == "server->client"
                         and "error" not in x
                         and isinstance(x.get("result"), dict)
                         and any("reject" in str(c.get("text", "")).lower()
                                 or "readonly" in str(c.get("text", "")).lower()
                                 for c in (x["result"].get("content") or [])))
    print("lines:", len(transcript), "write attempts refused:", writes_refused,
          "out:", args.out)


if __name__ == "__main__":
    main()
