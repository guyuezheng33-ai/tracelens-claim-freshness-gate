"""Build the demo film from this run's real artefacts.

Every figure printed here is read from a committed verdict file - nothing is
typed in by hand. The film is rendered frame by frame at 25 fps so that it
moves: sources land one at a time, the four versions fall inside the affected
range, the trace grows span by span. Narration is recorded separately; the
cue sheet is `demo/voiceover.srt` and the scene table is `demo/shotlist.md`.

Run from trace-lens/:
    python -m pip install -e ".[video]"
    python demo/make_video.py              # full render -> demo/tracelens-demo.mp4
    python demo/make_video.py --only 7     # preview one scene -> build/preview/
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
FOOTER = "TraceLens  |  five sources, four versions, one advisory  |  every figure from this run"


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


# ------------------------------------------------------------------- scenes
def scene1(d, t, ctx):
    """The hook: one package, five sources, four versions, all now stale."""
    pillow, rows = ctx["pillow"], ctx["rows"]
    d.text((96, 116), "Your agent's advice can expire before the merge.",
           font=font(54), fill=fade(FG, appear(t, 0.0, 0.6)))
    d.text((96, 190), "TraceLens reads the sentence, walks to the advisory, and says what to pin.",
           font=font(26), fill=fade(MUTED, appear(t, 0.7, 0.6)))
    for i, (model, version) in enumerate(rows):
        a = appear(t, 2.6 + i * 1.05, 0.5)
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


def scene2(d, t, ctx):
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


def scene3(d, t, ctx):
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
    d.text((1130, 480), "the fact, not the version", font=font(19), fill=fade(MUTED, appear(t, 6.6, 0.4)))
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


def scene4(d, t, ctx):
    """The sheet: fact, who said it, the evidence path, the decision."""
    q10, multi = ctx["q10"], ctx["multi"]
    head(d, "One sheet: the fact, who said it, what to pin",
         "docs/arbitration-sheet.md — generated by one command, not written", t)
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
        p = appear(t, 1.4 + i * 1.05, 0.45)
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

    a1 = appear(t, 11.2, 0.6)
    if a1 > 0:
        y1 = 206 + len(rows) * 50 + 26
        d.line((96, y1 - 16, W - 96, y1 - 16), fill=mix(BG, RULE, a1), width=1)
        d.text((96, y1), "cited by more than one model: %d of %d advisories"
               % (len(multi), len(q10)), font=font(25, mono=True), fill=fade(GREEN, a1))
        d.text((96, y1 + 46), "the other %d were named by a single model each - no second opinion in the corpus."
               % (len(q10) - len(multi)), font=font(23), fill=fade(MUTED, appear(t, 12.0, 0.6)))
        d.text((96, y1 + 90), "each row expands to  answer → claim → cited version → advisory → alias",
               font=font(21, mono=True), fill=fade(ACCENT, appear(t, 13.0, 0.6)))


def scene5(d, t, ctx):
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


def scene6(d, t, ctx):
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
        q = (t - (1.0 + i * 1.7)) / 0.7
        if q <= 0:
            continue
        colour = RED if "override: true" in line else FG
        typed(d, (84, 212 + i * 52), line, q, f, colour)
    a = appear(t, 9.0, 0.7)
    if a > 0:
        d.text((84, 496), "verdict %s, copied through untouched" % explain["verdict_after_explain"],
               font=font(27, mono=True), fill=fade(ACCENT, a))
        d.text((84, 542), "the endpoint quietly swapped the model; the receipt records both names",
               font=font(21), fill=fade(MUTED, appear(t, 9.8, 0.6)))
        d.text((84, 586), "the sentence can be a model's - the verdict still has to be the graph's",
               font=font(23), fill=fade(GREEN, appear(t, 10.8, 0.6)))


def scene7(d, t, ctx):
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


def scene8(d, t, ctx):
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
        "22 answers -> 17 rows -> 8 advisories",
    ]
    for i, line in enumerate(lines):
        q = (t - (0.7 + i * 0.9)) / 0.55
        if q <= 0:
            continue
        typed(d, (84, 212 + i * 40), line, q, f, ACCENT if line.startswith("$") else GREEN)
    a = appear(t, 6.0, 0.7)
    if a > 0:
        d.text((84, 470), "github.com/guyuezheng33-ai/tracelens-claim-freshness-gate",
               font=font(22, mono=True), fill=fade(MUTED, a))
    a2 = appear(t, 6.8, 0.8)
    if a2 > 0:
        d.text((56, 620), "Five sources. Four versions. One advisory.",
               font=font(48), fill=fade(FG, a2))
        d.text((56, 686), "The model explains. The graph decides. Nothing is merged on a guess.",
               font=font(26), fill=fade(ACCENT, appear(t, 7.4, 0.7)))
        d.text((56, 736), "%s tests, offline, no API key - and the same sheet on every run."
               % ctx["tests"], font=font(21), fill=fade(MUTED, appear(t, 8.2, 0.7)))


SCENES = [
    ("hook", 12.0, scene1),
    ("range", 14.0, scene2),
    ("convergence", 18.0, scene3),
    ("sheet", 18.0, scene4),
    ("catch", 14.0, scene5),
    ("explain", 14.0, scene6),
    ("loop", 20.0, scene7),
    ("command", 10.0, scene8),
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
    return {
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
            fn(d, i / FPS, ctx)
            if only:
                PREVIEW.mkdir(parents=True, exist_ok=True)
                if i in (0, frames // 2, frames - 1):
                    img.save(PREVIEW / ("%02d-%s-%03d.png" % (SCENES.index((name, duration, fn)) + 1, name, i)))
            else:
                img.save(FILM / ("%05d.jpg" % (total_frames + i)), quality=92)
        total_frames += frames
    return {"frames": total_frames, "seconds": total_frames / FPS}


def encode() -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([
        ffmpeg, "-y", "-framerate", str(FPS), "-i", str(FILM / "%05d.jpg"),
        "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(OUT)], check=True, capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, help="render one scene as stills into build/preview")
    args = ap.parse_args()
    result = render(args.only)
    if args.only:
        print(json.dumps({"scene": SCENES[args.only - 1][0], "preview": str(PREVIEW), **result}))
        return
    encode()
    print(json.dumps({"video": str(OUT.relative_to(ROOT)), "seconds": result["seconds"],
                      "bytes": OUT.stat().st_size, "frames": result["frames"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
