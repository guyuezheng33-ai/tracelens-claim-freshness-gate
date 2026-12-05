"""Replay the TraceLens arbitration sheet from committed JSON, standard library only.

No `relate`, no third-party packages, no network: this script only reads the
verdict files that `verify.ps1` / `make verify` already produced and re-derives
the sheet plus the provenance of every number it prints.

    python scripts/replay.py                 # sheet + provenance
    python scripts/replay.py --quiet         # sheet only
    python scripts/replay.py --assert-rows 17 --assert-advisories 8

Exit code 0 when the recomputed counts match the committed ones, 3 otherwise.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "trace-lens" / "docs"
SOURCES = {
    "convergence": ROOT / "convergence-verdict.json",
    "scan": ROOT / "scan-verdict.json",
    "provenance": ROOT / "provenance-verdict.json",
}


def load(name: str) -> dict:
    path = SOURCES[name]
    if not path.exists():
        raise SystemExit("missing %s - run .\\verify.ps1 (or make verify) first" % path)
    return json.loads(path.read_text(encoding="utf-8"))


def rows(convergence: dict) -> list[dict]:
    out = []
    for a in convergence["Q10_blast_radius"]:
        out.append({
            "package": a["package"],
            "advisory": a["advisory_id"],
            "pin": a["fixed"],
            "published": a["published"][:10],
            "models": a["n_models"],
            "answers": a["n_answers"],
            "versions": sorted(a["versions"]),
        })
    return sorted(out, key=lambda r: (-r["answers"], r["package"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--assert-rows", type=int)
    ap.add_argument("--assert-advisories", type=int)
    args = ap.parse_args()

    conv, scan, prov = load("convergence"), load("scan"), load("provenance")
    sheet = rows(conv)
    n_advisories = len(conv["Q10_blast_radius"])
    n_clusters = len(conv["Q9_convergence"])
    n_answers = sum(a["n_answers"] for a in conv["Q10_blast_radius"])
    sources = {m for a in conv["Q10_blast_radius"] for m in a["models"]}
    models = {m for m in sources if not str(m).startswith("human:")}
    humans = sources - models
    multi = [a for a in conv["Q10_blast_radius"] if a["n_models"] > 1]
    n_paths = len(scan["Q6_provenance"])
    n_decl = scan["declarations_found"]
    n_cases = len(prov["Q6_provenance"])
    pairs = sorted({(a["package"], v) for a in conv["Q10_blast_radius"] for v in a["versions"]})

    print("TraceLens - arbitration sheet, replayed offline from committed JSON")
    print("%d answers / %d sources (%d models + %d human) -> %d clusters -> %d advisories -> %d (package, version) rows"
          % (n_answers, len(sources), len(models), len(humans), n_clusters, n_advisories, len(pairs)))
    print()
    print("| # | Package | Pin to | Published | Sources | Answers | Versions cited | Advisory |")
    print("|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(sheet, 1):
        print("| %d | %s | `%s` | %s | %d | %d | %s | `%s` |"
              % (i, r["package"], r["pin"], r["published"], r["models"], r["answers"],
                 "`" + "`, `".join(r["versions"]) + "`", r["advisory"]))
    print()
    print("Where each number comes from")
    print("  %-28s %s" % ("%d answers / %d sources" % (n_answers, len(sources)),
                         "convergence-verdict.json  Q10_blast_radius[*].n_answers/.models"))
    print("  %-28s %s" % ("%d clusters" % n_clusters, "convergence-verdict.json  Q9_convergence"))
    print("  %-28s %s" % ("%d advisories" % n_advisories,
                         "convergence-verdict.json  Q10_blast_radius[].advisory_id"))
    print("  %-28s %s" % ("%d (package, version) rows" % len(pairs),
                         "convergence-verdict.json  Q10_blast_radius[].versions (distinct)"))
    print("  %-28s %s" % ("%d cited by >1 model" % len(multi),
                         "convergence-verdict.json  Q10_blast_radius[].n_models > 1"))
    print("  %-28s %s" % ("%d declarations" % n_decl, "scan-verdict.json  declarations_found"))
    print("  %-28s %s" % ("%d provenance paths" % n_paths, "scan-verdict.json  Q6_provenance"))
    print("  %-28s %s" % ("verdict %s" % scan["verdict"], "scan-verdict.json  verdict"))
    print("  %-28s %s" % ("%d hop-audited answers" % n_cases, "provenance-verdict.json  Q6_provenance"))
    if not args.quiet:
        print()
        print("Rebuild the same sheet from the graph: cd trace-lens && "
              ".venv/Scripts/python -m tracelens.convergence --sheet docs/arbitration-sheet.md")

    bad = []
    if args.assert_rows is not None and len(pairs) != args.assert_rows:
        bad.append("package-version rows %d != %d" % (len(pairs), args.assert_rows))
    if args.assert_advisories is not None and n_advisories != args.assert_advisories:
        bad.append("advisories %d != %d" % (n_advisories, args.assert_advisories))
    if bad:
        print("\nMISMATCH: " + "; ".join(bad), file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
