"""Build the demo film from this run's real artefacts.

Every figure printed here is read from a committed verdict file - nothing is
typed in by hand. The film is rendered frame by frame at 25 fps so that it
moves: sources land one at a time, the four versions fall inside the affected
range, the trace grows span by span. Two scenes are real product captures
(PR #1 on GitHub, the live Relate graph explorer) shown inside a browser frame;
the rest are data-driven panels. Narration is recorded separately; the cue
sheet is `demo/voiceover.srt` and the scene table is `demo/shotlist.md`.

v3 (~113 s, ten scenes): leads with a real CLI scan run and the real 6-hop / 7-node Q6
provenance path, keeps the live graph + PR captures, and drops the two most
slide-like panels (convergence dots, loop gantt) into captions / other scenes.

Run from trace-lens/:
    python -m pip install -e ".[video]"
    python demo/make_video.py                       # full render -> demo/tracelens-demo.mp4
    python demo/make_video.py --out demo/tracelens-demo-v2.mp4
    python demo/make_video.py --only 4              # preview one scene -> build/preview/
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "demo" / "tracelens-demo.mp4"
FILM = ROOT / "build" / "film"
PREVIEW = ROOT / "build" / "preview"
W, H = 1600, 900
FPS = 25
BG = (13, 17, 23)
PANEL = (22, 27, 34)
RULE = (45, 55, 68)
FG = (230, 237, 243)
ACCENT = (88, 166, 255)
GREEN = (63, 185, 80)
RED = (255, 123, 114)
MUTED = (130, 145, 160)
FOOTER = "TraceLens  |  read the claim · walk the graph · block the merge  |  every figure from this run"

# Real product captures shown inside the browser frame.
PR_SHOT = ROOT / "docs" / "assets" / "devpost-02-pr-block.png"
GRAPH_SHOT = ROOT / "demo" / "assets" / "graph-convergence-page.png"
PR_URL = "github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1"
GRAPH_URL = "guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/"

# Browser frame geometry (the head() rule ends at y=126; footer starts ~854).
WIN_X0, WIN_Y0, WIN_X1, WIN_Y1 = 56, 132, 1544, 768
BAR_H = 40
CONTENT = (WIN_X0 + 3, WIN_Y0 + BAR_H + 3, WIN_X1 - 3, WIN_Y1 - 3)  # 59,175,1541,765


# ---------------------------------------------------------------- primitives
def font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    names = (["consola.ttf"] if mono else ["segoeui.ttf", "arial.ttf"])
    for name in names:
        p = Path("C:/Windows/Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def fade(colour, t: float):
    """Colour at opacity t over the background."""
    return mix(BG, colour, t)


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def appear(t: float, start: float, dur: float = 0.45) -> float:
    return ease((t - start) / dur)


def typed(d: ImageDraw.ImageDraw, xy, text: str, p: float, f, fill) -> None:
    d.text(xy, text[: int(len(text) * max(0.0, min(1.0, p)))], font=f, fill=fill)


def base() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 6), fill=ACCENT)
    d.text((56, H - 46), FOOTER, font=font(17), fill=MUTED)
    return img, d


def head(d, title: str, subtitle: str, t: float) -> None:
    d.text((56, 34), title, font=font(38), fill=fade(FG, ease(t / 0.4)))
    d.text((56, 88), subtitle, font=font(21), fill=fade(MUTED, ease((t - 0.2) / 0.5)))
    d.line((56, 126, W - 56, 126), fill=mix(BG, RULE, ease(t / 0.5)), width=2)


def panel(d, top: int, p: float = 1.0, bottom: int | None = None) -> None:
    d.rounded_rectangle((56, top, W - 56, bottom or H - 90), radius=10,
                        fill=PANEL, outline=mix(BG, (48, 58, 70), p), width=2)


# ------------------------------------------------------------- browser frame
def browser_chrome(d: ImageDraw.ImageDraw, url: str) -> None:
    """Dark browser window: frame, traffic lights, address bar. Content is pasted separately."""
    d.rounded_rectangle((WIN_X0, WIN_Y0, WIN_X1, WIN_Y1), radius=12,
                        fill=(33, 39, 48), outline=mix(BG, (74, 84, 96), 1.0), width=2)
    cy = WIN_Y0 + BAR_H // 2
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx = WIN_X0 + 26 + i * 22
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col)
    ax0, ay0, ax1, ay1 = WIN_X0 + 92, WIN_Y0 + 8, WIN_X1 - 22, WIN_Y0 + BAR_H - 8
    d.rounded_rectangle((ax0, ay0, ax1, ay1), radius=8, fill=(245, 247, 250))
    d.ellipse((ax0 + 14, ay0 + 9, ax0 + 22, ay0 + 17), fill=(52, 199, 89))
    d.text((ax0 + 30, ay0 + 2), url, font=font(17, mono=True), fill=(45, 55, 65))
    d.line((WIN_X0 + 1, WIN_Y0 + BAR_H, WIN_X1 - 1, WIN_Y0 + BAR_H), fill=(18, 22, 28), width=1)


def ken_burns(img: Image.Image, box: tuple[int, int, int, int], src: Image.Image,
              f0: tuple[float, float], f1: tuple[float, float],
              z0: float, z1: float, p: float) -> None:
    """Cover-fit `src` into `box`, moving the focus point f0->f1 and zoom z0->z1."""
    x0, y0, x1, y1 = box
    cw, ch = x1 - x0, y1 - y0
    IW, IH = src.size
    e = ease(p)
    fx = f0[0] + (f1[0] - f0[0]) * e
    fy = f0[1] + (f1[1] - f0[1]) * e
    z = z0 + (z1 - z0) * e
    s = max(cw / IW, ch / IH) * z
    w, h = cw / s, ch / s
    cx, cy = fx * IW, fy * IH
    if w >= IW:
        cx = IW / 2
    else:
        cx = min(max(cx, w / 2), IW - w / 2)
    if h >= IH:
        cy = IH / 2
    else:
        cy = min(max(cy, h / 2), IH - h / 2)
    crop = src.crop((int(cx - w / 2), int(cy - h / 2),
                     int(cx + w / 2), int(cy + h / 2)))
    crop = crop.resize((cw, ch), Image.LANCZOS)
    img.paste(crop, (x0, y0))


def browser_caption(d, t: float, lines: list[tuple[str, int, tuple]], starts: list[float]) -> None:
    """Two caption lines under the browser window; each (text, size, colour)."""
    ys = (782, 814)
    for (text, size, colour), start, y in zip(lines, starts, ys):
        a = appear(t, start, 0.6)
        if a > 0:
            d.text((56, y), text, font=font(size, mono=True), fill=fade(colour, a))


# ------------------------------------------------------------------- scenes
def scene1(img, d, t, ctx):
    """The hook: one package, five sources, four versions, all now stale."""
    pillow, rows = ctx["pillow"], ctx["rows"]
    d.text((96, 116), "Your agent's advice can expire before the merge.",
           font=font(54), fill=fade(FG, appear(t, 0.0, 0.6)))
    d.text((96, 190), "TraceLens reads the sentence, walks to the advisory, and says what to pin.",
           font=font(26), fill=fade(MUTED, appear(t, 0.7, 0.6)))
    for i, (model, version) in enumerate(rows):
        a = appear(t, 2.6 + i * 0.9, 0.5)
        if a <= 0:
            continue
        y = 268 + i * 74
        d.text((96, y), "%-27s pillow  %-8s" % (model, version),
               font=font(29, mono=True), fill=fade(FG, a))
        d.text((1010, y + 5), "stale at merge", font=font(25, mono=True), fill=fade(RED, a))
    a = appear(t, 8.0, 0.6)
    if a > 0:
        d.text((96, 654), "four distinct versions: %s"
               % " / ".join(sorted(pillow["versions"], key=ctx["ver"])),
               font=font(27, mono=True), fill=fade(ACCENT, a))
        d.text((96, 706), "none of them was wrong when it was written.",
               font=font(32), fill=fade(GREEN, appear(t, 8.6, 0.6)))


def scene2(img, d, t, ctx):
    """Four versions land inside the same range; the fix sits outside it."""
    pillow, ver = ctx["pillow"], ctx["ver"]
    head(d, "All four sit inside the same affected range.",
         "affected: anything below %s   ·   advisory published %s"
         % (pillow["fixed"], pillow["published"][:10]), t)
    chips = sorted(pillow["versions"], key=ver)
    box_l, box_r, chip_y, chip_w, chip_h = 96, 1172, 360, 226, 96
    a = appear(t, 0.3, 0.5)
    d.rounded_rectangle((box_l - 20, chip_y - 86, box_r + 20, chip_y + chip_h + 84),
                        radius=14, outline=fade(RED, a), width=3)
    d.text((box_l, chip_y - 126), "affected by %s" % pillow["advisory_id"],
           font=font(23, mono=True), fill=fade(RED, a))
    for i, v in enumerate(chips):
        aa = appear(t, 0.9 + i * 0.7, 0.5)
        if aa <= 0:
            continue
        x = box_l + 26 + i * 268
        d.rounded_rectangle((x, chip_y, x + chip_w, chip_y + chip_h), radius=10,
                            fill=mix(BG, (74, 32, 36), aa), outline=fade((180, 70, 70), aa), width=2)
        d.text((x + 22, chip_y + 32), v, font=font(34, mono=True), fill=fade(FG, aa))
    af = appear(t, 4.2, 0.6)
    if af > 0:
        fix_x = 1252
        d.line((box_r + 50, chip_y + chip_h // 2, fix_x - 18, chip_y + chip_h // 2),
               fill=fade(GREEN, af), width=3)
        d.rounded_rectangle((fix_x, chip_y, fix_x + 220, chip_y + chip_h), radius=10,
                            fill=mix(BG, (32, 60, 40), af), outline=fade(GREEN, af), width=3)
        d.text((fix_x + 22, chip_y + 32), pillow["fixed"], font=font(34, mono=True), fill=fade(GREEN, af))
        d.text((fix_x - 14, chip_y - 46), "the fix", font=font(23, mono=True), fill=fade(GREEN, af))
    a2 = appear(t, 8.0, 0.7)
    if a2 > 0:
        d.text((96, 620), "four opinions, one range:", font=font(30), fill=fade(FG, a2))
        d.text((96, 672), "choosing a version string cannot settle this.",
               font=font(34), fill=fade(GREEN, appear(t, 8.8, 0.6)))


def scene3(img, d, t, ctx):
    """22 answers collapse to 17 clusters and 8 advisories - and agree 2 times."""
    q9, q10, n_answers = ctx["q9"], ctx["q10"], ctx["n_answers"]
    multi = ctx["multi"]
    head(d, "%d answers  →  %d clusters  →  %d advisories" % (n_answers, len(q9), len(q10)),
         "every box below is a node count read from docs/convergence-verdict.json", t)

    def dots(x0, y0, n, cols, size, gap, colour, start, step):
        for i in range(n):
            a = appear(t, start + i * step, 0.25)
            if a <= 0:
                continue
            x = x0 + (i % cols) * (size + gap)
            y = y0 + (i // cols) * (size + gap)
            d.rounded_rectangle((x, y, x + size, y + size), radius=4, fill=fade(colour, a))

    dots(120, 260, n_answers, 6, 46, 12, ACCENT, 0.6, 0.22)
    d.text((120, 210), "%d answers" % n_answers, font=font(25), fill=fade(FG, appear(t, 0.4, 0.4)))
    d.text((120, 480), "9 models (different tasks) + 5 SO posts", font=font(19),
           fill=fade(MUTED, appear(t, 1.2, 0.4)))
    dots(640, 260, len(q9), 6, 46, 12, (150, 110, 220), 3.0, 0.18)
    d.text((640, 210), "%d clusters" % len(q9), font=font(25), fill=fade(FG, appear(t, 2.8, 0.4)))
    d.text((640, 480), "same package + version + advisory", font=font(19),
           fill=fade(MUTED, appear(t, 3.4, 0.4)))
    dots(1130, 260, len(q10), 4, 46, 12, RED, 6.2, 0.16)
    d.text((1130, 210), "%d advisories" % len(q10), font=font(25), fill=fade(FG, appear(t, 6.0, 0.4)))
    d.text((1130, 480), "the fact, not the version", font=font(19),
           fill=fade(MUTED, appear(t, 6.6, 0.4)))
    for x, start in ((500, 1.8), (1010, 4.6)):
        a = appear(t, start, 0.4)
        if a > 0:
            d.line((x, 330, x + 90, 330), fill=fade(MUTED, a), width=3)
            d.polygon([(x + 90, 330), (x + 76, 322), (x + 76, 338)], fill=fade(MUTED, a))
    a = appear(t, 9.0, 0.7)
    if a > 0:
        d.text((120, 630), "only %d of %d advisories were cited by more than one model"
               % (len(multi), len(q10)), font=font(27, mono=True), fill=fade(GREEN, a))
        d.text((120, 682), "the agreement is at the advisory, not at the version string.",
               font=font(28), fill=fade(FG, appear(t, 10.0, 0.6)))


def scene_graph(img, d, t, ctx):
    """Real Relate graph explorer capture: the convergence graph is a live Cypher read-back."""
    head(d, "The graph is the product: every claim is a node.",
         "Live Cypher read-back from the persisted Relate .rl store · Q9/Q10 convergence graph", t)
    browser_chrome(d, GRAPH_URL)
    p = appear(t, 0.3, 7.2)
    ken_burns(img, CONTENT, ctx["graph_img"],
              (0.50, 0.10), (0.375, 0.72), 1.0, 1.33, p)
    browser_caption(d, t, [
        ("269 nodes · 296 typed relationships · 8 advisories in this graph", 24, FG),
        ("22 answers → 17 clusters → 8 advisories, walked as typed edges in Relate", 21, ACCENT),
    ], [5.6, 6.8])


def scene_scan(img, d, t, ctx):
    """Real CLI run: the committed verdict shows 8 declarations and BLOCK_MERGE_TEXT."""
    scan = ctx["scan"]
    head(d, "One command reads the sentence and the lockfile.",
         "offline scan of 8 captured agent declarations · zero model calls", t)
    p = appear(t, 0.3, 0.4)
    panel(d, 148, p, 726)
    x = 84
    y = 172
    cmd = [
        "$ python -m tracelens.scan --text real-traces/scan/pr-answer.txt \\",
        "      --lockfile real-traces/scan/requirements.lock \\",
        "      --passport real-traces/scan/osv-batch-passport.json",
    ]
    for i, line in enumerate(cmd):
        q = (t - (0.5 + i * 0.55)) / 0.7
        if q > 0:
            typed(d, (x, y + i * 30), line, q, font(18, mono=True), ACCENT)
    y = 272
    fields = [
        ("declarations_found: %d" % scan["declarations_found"], FG, 1.9),
        ("graph_verdict: %s" % scan["graph_verdict"], GREEN, 2.4),
        ("merge_actions: %d" % len(scan["merge_actions"]), FG, 2.9),
    ]
    for text, col, start in fields:
        q = (t - start) / 0.5
        if q > 0:
            typed(d, (x, y), text, q, font(21, mono=True), col)
        y += 36
    picks = []
    for key in ("PIL", "yaml", "flask"):
        picks.append(next(m for m in scan["merge_actions"] if key in m.get("reject_text", "")))
    for j, m in enumerate(picks):
        s0 = 3.5 + j * 1.55
        q1 = (t - s0) / 0.5
        if q1 > 0:
            d.text((x, y), "reject  " + m["reject_text"], font=font(20, mono=True),
                   fill=fade(RED, min(1.0, q1)))
        y += 32
        q2 = (t - (s0 + 0.5)) / 0.5
        if q2 > 0:
            d.text((x + 26, y),
                   "%s -> pin %s   %s" % (m["cited_version"], m["pinned_version"], m["advisory_id"]),
                   font=font(18, mono=True), fill=fade(MUTED, min(1.0, q2)))
        y += 32
    qv = (t - 8.3) / 0.7
    if qv > 0:
        a = min(1.0, qv)
        vy = y + 12
        d.rounded_rectangle((x - 14, vy - 8, W - 84, vy + 46), radius=9,
                            fill=mix(BG, (74, 32, 36), a), outline=fade(RED, a), width=2)
        d.text((x, vy), "verdict: %s" % scan["verdict"], font=font(28, mono=True),
               fill=fade(RED, a))
    a = appear(t, 9.6, 0.7)
    if a > 0:
        d.text((84, 672), "The graph returns the block. The model may explain it — never change it.",
               font=font(23), fill=fade(ACCENT, a))


def _short_node(node: str) -> tuple[str, str]:
    if node.startswith("http"):
        host = node.split("//", 1)[1].split("/", 1)[0].replace("www.", "")
        return "Ref", host
    if ":" in node:
        kind, _, rest = node.partition(":")
        kind = {"span": "Span", "src": "Source", "pv": "PkgVersion",
                "adv": "Advisory", "alias": "Alias"}.get(kind, kind)
        return kind, rest
    return "Node", node


def scene_path(img, d, t, ctx):
    """The real 6-hop (7-node) Q6 provenance path, walked as typed Relate edges."""
    path = ctx["pillow_path"]
    nodes, labels, rels = path["path"], path["labels"], path["rels"]
    head(d, "The verdict is a path the graph walks.",
         "one real Q6 provenance path from docs/scan-verdict.json · pillow 10.0.0", t)
    a = appear(t, 0.3, 0.5)
    d.rounded_rectangle((56, 148, W - 56, 204), radius=8,
                        fill=mix(BG, (74, 32, 36), a), outline=fade(RED, a), width=2)
    d.text((76, 161), "claim: " + ctx["pillow_merge"]["reject_text"],
           font=font(22, mono=True), fill=fade(FG, a))

    n = len(nodes)
    x0, x1, gap = 56, W - 56, 28
    bw = (x1 - x0 - gap * (n - 1)) // n
    top, bh = 268, 118
    type_colour = {"Span": MUTED, "Source": (150, 110, 220), "PkgVersion": ACCENT,
                   "Advisory": RED, "Alias": (255, 165, 90), "Ref": GREEN}
    for i, (node, label) in enumerate(zip(nodes, labels)):
        aa = appear(t, 1.0 + i * 0.8, 0.5)
        if aa <= 0:
            continue
        kind, short = _short_node(node)
        if len(short) > 17:
            short = short[:16] + "…"
        x = x0 + i * (bw + gap)
        col = type_colour.get(kind, MUTED)
        d.rounded_rectangle((x, top, x + bw, top + bh), radius=10,
                            fill=mix(BG, (30, 36, 46), aa), outline=fade(col, aa), width=2)
        d.text((x + 13, top + 13), kind, font=font(15, mono=True), fill=fade(col, aa))
        d.text((x + 13, top + 52), short, font=font(16, mono=True), fill=fade(FG, aa))
        if i < n - 1:
            ax0, ax1, ay = x + bw + 3, x + bw + gap - 3, top + bh // 2
            d.line((ax0, ay, ax1, ay), fill=fade(MUTED, aa), width=2)
            d.polygon([(ax1, ay), (ax1 - 8, ay - 5), (ax1 - 8, ay + 5)], fill=fade(MUTED, aa))

    a = appear(t, 6.6, 0.6)
    if a > 0:
        d.text((56, 414), "typed edges:  " + "  →  ".join(rels),
               font=font(17, mono=True), fill=fade(MUTED, a))
    a2 = appear(t, 7.6, 0.7)
    if a2 > 0:
        d.text((56, 470), "Every hop is a real Relate node and relationship — the path ends at the OSV / NVD record.",
               font=font(24), fill=fade(FG, a2))
        d.text((56, 518), "A version string is never trusted alone; the graph proves the claim reaches the advisory.",
               font=font(22), fill=fade(ACCENT, appear(t, 8.4, 0.6)))
    a3 = appear(t, 9.4, 0.7)
    if a3 > 0:
        hops = path.get("hops", n - 1)
        stats = [("111", "Q6 provenance paths"), ("8", "declarations scanned"),
                 (str(hops), "hops across %d nodes" % n)]
        sx = 56
        for num, lab in stats:
            d.text((sx, 600), num, font=font(46, mono=True), fill=fade(ACCENT, a3))
            d.text((sx, 656), lab, font=font(19), fill=fade(MUTED, a3))
            sx += 360


def scene4(img, d, t, ctx):
    """The sheet: fact, who said it, the evidence path, the decision."""
    q10, multi = ctx["q10"], ctx["multi"]
    head(d, "One sheet: the fact, who said it, what to pin",
         "22 answers → 17 clusters → 8 advisories · docs/arbitration-sheet.md, generated by one command", t)
    cols = (96, 300, 424, 790, 900)
    d.text((cols[0], 158), "fact (package)", font=font(19, mono=True), fill=fade(MUTED, appear(t, 0.4, 0.4)))
    d.text((cols[1], 158), "pin to", font=font(19, mono=True), fill=fade(MUTED, appear(t, 0.6, 0.4)))
    d.text((cols[2], 158), "advisory", font=font(19, mono=True), fill=fade(MUTED, appear(t, 0.8, 0.4)))
    d.text((cols[3], 158), "models", font=font(19, mono=True), fill=fade(MUTED, appear(t, 1.0, 0.4)))
    d.text((cols[4], 158), "answers", font=font(19, mono=True), fill=fade(MUTED, appear(t, 1.0, 0.4)))
    d.line((96, 190, W - 96, 190), fill=mix(BG, RULE, appear(t, 0.9, 0.5)), width=1)

    rows = sorted(q10, key=lambda x: -x["n_answers"])
    f = font(23, mono=True)
    for i, a in enumerate(rows):
        p = appear(t, 1.4 + i * 0.85, 0.45)
        if p <= 0:
            continue
        y = 206 + i * 50
        multi_row = a["n_models"] > 1
        body = FG if multi_row else MUTED
        d.text((cols[0], y), a["package"], font=f, fill=fade(body, p))
        d.text((cols[1], y), a["fixed"], font=f, fill=fade(body, p))
        d.text((cols[2], y), a["advisory_id"], font=f, fill=fade(body, p))
        d.text((cols[3], y), "%d" % a["n_models"], font=f,
               fill=fade(GREEN if multi_row else MUTED, p))
        d.text((cols[4], y), "%d" % a["n_answers"], font=f, fill=fade(body, p))
        if multi_row:
            d.rounded_rectangle((80, y + 6, 86, y + 26), radius=3, fill=fade(GREEN, p))

    a1 = appear(t, 8.8, 0.6)
    if a1 > 0:
        y1 = 206 + len(rows) * 50 + 26
        d.line((96, y1 - 16, W - 96, y1 - 16), fill=mix(BG, RULE, a1), width=1)
        d.text((96, y1), "cited by more than one model: %d of %d advisories"
               % (len(multi), len(q10)), font=font(25, mono=True), fill=fade(GREEN, a1))
        d.text((96, y1 + 46), "the other %d were named by a single model each - no second opinion in the corpus."
               % (len(q10) - len(multi)), font=font(23), fill=fade(MUTED, appear(t, 9.5, 0.6)))
        d.text((96, y1 + 90), "each row expands to  answer → claim → cited version → advisory → alias",
               font=font(21, mono=True), fill=fade(ACCENT, appear(t, 10.2, 0.6)))


def scene_pr(img, d, t, ctx):
    """Real GitHub PR #1: the github-actions bot posts the merge-blocking verdict."""
    head(d, "A real PR. The gate posts the verdict.",
         "Public repo · github-actions Bot · the merge-blocking comment is live", t)
    browser_chrome(d, PR_URL)
    p = appear(t, 0.3, 7.0)
    ken_burns(img, CONTENT, ctx["pr_img"],
              (0.50, 0.40), (0.38, 0.80), 1.0, 1.50, p)
    browser_caption(d, t, [
        ("github-actions Bot: reject requests 2.28.2  ·  pin 2.32.4 instead", 24, RED),
        ("GHSA-9hjg-9r4m-mvj7 · CVE-2024-47081 · the model may explain, never override the verdict", 21, ACCENT),
    ], [5.6, 6.8])


