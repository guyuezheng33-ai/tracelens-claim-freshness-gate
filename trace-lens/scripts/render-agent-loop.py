"""Draw the recorded agent-loop trace as a span waterfall.

Reads only `docs/agent-loop.otlp.json` (the OTLP/JSON that `tracelens.fixloop`
exported from the run) and writes `docs/assets/agent-loop-spans.png`.
Nothing is positioned by hand: depth, order and width all come from the span
tree and its nanosecond clocks.

Run from trace-lens/:
    python scripts/render-agent-loop.py
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "agent-loop.otlp.json"
OUT = ROOT / "docs" / "assets" / "agent-loop-spans.png"
W, H = 1400, 860
BG = (13, 17, 23)
FG = (230, 237, 243)
MUTED = (130, 145, 160)
GRID = (40, 48, 60)
TINT = {
    "tracelens.fixloop": (88, 166, 255),
    "agent.turn": (150, 110, 220),
    "llm.turn": (86, 200, 200),
    "mcp.tools/call": (63, 185, 80),
    "gate.check": (255, 165, 90),
}


def font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    names = (["consola.ttf", "consolab.ttf"] if mono else ["segoeui.ttf", "arial.ttf"])
    for name in names:
        p = Path("C:/Windows/Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def spans() -> list[dict]:
    doc = json.loads(SRC.read_text(encoding="utf-8"))
    out = []
    for resource in doc["resourceSpans"]:
        for scope in resource["scopeSpans"]:
            for s in scope["spans"]:
                out.append({
                    "id": s["spanId"],
                    "parent": s.get("parentSpanId") or None,
                    "name": s["name"],
                    "start": int(s["startTimeUnixNano"]),
                    "end": int(s["endTimeUnixNano"]),
                    "trace": s["traceId"],
                })
    return out


def depth_of(span: dict, by_id: dict[str, dict]) -> int:
    d, node = 0, span
    while node["parent"]:
        node = by_id[node["parent"]]
        d += 1
    return d


def main() -> None:
    rows = spans()
    by_id = {s["id"]: s for s in rows}
    rows.sort(key=lambda s: (s["start"], -s["end"]))
    t0 = min(s["start"] for s in rows)
    t_end = max(s["end"] for s in rows)
    total_ms = (t_end - t0) / 1e6
    rounds = max(1, len([s for s in rows if s["name"] == "agent.turn"]))

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 6), fill=TINT["tracelens.fixloop"])
    d.text((48, 30), "One trace: %d rounds, %d spans, %.2f s end to end"
           % (rounds, len(rows), total_ms / 1000), font=font(34), fill=FG)
    d.text((48, 78), "docs/agent-loop.otlp.json — depth, order and width read from the span tree",
           font=font(20), fill=MUTED)
    d.line((48, 112, W - 48, 112), fill=GRID, width=2)

    label_x, bar_x, bar_w = 76, 470, 640
    top, row_h = 140, 36
    # time grid, four ticks
    for i in range(5):
        x = bar_x + bar_w * i // 4
        d.line((x, top - 12, x, top + row_h * len(rows) + 6), fill=GRID, width=1)
        d.text((x - 12, top + row_h * len(rows) + 10),
               "%.2fs" % (total_ms / 1000 * i / 4), font=font(15, mono=True), fill=MUTED)

    for i, s in enumerate(rows):
        y = top + i * row_h
        depth = depth_of(s, by_id)
        x0 = bar_x + int(bar_w * (s["start"] - t0) / (t_end - t0))
        x1 = bar_x + int(bar_w * (s["end"] - t0) / (t_end - t0))
        colour = TINT.get(s["name"], MUTED)
        d.text((label_x + depth * 26, y + 7), s["name"], font=font(17, mono=True), fill=FG)
        d.rounded_rectangle((x0, y + 4, max(x1, x0 + 3), y + 26), radius=3, fill=colour)
        ms = (s["end"] - s["start"]) / 1e6
        d.text((bar_x + bar_w + 20, y + 6), "%7.1f ms" % ms,
               font=font(16, mono=True), fill=MUTED)

    legend_y = top + row_h * len(rows) + 62
    x = label_x
    for name, colour in TINT.items():
        d.rounded_rectangle((x, legend_y, x + 14, legend_y + 14), radius=3, fill=colour)
        d.text((x + 22, legend_y - 2), name, font=font(16, mono=True), fill=MUTED)
        x += 34 + int(d.textlength(name, font=font(16, mono=True))) + 26

    d.text((48, H - 78), "trace_id %s" % rows[0]["trace"], font=font(16, mono=True), fill=MUTED)
    d.text((48, H - 46), "the model proposes, the gate decides — the spans record both",
           font=font(18), fill=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(json.dumps({"image": str(OUT.relative_to(ROOT)), "spans": len(rows),
                      "seconds": round(total_ms / 1000, 3), "bytes": OUT.stat().st_size}))


if __name__ == "__main__":
    main()
