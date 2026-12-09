# -*- coding: utf-8 -*-
"""Generate voiceover-v4.srt from build_video_v4.build_scenes() so the standalone
subtitles match the burned-in cues frame-for-frame on the global timeline.

Archived copy: resolves paths relative to this script (demo/v4/).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_video_v4 as B  # noqa: E402


def ts(t: float) -> str:
    if t < 0:
        t = 0.0
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    scenes = B.build_scenes()
    out = []
    idx = 1
    cursor = 0.0
    for sc in scenes:
        for (cs, ce, text) in sc.get("cues", []):
            out.append(str(idx))
            out.append(f"{ts(cursor + cs)} --> {ts(cursor + ce)}")
            out.append(text)
            out.append("")
            idx += 1
        cursor += float(sc["dur"])
    dest = HERE / "voiceover-v4.srt"
    dest.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {dest}  cues={idx - 1}  total={cursor:.1f}s")
    print("----")
    print("\n".join(out))


if __name__ == "__main__":
    main()