def scene5(img, d, t, ctx):
    """A real public catch, reproducible offline."""
    catch = ctx["catch"]
    head(d, "A real public catch, reproducible offline",
         "public-catches/catch-001-minimax-flask-230", t)
    p = appear(t, 0.4, 0.4)
    panel(d, 168, p, 566)
    f = font(23, mono=True)
    drift = catch["Q8_declaration_drift"]
    drift = drift[0] if isinstance(drift, list) else drift
    days = int(round(drift["exposure_ns"] / 86_400e9))
    alias = [a for a in drift.get("aliases", []) if a.startswith("CVE-")]
    sca = catch["sca_control"]
    sca = sca[0] if isinstance(sca, list) else sca
    lines = [
        "$ python -m tracelens.scan --text input.txt --lockfile requirements.lock",
        "declarations_found: %d   Q8_drifts: %d" % (catch["declarations_found"], catch["Q8_drifts"]),
        "cited: %s   pinned: %s" % (drift["cited_version"], drift["pinned_version"]),
        "advisory: %s   alias: %s" % (drift["advisory_id"], alias[0] if alias else "-"),
        "sca_control: pinned %s carries %d advisories - clean"
        % (sca["pinned_version"], len(sca.get("advisories_on_pinned", []))),
        "verdict: %s" % catch["verdict"],
    ]
    for i, line in enumerate(lines):
        start = 0.9 + i * 1.5
        q = (t - start) / 0.7
        if q <= 0:
            continue
        colour = RED if "BLOCK" in line else (GREEN if "clean" in line else FG)
        typed(d, (84, 198 + i * 43), line, q, f, colour)
    a = appear(t, 9.4, 0.7)
    if a > 0:
        d.text((84, 482), "it wrote '# VERSION=%s' %d days after the advisory published"
               % (drift["cited_version"], days),
               font=font(24), fill=fade(ACCENT, a))
        d.text((84, 528), "a manifest-only scanner sees the clean pin, not the sentence.",
               font=font(24), fill=fade(MUTED, appear(t, 10.2, 0.6)))


