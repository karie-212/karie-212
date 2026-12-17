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

    # Vòng tròn bán kính 36 -> chu vi ~ 226.19
    circumference = 226.19
    ratio = min(1.0, m["current"] / max(m["longest"], 1)) if m["longest"] > 0 else 0.0
    # Đảm bảo cung hiển thị đủ rõ kể cả khi streak đang là vài ngày
    visual_ratio = max(0.28, ratio) if m["current"] > 0 else 0.0
    target_offset = circumference * (1.0 - visual_ratio) if m["current"] > 0 else circumference

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="176" viewBox="0 0 860 176" fill="none">
  <defs>
    <filter id="greenGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="3.5" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <linearGradient id="cardGrad" x1="0" y1="0" x2="860" y2="176" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#161B22" />
      <stop offset="50%" stop-color="#1A2029" />
      <stop offset="100%" stop-color="#161B22" />
    </linearGradient>
    <style>
      .mono {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      .lbl {{ font-size: 11px; fill: #8B949E; letter-spacing: 0.08em; }}
      .lbl-green {{ font-size: 11px; font-weight: 700; fill: #3FB950; letter-spacing: 0.08em; }}
      .val {{ font-size: 28px; font-weight: 700; fill: #E6EDF3; }}
      .streak-val {{ font-size: 24px; font-weight: 700; fill: #F0F6FC; }}
      .sub {{ font-size: 11px; fill: #6E7681; }}
      .ring-track {{ stroke: #21262D; stroke-width: 5; }}
      .ring-arc {{
        stroke: #3FB950;
        stroke-width: 5;
        stroke-linecap: round;
        stroke-dasharray: {circumference:.2f};
        stroke-dashoffset: {target_offset:.2f};
        filter: url(#greenGlow);
        animation: ringGlow 2.2s ease-in-out infinite;
      }}
      .pulse-dot {{
        fill: #56D364;
        filter: url(#greenGlow);
        animation: dotBeat 1.6s ease-in-out infinite;
      }}
      .bar-left {{
        fill: #2EA043;
        animation: barWaveA 2.2s ease-in-out infinite;
      }}
      .bar-right {{
        fill: #2EA043;
        animation: barWaveB 2.2s ease-in-out infinite;
      }}
      @keyframes ringGlow {{
        0%, 100% {{ opacity: 0.72; stroke: #2EA043; }}
        50% {{ opacity: 1; stroke: #56D364; }}
      }}
      @keyframes dotBeat {{
        0%, 100% {{ opacity: 0.45; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes barWaveA {{
        0%, 100% {{ opacity: 0.35; }}
        50% {{ opacity: 0.95; }}
      }}
      @keyframes barWaveB {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.35; }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="859" height="175" rx="8" fill="url(#cardGrad)" stroke="#30363D" />

  <!-- Subtle top & bottom accent lines -->
  <rect x="52" y="146" width="156" height="3" rx="1.5" class="bar-left" />
  <rect x="652" y="146" width="156" height="3" rx="1.5" class="bar-right" />

  <!-- Dividers -->
  <line x1="260" y1="24" x2="260" y2="152" stroke="#21262D" />
  <line x1="600" y1="24" x2="600" y2="152" stroke="#21262D" />

  <!-- Left: Total Contributions -->
  <text x="130" y="48" text-anchor="middle" class="mono lbl">TOTAL CONTRIBUTIONS</text>
  <text x="130" y="94" text-anchor="middle" class="mono val">{total_str}</text>
  <text x="130" y="122" text-anchor="middle" class="mono sub">{active_str}</text>

  <!-- Center: Current Streak Ring -->
  <circle cx="430" cy="76" r="36" class="ring-track" />
  <circle cx="430" cy="76" r="36" class="ring-arc" transform="rotate(-90 430 76)" />
  <circle cx="430" cy="40" r="3" class="pulse-dot" />
  <text x="430" y="84" text-anchor="middle" class="mono streak-val">{curr_num}</text>
  <text x="430" y="132" text-anchor="middle" class="mono lbl-green">CURRENT STREAK</text>
  <text x="430" y="150" text-anchor="middle" class="mono sub">days in a row</text>

  <!-- Right: Longest Streak -->
  <text x="730" y="48" text-anchor="middle" class="mono lbl">LONGEST STREAK</text>
  <text x="730" y="94" text-anchor="middle" class="mono val">{best_str}</text>
  <text x="730" y="122" text-anchor="middle" class="mono sub">personal record</text>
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
