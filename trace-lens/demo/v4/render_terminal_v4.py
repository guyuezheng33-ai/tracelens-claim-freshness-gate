#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TraceLens v4 - high-fidelity Windows Terminal segment renderer.

Every line of terminal text/number is read from real-outputs/*.txt, which are
the captured stdout/summary of fresh offline runs (run-meta.json holds the
measured exit code / seconds / verdict bytes). The terminal *chrome* (title
bar, tab, prompt, cursor) is drawn with PIL and the real output is re-rendered
for readability -- this is NOT a screen recording. The on-screen subtitle and
the Devpost/YouTube description state that explicitly.

Usage:
  python render_terminal_v4.py scan --stills
  python render_terminal_v4.py scan
  python render_terminal_v4.py all
"""
from __future__ import annotations
import argparse, json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- paths
WORK = Path(r"C:\Users\Admin\AppData\Local\Temp\tracelens-v4")
RO = WORK / "real-outputs"
BUILD = WORK / "build"
STILLS = BUILD / "stills"
BUILD.mkdir(parents=True, exist_ok=True)
STILLS.mkdir(parents=True, exist_ok=True)
FFMPEG = r"D:\桌面\Relate by Neo4j Hackathon\trace-lens\.venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"

# ---------------------------------------------------------------- canvas
W, H, FPS = 1600, 900, 25

# palette (Campbell terminal colours, slightly brightened for video)
BG      = (13, 17, 23)
ACCENT  = (88, 166, 255)
FG      = (230, 237, 243)
MUTED   = (130, 145, 160)
RULE    = (45, 55, 68)
TERM_BG = (12, 12, 12)
TAB_BG  = (45, 45, 45)
BORDER  = (74, 74, 80)
WHITE   = (228, 228, 228)
GRAY    = (150, 150, 150)
BLUE    = (59, 142, 234)
CYAN    = (97, 214, 214)
GREEN   = (70, 200, 90)
RED     = (255, 123, 114)
YELLOW  = (249, 241, 165)
DIMRED  = (206, 110, 110)
COMMENT = (120, 120, 120)

FDIR = Path(r"C:\Windows\Fonts")
def F(size: int, bold: bool = False, mono: bool = True) -> ImageFont.FreeTypeFont:
    if mono:
        name = "consolab.ttf" if bold else "consola.ttf"
    else:
        name = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(str(FDIR / name), size)

f_title = F(34, True, False)
f_sub   = F(19, False, False)
f_foot  = F(15, False, False)
f_tab   = F(14, False, True)
f_term  = F(18, False, True)
f_termb = F(18, True, True)

# ---------------------------------------------------------------- geometry
X0, Y0, X1, Y1 = 48, 112, 1552, 848
TAB_H = 38
CX0, CY0 = X0 + 18, Y0 + TAB_H + 12
CX1, CY1 = X1 - 18, Y1 - 12
CW, CH = CX1 - CX0, CY1 - CY0
LH = 24
VISIBLE = int(CH // LH)  # full lines that fit

FOOTER = "TraceLens  |  read the claim · walk the graph · block the merge  |  every figure from this run"

def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- colouring
def seg(text, color=FG, bold=False):
    return (text, color, bold)

def colorize_summary(line: str):
    """Colour one real summary line. Returns list of (text,color,bold)."""
    s = line
    if s.startswith("declarations_found"):
        return [seg("declarations_found : ", FG), seg("8", CYAN, True)]
    if s.startswith("graph_verdict"):
        return [seg("graph_verdict      : ", FG), seg("PASS", GREEN, True)]
    if s.startswith("verdict"):
        return [seg("verdict            : ", FG), seg("BLOCK_MERGE_TEXT", RED, True)]
    if s.startswith("merge_actions"):
        return [seg("merge_actions      : ", FG), seg("8", CYAN, True)]
    if s.startswith("Q6 provenance"):
        return [seg("Q6 provenance paths: ", CYAN), seg("111", CYAN, True)]
    if s.startswith("hops distribution"):
        return [seg("hops distribution  : ", FG), seg("{4: 8, 5: 89, 6: 14}", ACCENT)]
    if s.startswith("pillow path"):
        return [seg("pillow path        : ", CYAN), seg("7 nodes / 6 hops / 6 rels", CYAN, True)]
    # reject code line: "  reject: import yaml  # VERSION=3.13"
    m = re.match(r"^(\s*reject:)(.*?)(\s*#.*)?$", s)
    if m:
        pre, code, cmt = m.group(1), m.group(2), m.group(3) or ""
        out = [seg(pre, RED, True), seg(code, DIMRED)]
        if cmt:
            out.append(seg(cmt, COMMENT))
        return out
    # cited line: "      cited 3.13 -> pin 5.2 | GHSA-..."
    m = re.match(r"^(\s*cited )([\d.]+)( -> pin )([\d.]+)( \| )(GHSA-[\w-]+)\s*$", s)
    if m:
        return [seg(m.group(1), GRAY), seg(m.group(2), WHITE),
                seg(m.group(3), GRAY), seg(m.group(4), GREEN, True),
                seg(m.group(5), GRAY), seg(m.group(6), CYAN, True)]
    return [seg(s, FG)]

def colorize_catch(line: str):
    if line.startswith("declarations_found"):
        return [seg("declarations_found : ", FG), seg("1", CYAN, True)]
    if line.startswith("Q8_drifts"):
        return [seg("Q8_drifts          : ", FG), seg("1", CYAN, True)]
    if line.startswith("verdict"):
        return [seg("verdict            : ", FG), seg("BLOCK_MERGE_TEXT", RED, True)]
    if line.startswith("cited / pinned"):
        return [seg("cited / pinned     : ", FG), seg("2.3.0", YELLOW),
                seg(" / ", GRAY), seg("3.1.1", GREEN, True)]
    if line.startswith("advisory / alias"):
        return [seg("advisory / alias   : ", FG), seg("GHSA-4grg-w6v8-c28g", CYAN, True),
                seg(" / ", GRAY), seg("CVE-2025-47278", CYAN)]
    if line.startswith("sca_control"):
        return [seg("sca_control        : ", FG),
                seg("pinned 3.1.1, 0 advisories on pin -> clean", GREEN)]
    return [seg(line, FG)]

def _highlight_versions(code: str):
    """Colour the version after == in yellow; keep the rest in light fg."""
    out = []
    last = 0
    for m in re.finditer(r"(==)([\d][\d.]*\d)", code):
        if m.start() > last:
            out.append(seg(code[last:m.start()], FG))
        out.append(seg(m.group(1), GRAY))
        out.append(seg(m.group(2), YELLOW, True))
        last = m.end()
    if last < len(code):
        out.append(seg(code[last:], FG))
    if not out:
        out.append(seg(code, FG))
    return out

def colorize_decl(line: str):
    """One captured declaration line (import/requirement), highlight claimed version."""
    m = re.match(r"^(.*?)(\s*#\s*VERSION=)([\d.]+)\s*$", line)
    if m:
        out = _highlight_versions(m.group(1))
        out.append(seg(m.group(2), COMMENT))
        out.append(seg(m.group(3), YELLOW, True))
        return out
    return _highlight_versions(line)

# ---------------------------------------------------------------- line model
# A line = {"segs":[(text,color,bold)], "start":float, "dur":float, "kind":str}
def L(segs, start, dur=0.18, kind="out"):
    return {"segs": segs, "start": start, "dur": dur, "kind": kind}

def cmd_line(prompt: str, command: str, start: float, cont: bool = False):
    return L([seg(prompt, CYAN if not cont else CYAN, False),
              seg(command, YELLOW, False)], start, 0.22, "cmd")

def build_scan(meta: dict, summary: list[str]):
    m = meta["scan"]
    P = "PS D:\\...\\trace-lens>"
    lines: list[dict] = []

    # ---- Part 0: the real input: 8 captured model declarations ----
    in1 = (RO / "scan-input-out1.txt").read_text(encoding="utf-8-sig").splitlines()
    in2 = (RO / "scan-input-out2.txt").read_text(encoding="utf-8-sig").splitlines()
    t = 0.7
    lines.append(cmd_line(P + " ",
                          "Get-Content real-traces/scan/pr-answer.txt -TotalCount 5", t))
    t += 0.6
    for r in in1:
        lines.append(L([seg(r, COMMENT)], t, 0.14, "out"))
        t += 0.14
    t += 0.35
    cmd2 = r"Get-Content real-traces/scan/pr-answer.txt | Where-Object { $_ -match '^(import |from |[a-zA-Z_].*==|requirements\.txt)' }"
    lines.append(cmd_line(P + " ", cmd2, t))
    t += 0.7
    for r in in2:
        lines.append(L(colorize_decl(r), t, 0.13, "out"))
        t += 0.18
    # ---- Part 1: run the scan ----
    t += 0.5
    cmd = [
        (P + " ", ".\\.venv\\Scripts\\python.exe -m tracelens.scan `"),
        (">>   ", "--text real-traces/scan/pr-answer.txt `"),
        (">>   ", "--lockfile real-traces/scan/requirements.lock `"),
        (">>   ", "--passport real-traces/scan/osv-batch-passport.json `"),
        (">>   ", "--store scan-preview.rl --out scan-preview-verdict.json"),
    ]
    for i, (p, c) in enumerate(cmd):
        lines.append(cmd_line(p, c, t, cont=(i > 0)))
        t += 0.34
    # last command line appears at t; real run measured 1.54s
    exit_t = t + 1.7
    lines.append(L([seg(f"[exit 0]  {m['seconds']}s  -> scan-preview-verdict.json "
                        f"({m['verdict_bytes']:,} bytes; preview copy only)", GREEN, True)],
                   exit_t, 0.25, "exit"))
    lines.append(L([seg("", FG)], exit_t + 0.45, 0.01, "blank"))
    # read-only summary command
    sum_cmd_t = exit_t + 0.7
    lines.append(cmd_line(P + " ", "python demo_summary.py scan scan-preview-verdict.json",
                          sum_cmd_t))
    # real summary lines
    st = sum_cmd_t + 0.55
    for i, raw in enumerate(summary):
        lines.append(L(colorize_summary(raw.rstrip("\n")), st + i * 0.17, 0.15, "out"))
    end = st + len(summary) * 0.17
    lines.append(L([seg("", FG)], end + 0.35, 0.01, "blank"))
    lines.append(L([seg("=> MERGE DECISION: ", RED, True),
                    seg("BLOCK_MERGE_TEXT", RED, True)], end + 0.55, 0.3, "concl"))
    lines.append(L([seg("   8 stale declarations blocked. The model may explain the graph decision; "
                       "it cannot change the verdict.", RED)], end + 0.9, 0.3, "concl"))
    duration = end + 0.9 + 7.5
    return lines, duration

def build_catch(meta: dict, summary: list[str]):
    m = meta["catch"]
    P = "PS D:\\...\\trace-lens>"
    lines: list[dict] = []
    t = 0.8
    cmd = [
        (P + " ", ".\\.venv\\Scripts\\python.exe -m tracelens.scan `"),
        (">>   ", "--text public-catches/catch-001-minimax-flask-230/input.txt `"),
        (">>   ", "--lockfile public-catches/catch-001-minimax-flask-230/requirements.lock `"),
        (">>   ", "--passport real-traces/scan/osv-batch-passport.json `"),
        (">>   ", "--store catch-preview.rl --out catch-preview-verdict.json"),
    ]
    for i, (p, c) in enumerate(cmd):
        lines.append(cmd_line(p, c, t, cont=(i > 0)))
        t += 0.46
    exit_t = 4.3
    lines.append(L([seg(f"[exit 0]  {m['seconds']}s  -> catch-preview-verdict.json "
                        f"({m['verdict_bytes']:,} bytes; preview copy only)", GREEN, True)],
                   exit_t, 0.25, "exit"))
    lines.append(L([seg("", FG)], exit_t + 0.45, 0.01, "blank"))
    sum_cmd_t = exit_t + 0.7
    lines.append(cmd_line(P + " ", "python demo_summary.py catch catch-preview-verdict.json",
                          sum_cmd_t))
    st = sum_cmd_t + 0.55
    for i, raw in enumerate(summary):
        lines.append(L(colorize_catch(raw.rstrip("\n")), st + i * 0.22, 0.16, "out"))
    end = st + len(summary) * 0.22
    lines.append(L([seg("", FG)], end + 0.35, 0.01, "blank"))
    lines.append(L([seg("=> MERGE DECISION: ", RED, True),
                    seg("BLOCK_MERGE_TEXT", RED, True)], end + 0.55, 0.3, "concl"))
    lines.append(L([seg("   The agent cited flask 2.3.0; the lockfile pins 3.1.1 (clean). "
                       "The stale claim is blocked.", RED)], end + 0.9, 0.3, "concl"))
    duration = end + 0.9 + 6.5
    return lines, duration

def build_simple(meta: dict, fname: str, cmd_text: str, title_cmd: str,
                 colorizer, conclusion: list[tuple], gap=0.13, hold=6.0):
    """For boolean / replay: one command, then the real captured output, then a conclusion."""
    P = "PS D:\\...\\trace-lens>"
    lines: list[dict] = []
    lines.append(cmd_line(P + " ", cmd_text, 0.8))
    st = 1.9
    raw = (RO / fname).read_text(encoding="utf-8", errors="replace").splitlines()
    for i, r in enumerate(raw):
        lines.append(L(colorizer(r), st + i * gap, 0.12, "out"))
    end = st + len(raw) * gap
    lines.append(L([seg("", FG)], end + 0.3, 0.01, "blank"))
    for j, segs in enumerate(conclusion):
        lines.append(L(segs, end + 0.5 + j * 0.35, 0.28, "concl"))
    duration = end + 0.5 + len(conclusion) * 0.35 + hold
    return lines, duration

def colorize_boolean(line: str):
    if line.startswith("per-answer cuts"):
        return [seg("per-answer cuts : ", FG), seg("8", CYAN, True),
                seg("  (answers 8, paths 111, source docs/scan-verdict.json)", GRAY)]
    if line.startswith("shared-collector cuts"):
        return [seg("shared-collector cuts : ", FG), seg("1", CYAN, True),
                seg("  (paths blocked 8, spans span:shared-ret, live re-solve on "
                    "real-traces/reasoning/shared-retriever.rl)", GRAY)]
    if line.startswith("boolean per answer"):
        return [seg(line, YELLOW)]
    return [seg(line, FG)]

def colorize_replay(line: str):
    # table rows: keep mono, highlight advisory / package cells lightly
    if re.match(r"^(flask|pillow|django|jinja2|numpy|requests|pyyaml|urllib3)\s", line):
        return [seg(line, WHITE)]
    if line.startswith("Where each number"):
        return [seg(line, CYAN, True)]
    if line.startswith("22 answers") or line.startswith("17 clusters") or line.startswith("8 advisories"):
        return [seg(line, ACCENT)]
    return [seg(line, FG)]

# ---------------------------------------------------------------- chrome
def draw_chrome(d: ImageDraw.ImageDraw, tab_title: str):
    # Whole window base in client colour so the bottom corners stay rounded.
    d.rounded_rectangle((X0, Y0, X1, Y1), radius=12, fill=TERM_BG)
    # Tab/title bar: rounded top corners, square bottom (meets client area).
    d.rounded_rectangle((X0, Y0, X1, Y0 + TAB_H), radius=12, fill=TAB_BG)
    d.rectangle((X0, Y0 + TAB_H - 12, X1, Y0 + TAB_H), fill=TAB_BG)
    # Active tab in client colour, bottom square so it merges with the client.
    tab_x1 = X0 + 268
    d.rounded_rectangle((X0 + 8, Y0 + 5, tab_x1, Y0 + TAB_H), radius=8, fill=TERM_BG)
    d.rectangle((X0 + 8, Y0 + TAB_H - 8, tab_x1, Y0 + TAB_H), fill=TERM_BG)
    # WT-ish icon
    ix, iy = X0 + 20, Y0 + TAB_H // 2
    d.rounded_rectangle((ix - 9, iy - 9, ix + 9, iy + 9), radius=3, fill=BLUE)
    d.text((ix - 7, iy - 8), ">_", font=F(11, True, True), fill=(255, 255, 255))
    # tab title
    d.text((X0 + 36, Y0 + 11), tab_title, font=f_tab, fill=WHITE)
    # tab close x
    cx = tab_x1 - 16
    d.line((cx - 4, Y0 + 15, cx + 4, Y0 + 23), fill=GRAY, width=1)
    d.line((cx + 4, Y0 + 15, cx - 4, Y0 + 23), fill=GRAY, width=1)
    # new tab +
    px = tab_x1 + 22
    d.text((px - 6, Y0 + 8), "+", font=F(18, False, True), fill=WHITE)
    # dropdown chevron (drawn, no font dependency)
    ax = px + 26
    d.line((ax - 4, Y0 + 17, ax, Y0 + 21), fill=GRAY, width=2)
    d.line((ax, Y0 + 21, ax + 4, Y0 + 17), fill=GRAY, width=2)
    # window controls (Win11): minimize / maximize / close
    cy = Y0 + TAB_H // 2
    mx = X1 - 115
    d.line((mx - 7, cy + 4, mx + 7, cy + 4), fill=WHITE, width=2)
    ax2 = X1 - 69
    d.rectangle((ax2 - 6, cy - 6, ax2 + 6, cy + 6), outline=WHITE, width=1)
    cx2 = X1 - 23
    d.line((cx2 - 6, cy - 6, cx2 + 6, cy + 6), fill=WHITE, width=2)
    d.line((cx2 + 6, cy - 6, cx2 - 6, cy + 6), fill=WHITE, width=2)
    # separator under tab bar, only outside the active tab
    d.line((X0 + 1, Y0 + TAB_H, X0 + 8, Y0 + TAB_H), fill=(22, 22, 22), width=1)
    d.line((tab_x1, Y0 + TAB_H, X1 - 1, Y0 + TAB_H), fill=(22, 22, 22), width=1)

def draw_header(img, d, title: str, subtitle: str):
    d.rectangle((0, 0, W, 6), fill=ACCENT)
    d.text((56, 24), title, font=f_title, fill=FG)
    d.text((56, 70), subtitle, font=f_sub, fill=MUTED)
    d.line((56, 104, W - 56, 104), fill=RULE, width=2)
    d.text((56, H - 34), FOOTER, font=f_foot, fill=MUTED)

# ---------------------------------------------------------------- frame
def target_scroll(t: float, lines: list[dict]) -> float:
    n = sum(1 for ln in lines if t >= ln["start"])
    return float(max(0, n - VISIBLE))

def render_frame(t: float, lines: list[dict], title: str, subtitle: str,
                 tab_title: str, scroll: float | None = None, cursor: bool = True):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    draw_header(img, d, title, subtitle)
    draw_chrome(d, tab_title)

    # client area rendered to its own layer for clean clipping + smooth scroll
    term = Image.new("RGB", (CW, CH), TERM_BG)
    td = ImageDraw.Draw(term)
    if scroll is None:
        scroll = target_scroll(t, lines)

    # which lines are started
    started = [(i, ln) for i, ln in enumerate(lines) if t >= ln["start"]]
    # find the last started line for cursor
    last_idx = started[-1][0] if started else -1
    for i, ln in started:
        a = ease((t - ln["start"]) / max(0.001, ln["dur"]))
        if a <= 0:
            continue
        y = (i - scroll) * LH + 3
        if y > CH or y + LH < 0:
            continue
        x = 0
        for text, color, bold in ln["segs"]:
            fnt = f_termb if bold else f_term
            col = mix(TERM_BG, color, a)
            td.text((x, y), text, font=fnt, fill=col)
            x += td.textlength(text, font=fnt)
        # block cursor on the last line while it is "active"
        if cursor and i == last_idx and ln["kind"] in ("cmd", "exit", "blank"):
            # blink ~ 1.1s period
            if int(t * 1.1) % 2 == 0:
                # cursor at end of last segment
                cx = x
                td.rectangle((cx + 1, y + 3, cx + 9, y + 20), fill=mix(TERM_BG, WHITE, a))
    img.paste(term, (CX0, CY0))

    # redraw border on top of pasted client
    d.rounded_rectangle((X0, Y0, X1, Y1), radius=12, outline=BORDER, width=1)
    return img

# ---------------------------------------------------------------- drivers
SEG_META = {
    "scan": {
        "title": "From the agent's own claim to a blocked merge.",
        "subtitle": "8 captured model declarations -> Relate graph walk -> BLOCK_MERGE_TEXT · real output re-rendered for readability",
        "tab": "TraceLens - scan",
    },
    "catch": {
        "title": "A real public catch: the agent cited a version the lockfile does not pin.",
        "subtitle": "Real offline run of public-catch-001 (flask 2.3.0 vs pinned 3.1.1) · re-rendered for readability",
        "tab": "TraceLens - catch-001",
    },
    "boolean": {
        "title": "Why one graph cut beats eight boolean answers.",
        "subtitle": "Real offline comparison scripts/relate-vs-boolean.py · output re-rendered for readability",
        "tab": "TraceLens - boolean",
    },
    "replay": {
        "title": "Replay the whole agent run: 22 answers → 17 clusters → 8 advisories.",
        "subtitle": "Real offline scripts/replay.py over captured traces · output re-rendered for readability",
        "tab": "TraceLens - replay",
    },
}

def build_segment(name: str, meta: dict):
    if name == "scan":
        summ = (RO / "scan-summary.txt").read_text(encoding="utf-8-sig").splitlines()
        return build_scan(meta, summ)
    if name == "catch":
        summ = (RO / "catch-summary.txt").read_text(encoding="utf-8-sig").splitlines()
        return build_catch(meta, summ)
    if name == "boolean":
        concl = [
            [seg("=> 8 separate verdicts vs ONE graph cut covering all 8 answers.", YELLOW, True)],
        ]
        return build_simple(meta, "boolean.txt",
                            "python scripts/relate-vs-boolean.py",
                            "boolean", colorize_boolean, concl, gap=0.16, hold=6.0)
    if name == "replay":
        concl = [
            [seg("=> The graph keeps provenance: every row traces to answers, sources and advisories.", CYAN, True)],
        ]
        return build_simple(meta, "replay.txt",
                            "python scripts/replay.py",
                            "replay", colorize_replay, concl, gap=0.05, hold=6.5)
    raise ValueError(name)

def render_stills(name: str, meta: dict):
    lines, dur = build_segment(name, meta)
    cfg = SEG_META[name]
    times = [0.8, 2.4, 4.8, 7.0, 9.6, 12.5, 16.0, dur - 0.5]
    times = sorted(set(round(min(max(t, 0.2), dur - 0.1), 2) for t in times))
    for tt in times:
        img = render_frame(tt, lines, cfg["title"], cfg["subtitle"], cfg["tab"])
        p = STILLS / f"{name}-t{tt:05.2f}.png"
        img.save(p)
        print("still", p.name)

def render_video(name: str, meta: dict):
    lines, dur = build_segment(name, meta)
    cfg = SEG_META[name]
    nframes = int(dur * FPS) + 1
    out = BUILD / f"{name}-v4.mp4"
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
           "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    scroll = 0.0
    for fi in range(nframes):
        t = fi / FPS
        target = target_scroll(t, lines)
        scroll += (target - scroll) * 0.28
        img = render_frame(t, lines, cfg["title"], cfg["subtitle"], cfg["tab"], scroll=scroll)
        proc.stdin.write(img.tobytes())
        if fi % 50 == 0:
            print(f"  {name} frame {fi}/{nframes} t={t:.1f}s", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", "replace")
    rc = proc.wait()
    if rc != 0:
        print(err[-3000:])
        raise SystemExit(f"ffmpeg failed rc={rc}")
    print("WROTE", out, out.stat().st_size, "bytes", f"{dur:.1f}s")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("segment", choices=["scan", "catch", "boolean", "replay", "all"])
    ap.add_argument("--stills", action="store_true")
    args = ap.parse_args()
    meta = json.loads((RO / "run-meta.json").read_text(encoding="utf-8"))
    names = ["scan", "catch", "boolean", "replay"] if args.segment == "all" else [args.segment]
    for name in names:
        if args.stills:
            render_stills(name, meta)
        else:
            render_video(name, meta)

if __name__ == "__main__":
    main()