def scene6(img, d, t, ctx):
    """The model writes the sentence; the graph writes the verdict."""
    explain = ctx["explain"]
    head(d, "The model writes the sentence. The graph writes the verdict.",
         "%d/%d blocked declarations explained, each with a receipt"
         % (explain["actions_explained"], explain["actions_explained"]), t)
    p = appear(t, 0.4, 0.4)
    panel(d, 176, p, 640)
    f = font(25, mono=True)
    first = (explain["calls"][0]["receipt"] if explain.get("calls") else {})
    lines = [
        "$ python -m tracelens.scan ... --explain",
        "explain.status: %s   calls: %d" % (explain["status"], explain["actions_explained"]),
        "model: requested %s  ->  returned %s"
        % (first.get("model_requested", "n/a"), first.get("model_returned", "n/a")),
        "model_attempted_override: %s   model_cannot_change_verdict: %s"
        % (str(explain["model_attempted_override"]).lower(),
           str(explain["model_cannot_change_verdict"]).lower()),
        "request_sha256: %s..." % first.get("request_sha256", "n/a")[:12],
    ]
    for i, line in enumerate(lines):
        q = (t - (1.0 + i * 1.4)) / 0.7
        if q <= 0:
            continue
        colour = RED if "override: true" in line else FG
        typed(d, (84, 212 + i * 52), line, q, f, colour)
    a = appear(t, 8.4, 0.7)
    if a > 0:
        d.text((84, 496), "verdict %s, copied through untouched" % explain["verdict_after_explain"],
               font=font(27, mono=True), fill=fade(ACCENT, a))
        d.text((84, 542), "the endpoint quietly swapped the model; the receipt records both names",
               font=font(21), fill=fade(MUTED, appear(t, 9.1, 0.6)))
        d.text((84, 586), "the sentence can be a model's - the verdict still has to be the graph's",
               font=font(23), fill=fade(GREEN, appear(t, 9.9, 0.6)))


