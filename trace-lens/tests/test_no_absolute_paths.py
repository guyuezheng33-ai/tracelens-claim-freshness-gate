"""Gate: no local checkout path may be published in a judge-visible artefact.

A fresh clone must be able to read every number and walk every graph node
without knowing the author's disk layout. Paths used for file IO and store
opening stay absolute internally; only published fields are constrained here.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Drive letter at a token boundary. The lookbehind keeps URL schemes such as
# ``https://`` (real OSV reference data) from matching ``s:/``.
WINDOWS_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s\"'<>]{2,}")

# Persistence stores are binary: decoded latin-1 they contain arbitrary bytes
# and OSV URL fragments, so the generic rule would produce false positives.
# Require the concrete checkout marker after the drive letter instead.
CHECKOUT_PATH = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\n\r]{0,160}Relate by Neo4j"
)


def _text_artifacts() -> list[Path]:
    files = set(ROOT.glob("*.md"))
    files |= set((ROOT / "docs").glob("*.json"))
    files |= set((ROOT / "docs").glob("*.html"))
    files |= set((ROOT / "docs").glob("*.md"))
    files |= set((ROOT / "docs").glob("*.svg"))
    files |= set(ROOT.glob("real-cases/**/scan-verdict.json"))
    files |= set(ROOT.glob("public-catches/**/scan-verdict.json"))
    return sorted(files)


def _stores() -> list[Path]:
    return sorted((ROOT / "real-traces").glob("**/*.rl")) + sorted(
        (ROOT / "store").glob("*.rl")
    )


@pytest.mark.parametrize("path", _text_artifacts(),
                         ids=lambda p: str(p.relative_to(ROOT)))
def test_text_artifact_has_no_windows_absolute_path(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    hits = WINDOWS_PATH.findall(text)
    assert not hits, f"{path.relative_to(ROOT)} leaks local path(s): {hits[:3]}"


@pytest.mark.parametrize("path", _stores(),
                         ids=lambda p: str(p.relative_to(ROOT)))
def test_store_has_no_checkout_path(path: Path) -> None:
    text = path.read_bytes().decode("latin-1")
    hits = CHECKOUT_PATH.findall(text)
    assert not hits, f"{path.relative_to(ROOT)} embeds a local checkout path"
