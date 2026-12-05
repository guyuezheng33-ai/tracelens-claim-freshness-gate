"""Eight answers, eight cuts - or one cut on the collector they all read from.

The two numbers come from two graphs that ship with the repo, both produced by
`verify.ps1` (never hand-written):

  per-answer cuts   docs/scan-verdict.json        - 8 declarations, 111 variable-length
                                                    provenance paths; each answer needs its
                                                    own cut because each has its own chain.
  shared-collector  docs/reasoning-shared-verdict.json - one shared retriever span; cutting it
      cuts                                          blocks all 8 paths (repair_size = 1).

Run with the venv interpreter to also re-solve the shared graph live (needs `relate`);
without it the script replays the committed solve and names the file it read.

    python scripts/relate-vs-boolean.py
    python scripts/relate-vs-boolean.py --json out.json
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "trace-lens" / "docs"


def load(name: str) -> dict:
    path = DOCS / name
    if not path.exists():
        raise SystemExit("missing %s - run .\\verify.ps1 (or make verify) first" % path)
    return json.loads(path.read_text(encoding="utf-8"))


def per_answer_cuts(scan: dict) -> tuple[int, int]:
    """One cut per answer: each answer's paths share that answer's own nodes only."""
    by_answer: dict[str, list[set[str]]] = defaultdict(list)
    for p in scan["Q6_provenance"]:
        by_answer[p["answer_id"]].append(set(p["path"]))
    return len(by_answer), len(scan["Q6_provenance"])


def shared_cuts() -> tuple[int, int, list[str], str]:
    """Replay the committed R5 solve; prefer a live re-solve when `relate` is installed."""
    committed = load("reasoning-shared-verdict.json")["intervention"]
    source = "docs/reasoning-shared-verdict.json (committed R5 solve)"
    try:
        from tracelens import reasoning
    except ImportError as exc:
        print("note: %s - replaying the committed solve" % exc, file=sys.stderr)
    else:
        try:
            live = reasoning.run_reasoning(DOCS.parent / "real-traces/reasoning/shared-retriever.rl")
            committed = live["intervention"]
            source = "live re-solve on real-traces/reasoning/shared-retriever.rl"
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            print("note: live re-solve failed (%s) - replaying the committed solve" % exc,
                  file=sys.stderr)
    return (int(committed["repair_size"]), len(committed["blocked_paths"]),
            list(committed["intervention_spans"]), source)


def main() -> int:
    scan = load("scan-verdict.json")
    n_answers, n_paths = per_answer_cuts(scan)
    shared, blocked, spans, source = shared_cuts()
    print("per-answer cuts: %d    (answers %d, provenance paths %d, source docs/scan-verdict.json)"
          % (n_answers, n_answers, n_paths))
    print("shared-collector cuts: %d    (paths blocked %d, spans %s, source %s)"
          % (shared, blocked, ", ".join(spans), source))
    print("boolean per answer gives you %d separate verdicts; the graph gives you one cut that "
          "covers all %d answers." % (n_answers, blocked))
    if "--json" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--json") + 1])
        out.write_text(json.dumps({"per_answer_cuts": n_answers, "answers": n_answers,
                                   "paths": n_paths, "shared_collector_cuts": shared,
                                   "paths_blocked": blocked, "spans": spans,
                                   "source": source}, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    ok = n_answers == blocked and shared >= 1
    return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