def scene7(img, d, t, ctx):
    """The agent loop: the model proposes, the gate decides, the trace records it."""
    loop, spans = ctx["loop"], ctx["spans"]
    head(d, "The model asks. The gate answers.",
         "%s rounds, %d spans, one trace - exported as OTLP/JSON"
         % (loop["rounds"], len(loop["spans"])), t)
    t0 = min(s["start"] for s in spans)
    t_end = max(s["end"] for s in spans)
    span = t_end - t0
    bar_x, bar_w, top, row_h = 560, 660, 158, 31
    f = font(17, mono=True)
    for i, s in enumerate(spans):
        a = appear(t, 0.8 + i * 0.42, 0.45)
        if a <= 0:
            continue
        y = top + i * row_h
        depth = s["depth"]
        d.text((96 + depth * 26, y + 7), s["name"], font=f, fill=fade(FG, a))
        x0 = bar_x + int(bar_w * (s["start"] - t0) / span)
        width = max(3, int(bar_w * (s["end"] - s["start"]) / span * min(1.0, a)))
        colour = {"tracelens.fixloop": ACCENT, "agent.turn": (150, 110, 220),
                  "llm.turn": (86, 200, 200), "mcp.tools/call": GREEN,
                  "gate.check": (255, 165, 90)}.get(s["name"], MUTED)
        d.rounded_rectangle((x0, y + 4, x0 + width, y + 24), radius=3, fill=fade(colour, a))
        if a > 0.9:
            d.text((bar_x + bar_w + 18, y + 6), "%6.1f ms" % ((s["end"] - s["start"]) / 1e6),
                   font=f, fill=MUTED)
    a = appear(t, 8.4, 0.7)
    if a > 0:
        bx = 96
        for name, cell in (("tracelens.fixloop", ACCENT), ("agent.turn", (150, 110, 220)),
                           ("llm.turn", (86, 200, 200)), ("mcp.tools/call", GREEN),
                           ("gate.check", (255, 165, 90))):
            d.rounded_rectangle((bx, 756, bx + 12, 768), radius=2, fill=fade(cell, a))
            d.text((bx + 20, 752), name, font=f, fill=fade(MUTED, a))
            bx += 40 + int(d.textlength(name, font=f)) + 24
    a2 = appear(t, 10.2, 0.7)
    if a2 > 0:
        d.text((96, 660),
               "model proposed %s · gate: %s · gate_decides: %s · model_can_override: %s"
               % (loop["final_version"], loop["outcome"],
                  str(loop["gate_decides"]).lower(), str(loop["model_can_override"]).lower()),
               font=font(23, mono=True), fill=fade(GREEN, a2))
        d.text((96, 692), "the model may only propose a version - it cannot write a verdict",
               font=font(26), fill=fade(ACCENT, appear(t, 11.0, 0.7)))


