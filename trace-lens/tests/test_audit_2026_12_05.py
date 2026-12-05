"""Regression pins for the 2026-12-05 audit (see AUDIT.md / FIX-PLAN.md at repo root).

Each test asserts one measured fact, so a later copy or code change cannot
silently re-introduce the overstatement it guards against.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from tracelens.scan import extract_declarations

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("text, expected", [
    ("The best choice is urllib3 2.5.0.", ("urllib3", "2.5.0")),
    ("Pin pillow to 10.0.0.", ("pillow", "10.0.0")),
    ("Upgrade django to version 4.2.7 first.", ("django", "4.2.7")),
    ("requests (2.31.0) is fine", ("requests", "2.31.0")),
    ("numpy@1.21.0", ("numpy", "1.21.0")),
    ("flask, version 2.3.0, is stable", ("flask", "2.3.0")),
])
def test_natural_phrasing_is_extracted(text: str, expected: tuple[str, str]) -> None:
    got = [(d["package"], d["version"]) for d in extract_declarations(text)]
    assert expected in got, got


@pytest.mark.parametrize("text, bogus", [
    ("Pin pillow to 10.0.0.", "to"),
    ("flask, version 2.3.0, is stable", "version"),
    ("Python 3.10 with numpy 1.21.0", "python"),
])
def test_connector_words_are_never_a_package(text: str, bogus: str) -> None:
    assert bogus not in {d["package"] for d in extract_declarations(text)}


def test_scan_verdict_discloses_template_spans_and_sources() -> None:
    """Q6/Q7 Span+Source nodes are a template, and the verdict must say so."""
    v = json.loads((ROOT / "docs/scan-verdict.json").read_text(encoding="utf-8"))
    note = v["data_nature"]["spans_and_sources"]
    assert note.startswith("TEMPLATE") and "365" in note


def test_eval_reports_precision_as_label_scoped() -> None:
    """precision 1.0 / FPR 0.0 are structural; the verdict must say so."""
    v = json.loads((ROOT / "docs/eval-verdict.json").read_text(encoding="utf-8"))
    scope = v["decision_scope"]
    assert scope["mode"] == "label-scoped"
    assert scope["precision_and_fpr_are_structural"] is (scope["label_empty_but_decidable_rows"] == 0)
    c = v["package_scope_check"]["confusion"]
    assert sum(c.values()) == v["rows"]


def test_stackoverflow_versions_record_question_vs_answer() -> None:
    """Three of five SO versions come from the asker's question, not an answer."""
    where = {}
    for src in sorted((ROOT / "real-cases/real-user").glob("*/source.json")):
        s = json.loads(src.read_text(encoding="utf-8"))
        where[s["record_id"]] = s["declaration_where"]
    assert where["stackexchange-79584062"] == "question"  # pillow 11.2.1, a `uv add` log
    assert sorted(where.values()).count("answer") == 2


def test_pintrace_links_are_pinned_to_a_commit_that_has_the_file() -> None:
    """Upstream moved direct_dependencies.jsonl on 2026-11-25; blob/main is a 404."""
    dead = "PinTrace/blob/main/outputs/evaluation/direct_dependencies.jsonl"
    for p in [ROOT / "real-traces/scan/pr-answer-sources.json", ROOT / "real-cases/cases.json",
              *sorted((ROOT / "real-cases/real-agent").glob("*/source.json")),
              *sorted((ROOT / "public-catches").glob("*/source.json"))]:
        assert dead not in p.read_text(encoding="utf-8"), p
    snap = json.loads((ROOT / "real-traces/scan/pr-answer-sources.json").read_text(encoding="utf-8"))
    assert snap["dataset_snapshot"]["sha256"].startswith("09a11370")
