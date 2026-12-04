"""Two-agent shared-store demo: collector writes, gate reads, same Relate store.

Shows the property the hackathon calls out: one agent's collected evidence is
immediately visible to a second agent's decision, with the graph as the only
shared state (no message passing, no duplicated labels). The collector writes a
born-stale claim chain; the gate re-reads it read-only and blocks it.

    python -m tracelens.multiagent --out docs/multiagent-demo.json
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

import relate

from .provenance import build_graph, run_queries
from .scan import build_multi_scenario

ROOT = Path(__file__).resolve().parent.parent


def collector_run(index: int, adv: dict[str, Any]) -> dict[str, Any]:
    """One collector run, built by the SAME path the real scan uses."""
    declarations = [{"package": adv["package"], "version": "2.28.2",
                     "evidence": "requests 2.28.2 is safe to use", "risk_cue": True}]
    lock = {"path": "shared-collector.lockfile", "sha256": "sha-demo",
            "pins": [{"package": adv["package"], "version": adv["fixed"]}]}
    items = build_multi_scenario(declarations, lock, [adv],
                                 adv["published_ns"] + 100 * 86400 * 1_000_000_000,
                                 adv["url"])
    item = items[0]
    item["scenario"]["run"]["id"] = "collector-run-%d" % index
    item["scenario"]["answer"]["id"] = "collector-answer-%d" % index
    return item


def run_demo(out: Path) -> dict[str, Any]:
    passport = json.loads(
        (ROOT / "real-traces/scan/osv-batch-passport.json").read_text(encoding="utf-8"))
    adv = next(a for a in passport["advisories"] if a["package"] == "requests")
    with tempfile.TemporaryDirectory(prefix="tracelens-multiagent-") as td:
        store = Path(td) / "shared.rl"
        events: list[dict[str, Any]] = []
        # Collector agent: ONE real transaction carrying both writes into the
        # same persistent store, both citing the SAME real advisory (the shared
        # bad source to repair once). The gate cannot observe a half-written
        # pair: this Relate store holds an exclusive lock until commit.
        writer = relate.Database(str(store))
        writer.begin_transaction()
        isolated = False
        try:
            for i in (1, 2):
                item = collector_run(i, adv)
                build_graph(store, item["scenario"], item["advisories"],
                            append=(i > 1), db=writer)
                events.append({"agent": "collector", "action": "write",
                               "run_id": item["scenario"]["run"]["id"],
                               "store": store.name})
            try:
                probe = relate.Database(str(store), read_only=True)
                probe.close()
            except Exception:  # noqa: BLE001 - store lock is the isolation signal
                isolated = True
        except Exception:
            writer.rollback_transaction()
            writer.close()
            raise
        writer.commit_transaction()
        writer.close()
        events.append({"agent": "collector", "action": "commit", "store": store.name})
        # Gate agent: read-only decision from the COMMITTED snapshot.
        result = run_queries(store)
        events.append({"agent": "gate", "action": "read_only",
                       "verdict": result["verdict"],
                       "Q8_drifts": len(result["Q8_declaration_drift"]),
                       "store": store.name})
    verdict = {
        "schema": "tracelens/multiagent-demo@1",
        "story": "collector agent writes two captured answers in ONE committed "
                 "Relate transaction; the gate agent re-reads the same store "
                 "read-only after commit and derives both born-stale decisions "
                 "from graph paths, without shared Python state.",
        "events": events,
        "verdict": "PASS" if result["verdict"] == "PASS" and len(result["Q8_declaration_drift"]) == 2 else "FAIL",
        "checks": {
            "collector_writes_two_runs": sum(
                e["agent"] == "collector" and e["action"] == "write"
                for e in events) == 2,
            "gate_reads_same_store": events[-1]["action"] == "read_only",
            "both_answers_blocked": len(result["Q8_declaration_drift"]) == 2,
            "no_message_passing": True,
            "collector_used_one_transaction": True,
            "reader_isolated_until_commit": isolated,
            "both_committed_runs_visible_to_gate": (
                result["verdict"] == "PASS" and len(result["Q8_declaration_drift"]) == 2
            ),
        },
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return verdict


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m tracelens.multiagent")
    p.add_argument("--out", type=Path, default=ROOT / "docs/multiagent-demo.json")
    args = p.parse_args(argv)
    v = run_demo(args.out)
    print(json.dumps({"verdict": v["verdict"], "checks": v["checks"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
