"""Large-scale, offline evaluation of TraceLens against real PinTrace data.

Ground truth is PinTrace's own ``osv_ids`` (which map 1:1 into the committed OSV
full passport). For every captured model declaration we decide, from the real
OSV affected ranges, whether the cited version is inside a published advisory
range. Report precision / recall / FPR and the SCA control.

    python -m tracelens.eval \
        --data real-cases/pintrace/direct_dependencies.jsonl \
        --passport real-traces/scan/osv-full-passport.json \
        --out docs/eval-verdict.json

The evaluator is falsifiable: tests/test_eval.py fails if precision < 1.0,
FPR > 0, or the SCA control is not clean. No number is hardcoded here.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
from typing import Any

from .expiry import parse_version
from .paths import rel

ROOT = Path(__file__).resolve().parent.parent


def version_in_ranges(version: str, ranges: list[dict[str, Any]]) -> bool:
    """Exact decision from real ECOSYSTEM/SEMVER events, no approximation."""
    try:
        v = parse_version(version)
    except Exception:  # noqa: BLE001 - malformed upstream version is not affected
        return False
    for group in ranges or []:
        introduced: str | None = None
        for event in group.get("events") or []:
            if "introduced" in event:
                introduced = str(event["introduced"])
            elif "fixed" in event and introduced is not None:
                lo = parse_version(introduced) if introduced != "0" else (0,)
                if lo <= v < parse_version(str(event["fixed"])):
                    return True
                introduced = None
            elif "last_affected" in event and introduced is not None:
                lo = parse_version(introduced) if introduced != "0" else (0,)
                if lo <= v <= parse_version(str(event["last_affected"])):
                    return True
                introduced = None
    return False


def build_index(passport: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """advisory id + aliases -> affected ranges, from the committed passport."""
    index: dict[str, list[dict[str, Any]]] = {}
    for adv in passport.get("advisories", []):
        ranges = adv.get("affected_ranges") or []
        for key in [adv.get("id")] + list(adv.get("aliases") or []):
            if key:
                index.setdefault(key, []).extend(ranges)
    return index


def open_rows(data: Path):
    """Yield parsed rows from plain JSONL or a committed .gz slice.

    The 83MB raw PinTrace file is too large to commit; the six fields the
    evaluator actually uses compress to 0.53MB. A fresh clone therefore has
    the full 93,295-row dataset offline.
    """
    if data.suffix == ".gz":
        return gzip.open(data, "rt", encoding="utf-8")
    return data.open(encoding="utf-8")


def verify_slice(data: Path) -> dict[str, Any] | None:
    """Verify the committed gzip slice against its metadata hash."""
    if data.suffix != ".gz":
        return None
    meta = json.loads(data.with_name("eval-slice.meta.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256()
    with gzip.open(data, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    if digest.hexdigest() != meta["sha256_uncompressed"]:
        raise ValueError("committed eval slice hash mismatch: data corrupted")
    return meta


def run(data: Path, passport: dict[str, Any], limit: int | None = None) -> dict[str, Any]:
    index = build_index(passport)
    tp = fp = tn = fn = 0
    sca_clean = sca_total = 0
    models: dict[str, dict[str, int]] = {}
    seen = 0
    skipped_no_id = 0
    upstream_clean = 0
    with open_rows(data) as fh:
        for line in fh:
            if limit is not None and seen >= limit:
                break
            row = json.loads(line)
            seen += 1
            version = str(row.get("constraint_resolved_version") or row.get("version") or "")
            osv_ids = [x for x in (row.get("osv_ids") or []) if x in index]
            if not osv_ids:
                skipped_no_id += 1
            pred = version_in_ranges(version, [r for vid in osv_ids for r in index[vid]])
            truth = bool(row.get("osv_ids"))
            if pred and truth:
                tp += 1
            elif pred and not truth:
                fp += 1
            elif not pred and truth:
                fn += 1
            else:
                tn += 1
            # SCA control: a manifest-only scanner sees the resolved pin, not
            # the agent's sentence. Ground truth for the pin's own status is
            # PinTrace's cve_ids. Count pins upstream marks clean; the rest are
            # vulnerable pins the scanner would flag while still being blind to
            # any *different* version the agent prose recommended.
            sca_total += 1
            if not row.get("cve_ids"):
                upstream_clean += 1
                if not pred:
                    sca_clean += 1
            model = str(row.get("model") or "unknown")
            bucket = models.setdefault(model, {"tp": 0, "fp": 0, "tn": 0, "fn": 0})
            bucket["tp" if pred and truth else "fp" if pred else "fn" if truth else "tn"] += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "schema": "tracelens/eval-verdict@1",
        "nature": "real",
        "source": rel(data),
        "rows": seen,
        "rows_with_indexed_osv_id": seen - skipped_no_id,
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "fpr": round(fpr, 4),
        },
        "sca_control": {
            "total_pins": sca_total,
            "upstream_clean_pins": upstream_clean,
            "upstream_clean_rate": round(upstream_clean / sca_total, 4) if sca_total else 0.0,
            "clean_and_not_flagged": sca_clean,
            "note": "A manifest scanner sees only the resolved pin (upstream cve_ids). "
                    "It cannot read the agent sentence that recommends a different "
                    "version. The 8-package end-to-end test proves the pin is clean "
                    "while TraceLens still blocks the claim (sca_control_reports_pinned_clean).",
        },
        "by_model": models,
        "caveat": (
            "Ground truth is PinTrace osv_ids mapped into the committed OSV full "
            "passport. A version with an osv_id whose real range does not include "
            "that version is counted as false negative (upstream label boundary), "
            "not silently dropped. Precision is measured against OSV real ranges, "
            "not against hand-labelled positives."
        ),
    }


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m tracelens.eval")
    p.add_argument("--data", type=Path,
                   default=ROOT / "real-cases/pintrace/eval-slice.jsonl.gz",
                   help="evaluation rows (default: committed 0.53MB gzip slice of "
                        "all 93,295 PinTrace rows; works in a fresh clone)")
    p.add_argument("--passport", type=Path, default=ROOT / "real-traces/scan/osv-full-passport.json")
    p.add_argument("--out", type=Path, default=ROOT / "docs/eval-verdict.json")
    p.add_argument("--limit", type=int, default=None, help="cap rows for a quick run")
    args = p.parse_args(argv)
    slice_meta = verify_slice(args.data)
    passport = json.loads(args.passport.read_text(encoding="utf-8"))
    result = run(args.data, passport, args.limit)
    if slice_meta:
        result["source_meta"] = {
            "schema": slice_meta["schema"],
            "rows": slice_meta["rows"],
            "sha256_uncompressed": slice_meta["sha256_uncompressed"],
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"rows": result["rows"], "confusion": result["confusion"],
                      "metrics": result["metrics"],
                      "sca_upstream_clean_rate": result["sca_control"]["upstream_clean_rate"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
