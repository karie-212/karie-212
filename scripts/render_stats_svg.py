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

    ratio = min(1.0, m["current"] / max(m["longest"], 1)) if m["longest"] > 0 else 0.0
    bar_w = max(24, int(round(ratio * 780)))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="156" viewBox="0 0 860 156" fill="none">
  <defs>
    <style>
      .mono {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      .lbl {{ font-size: 11px; fill: #8B949E; letter-spacing: 0.08em; }}
      .val {{ font-size: 28px; font-weight: 700; fill: #E6EDF3; }}
      .sub {{ font-size: 11px; fill: #6E7681; }}
      .streak-live {{
        fill: #F0F6FC;
        animation: breathe 2.6s ease-in-out infinite;
      }}
      .bar-fill {{
        fill: #8B949E;
        animation: shimmer 3s ease-in-out infinite;
      }}
      @keyframes breathe {{
        0%, 100% {{ opacity: 0.65; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes shimmer {{
        0%, 100% {{ opacity: 0.55; }}
        50% {{ opacity: 0.95; }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="859" height="155" rx="6" fill="#161B22" stroke="#30363D" />

  <!-- 3 clean blocks -->
  <line x1="286" y1="22" x2="286" y2="104" stroke="#21262D" />
  <line x1="573" y1="22" x2="573" y2="104" stroke="#21262D" />

  <text x="143" y="42" text-anchor="middle" class="mono lbl">CURRENT STREAK</text>
  <text x="143" y="78" text-anchor="middle" class="mono val streak-live">{curr}</text>
  <text x="143" y="98" text-anchor="middle" class="mono sub">active run</text>

  <text x="430" y="42" text-anchor="middle" class="mono lbl">LONGEST STREAK</text>
  <text x="430" y="78" text-anchor="middle" class="mono val">{best}</text>
  <text x="430" y="98" text-anchor="middle" class="mono sub">best run</text>

  <text x="716" y="42" text-anchor="middle" class="mono lbl">CONTRIBUTIONS</text>
  <text x="716" y="78" text-anchor="middle" class="mono val">{total}</text>
  <text x="716" y="98" text-anchor="middle" class="mono sub">{active} active</text>

  <!-- Minimal streak-to-best progress track -->
  <rect x="40" y="122" width="780" height="6" rx="3" fill="#21262D" />
  <rect x="40" y="122" width="{bar_w}" height="6" rx="3" class="bar-fill" />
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