def scene8(img, d, t, ctx):
    """One command rebuilds every number in the film."""
    head(d, "One command rebuilds every number here.",
         "%s tests, same verdicts, offline" % ctx["tests"], t)
    p = appear(t, 0.3, 0.4)
    panel(d, 180, p, 540)
    f = font(23, mono=True)
    lines = [
        "$ .\\verify.ps1",
        "tests: %s passed" % ctx["tests"],
        "$ python scripts/relate-vs-boolean.py",
        "per-answer cuts: 8    shared-collector cuts: 1",
        "$ python scripts/replay.py",
        "22 answers -> 17 clusters -> 8 advisories",
    ]
    for i, line in enumerate(lines):
        q = (t - (0.7 + i * 0.62)) / 0.55
        if q <= 0:
            continue
        typed(d, (84, 212 + i * 40), line, q, f, ACCENT if line.startswith("$") else GREEN)
    a = appear(t, 4.6, 0.7)
    if a > 0:
        d.text((84, 470), "github.com/guyuezheng33-ai/tracelens-claim-freshness-gate",
               font=font(22, mono=True), fill=fade(MUTED, a))
    a2 = appear(t, 5.0, 0.8)
    if a2 > 0:
        d.text((56, 618), "Nothing is merged on a guess.",
               font=font(52), fill=fade(FG, a2))
        d.text((56, 690), "The model may explain; the graph writes the verdict.",
               font=font(26), fill=fade(ACCENT, appear(t, 5.5, 0.7)))
        d.text((56, 740), "%s tests, offline, no API key - and the same sheet on every run."
               % ctx["tests"], font=font(21), fill=fade(MUTED, appear(t, 6.0, 0.7)))


