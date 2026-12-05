"""Windows PowerShell 5.1 reads a BOM-less script in the system ANSI code page.

On a Chinese-locale Windows a fresh clone (CRLF checkout) of a BOM-less UTF-8
script with Chinese step titles fails to parse, and verify.ps1 used to exit 0
anyway. Pin both halves: every non-ASCII .ps1 carries a UTF-8 BOM, and the
root entry point refuses to report success when no step ran.
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = sorted(p for p in REPO.rglob("*.ps1")
                 if not any(part in {".venv", "node_modules", "_audit"} for part in p.parts))


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.relative_to(REPO).as_posix())
def test_non_ascii_powershell_script_has_utf8_bom(path: Path) -> None:
    raw = path.read_bytes()
    if all(b < 128 for b in raw):
        return
    assert raw.startswith(b"\xef\xbb\xbf"), (
        f"{path.relative_to(REPO)} has non-ASCII text but no UTF-8 BOM; "
        "Windows PowerShell 5.1 will mis-decode it")


def test_root_verify_fails_when_inner_script_runs_nothing() -> None:
    text = (REPO / "verify.ps1").read_text(encoding="utf-8-sig")
    assert "$null -eq $LASTEXITCODE" in text and "exit 1" in text
