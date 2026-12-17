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
    curr_num = str(m["current"])
    best_str = f"{m['longest']} days"
    total_str = f"{m['total']:,}"
    active_str = f"{m['active']} active days"

    circumference = 175.93
    ratio = min(1.0, m["current"] / max(m["longest"], 1)) if m["longest"] > 0 else 0.0
    target_offset = circumference * (1.0 - max(0.15, ratio)) if m["current"] > 0 else circumference

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="168" viewBox="0 0 860 168" fill="none">
  <defs>
    <style>
      .mono {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      .lbl {{ font-size: 11px; fill: #8B949E; letter-spacing: 0.06em; }}
      .lbl-green {{ font-size: 11px; font-weight: 600; fill: #3FB950; letter-spacing: 0.06em; }}
      .val {{ font-size: 26px; font-weight: 700; fill: #E6EDF3; }}
      .streak-val {{ font-size: 22px; font-weight: 700; fill: #F0F6FC; }}
      .sub {{ font-size: 11px; fill: #6E7681; }}

      .enter-1 {{
        opacity: 0;
        animation: fadeRise 0.65s cubic-bezier(0.22, 1, 0.36, 1) 0.08s forwards;
      }}
      .enter-2 {{
        opacity: 0;
        animation: fadeRise 0.65s cubic-bezier(0.22, 1, 0.36, 1) 0.22s forwards;
      }}
      .enter-3 {{
        opacity: 0;
        animation: fadeRise 0.65s cubic-bezier(0.22, 1, 0.36, 1) 0.36s forwards;
      }}

      .ring-track {{ stroke: #21262D; stroke-width: 4; }}
      .ring-arc {{
        stroke: #3FB950;
        stroke-width: 4;
        stroke-linecap: round;
        stroke-dasharray: {circumference:.2f};
        stroke-dashoffset: {circumference:.2f};
        animation:
          ringFill 1.1s cubic-bezier(0.22, 1, 0.36, 1) 0.25s forwards,
          ringPulse 3s ease-in-out 1.45s infinite;
      }}

      @keyframes fadeRise {{
        0% {{
          opacity: 0;
          transform: translateY(10px);
        }}
        100% {{
          opacity: 1;
          transform: translateY(0px);
        }}
      }}
      @keyframes ringFill {{
        0% {{ stroke-dashoffset: {circumference:.2f}; }}
        100% {{ stroke-dashoffset: {target_offset:.2f}; }}
      }}
      @keyframes ringPulse {{
        0%, 100% {{ opacity: 0.75; }}
        50% {{ opacity: 1; }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="859" height="167" rx="6" fill="#161B22" stroke="#30363D" />

  <!-- Dividers -->
  <line x1="260" y1="26" x2="260" y2="142" stroke="#21262D" />
  <line x1="600" y1="26" x2="600" y2="142" stroke="#21262D" />

  <!-- Left: Total Contributions -->
  <g class="enter-1">
    <text x="130" y="48" text-anchor="middle" class="mono lbl">TOTAL CONTRIBUTIONS</text>
    <text x="130" y="92" text-anchor="middle" class="mono val">{total_str}</text>
    <text x="130" y="122" text-anchor="middle" class="mono sub">{active_str}</text>
  </g>

  <!-- Center: Current Streak Ring -->
  <g class="enter-2">
    <circle cx="430" cy="76" r="28" class="ring-track" />
    <circle cx="430" cy="76" r="28" class="ring-arc" transform="rotate(-90 430 76)" />
    <text x="430" y="83" text-anchor="middle" class="mono streak-val">{curr_num}</text>
    <text x="430" y="126" text-anchor="middle" class="mono lbl-green">CURRENT STREAK</text>
    <text x="430" y="144" text-anchor="middle" class="mono sub">days in a row</text>
  </g>

  <!-- Right: Longest Streak -->
  <g class="enter-3">
    <text x="730" y="48" text-anchor="middle" class="mono lbl">LONGEST STREAK</text>
    <text x="730" y="92" text-anchor="middle" class="mono val">{best_str}</text>
    <text x="730" y="122" text-anchor="middle" class="mono sub">personal record</text>
  </g>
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