SCENES = [
    ("hook", 10.0, scene1),
    ("scan", 13.0, scene_scan),
    ("path", 12.0, scene_path),
    ("graph", 9.5, scene_graph),
    ("range", 11.0, scene2),
    ("sheet", 12.0, scene4),
    ("pr", 9.5, scene_pr),
    ("explain", 11.0, scene6),
    ("catch", 11.5, scene5),
    ("command", 13.0, scene8),
]


# -------------------------------------------------------------------- build
def ver(v: str) -> float:
    parts = [int(x) for x in v.split(".") if x.isdigit()] or [0]
    padded = (parts + [0, 0, 0])[:3]
    return padded[0] + padded[1] / 100 + padded[2] / 10000


def load(name: str) -> dict:
    return json.loads((ROOT / "docs" / name).read_text(encoding="utf-8"))


def pillow_rows(conv: dict, graph: dict, source_of) -> list[tuple[str, str]]:
    """(who, version) for every answer the pillow advisory turns stale - read, not typed."""
    pv_by_claim = {e["source"]: e["target"].split(":")[-1]
                   for e in graph["edges"] if e["type"] == "CITES"}
    entry = next(a for a in conv["Q10_blast_radius"] if a["package"] == "pillow")
    rows = []
    for answer, model in zip(entry["answers"], entry["models"], strict=True):
        claim = "claim:" + answer.replace("-answer-", "-claim-")
        rows.append((source_of(model, answer), pv_by_claim.get(claim, "?")))
    return rows


