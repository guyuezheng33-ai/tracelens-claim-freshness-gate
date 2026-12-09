"""TraceLens demo v4 builder.

Real product footage first:
  * record-ui.mp4  - real interactive walkthrough of the LIVE graph explorer
                     (headless system Chrome driving the online GitHub Pages app)
  * scan-v4.mp4    - high-fidelity terminal re-render of real CLI output
  * ui-pr-block.png / ui-scan-selfcheck.png - real product captures
The underlying product pixels are never altered; only a bottom caption bar and
( for image scenes ) a browser frame / head title are drawn. 1600x900 @25fps H.264.

Run with the repo venv python:
  python build_v4.py --only s3-q6
  python build_v4.py --only s1-pr,s3-q6,s6-selfcheck
  python build_v4.py
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

# ---------------------------------------------------------------- paths
# Archived copy: every input lives next to this script under assets/, so the
# v4 cut can be re-rendered from a fresh clone without the original Temp workspace.
HERE = Path(__file__).resolve().parent          # trace-lens/demo/v4
ASSETS = HERE / "assets"
OUTDIR = HERE / "build"
OUTDIR.mkdir(parents=True, exist_ok=True)
REC = ASSETS / "record-ui.mp4"
SCAN = ASSETS / "scan-sample.mp4"
PR_IMG = ASSETS / "ui-pr-block.png"
SELF_IMG = ASSETS / "ui-scan-selfcheck.png"
REPO_DEMO = HERE.parent                          # trace-lens/demo
FINAL_NAME = "tracelens-demo-v4.mp4"

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1600, 900, 25
BG = (13, 17, 23)
FG = (232, 238, 245)
MUTED = (150, 164, 178)
ACCENT = (88, 166, 255)
CYAN = (120, 205, 255)
GREEN = (70, 200, 110)
RED = (255, 123, 114)

# browser frame geometry (mirrors make_video.py)
WIN_X0, WIN_Y0, WIN_X1, WIN_Y1 = 56, 132, 1544, 768
BAR_H = 40
CONTENT = (WIN_X0 + 3, WIN_Y0 + BAR_H + 3, WIN_X1 - 3, WIN_Y1 - 3)  # 59,175,1541,765
BAR_Y0 = 768  # bottom caption bar starts exactly under the browser window

# ---------------------------------------------------------------- fonts
_FCACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}

def font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    key = (size, mono)
    if key in _FCACHE:
        return _FCACHE[key]
    names = ["consola.ttf", "consolab.ttf"] if mono else ["segoeui.ttf", "segoeuib.ttf", "arial.ttf"]
    for name in names:
        p = Path("C:/Windows/Fonts") / name
        if p.exists():
            f = ImageFont.truetype(str(p), size)
            _FCACHE[key] = f
            return f
    f = ImageFont.load_default()
    _FCACHE[key] = f
    return f

def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))

def fade(colour, t):
    return mix(BG, colour, t)

def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- bottom caption bar
def draw_bottom_bar(img: Image.Image, tag: str | None, cues: list[tuple[float, float, str]], tt: float) -> Image.Image:
    if not tag and not cues:
        return img
    img = img.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    # near-opaque bar so product pixels under it never bleed through
    od.rectangle((0, BAR_Y0, W, H), fill=(8, 12, 18, 244))
    od.rectangle((0, BAR_Y0, W, BAR_Y0 + 2), fill=(88, 166, 255, 215))

    # chapter tag inside the bar
    if tag:
        ftag = font(17, mono=True)
        tw = od.textlength(tag, font=ftag)
        od.text(((W - tw) / 2, BAR_Y0 + 11), tag, font=ftag, fill=(125, 205, 255, 255))

    # active cue
    cue = None
    for s, e, txt in cues:
        if s - 0.05 <= tt <= e + 0.05:
            cue = (s, e, txt)
            break
    if cue:
        s, e, txt = cue
        a = min(ease((tt - s) / 0.28), ease((e - tt) / 0.32))
        if a > 0.01:
            f = font(26)
            lines = wrap(od, txt, f, W - 130)
            if len(lines) > 2:
                f = font(22)
                lines = wrap(od, txt, f, W - 130)
            lh = 33 if f.size >= 25 else 29
            block_h = len(lines) * lh
            top = BAR_Y0 + (40 if tag else 16)
            bot = H - 14
            yy = top + max(0, (bot - top - block_h) / 2)
            for i, ln in enumerate(lines):
                tw = od.textlength(ln, font=f)
                x = (W - tw) / 2
                y = yy + i * lh
                od.text((x + 1, y + 2), ln, font=f, fill=(0, 0, 0, int(200 * a)))
                od.text((x, y), ln, font=f, fill=(235, 240, 246, int(255 * a)))
    return Image.alpha_composite(img, ov).convert("RGB")

# ---------------------------------------------------------------- browser frame + head (image scenes)
def head(d: ImageDraw.ImageDraw, title: str, subtitle: str, t: float) -> None:
    d.text((56, 32), title, font=font(36), fill=fade(FG, ease(t / 0.4)))
    d.text((56, 84), subtitle, font=font(20), fill=fade(MUTED, ease((t - 0.2) / 0.5)))
    d.line((56, 124, W - 56, 124), fill=mix(BG, (45, 55, 68), ease(t / 0.5)), width=2)

def browser_chrome(d: ImageDraw.ImageDraw, url: str) -> None:
    d.rounded_rectangle((WIN_X0, WIN_Y0, WIN_X1, WIN_Y1), radius=12,
                        fill=(33, 39, 48), outline=(74, 84, 96), width=2)
    cy = WIN_Y0 + BAR_H // 2
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx = WIN_X0 + 26 + i * 22
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col)
    ax0, ay0, ax1, ay1 = WIN_X0 + 92, WIN_Y0 + 8, WIN_X1 - 22, WIN_Y0 + BAR_H - 8
    d.rounded_rectangle((ax0, ay0, ax1, ay1), radius=8, fill=(245, 247, 250))
    d.ellipse((ax0 + 14, ay0 + 9, ax0 + 22, ay0 + 17), fill=(52, 199, 89))
    d.text((ax0 + 30, ay0 + 2), url, font=font(16, mono=True), fill=(45, 55, 65))
    d.line((WIN_X0 + 1, WIN_Y0 + BAR_H, WIN_X1 - 1, WIN_Y0 + BAR_H), fill=(18, 22, 28), width=1)

def ken_burns_into(img: Image.Image, src: Image.Image, box, p: float, f0, f1, z0: float, z1: float) -> None:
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
    crop = src.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2)))
    crop = crop.resize((cw, ch), Image.LANCZOS)
    img.paste(crop, (x0, y0))

# ---------------------------------------------------------------- video reader / encoder
def _read_exact(stream, n: int) -> bytes | None:
    chunks, remaining = [], n
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks) if remaining == 0 else None

class FrameReader:
    def __init__(self, src: Path, start: float, dur: float, logpath: Path):
        self.n = int(round(dur * FPS))
        cmd = [FFMPEG, "-hide_banner", "-loglevel", "error",
               "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
               "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.log = open(logpath, "wb")
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=self.log)
        self.last: Image.Image | None = None

    def frames(self):
        nbytes = W * H * 3
        for _ in range(self.n):
            buf = _read_exact(self.proc.stdout, nbytes)
            if buf is None:
                yield self.last.copy() if self.last is not None else Image.new("RGB", (W, H), BG)
                continue
            img = Image.frombytes("RGB", (W, H), buf)
            self.last = img
            yield img

    def close(self):
        try:
            self.proc.stdout.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=10)
        except Exception:
            self.proc.kill()
        self.log.close()

class Encoder:
    def __init__(self, out_path: Path):
        self.out = out_path
        self.log = open(out_path.with_suffix(".enc.log"), "wb")
        cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-c:v", "libx264", "-preset", "medium", "-crf", "20",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_path)]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self.log)

    def write(self, img: Image.Image):
        self.proc.stdin.write(img.convert("RGB").tobytes())

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        self.proc.wait(timeout=60)
        self.log.close()

# ---------------------------------------------------------------- closing card
def render_card(tt: float, dur: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 6), fill=ACCENT)
    a = ease(tt / 0.6)
    d.text((96, 92), "Reproduce it yourself.", font=font(50),
           fill=tuple(int(c * a + BG[i] * (1 - a)) for i, c in enumerate(FG)))
    d.text((98, 162), "Apache-2.0  ·  offline  ·  no API key  ·  same verdicts on every run",
           font=font(23), fill=MUTED)
    lines = [
        ("$ git clone https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate.git", 0.6, FG, 20),
        ("$ cd tracelens && python -m venv .venv", 1.15, FG, 20),
        ("$ .venv\\Scripts\\python -m pip install -e \".[video]\"", 1.7, FG, 20),
        ("$ .venv\\Scripts\\python -m pytest -q", 2.25, FG, 20),
        ("259 passed", 2.75, GREEN, 23),
        ("$ .venv\\Scripts\\python -m tracelens.scan --text real-traces/scan/pr-answer.txt --lockfile real-traces/scan/requirements.lock", 3.3, FG, 18),
        ("$ .\\verify.ps1", 3.9, FG, 20),
    ]
    y = 224
    for text, start, col, sz in lines:
        aa = ease((tt - start) / 0.5)
        if aa <= 0:
            y += 44
            continue
        d.text((96 if text.startswith("$") else 150, y), text, font=font(sz, mono=True),
               fill=tuple(int(c * aa + BG[i] * (1 - aa)) for i, c in enumerate(col)))
        y += 44
    a2 = ease((tt - 5.4) / 0.7)
    if a2 > 0:
        d.text((96, 636), "Read the claim  ·  Walk the graph  ·  Block the merge.",
               font=font(36), fill=tuple(int(c * a2 + BG[i] * (1 - a2)) for i, c in enumerate(ACCENT)))
        d.text((98, 700), "github.com/guyuezheng33-ai/tracelens-claim-freshness-gate",
               font=font(23, mono=True), fill=tuple(int(c * a2 + BG[i] * (1 - a2)) for i, c in enumerate(MUTED)))
    d.text((56, H - 40), "TraceLens  |  every figure from this run's real artefacts", font=font(17), fill=(96, 110, 124))
    return img

# ---------------------------------------------------------------- scenes
def build_scenes() -> list[dict]:
    pr = Image.open(PR_IMG).convert("RGB")
    self_img = Image.open(SELF_IMG).convert("RGB")
    return [
        dict(id="s1a-claim", kind="image", img=pr, dur=4.6,
             title="A real PR. The gate posts the verdict.",
             subtitle="The agent's claim, captured in the PR conversation",
             url="github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1",
             kb=((0.50, 0.50), (0.50, 0.53), 1.05, 1.30),
             tag="00 · REAL GITHUB PULL REQUEST #1 — THE CLAIM",
             cues=[(0.4, 4.6, "An AI agent claimed requests 2.28.2 was safe to use.")]),
        dict(id="s1b-block", kind="image", img=pr, dur=5.6,
             title="A real PR. The gate posts the verdict.",
             subtitle="github-actions Bot · the merge-blocking comment is live",
             url="github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1",
             kb=((0.50, 0.70), (0.50, 0.86), 1.38, 1.50),
             tag="00 · REAL GITHUB PULL REQUEST #1 — BLOCKED",
             cues=[(0.3, 5.6, "TraceLens blocked the merge: 2.28.2 is inside the vulnerable range — pin 2.32.4 (GHSA-9hjg-9r4m-mvj7 / CVE-2024-47081).")]),
        dict(id="s2-home", kind="video", src=REC, start=13.0, dur=6.6,
             tag="01 · THE PRODUCT — LIVE GRAPH EXPLORER",
             cues=[(0.3, 3.2, "93,295 rows · recall 0.8749 vs PinTrace · precision 1.0 / FPR 0.0 · 27,162 advisories / 13,934 packages."),
                   (3.6, 6.6, "Every claim is a node; every verdict is a typed path through the persisted Relate store.")]),
        dict(id="s3-q6", kind="video", src=REC, start=29.0, dur=11.5,
             tag="02 · Q6 MULTI-HOP PROVENANCE — ONE CLAIM, ONE GRAPH WALK",
             cues=[(0.3, 3.0, "The agent's sentence becomes a node in the persisted provenance store."),
                   (3.0, 7.0, "Q6 walks typed edges: span → source → version → advisory → alias → reference."),
                   (7.0, 9.0, "6 hops, and every node resolves to the exported graph — not a hand-drawn diagram."),
                   (9.0, 11.5, "Click any node to inspect its properties and connections.")]),
        dict(id="s4-cli", kind="video", src=SCAN, start=14.5, dur=8.9,
             tag=None, cues=[]),
        dict(id="s5-q9", kind="video", src=REC, start=58.0, dur=17.0,
             tag="03 · Q9 CROSS-ANSWER CONVERGENCE",
             cues=[(0.3, 2.8, "Different models, different version strings — the same advisory."),
                   (2.8, 8.8, "Q9 converges answers on one risk version: pillow 10.0.0 (Claude Sonnet 4.6 + Gemini 3.1 Pro) → GHSA-22hg-r758-rrw9, fixed 13.0.0."),
                   (8.8, 13.0, "django 4.2.7 converges the same way — agreement at the advisory, not at the version string."),
                   (13.0, 17.0, "The graph shows agreement where a manifest scanner sees only separate versions.")]),
        dict(id="s6-selfcheck", kind="image", img=self_img, dur=11.0,
             title="Verified, not asserted.",
             subtitle="Every node and edge is read back via Cypher from the persisted Relate .rl store",
             url="guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/",
             kb=((0.87, 0.40), (0.90, 0.47), 1.0, 1.55),
             tag="04 · EXPORT SELF-CHECK — 7 / 7 PASS",
             cues=[(0.5, 5.8, "Nodes, edges, properties, endpoints and Q6 path resolution all PASS."),
                   (5.8, 11.0, "Snapshot sha256 matches the on-disk Relate store · 259 pytest tests · CI on Ubuntu / macOS / Windows.")]),
        dict(id="s7-close", kind="card", dur=14.0, tag=None, cues=[]),
    ]

def render_scene(sc: dict) -> Path:
    out = OUTDIR / f"{sc['id']}.mp4"
    enc = Encoder(out)
    n = int(round(sc["dur"] * FPS))
    reader = None
    frame_iter = None
    if sc["kind"] == "video":
        reader = FrameReader(sc["src"], sc["start"], sc["dur"], OUTDIR / f"{sc['id']}.read.log")
        frame_iter = reader.frames()
    for i in range(n):
        tt = i / FPS
        if sc["kind"] == "video":
            img = next(frame_iter)
        elif sc["kind"] == "image":
            img = Image.new("RGB", (W, H), BG)
            d = ImageDraw.Draw(img)
            head(d, sc["title"], sc["subtitle"], tt)
            browser_chrome(d, sc["url"])
            ken_burns_into(img, sc["img"], CONTENT, tt / sc["dur"], *sc["kb"])
        else:
            img = render_card(tt, sc["dur"])
        img = draw_bottom_bar(img, sc.get("tag"), sc.get("cues", []), tt)
        enc.write(img)
        if i % 60 == 0:
            print(f"  {sc['id']} frame {i}/{n}", flush=True)
    enc.close()
    if reader:
        reader.close()
    print(f"  -> {out.name} {out.stat().st_size//1024}KB", flush=True)
    return out

def concat(scenes: list[dict], final: Path) -> None:
    lst = OUTDIR / "concat.txt"
    lst.write_text("\n".join(f"file '{OUTDIR / (s['id'] + '.mp4')}'" for s in scenes), encoding="utf-8")
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
           "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(final)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", str(lst), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(final)], check=True)
    print(f"CONCAT -> {final} {final.stat().st_size//1024}KB", flush=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="comma-separated scene ids / prefixes")
    ap.add_argument("--no-copy", action="store_true")
    args = ap.parse_args()
    scenes = build_scenes()
    if args.only:
        ids = [x.strip() for x in args.only.split(",") if x.strip()]
        picked = [s for s in scenes
                  if s["id"] in ids or any(s["id"].startswith(i + "-") or s["id"] == i for i in ids)]
        if not picked:
            raise SystemExit(f"no scene matches {args.only!r}; ids={[s['id'] for s in scenes]}")
        for sc in picked:
            render_scene(sc)
        return
    total = 0.0
    for sc in scenes:
        render_scene(sc)
        total += sc["dur"]
    final = OUTDIR / FINAL_NAME
    concat(scenes, final)
    print(f"TOTAL {total:.1f}s ({total/60:.2f} min)", flush=True)
    if not args.no_copy:
        REPO_DEMO.mkdir(parents=True, exist_ok=True)
        dest = REPO_DEMO / FINAL_NAME
        shutil.copy2(final, dest)
        print(f"COPIED -> {dest} {dest.stat().st_size//1024}KB", flush=True)

if __name__ == "__main__":
    main()
