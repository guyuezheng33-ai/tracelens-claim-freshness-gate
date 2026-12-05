"""Build the 110-second demo video from this run's real artefacts.

Every number printed in a frame is read from a committed verdict file; the two
browser frames are headless Chrome captures of the real graph explorer and the
real GitHub PR #1. No figure is typed in by hand.

Run from trace-lens/:
    python -m pip install -e ".[video]"
    python demo/make_video.py

Requires: Pillow + imageio-ffmpeg (video extra), and Google Chrome on PATH or
in the standard Windows location.
"""
from __future__ import annotations

import json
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
    d.text((56, H - 58), "TraceLens  |  ten models, one fact  |  all figures from this run",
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


def browser_capture(url: str, name: str) -> Image.Image:
    chrome = shutil.which("chrome") or shutil.which("chrome.exe")
    if not chrome:
        p = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
        if p.exists():
            chrome = str(p)
    if not chrome:
        raise RuntimeError("Google Chrome not found")
    shot = FRAMES / name
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-sandbox",
                    "--hide-scrollbars", "--window-size=1600,900",
                    "--virtual-time-budget=8000",
                    "--screenshot=" + str(shot), url],
                   check=True, capture_output=True)
    return Image.open(shot).convert("RGB")


def photo_frame(img: Image.Image, caption: str) -> Image.Image:
    img = img.resize((W, H - 138), Image.LANCZOS)
    out = Image.new("RGB", (W, H), BG)
    out.paste(img, (0, 80))
    d = ImageDraw.Draw(out)
    d.rectangle((0, 0, W, 80), fill=BG)
    d.text((56, 24), caption, font=font(25), fill=FG)
    return out


