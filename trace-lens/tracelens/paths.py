"""Project-relative paths for judge-visible output fields.

File IO and store opening still receive the real path; this module is ONLY for
values that are written into JSON / HTML / graph properties a reader outside
this machine will see. A checkout must not publish ``D:\\...`` or ``C:\\Users``.

Rules:
  * an already-relative POSIX path passes through unchanged (graph node IDs
    such as ``lf:real-traces/scan/requirements.lock`` must stay resolvable);
  * an absolute path inside the trace-lens package root becomes POSIX-relative;
  * an absolute path outside the root collapses to its file name, so no
    machine-specific directory can leak into a published artefact.
"""
from __future__ import annotations

from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent


def rel(p: str | Path) -> str:
    """Return a safe, human-facing path for a published output field."""
    raw = str(p)
    posix = raw.replace("\\", "/")
    if not Path(raw).is_absolute():
        return PurePosixPath(posix).as_posix()
    try:
        return Path(raw).resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return Path(raw).name or PurePosixPath(posix).name