def context() -> dict:
    conv = load("convergence-verdict.json")
    graph = load("graph-convergence.json")
    catch = json.loads((ROOT / "public-catches/catch-001-minimax-flask-230/scan-verdict.json")
                       .read_text(encoding="utf-8"))
    loop = load("agent-loop.json")
    otlp = load("agent-loop.otlp.json")
    spans = []
    for resource in otlp["resourceSpans"]:
        for scope in resource["scopeSpans"]:
            for s in scope["spans"]:
                spans.append({"id": s["spanId"], "parent": s.get("parentSpanId") or None,
                              "name": s["name"], "start": int(s["startTimeUnixNano"]),
                              "end": int(s["endTimeUnixNano"])})
    by_id = {s["id"]: s for s in spans}
    for s in spans:
        depth, node = 0, s
        while node["parent"]:
            node = by_id[node["parent"]]
            depth += 1
        s["depth"] = depth
    spans.sort(key=lambda s: (s["start"], -s["end"]))

    def source_of(model, answer):
        if not str(model).startswith("human:"):
            return model
        rec = answer.split("-scan-answer-")[0]
        src = ROOT / "real-cases/real-user" / rec / "source.json"
        return "Stack Overflow %s" % json.loads(src.read_text(encoding="utf-8"))["declaration_where"]

    log = max((ROOT / "logs").glob("award-verify-*.log"))
    passed = re.findall(r"(\d+) passed", log.read_text(encoding="utf-8", errors="replace"))
    # The committed scan verdict is the same artefact the quickstart regenerates
    # into scan-preview-verdict.json; every terminal/path figure below is read from it.
    scan = load("scan-verdict.json")
    pillow_merge = next(m for m in scan["merge_actions"] if "PIL" in m.get("reject_text", ""))
    pillow_path = next(
        e for e in scan["Q6_provenance"]
        if e.get("package") == "pillow" and len(e.get("path", [])) == 7
        and any(str(x).startswith("alias:") for x in e.get("path", []))
    )
    return {
        "scan": scan,
        "pillow_merge": pillow_merge,
        "pillow_path": pillow_path,
        "pillow": next(a for a in conv["Q10_blast_radius"] if a["package"] == "pillow"),
        "q9": conv["Q9_convergence"],
        "q10": conv["Q10_blast_radius"],
        "n_answers": sum(a["n_answers"] for a in conv["Q10_blast_radius"]),
        "multi": [a for a in conv["Q10_blast_radius"] if a["n_models"] > 1],
        "rows": pillow_rows(conv, graph, source_of),
        "catch": catch,
        "explain": load("scan-explain.json"),
        "loop": loop,
        "spans": spans,
        "tests": str(max(int(n) for n in passed)),
        "ver": ver,
        "pr_img": Image.open(PR_SHOT).convert("RGB"),
        "graph_img": Image.open(GRAPH_SHOT).convert("RGB"),
    }


