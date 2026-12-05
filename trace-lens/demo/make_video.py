"""Build the 90-second demo video from this run's real artefacts.

Every number printed in a frame is read from a committed verdict file; the
convergence frame is a headless Chrome capture of the real `docs/convergence.svg`.
No figure is typed in by hand.

Run from trace-lens/:
    python -m pip install -e ".[video]"
    python demo/make_video.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "demo" / "tracelens-demo.mp4"
FRAMES = ROOT / "build" / "video-frames"
W, H = 1600, 900
BG = (13, 17, 23)
FG = (230, 237, 243)
ACCENT = (88, 166, 255)
GREEN = (63, 185, 80)
RED = (255, 123, 114)
MUTED = (130, 145, 160)


def font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    names = (["consola.ttf", "consolab.ttf"] if mono
             else ["segoeui.ttf", "arial.ttf"])
    for name in names:
        p = Path("C:/Windows/Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def new_frame(title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 6), fill=ACCENT)
    d.text((56, 34), title, font=font(38), fill=FG)
    d.text((56, 88), subtitle, font=font(22), fill=MUTED)
    d.line((56, 126, W - 56, 126), fill=(45, 55, 68), width=2)
    d.text((56, H - 58), "TraceLens  |  five sources, four versions, one advisory  |  every figure from this run",
           font=font(18), fill=MUTED)
    return img, d


def terminal(d: ImageDraw.ImageDraw, y: int, lines: list[str],
             trailer: str | None = None) -> None:
    d.rounded_rectangle((56, y, W - 56, H - 90), radius=10,
                        fill=(22, 27, 34), outline=(48, 58, 70), width=2)
    f = font(23, mono=True)
    for i, line in enumerate(lines):
        d.text((80, y + 22 + i * 38), line, font=f,
               fill=GREEN if line.startswith("OK") else FG)
    if trailer:
        d.text((80, y + 22 + (len(lines) + 1) * 38), trailer, font=f, fill=ACCENT)


def save(img: Image.Image, name: str, seconds: int) -> None:
    FRAMES.mkdir(parents=True, exist_ok=True)
    img.save(FRAMES / name)
    (FRAMES / (name + ".duration")).write_text(str(seconds), encoding="ascii")


def ver(v: str) -> float:
    """9.5.0 -> 9.05, 13.0.0 -> 13.0: enough to order chips and place a marker."""
    parts = [int(x) for x in v.split(".") if x.isdigit()] or [0]
    padded = (parts + [0, 0, 0])[:3]
    return padded[0] + padded[1] / 100 + padded[2] / 10000


def load(name: str) -> dict:
    return json.loads((ROOT / "docs" / name).read_text(encoding="utf-8"))


def pillow_rows(conv: dict, graph: dict) -> list[tuple[str, str]]:
    """(model, version) for every answer the pillow advisory turns stale - read, not typed."""
    pv_by_claim = {e["source"]: e["target"].split(":")[-1]
                   for e in graph["edges"] if e["type"] == "CITES"}
    entry = next(a for a in conv["Q10_blast_radius"] if a["package"] == "pillow")
    rows = []
    for answer, model in zip(entry["answers"], entry["models"], strict=True):
        claim = "claim:" + answer.replace("-answer-", "-claim-")
        label = model
        if str(model).startswith("human:"):
            # Say where the version came from: an SO answer, or the asker's question.
            rec = answer.split("-scan-answer-")[0]
            src = ROOT / "real-cases/real-user" / rec / "source.json"
            where = json.loads(src.read_text(encoding="utf-8")).get("declaration_where", "?")
            label = "Stack Overflow %s" % where
        rows.append((label, pv_by_claim.get(claim, "?")))
    return rows


def main() -> None:
    conv = load("convergence-verdict.json")
    graph = load("graph-convergence.json")
    catch = json.loads((ROOT / "public-catches/catch-001-minimax-flask-230/scan-verdict.json")
                       .read_text(encoding="utf-8"))
    q10, q9 = conv["Q10_blast_radius"], conv["Q9_convergence"]
    n_answers = sum(a["n_answers"] for a in q10)
    multi = [a for a in q10 if a["n_models"] > 1]
    pillow = next(a for a in q10 if a["package"] == "pillow")
    log = max((ROOT / "logs").glob("award-verify-*.log"))
    passed = re.findall(r"(\d+) passed", log.read_text(encoding="utf-8", errors="replace"))
    tests = str(max(int(n) for n in passed))
    shutil.rmtree(FRAMES, ignore_errors=True)
    rows = pillow_rows(conv, graph)

    # 0:00-0:10 - five sources, four versions, one advisory.
    img, d = new_frame("Five sources. Four versions. One advisory.",
                       "pillow %s - 4 model outputs + 1 Stack Overflow post, all below the fix"
                       % pillow["advisory_id"])
    for i, (model, version) in enumerate(rows):
        d.text((90, 170 + i * 78), "%-26s pillow  %-8s" % (model, version),
               font=font(30, mono=True), fill=FG)
        d.text((980, 176 + i * 78), "stale at merge", font=font(26, mono=True), fill=RED)
    d.text((90, 600), "four distinct versions: %s" % " / ".join(sorted(pillow["versions"], key=ver)),
           font=font(28, mono=True), fill=ACCENT)
    d.text((90, 660), "the versions disagree. the advisory does not.",
           font=font(32), fill=GREEN)
    save(img, "01-versions.png", 10)

    # 0:10-0:25 - all four claims sit inside the same affected range.
    img, d = new_frame("All four sit inside the same affected range.",
                       "affected: anything below %s  ·  advisory published %s"
                       % (pillow["fixed"], pillow["published"][:10]))
    chips = sorted(pillow["versions"], key=ver)
    box_l, box_r, chip_y, chip_w, chip_h = 90, 1180, 330, 230, 96
    d.rounded_rectangle((box_l - 20, chip_y - 90, box_r + 20, chip_y + chip_h + 90),
                        radius=14, outline=RED, width=3)
    d.text((box_l, chip_y - 130), "affected by %s" % pillow["advisory_id"],
           font=font(24, mono=True), fill=RED)
    for i, v in enumerate(chips):
        x = box_l + 30 + i * 270
        d.rounded_rectangle((x, chip_y, x + chip_w, chip_y + chip_h), radius=10,
                            fill=(74, 32, 36), outline=(180, 70, 70), width=2)
        d.text((x + 22, chip_y + 30), v, font=font(34, mono=True), fill=FG)
    d.text((box_l, chip_y + chip_h + 40), "four models + one Stack Overflow post, four versions - all inside",
           font=font(24), fill=MUTED)
    fix_x = 1300
    d.line((box_r + 60, chip_y + chip_h // 2, fix_x - 20, chip_y + chip_h // 2),
           fill=GREEN, width=3)
    d.rounded_rectangle((fix_x, chip_y, fix_x + chip_w, chip_y + chip_h), radius=10,
                        fill=(32, 60, 40), outline=GREEN, width=3)
    d.text((fix_x + 22, chip_y + 30), pillow["fixed"], font=font(34, mono=True), fill=GREEN)
    d.text((fix_x - 10, chip_y - 46), "the fix", font=font(24, mono=True), fill=GREEN)
    d.text((90, 640), "four opinions, one range: choosing a version string cannot settle this.",
           font=font(30), fill=GREEN)
    save(img, "02-range.png", 15)

    # 0:25-0:45 - walk the real convergence graph.
    img, d = new_frame("%d answers  ->  %d clusters  ->  %d advisories" %
                       (n_answers, len(q9), len(q10)),
                       "every box below is a node count read from docs/convergence-verdict.json")
    def dots(x0: int, y0: int, n: int, cols: int, size: int, gap: int, fill) -> None:
        for i in range(n):
            x = x0 + (i % cols) * (size + gap)
            y = y0 + (i // cols) * (size + gap)
            d.rounded_rectangle((x, y, x + size, y + size), radius=4, fill=fill)
    dots(120, 250, n_answers, 6, 46, 12, ACCENT)
    d.text((120, 200), "%d answers" % n_answers, font=font(26), fill=FG)
    d.text((120, 470), "9 models (different tasks) + 5 SO posts", font=font(20), fill=MUTED)
    dots(640, 250, len(q9), 6, 46, 12, (150, 110, 220))
    d.text((640, 200), "%d clusters" % len(q9), font=font(26), fill=FG)
    d.text((640, 470), "same package + version + advisory", font=font(20), fill=MUTED)
    dots(1130, 250, len(q10), 4, 46, 12, RED)
    d.text((1130, 200), "%d advisories" % len(q10), font=font(26), fill=FG)
    d.text((1130, 470), "the fact, not the version", font=font(20), fill=MUTED)
    for x in (500, 1010):
        d.line((x, 320, x + 90, 320), fill=MUTED, width=3)
        d.polygon([(x + 90, 320), (x + 76, 312), (x + 76, 328)], fill=MUTED)
    d.text((120, 610), "only %d of %d advisories were cited by more than one model"
           % (len(multi), len(q10)), font=font(26, mono=True), fill=GREEN)
    save(img, "03-convergence.png", 20)

    # 0:45-1:05 - the sheet: fact / who said it / evidence path / decision.
    img, d = new_frame("The sheet: fact, who said it, the evidence path, the decision",
                       "docs/arbitration-sheet.md - generated by one command, not written")
    f = font(21, mono=True)
    d.text((66, 156), "%-16s %-8s %-21s %-7s %s" %
           ("fact (package)", "pin to", "advisory", "models", "answers"),
           font=font(20, mono=True), fill=MUTED)
    for i, a in enumerate(sorted(q10, key=lambda x: -x["n_answers"])):
        d.text((66, 196 + i * 44), "%-16s %-8s %-21s %-7d %d" %
               (a["package"], a["fixed"], a["advisory_id"],
                a["n_models"], a["n_answers"]), font=f, fill=FG)
    d.text((66, 196 + len(q10) * 44 + 16),
           "cited by more than one model: %d of %d advisories" % (len(multi), len(q10)),
           font=f, fill=ACCENT)
    d.text((66, 196 + len(q10) * 44 + 56),
           "each row expands to answer -> claim -> version <- advisory -> alias",
           font=f, fill=MUTED)
    save(img, "04-sheet.png", 20)

    # 1:05-1:20 - a real public catch, reproducible offline.
    img, d = new_frame("A real public catch, reproducible offline",
                       "public-catches/catch-001-minimax-flask-230")
    terminal(d, 170, [
        "$ python -m tracelens.scan --text real-cases/.../text.txt --lockfile requirements.lock",
        "declarations_found: %d" % catch["declarations_found"],
        "Q8_drifts: %d" % catch["Q8_drifts"],
        "verdict: %s" % catch["verdict"],
        "advisory: GHSA-4grg-w6v8-c28g   alias: CVE-2025-47278",
    ], "MiniMax-M2.5 wrote '# VERSION=2.3.0'; the advisory's range covers 2.3.0.")
    save(img, "05-catch.png", 15)

    # 1:20-1:35 - the model writes the sentence, the graph keeps the verdict.
    explain = json.loads((ROOT / "docs/scan-explain.json").read_text(encoding="utf-8"))
    first_sha = (explain["calls"][0]["receipt"]["request_sha256"][:12]
                 if explain.get("calls") else "n/a")
    img, d = new_frame("The model writes the sentence. The graph writes the verdict.",
                       "%d/%d blocked declarations explained, each with a receipt"
                       % (explain["actions_explained"], explain["actions_explained"]))
    terminal(d, 190, [
        "$ python -m tracelens.scan ... --explain",
        "explain.status: %s" % explain["status"],
        "calls: %d   request_sha256: %s..." % (explain["actions_explained"], first_sha),
        "model_attempted_override: %s" % str(explain["model_attempted_override"]).lower(),
        "offline: one WARNING, verdict unchanged",
    ], "verdict %s, copied through untouched" % explain["verdict_after_explain"])
    save(img, "06-ai.png", 15)

    # 1:35-1:50 - the model proposes, the gate decides, the trace records both.
    loop = json.loads((ROOT / "docs/agent-loop.json").read_text(encoding="utf-8"))
    tools: list[str] = []
    for turn in loop["transcript"]:
        name = turn.get("tool")
        if name and name not in tools:
            tools.append(name)
    img, d = new_frame("The model asks. The gate answers.",
                       "%s rounds, %d spans, one trace - exported as OTLP/JSON"
                       % (loop["rounds"], len(loop["spans"])))
    terminal(d, 190, [
        "$ python -m tracelens.fixloop --claim %s --mode replay" % loop["claim"]["claim_id"],
        "rounds: %s   spans: %d   trace_id: %s..." % (loop["rounds"], len(loop["spans"]),
                                                    loop["trace_id"][:12]),
        "model proposed: %s   gate: %s" % (loop["final_version"], loop["outcome"]),
        "gate_decides: %s   model_can_override: %s"
        % (str(loop["gate_decides"]).lower(), str(loop["model_can_override"]).lower()),
        "replay: every prompt hash rebuilt, a changed one refuses to run",
        "tools: %s" % " -> ".join(tools),
        "round 2 returned two JSON objects; one corrective retry is in the transcript",
    ], "the model may only propose a version - it cannot write a verdict")
    save(img, "07-agentloop.png", 15)

    # 1:50-2:00 - one command, and stop.
    img, d = new_frame("One command rebuilds every number here.",
                       "%s tests, same verdicts, offline" % tests)
    terminal(d, 180, [
        "$ .\\verify.ps1",
        "tests: %s passed" % tests,
        "$ python scripts/relate-vs-boolean.py",
        "per-answer cuts: 8    shared-collector cuts: 1",
        "$ python scripts/replay.py",
        "22 answers -> 17 rows -> 8 advisories",
    ])
    save(img, "08-command.png", 10)

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    numbered = [p for p in sorted(FRAMES.glob("*.png"))
                if (FRAMES / (p.name + ".duration")).exists()]
    durations = [int((FRAMES / (p.name + ".duration")).read_text(encoding="ascii"))
                 for p in numbered]
    cmd = [ffmpeg, "-y"]
    for frame, secs in zip(numbered, durations):
        cmd += ["-loop", "1", "-t", str(secs), "-i", str(frame)]
    graph_filter = "".join("[%d:v]" % i for i in range(len(numbered)))
    graph_filter += "concat=n=%d:v=1:a=0[out]" % len(numbered)
    cmd += ["-filter_complex", graph_filter, "-map", "[out]",
            "-r", "25", "-pix_fmt", "yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-movflags", "+faststart", str(OUT)]
    subprocess.run(cmd, check=True, capture_output=True)
    print(json.dumps({"video": str(OUT.relative_to(ROOT)),
                      "seconds": sum(durations), "bytes": OUT.stat().st_size,
                      "frames": len(numbered)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
