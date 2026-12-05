"""The two no-dependency entry points must replay the committed numbers, not restate them.

`scripts/replay.py` is run with `-S` (site-packages disabled) so the test proves the
"no third-party install required" claim instead of assuming it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TRACE = Path(__file__).resolve().parents[1]
REPO = TRACE.parent
REPLAY = REPO / "scripts" / "replay.py"
BOOLEAN = REPO / "scripts" / "relate-vs-boolean.py"


def run(script: Path, *args: str, isolate: bool = False) -> subprocess.CompletedProcess:
    cmd = [sys.executable] + (["-S"] if isolate else []) + [str(script), *args]
    return subprocess.run(cmd, check=False, cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                          timeout=180)


def test_replay_reads_committed_json_without_site_packages() -> None:
    done = run(REPLAY, "--assert-rows", "17", "--assert-advisories", "8", isolate=True)
    assert done.returncode == 0, done.stderr
    assert "22 answers / 10 sources (9 models + 1 human)" in done.stdout
    assert "8 advisories" in done.stdout
    assert "17 (package, version) rows" in done.stdout
    assert "convergence-verdict.json" in done.stdout and "scan-verdict.json" in done.stdout
    assert "traceback" not in done.stderr.lower()


def test_replay_numbers_match_the_verdict_files() -> None:
    conv = json.loads((TRACE / "docs" / "convergence-verdict.json").read_text(encoding="utf-8"))
    answers = sum(a["n_answers"] for a in conv["Q10_blast_radius"])
    sources = {m for a in conv["Q10_blast_radius"] for m in a["models"]}
    done = run(REPLAY, isolate=True)
    assert done.returncode == 0, done.stderr
    assert "%d answers / %d sources" % (answers, len(sources)) in done.stdout


def test_a_human_answer_is_a_source_not_a_model() -> None:
    # The fifth pillow answer is one Stack Overflow post; counting it as a model
    # would overstate the headline "N models".
    conv = json.loads((TRACE / "docs" / "convergence-verdict.json").read_text(encoding="utf-8"))
    sources = {m for a in conv["Q10_blast_radius"] for m in a["models"]}
    humans = [m for m in sources if str(m).startswith("human:")]
    done = run(REPLAY, isolate=True)
    assert done.returncode == 0, done.stderr
    assert "(%d models + %d human)" % (len(sources) - len(humans), len(humans)) in done.stdout


def test_replay_fails_loudly_on_a_wrong_assertion() -> None:
    done = run(REPLAY, "--assert-rows", "18", isolate=True)
    assert done.returncode == 3
    assert "MISMATCH" in done.stderr


def test_boolean_versus_shared_collector_is_eight_to_one() -> None:
    out = REPO / "scripts" / "_relate-vs-boolean.test.json"
    done = run(BOOLEAN, "--json", str(out))
    assert done.returncode == 0, done.stderr
    assert "per-answer cuts: 8" in done.stdout
    assert "shared-collector cuts: 1" in done.stdout
    payload = json.loads(out.read_text(encoding="utf-8"))
    out.unlink()
    assert payload["per_answer_cuts"] == payload["paths_blocked"] == 8
    assert payload["shared_collector_cuts"] == 1
    assert payload["spans"] == ["span:shared-ret"]
