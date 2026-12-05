"""Gate: no local checkout path may be published in a judge-visible artefact.

A fresh clone must be able to read every number and walk every graph node
without knowing the author's disk layout. Paths used for file IO and store
opening stay absolute internally; only published fields are constrained here.
"""
from __future__ import annotations

import re
import subprocess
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


def _git_ignored(paths: set[Path]) -> set[Path]:
    """Paths the repo's .gitignore excludes, i.e. never published.

    Without this filter the parametrised test count depended on which local
    drafts happened to sit in docs/ (author machine 224, fresh clone 222).
    Every published artefact is still checked. If git is unavailable the
    filter is a no-op, so the gate can only get stricter, never looser.
    """
    if not paths:
        return set()
    try:
        # -z: NUL-separated, unquoted output (non-ASCII checkout paths stay intact)
        out = subprocess.run(
            ["git", "check-ignore", "-z", "--stdin"], cwd=ROOT, capture_output=True, check=False,
            input="\0".join(p.relative_to(ROOT).as_posix() for p in sorted(paths)).encode("utf-8"),
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    if out.returncode not in (0, 1):  # 128 = not a git checkout
        return set()
    names = out.stdout.decode("utf-8", errors="replace").split("\0")
    return {(ROOT / n).resolve() for n in names if n}


def _text_artifacts() -> list[Path]:
    files = set(ROOT.glob("*.md"))
    files |= set((ROOT / "docs").glob("*.json"))
    files |= set((ROOT / "docs").glob("*.html"))
    files |= set((ROOT / "docs").glob("*.md"))
    files |= set((ROOT / "docs").glob("*.svg"))
    files |= set(ROOT.glob("real-cases/**/scan-verdict.json"))
    files |= set(ROOT.glob("public-catches/**/scan-verdict.json"))
    ignored = _git_ignored(files)
    return sorted(p for p in files if p.resolve() not in ignored)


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


def _decoded(raw: bytes) -> str:
    """PowerShell Tee-Object writes UTF-16LE; POSIX shells write UTF-8."""
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def test_real_trace_json_has_no_local_path() -> None:
    """JSON fields must not carry an absolute answers_file / store path."""
    leaks = []
    for path in sorted((ROOT / "real-traces").glob("**/*.json")):
        hits = WINDOWS_PATH.findall(_decoded(path.read_bytes()))
        if hits:
            leaks.append((str(path.relative_to(ROOT)), hits[:3]))
    assert not leaks, f"real-trace JSON leaks local path(s): {leaks[:5]}"


def test_runtime_logs_have_no_local_path() -> None:
    """Audit logs are readable artefacts; absolute fields are normalised."""
    leaks = []
    for path in sorted((ROOT / "logs").glob("*")):
        if not path.is_file():
            continue
        hits = WINDOWS_PATH.findall(_decoded(path.read_bytes()))
        if hits:
            leaks.append((str(path.relative_to(ROOT)), hits[:3]))
    assert not leaks, f"runtime logs leak local path(s): {leaks[:5]}"
