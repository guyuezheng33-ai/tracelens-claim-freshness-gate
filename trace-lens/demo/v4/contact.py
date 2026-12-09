"""Build a labeled contact sheet from specific timestamps of a video.
Usage: python contact.py <video> <out.png> <t1,t2,...> [cols]
"""
import subprocess, sys, tempfile, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ff = imageio_ffmpeg.get_ffmpeg_exe()
src, out, times = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 2
cw, ch, lab = 800, 450, 30
tmp = Path(tempfile.mkdtemp())
frames = []
for i, t in enumerate(times):
    fp = tmp / f"f{i:02d}.png"
    r = subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-q:v", "2", str(fp)],
                       capture_output=True)
    if r.returncode != 0 or not fp.exists():
        print("FAIL", t, r.stderr.decode(errors="ignore")[-300:])
        continue
    frames.append((t, fp))

rows = (len(frames) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cw, rows * (ch + lab)), (18, 22, 28))
d = ImageDraw.Draw(sheet)
fnt = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
for j, (t, fp) in enumerate(frames):
    im = Image.open(fp).convert("RGB").resize((cw, ch), Image.LANCZOS)
    r, c = divmod(j, cols)
    x, y = c * cw, r * (ch + lab)
    sheet.paste(im, (x, y + lab))
    d.rectangle((x, y, x + 170, y + lab), fill=(8, 12, 18))
    d.text((x + 8, y + 3), f"t={t}s", font=fnt, fill=(120, 205, 255))
sheet.save(out, quality=90)
print("WROTE", out, sheet.size, "frames", len(frames))
