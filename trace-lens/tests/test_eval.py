"""Falsifiable guards for the large-scale offline evaluation.

These tests can FAIL: they re-derive the numbers from the committed data and
passport in this run, and refuse to accept a degenerate evaluator.
"""

from __future__ import annotations

import json
from pathlib import Path

from tracelens.eval import build_index, run, version_in_ranges

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "real-cases/pintrace/eval-slice.jsonl.gz"
PASSPORT = ROOT / "real-traces/scan/osv-full-passport.json"
VERDICT = ROOT / "docs/eval-verdict.json"


def test_exact_range_decision_rejects_degenerate_cases():
    """A version below 'any fixed' is NOT automatically affected; prove it."""
    ranges = [{"package": "pkg", "events": [{"introduced": "0"}, {"fixed": "2.0"}]}]
    assert version_in_ranges("1.5", ranges) is True
    assert version_in_ranges("2.0", ranges) is False   # fixed version is clean
    assert version_in_ranges("3.0", ranges) is False
    # Multiple advisories must not create a false positive on the fixed one.
    many = ranges + [{"package": "pkg", "events": [
        {"introduced": "3.0"}, {"fixed": "4.0"}]}]
    assert version_in_ranges("2.5", many) is False
    # No declared version is not version zero: it must never match a range.
    assert version_in_ranges("", ranges) is False
    assert version_in_ranges("   ", ranges) is False


def test_full_evaluation_is_falsifiable_and_clean():
    """Re-run a bounded slice this round; refuse a broken/lying evaluator."""
    passport = json.loads(PASSPORT.read_text(encoding="utf-8"))
    index = build_index(passport)
    assert len(index) > 30000, "passport index too small to be the full dump"
    result = run(DATA, passport, limit=3000)
    m = result["metrics"]
    c = result["confusion"]
    assert result["rows"] == 3000
    assert c["tp"] > 0 and c["tn"] > 0, "evaluator must find both classes"
    assert m["precision"] == 1.0, "false positives present: evaluator is lying"
    assert m["fpr"] == 0.0, "clean versions wrongly flagged"
    assert m["recall"] > 0.5, "recall collapsed: range matching is broken"
    assert result["sca_control"]["total_pins"] == 3000


def test_confusion_buckets_and_recall_denominator_are_self_consistent():
    """The four outcome buckets partition the rows; recall uses tp+fn only."""
    passport = json.loads(PASSPORT.read_text(encoding="utf-8"))
    result = run(DATA, passport, limit=3000)
    c = result["confusion"]
    assert sum(c.values()) == result["rows"], "four buckets must cover every row"
    denominator = c["tp"] + c["fn"]
    expected = round(c["tp"] / denominator, 4) if denominator else 0.0
    assert result["metrics"]["recall"] == expected, "recall denominator must be tp+fn"
    assert sum(result["fn_breakdown"].values()) == c["fn"]
    assert all(result["self_consistency"][k] for k in (
        "confusion_sums_to_rows", "fn_breakdown_sums_to_fn",
        "indexed_plus_alias_plus_unresolvable_equals_raw", "tp_plus_fn_equals_raw"))


def test_committed_verdict_matches_this_round_recompute():
    """The published verdict must be reproducible, not a remembered number."""
    if not VERDICT.exists():
        return
    v = json.loads(VERDICT.read_text(encoding="utf-8"))
    passport = json.loads(PASSPORT.read_text(encoding="utf-8"))
    fresh = run(DATA, passport)
    assert v["rows"] == fresh["rows"] == 93295
    assert v["confusion"] == fresh["confusion"]
    assert v["fn_breakdown"] == fresh["fn_breakdown"]
    assert all(v["self_consistency"][k] for k in v["self_consistency"]
               if isinstance(v["self_consistency"][k], bool))
    assert v["metrics"] == fresh["metrics"]
