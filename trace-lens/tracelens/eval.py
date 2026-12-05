"""Large-scale, offline evaluation of TraceLens against real PinTrace data.

Ground truth is PinTrace's own ``osv_ids`` (which map 1:1 into the committed OSV
full passport). For every captured model declaration we decide, from the real
OSV affected ranges, whether the cited version is inside a published advisory
range. Report precision / recall / FPR and the SCA control.

    python -m tracelens.eval \
        --data real-cases/pintrace/direct_dependencies.jsonl \
        --passport real-traces/scan/osv-full-passport.json \
        --out docs/eval-verdict.json

Scope (measured 2026-12-05): the decision only consults advisories named in the
row's own label, so precision 1.0 / FPR 0.0 follow by construction whenever
``decision_scope.label_empty_but_decidable_rows`` is 0. Recall is the
meaningful number: agreement between upstream labels and real OSV ranges.
``package_scope_check`` reports the label-free decision for comparison.
No number is hardcoded here.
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
    """Exact decision from real ECOSYSTEM/SEMVER events, no approximation.

    An absent version is NOT version zero. Without this guard, a row with no
    captured declaration matched every ``introduced: 0`` range and was counted
    as a true positive, inflating recall with a claim that was never made.
    """
    if not version or not str(version).strip():
        return False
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


def _metrics(c: dict[str, int]) -> dict[str, float]:
    p = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else 0.0
    r = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4),
            "fpr": round(c["fp"] / (c["fp"] + c["tn"]), 4) if c["fp"] + c["tn"] else 0.0}


def run(data: Path, passport: dict[str, Any], limit: int | None = None) -> dict[str, Any]:
    index = build_index(passport)
    tp = fp = tn = fn = 0
    sca_clean = sca_total = 0
    models: dict[str, dict[str, int]] = {}
    seen = 0
    skipped_no_id = 0
    alias_recovered = 0
    seen_with_raw_id = 0
    fn_no_indexed_range = 0
    fn_range_boundary = 0
    fn_extractor_miss = 0
    upstream_clean = 0
    label_empty_but_decidable = 0
    by_pkg: dict[str, list[dict[str, Any]]] = {}
    for adv in passport.get("advisories", []):
        by_pkg.setdefault(str(adv.get("package") or "").lower(), []).extend(
            adv.get("affected_ranges") or [])
    pkg_scope = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    with open_rows(data) as fh:
        for line in fh:
            if limit is not None and seen >= limit:
                break
            row = json.loads(line)
            seen += 1
            # Fall back to the real installed version that PinTrace resolved
            # when the declaration carries no explicit constraint. This is a
            # real upstream field, not an inferred pin: it is the version the
            # agent actually had in its environment.
            version = str(
                row.get("constraint_resolved_version")
                or row.get("version")
                or row.get("resolved_version")
                or ""
            )
            raw_ids = row.get("osv_ids") or []
            if raw_ids:
                seen_with_raw_id += 1
            osv_ids = [x for x in raw_ids if x in index]
            if not osv_ids:
                skipped_no_id += 1
            # Cross-database identity: upstream sometimes labels with a BIT id
            # that the OSV PyPI dump does not carry, while its CVE alias is in
            # the same passport. Resolve through the real alias key, exactly as
            # the graph's Advisory -[:HAS_ALIAS]-> Alias join does. This does
            # not relax the decision: a real version and a real affected range
            # are still required.
            alias_ids = [x for x in (row.get("cve_ids") or []) if x in index]
            if not osv_ids and alias_ids:
                alias_recovered += 1
            decision_ids = list(dict.fromkeys(osv_ids + alias_ids))
            pred = version_in_ranges(
                version, [r for vid in decision_ids for r in index[vid]])
            truth = bool(row.get("osv_ids"))
            if not truth and decision_ids:
                label_empty_but_decidable += 1
            # Independent check: every advisory the passport lists for this
            # package, ignoring the row's label entirely.
            pkg_pred = version_in_ranges(
                version, by_pkg.get(str(row.get("pypi_name") or "").lower(), []))
            pkg_scope["tp" if pkg_pred and truth else "fp" if pkg_pred
                      else "fn" if truth else "tn"] += 1
            if pred and truth:
                tp += 1
            elif pred and not truth:
                fp += 1
            elif not pred and truth:
                fn += 1
                # Three mutually exclusive, actionable causes. No FN is left
                # un-attributed, and every bucket is derived from this row's
                # real upstream fields -- never from a hand-picked sample.
                if not decision_ids:
                    fn_no_indexed_range += 1
                elif not version:
                    fn_extractor_miss += 1
                else:
                    fn_range_boundary += 1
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

    assert tp + fp + tn + fn == seen, "confusion must partition every row"
    fn_breakdown = {
        "fn_no_indexed_range": fn_no_indexed_range,
        "fn_range_boundary": fn_range_boundary,
        "fn_extractor_miss": fn_extractor_miss,
    }
    assert sum(fn_breakdown.values()) == fn, "FN buckets must partition every FN"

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
        "rows_with_alias_recovered_id": alias_recovered,
        "rows_with_raw_osv_id": seen_with_raw_id,
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "fn_breakdown": fn_breakdown,
        "self_consistency": {
            "confusion_sums_to_rows": tp + fp + tn + fn == seen,
            "fn_breakdown_sums_to_fn": sum(fn_breakdown.values()) == fn,
            "indexed_plus_alias_plus_unresolvable_equals_raw": (
                (seen - skipped_no_id) + alias_recovered + fn_no_indexed_range
                == seen_with_raw_id
            ),
            "tp_plus_fn_equals_raw": tp + fn == seen_with_raw_id,
            "rows_decidable_from_index": seen - fn_no_indexed_range,
        },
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
        # What the headline metrics can and cannot mean. The decision only
        # consults advisories the row's own upstream label names, so a row with
        # an empty label can never be predicted positive: fp == 0 and
        # precision == 1.0 hold by construction whenever this count is 0.
        "decision_scope": {
            "mode": "label-scoped",
            "label_empty_but_decidable_rows": label_empty_but_decidable,
            "precision_and_fpr_are_structural": label_empty_but_decidable == 0,
            "what_recall_means": "of the rows PinTrace labels vulnerable, the share whose "
                                 "version the real OSV affected range of that labelled "
                                 "advisory also covers (agreement with upstream labels)",
        },
        "package_scope_check": {
            "confusion": pkg_scope,
            "metrics": _metrics(pkg_scope),
            "note": "Same rows, decided against every advisory the passport lists for the "
                    "package, ignoring the label. Disagreements include advisories newer "
                    "than PinTrace's labels and package-name normalisation gaps, so this "
                    "is a cross-check that precision 1.0 is label-scoped, not a second "
                    "headline accuracy.",
        },
        "caveat": (
            "Ground truth is PinTrace osv_ids mapped into the committed OSV full "
            "passport. Every false negative is attributed to exactly one bucket: "
            "fn_no_indexed_range (upstream id absent from the committed passport, "
            "so no real range exists to decide from), fn_extractor_miss (neither an "
            "explicit constraint nor a real resolved version captured upstream), "
            "fn_range_boundary (a real version from the declaration or the real "
            "resolver, but the real OSV range genuinely excludes it). None is "
            "silently dropped. Precision and FPR are label-scoped (see "
            "decision_scope): only recall is an independent agreement measure; "
            "package_scope_check reports the label-free decision."
        ),
    }


def _load_history(result: dict[str, Any]) -> list[dict[str, Any]]:
    """Attach the committed round history, refusing a stale last entry."""
    path = ROOT / "docs/eval-history.json"
    if not path.exists():
        return []
    history = json.loads(path.read_text(encoding="utf-8"))
    if history and history[-1].get("metrics") != result["metrics"]:
        raise ValueError("committed eval history does not match this run's metrics")
    return history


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
    result["history"] = _load_history(result)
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
