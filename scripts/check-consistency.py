"""Consistency gate for judge-visible docs and passports.

Run: python scripts/check-consistency.py   (from repo root, any OS)

Fails (exit 1) if any judge-visible Markdown contains:
  - a local Windows/absolute checkout path that a fresh clone cannot reproduce
  - a stale test count presented as current (121/128/119/115/137/143 passed)
  - the old "first-place-benchmark" filename or "Born-Stale Claim Guard" label
  - a stale numeric value 659.663 / 1455.509 used as the current latency

Deliberately scoped to Markdown prose so CVE identifiers such as
PYSEC-2021-92, PYSEC-2022-128 and node counts are never flagged.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Files a judge can actually read in the public repo. Internal review handoffs
# are gitignored and excluded here by construction (not by a hardcoded skip).
DOCS = [
    ROOT / "README.md",
    ROOT / "SUBMISSION.md",
    ROOT / "CONTRACT.md",
    ROOT / "DEVPOST-FIELDS.md",
    ROOT / "trace-lens" / "README.md",
    ROOT / "trace-lens" / "docs" / "EVIDENCE.md",
    ROOT / "trace-lens" / "docs" / "report.md",
    ROOT / "trace-lens" / "demo" / "shotlist.md",
]

# (label, compiled pattern) -- each pattern is anchored to a prose context,
# never to bare digits, so real CVE IDs and node counts cannot trigger it.
RULES = [
    ("local checkout path", re.compile(r"(?:[A-Za-z]:\\[^\s`]*Relate by Neo4j|Relate by Neo4j Hackathon[/\\]trace-lens)")),
    ("stale test count", re.compile(r"\b(?:121|128|119|115|137|143)\b\s*(?:passed|tests|条|测试)")),
    ("old self-crowning filename", re.compile(r"first-place-benchmark")),
    ("old product label", re.compile(r"Born-Stale Claim Guard", re.I)),
    ("stale latency as current", re.compile(r"\b659\.663\s*ms\b")),
]

failures: list[str] = []
checked = 0
for path in DOCS:
    if not path.exists():
        failures.append(f"MISSING doc: {path.relative_to(ROOT)}")
        continue
    text = path.read_text(encoding="utf-8")
    checked += 1
    for lineno, line in enumerate(text.splitlines(), 1):
        for label, pattern in RULES:
            if pattern.search(line):
                failures.append(f"{path.relative_to(ROOT)}:{lineno} [{label}] {line.strip()[:120]}")

# The benchmark archive must carry the neutral name, both as filename and schema.
bench = ROOT / "trace-lens" / "docs" / "judging-benchmark.json"
if not bench.exists():
    failures.append("MISSING: trace-lens/docs/judging-benchmark.json")
elif "tracelens/judging-benchmark@1" not in bench.read_text(encoding="utf-8"):
    failures.append("judging-benchmark.json schema is not tracelens/judging-benchmark@1")

print(f"checked {checked} judge-visible docs, {len(RULES)} rules")
if failures:
    print("CONSISTENCY FAIL:")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("CONSISTENCY OK: 0 stale paths, counts, labels or filenames")
