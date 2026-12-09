# -*- coding: utf-8 -*-
"""Mix the 14 cloud-TTS segments onto the silent v6 cut, then mux.

Global windows are derived from vo_script_v6.json: scene-local cue/voice
windows are accumulated by scene duration. Raw clips are cached in
build_v6/vo_cloud and downloaded from vo_urls_v6.json when missing.

Run with the repo venv python:
  python make_voiceover_v6.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import urllib.request
import wave
from pathlib import Path

import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "vo_script_v6.json").read_text(encoding="utf-8"))
URLS = json.loads((HERE / "vo_urls_v6.json").read_text(encoding="utf-8"))

VO = HERE / "build_v6" / "vo_cloud"
VO.mkdir(parents=True, exist_ok=True)
SILENT = HERE / "build_v6" / "tracelens-demo-v6.mp4"
VOICE = HERE / "build_v6" / "voiceover-v6.m4a"
VOICED = HERE / "build_v6" / "tracelens-demo-v6-voiced.mp4"
OUT = HERE.parent / "tracelens-demo-v6.mp4"

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TOTAL = float(DATA["meta"]["total_duration"])
MAX_TEMPO = 1.15
TAIL = 0.10


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("CMD FAILED:", " ".join(str(c) for c in cmd))
        print(r.stdout)
        print(r.stderr)
        raise SystemExit(r.returncode)
    return r


def wav_dur(p: Path) -> float:
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def ensure_raw(sid: str) -> Path:
    raw = VO / f"{sid}_raw.wav"
    if raw.exists() and raw.stat().st_size > 10000:
        return raw
    url = URLS[sid]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r, open(raw, "wb") as f:
        f.write(r.read())
    return raw


def derive_segments():
    segs = []
    gs = 0.0
    for sc in DATA["scenes"]:
        for c in sc.get("cues", []):
            segs.append((c["narration"], gs + float(c["start"]), gs + float(c["end"])))
        v = sc.get("voice")
        if v:
            segs.append((v["id"], gs + float(v["start"]), gs + float(v["end"])))
        gs += float(sc["dur"])
    segs.sort(key=lambda x: x[1])
    return segs


def main():
    segs = derive_segments()
    assert len(segs) == 14, f"expected 14 segments, got {len(segs)}"
    fit_files = []
    for sid, start, end in segs:
        raw = ensure_raw(sid)
        norm = VO / f"{sid}_norm.wav"
        fit = VO / f"{sid}_fit.wav"
        run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", raw,
             "-ar", "48000", "-ac", "2", norm])
        dur = wav_dur(norm)
        avail = (end - start) - TAIL
        tempo = min(MAX_TEMPO, dur / avail) if dur > avail else 1.0
        af = f"atempo={tempo:.4f},aformat=sample_rates=48000:channel_layouts=stereo"
        run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", norm,
             "-af", af, "-ar", "48000", "-ac", "2", fit])
        fd = wav_dur(fit)
        flag = "OK" if fd <= (end - start) + 0.05 else "STILL_LONG"
        print(f"{sid}: {start:6.2f}-{end:6.2f} win {end-start:4.2f}s "
              f"raw {dur:5.2f} tempo {tempo:.3f} fit {fd:5.2f} {flag}", flush=True)
        fit_files.append((sid, start, fit))

    inputs = []
    for _sid, _start, fit in fit_files:
        inputs += ["-i", str(fit)]
    fc, labels = [], []
    for idx, (_sid, start, _fit) in enumerate(fit_files):
        ms = int(round(start * 1000))
        fc.append(f"[{idx}:a]adelay={ms}|{ms}[a{idx}]")
        labels.append(f"[a{idx}]")
    n = len(fit_files)
    fc.append("".join(labels) +
              f"amix=inputs={n}:duration=longest:normalize=0,apad,atrim=0:{TOTAL},"
              f"loudnorm=I=-16:TP=-1.5:LRA=11,"
              f"aformat=sample_rates=48000:channel_layouts=stereo[aout]")
    run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + inputs +
        ["-filter_complex", ";".join(fc), "-map", "[aout]",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", VOICE])
    print("mixed:", VOICE.stat().st_size, "bytes", flush=True)

    run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-i", SILENT, "-i", VOICE,
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-ar", "48000", "-ac", "2", "-shortest", VOICED])
    shutil.copy2(VOICED, OUT)
    print("WROTE", OUT, OUT.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    main()