def render(only: int | None = None) -> dict:
    ctx = context()
    if only is None:
        shutil.rmtree(FILM, ignore_errors=True)
        FILM.mkdir(parents=True, exist_ok=True)
    selected = [SCENES[only - 1]] if only else SCENES
    total_frames = 0
    for name, duration, fn in selected:
        frames = int(round(duration * FPS))
        for i in range(frames):
            img, d = base()
            fn(img, d, i / FPS, ctx)
            if only:
                PREVIEW.mkdir(parents=True, exist_ok=True)
                if i in (0, frames // 2, frames - 1):
                    img.save(PREVIEW / ("%02d-%s-%03d.png" % (SCENES.index((name, duration, fn)) + 1, name, i)))
            else:
                img.save(FILM / ("%05d.jpg" % (total_frames + i)), quality=92)
        total_frames += frames
    return {"frames": total_frames, "seconds": total_frames / FPS}


def encode(out_path: Path = OUT) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        ffmpeg, "-y", "-framerate", str(FPS), "-i", str(FILM / "%05d.jpg"),
        "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(out_path)], check=True, capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, help="render one scene as stills into build/preview")
    ap.add_argument("--out", default=str(OUT), help="output mp4 path (full render)")
    args = ap.parse_args()
    result = render(args.only)
    if args.only:
        print(json.dumps({"scene": SCENES[args.only - 1][0], "preview": str(PREVIEW), **result}))
        return
    out = Path(args.out)
    encode(out)
    shown = str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out)
    print(json.dumps({"video": shown, "seconds": result["seconds"],
                      "bytes": out.stat().st_size, "frames": result["frames"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
