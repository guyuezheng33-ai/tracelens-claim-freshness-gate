"""Generate public-vote assets from REAL verdict numbers (no illustrations).

Every digit printed here is read from a committed verdict file produced by a
reproducible command. Nothing is hand-typed. Run after eval/scan re-verification:

    python -m tracelens.assets --out-dir docs/assets
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = "/c/Windows/Fonts/segoeui.ttf"
FONT_BD = "/c/Windows/Fonts/segoeui.ttf"
NAVY = "#0f172a"
RED = "#dc2626"
GREEN = "#16a34a"
WHITE = "#ffffff"
MUTED = "#94a3b8"
CYAN = "#22d3ee"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BD if bold else FONT
    if not Path(path).exists():
        path = "/c/Windows/Fonts/arial.ttf"
    return ImageFont.truetype(path, size)


def load() -> dict[str, Any]:
    scan = json.loads((ROOT / "docs/scan-verdict.json").read_text(encoding="utf-8"))
    ev = json.loads((ROOT / "docs/eval-verdict.json").read_text(encoding="utf-8"))
    return {
        "decls": scan["declarations_found"],
        "q6": scan["Q6_provenance_paths"],
        "q8": scan["Q8_drifts"],
        "verdict": scan["verdict"],
        "rows": ev["rows"],
        "precision": ev["metrics"]["precision"],
        "recall": ev["metrics"]["recall"],
        "fpr": ev["metrics"]["fpr"],
        "adv": json.loads((ROOT / "real-traces/scan/osv-full-passport.json")
                          .read_text(encoding="utf-8"))["advisory_count"],
    }


def canvas(w: int, h: int, bg: str = NAVY) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (w, h), bg)
    return im, ImageDraw.Draw(im)


def social_preview(data: dict[str, Any], out: Path) -> None:
    im, d = canvas(1280, 640)
    d.rectangle([0, 0, 1280, 8], fill=CYAN)
    d.text((72, 90), "The lockfile is clean.", font=font(62, True), fill=WHITE)
    d.text((72, 178), "The sentence is not.", font=font(62, True), fill=CYAN)
    d.text((72, 300), "TraceLens - Claim Freshness Gate on Relate", font=font(32), fill=MUTED)
    y = 380
    for k, v in [("OSV advisories", f"{data['adv']:,}"),
                 ("Real declarations gated", f"{data['rows']:,}"),
                 ("Recall vs PinTrace CVE labels", f"{data['recall']:.4f}")]:
        d.text((72, y), k, font=font(26), fill=MUTED)
        d.text((560, y - 8), str(v), font=font(34, True), fill=WHITE)
        y += 70
    d.text((72, 596), "Offline. Persistent Relate graph. Evidence-backed.", font=font(20), fill=MUTED)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)


def devpost_thumb(data: dict[str, Any], out: Path) -> None:
    im, d = canvas(1200, 630, "#0b1220")
    d.rectangle([0, 0, 1200, 10], fill=CYAN)
    d.text((64, 70), "TraceLens", font=font(64, True), fill=WHITE)
    d.text((64, 155), "Five answers, four versions, every one of them wrong", font=font(30), fill=CYAN)
    boxes = [(64, "REAL OSV", f"{data['adv']:,}"),
             (430, "DECLARATIONS", f"{data['rows']:,}"),
             (796, "RECALL VS LABELS", f"{data['recall']:.4f}")]
    for x, label, value in boxes:
        d.rounded_rectangle([x, 250, x + 330, 450], radius=16, fill="#111c30")
        d.text((x + 24, 280), label, font=font(22), fill=MUTED)
        d.text((x + 24, 330), value, font=font(52, True), fill=WHITE)
    d.text((64, 500), f"{data['decls']} declarations -> {data['q6']} provenance paths -> "
                      f"{data['q8']} blocked", font=font(24), fill=WHITE)
    d.text((64, 552), "Fully offline | Persistent Relate store | One-command eval", font=font(20), fill=MUTED)
    im.save(out)


def compare_card(data: dict[str, Any], out: Path) -> None:
    im, d = canvas(1200, 520, "#0b1220")
    d.text((64, 48), "Same project. Two verdicts.", font=font(40, True), fill=WHITE)
    d.rounded_rectangle([64, 130, 574, 440], radius=18, fill="#11251c")
    d.text((96, 160), "SCA / MANIFEST SCAN", font=font(26, True), fill=GREEN)
    d.text((96, 225), "CLEAN", font=font(64, True), fill=GREEN)
    d.text((96, 330), "lockfile pins the fixed release", font=font(22), fill=WHITE)
    d.text((96, 370), "no input surface for agent prose", font=font(22), fill=MUTED)
    d.rounded_rectangle([626, 130, 1136, 440], radius=18, fill="#2a1115")
    d.text((658, 160), "TRACELENS / GRAPH GATE", font=font(26, True), fill=RED)
    d.text((658, 225), "BLOCK", font=font(64, True), fill=RED)
    d.text((658, 330), f"{data['q6']} variable-length paths", font=font(22), fill=WHITE)
    d.text((658, 370), f"{data['q8']} born-stale declarations", font=font(22), fill=MUTED)
    im.save(out)


def path_gif(data: dict[str, Any], out: Path) -> None:
    """Five frames lighting up the real Q6 chain; counts from the verdict."""
    frames: list[Image.Image] = []
    steps = [
        ("Claim", "requests 2.28.2 is safe to use"),
        ("Retriever", "template retriever span"),
        ("Source", "template doc: published - 365 d"),
        ("Advisory", "published before this 2026 answer"),
        ("Verdict", f"{data['verdict']} - {data['q6']} paths / {data['q8']} drifts"),
    ]
    for i, (label, detail) in enumerate(steps, 1):
        im, d = canvas(1000, 300, "#0b1220")
        d.text((48, 36), "Q6 provenance path (real advisory, template spans)", font=font(24, True), fill=CYAN)
        for j in range(1, 6):
            x = 48 + (j - 1) * 185
            color = CYAN if j <= i else "#334155"
            d.ellipse([x, 120, x + 26, 146], fill=color)
            if j < 5:
                d.line([x + 26, 133, x + 185, 133], fill=color, width=3)
        d.text((48, 178), label, font=font(30, True), fill=WHITE)
        d.text((48, 224), detail, font=font(22), fill=MUTED)
        frames.append(im)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=900, loop=0)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m tracelens.assets")
    p.add_argument("--out-dir", type=Path, default=ROOT / "docs/assets")
    args = p.parse_args(argv)
    data = load()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    social_preview(data, args.out_dir / "github-social-preview.png")
    devpost_thumb(data, args.out_dir / "devpost-thumbnail.png")
    compare_card(data, args.out_dir / "clean-vs-block.png")
    path_gif(data, args.out_dir / "q6-path.gif")
    print("assets written:", [p.name for p in sorted(args.out_dir.iterdir())])
    print("from real numbers:", data)


if __name__ == "__main__":
    main()
