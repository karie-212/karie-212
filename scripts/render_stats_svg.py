import json
from pathlib import Path

DATA_PATH = Path("data/contributions.json")
OUT_PATH = Path("stats.svg")


def load_days(path: Path) -> list[tuple[str, int]]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))

    days: list[tuple[str, int]] = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and item.get("date"):
                count = item.get("count", item.get("contributions", 0))
                days.append((str(item["date"]), int(count)))
    elif isinstance(raw, dict):
        if isinstance(raw.get("days"), list):
            for item in raw["days"]:
                if isinstance(item, dict) and item.get("date"):
                    count = item.get("count", item.get("contributions", 0))
                    days.append((str(item["date"]), int(count)))
        else:
            for k, v in raw.items():
                if isinstance(v, (int, float)) and len(k) == 10 and k[4] == "-":
                    days.append((k, int(v)))

    days.sort(key=lambda x: x[0])
    return days


def compute_metrics(days: list[tuple[str, int]]) -> dict:
    if not days:
        return {"total": 0, "current": 0, "longest": 0, "active": 0}

    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c > 0)

    longest = 0
    streak = 0
    for _, c in days:
        if c > 0:
            streak += 1
            if streak > longest:
                longest = streak
        else:
            streak = 0

    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1

    return {
        "total": total,
        "current": current,
        "longest": longest,
        "active": active,
    }


def build_svg(m: dict) -> str:
    curr = f"{m['current']}d"
    best = f"{m['longest']}d"
    total = f"{m['total']:,}"
    active = f"{m['active']}d"

    top_box = "+----------------------------------+"
    mid_box = "+---------------------------------------+"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="176" viewBox="0 0 860 176" fill="none">
  <defs>
    <style>
      .mono {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      .frame {{ font-size: 13px; fill: #30363D; }}
      .hdr {{ font-size: 12px; fill: #8B949E; }}
      .lbl {{ font-size: 12px; fill: #8B949E; }}
      .num {{ font-size: 16px; font-weight: 700; fill: #E6EDF3; }}
      .pulse {{
        fill: #E6EDF3;
        animation: pulseGlow 2.4s ease-in-out infinite;
      }}
      .scan {{
        animation: scanMove 3.2s linear infinite;
      }}
      .wave1 {{
        fill: #8B949E;
        animation: waveShiftA 1.8s ease-in-out infinite;
      }}
      .wave2 {{
        fill: #C9D1D9;
        animation: waveShiftB 1.8s ease-in-out infinite;
      }}
      @keyframes pulseGlow {{
        0%, 100% {{ opacity: 0.55; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes scanMove {{
        0% {{ transform: translateX(0px); opacity: 0.15; }}
        50% {{ opacity: 0.9; }}
        100% {{ transform: translateX(220px); opacity: 0.15; }}
      }}
      @keyframes waveShiftA {{
        0%, 100% {{ opacity: 0.35; }}
        50% {{ opacity: 0.95; }}
      }}
      @keyframes waveShiftB {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.35; }}
      }}
    </style>
  </defs>

  <!-- Base Dark-Gray Canvas -->
  <rect x="0" y="0" width="860" height="176" rx="4" fill="#161B22" stroke="#30363D" />

  <!-- Animated Scan Beam -->
  <rect x="24" y="8" width="68" height="2" rx="1" fill="#8B949E" class="scan" />

  <!-- Top ASCII Header -->
  <text x="24" y="30" class="mono hdr">$ ./streak.sh --compact</text>
  <text x="836" y="30" text-anchor="end" class="mono wave2">~ ~ ~ LIVE ~ ~ ~</text>

  <!-- Left Column: ASCII Box (Streak & Total) -->
  <text x="24" y="56" class="mono frame">{top_box}</text>
  <text x="24" y="76" class="mono frame">|  <tspan class="lbl">streak.now</tspan>   <tspan class="num pulse">{curr:&gt;6}</tspan>        |</text>
  <text x="24" y="96" class="mono frame">|  <tspan class="lbl">streak.max</tspan>   <tspan class="num">{best:&gt;6}</tspan>        |</text>
  <text x="24" y="116" class="mono frame">|  <tspan class="lbl">commits.sum</tspan>  <tspan class="num">{total:&gt;6}</tspan>        |</text>
  <text x="24" y="136" class="mono frame">|  <tspan class="lbl">active.days</tspan>  <tspan class="num">{active:&gt;6}</tspan>        |</text>
  <text x="24" y="156" class="mono frame">{top_box}</text>

  <!-- Right Column: ASCII Telemetry Box + Animated Signal -->
  <text x="438" y="56" class="mono frame">{mid_box}</text>
  <text x="438" y="76" class="mono frame">|  <tspan class="lbl">daemon</tspan>   : <tspan class="pulse">RUNNING</tspan>               |</text>
  <text x="438" y="96" class="mono frame">|  <tspan class="lbl">signal</tspan>   : <tspan class="wave1">_/\_/\_/\_/\_/\_/\_/\</tspan>  |</text>
  <text x="438" y="116" class="mono frame">|  <tspan class="lbl">cadence</tspan>  : <tspan class="wave2"># # # # # . . . . . .</tspan>  |</text>
  <text x="438" y="136" class="mono frame">|  <tspan class="lbl">target</tspan>   : <tspan class="lbl">karie-212</tspan>             |</text>
  <text x="438" y="156" class="mono frame">{mid_box}</text>
</svg>
"""


def main() -> None:
    days = load_days(DATA_PATH)
    metrics = compute_metrics(days)
    svg = build_svg(metrics)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT_PATH}: {metrics}")


if __name__ == "__main__":
    main()