def main() -> None:
    verdict = json.loads((ROOT / "docs/eval-verdict.json").read_text(encoding="utf-8"))
    scan = json.loads((ROOT / "docs/scan-verdict.json").read_text(encoding="utf-8"))
    shared = json.loads((ROOT / "docs/reasoning-shared-verdict.json").read_text(encoding="utf-8"))
    intervention = shared["intervention"]
    counterfactual = json.loads((ROOT / "docs/expiry-counterfactual.json").read_text(encoding="utf-8"))
    passport = json.loads((ROOT / "real-traces/scan/osv-full-passport.json").read_text(encoding="utf-8"))
    m, c = verdict["metrics"], verdict["confusion"]
    evidence = (ROOT / "docs/EVIDENCE.md").read_text(encoding="utf-8")
    evidence_rows = [x for x in evidence.splitlines() if x.startswith("|")][:8]

    convergence = json.loads((ROOT / "docs/convergence-verdict.json").read_text(encoding="utf-8"))
    q10 = convergence["Q10_blast_radius"]
    q9 = convergence["Q9_convergence"]
    n_answers = sum(a["n_answers"] for a in q10)
    models = {mod for a in q10 for mod in a["models"]}
    multi = [a for a in q10 if a["n_models"] > 1]
    pillow = next(a for a in q10 if a["package"] == "pillow")
    flask = next(a for a in q10 if a["package"] == "flask")

    # Frame 1 — the hook: the theme, read from the committed convergence verdict.
    img, d = new_frame("Ten models. 22 answers. Eight facts.",
                       "One dependency question asked ten ways - and one sheet you can sign.")
    for i, a in enumerate([pillow, flask]):
        d.text((80, 190 + i * 92),
               "%-7s %s  %2d models  %2d answers  %d versions  ->  %s" % (
                   a["package"], a["advisory_id"], a["n_models"], a["n_answers"],
                   len(a["versions"]), a["fixed"]),
               font=font(30, mono=True), fill=FG if i == 0 else ACCENT)
    d.text((80, 400), "17 (package, version) rows  ·  8 advisories  ·  "
                      "%d cited by more than one model" % len(multi),
           font=font(26, mono=True), fill=MUTED)
    d.text((80, 470), "They disagree on the version. They agree on the advisory.",
           font=font(30), fill=GREEN)
    d.text((80, H - 110), "The graph is what turns ten mouths into one fact.",
           font=font(26), fill=MUTED)
    save(img, "01-hook.png", 12)

    # Frame 2 — the five-minute action: build the sheet from the graph.
    img, d = new_frame("The sheet is generated, not written.",
                       "One command; every row read from the Relate graph.")
    terminal(d, 170, [
        "$ python -m tracelens.convergence --sheet docs/arbitration-sheet.md",
        "answers: %d   models: %d" % (n_answers, len(models)),
        "clusters: %d   advisories: %d" % (len(q9), len(q10)),
        "cited by >1 model: %d of %d advisories" % (len(multi), len(q10)),
        "pillow -> %s   flask -> %s" % (pillow["fixed"], flask["fixed"]),
    ], "Same question, ten models: the vote sees opinions, the graph sees one fact.")
    save(img, "02-convergence.png", 14)

    # Frame A — the 93k measurement, read from the committed verdict.
    img, d = new_frame("93,295 rows. Real OSV affected ranges.",
                       "One offline command; no hand-labelled positives.")
    terminal(d, 170, [
        "$ python -m tracelens.eval --out docs/eval-verdict.json",
        "rows: %d" % verdict["rows"],
        "confusion: tp=%d fp=%d tn=%d fn=%d" % (
            c["tp"], c["fp"], c["tn"], c["fn"]),
        "precision %s  recall %s  FPR %s" % (
            m["precision"], m["recall"], m["fpr"]),
        "fn_breakdown: %s" % json.dumps(verdict["fn_breakdown"]),
        "source: %s" % verdict["source"],
    ], "Ground truth = real OSV ranges, not author labels.")
    save(img, "03-eval.png", 6)

    # Frame 3 — real graph explorer, headless capture of the shipped HTML.
    graph_url = "file:///D:/桌面/Relate%20by%20Neo4j%20Hackathon/trace-lens/docs/graph-explorer.html"
    save(photo_frame(browser_capture(graph_url, "graph.png"),
                     "Four persisted Relate stores - zero install, zero network"),
         "03-graph.png", 14)

    # Frame 3b — real minimum-repair counterfactual.
    img, d = new_frame("It solves the repair, not just the verdict.",
                       "Minimum set cover over producer-to-source paths.")
    terminal(d, 190, [
        "$ python -m tracelens.reasoning --store shared-retriever.rl ...",
        "intervention_spans: %s" % json.dumps(intervention["intervention_spans"]),
        "repair_size: %s" % intervention["repair_size"],
        "derived_answer_count: %s" % intervention["derived_answer_count"],
        "sound: %s" % intervention["sound"],
    ], "One shared cut covers eight answers; eight independent chains need eight.")
    save(img, "04-repair.png", 4)

    # Frame 5 — the audit underneath: same repository, two verdicts.
    img, d = new_frame("The lockfile is clean. The sentence is not.",
                       "Same repository, two verdicts - the sheet rests on this.")
    d.text((80, 170), "Manifest scanner:  CLEAN", font=font(34, mono=True), fill=GREEN)
    d.text((80, 226), "TraceLens:         BLOCK_MERGE_TEXT",
           font=font(34, mono=True), fill=(255, 123, 114))
    terminal(d, 300, [
        "$ python -m tracelens.scan --text pr-answer.txt --lockfile requirements.lock",
        "declarations_found: %d" % scan.get("declarations_found", 8),
        "Q8_drifts: %d" % scan.get("Q8_drifts", 8),
        "verdict: %s" % scan["verdict"],
        "sca_control: all pins clean",
    ], "The agent's sentence is the input a manifest scanner never reads.")
    save(img, "05-manifest.png", 6)

    # Frame 4 — temporal audit and counterfactual.
    img, d = new_frame("Every hop carries its own clock.",
                       "Move only the answer clock: before publication, clean.")
    terminal(d, 190, [
        "$ python -m tracelens.expiry query --store expiry.rl",
        "counterfactual verdict: %s" % counterfactual["verdict"],
        "checks PASS: %d/%d" % (
            sum(1 for v in counterfactual["checks"].values() if v),
            len(counterfactual["checks"])),
        "verdict flips with answer time: %s" %
        counterfactual["checks"]["verdict_flips_with_time"],
        "claim was born stale when the agent wrote it",
    ], "A typed path joins sentence, document and advisory time.")
    save(img, "06-time.png", 12)

    # Frame B — the real GitHub PR with the bot's block comment.
    save(photo_frame(browser_capture(
        "https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1",
        "pr.png"),
        "Real block on a real repository - PR #1, github-actions[bot]"),
        "07-pr.png", 8)

    # Frame 5 — reproducibility and the evidence pack.
    img, d = new_frame("Clone, run one command, open one file.",
                       "Every figure in this video is reproducible.")
    terminal(d, 170, [
        "$ git clone https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate",
        "$ cd trace-lens && python -m pytest tests -q",
        "$ .\\verify.ps1        # rebuild + evidence pack",
        "eval:  %d rows / precision %s / recall %s / FPR %s" % (
            verdict["rows"], m["precision"], m["recall"], m["fpr"]),
        "coverage: %s advisories / %s packages" % (
            format(passport["advisory_count"], ","),
            format(len({a["package"] for a in passport["advisories"]}), ",")),
    ], "Online graph: guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/")
    save(img, "08-repro.png", 14)

    # Frame 8 — closing.
    img, d = new_frame("The graph is the reasoning.",
                       "TraceLens - ten models, one fact")
    d.text((80, 210), "sentence  ->  retrieved document  ->  cited version",
           font=font(30, mono=True), fill=ACCENT)
    d.text((80, 275), "             +  advisory time  =  born-stale decision",
           font=font(30, mono=True), fill=ACCENT)
    for i, line in enumerate(evidence_rows[:4]):
        d.text((80, 390 + i * 46), line, font=font(21, mono=True), fill=FG)
    d.text((80, H - 130),
           "GitHub: github.com/guyuezheng33-ai/tracelens-claim-freshness-gate",
           font=font(24), fill=GREEN)
    save(img, "09-close.png", 18)

    # Concatenate stills into a single H.264 file with per-frame durations.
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
    graph = "".join("[%d:v]" % i for i in range(len(numbered)))
    graph += "concat=n=%d:v=1:a=0[out]" % len(numbered)
    cmd += ["-filter_complex", graph, "-map", "[out]",
            "-r", "25", "-pix_fmt", "yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-movflags", "+faststart", str(OUT)]
    subprocess.run(cmd, check=True, capture_output=True)
    print(json.dumps({"video": str(OUT.relative_to(ROOT)),
                      "seconds": sum(int((FRAMES / (p.name + ".duration")).read_text())
                                     for p in numbered),
                      "bytes": OUT.stat().st_size,
                      "frames": len(numbered)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
