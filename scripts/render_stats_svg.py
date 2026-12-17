import json
from datetime import datetime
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
        return {
            "total": 0,
            "current": 0,
            "longest": 0,
            "active": 0,
            "span": "n/a",
        }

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
        "span": f"{days[0][0]} .. {days[-1][0]}",
    }


def build_svg(m: dict) -> str:
    now_str = datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
    total_str = f"{m['total']:,}"
    curr_str = f"{m['current']} days"
    best_str = f"{m['longest']} days"
    active_str = f"{m['active']} days"
    span_str = m["span"]

    # Thanh tỷ lệ active / tổng ngày theo dõi (max 24 ô)
    bar_total = 24
    ratio = (m["active"] / max(m["active"] + 30, 1)) if m["active"] > 0 else 0
    filled = max(1, min(bar_total, round(ratio * bar_total))) if m["active"] > 0 else 0
    bar_blocks = ("#" * filled) + ("-" * (bar_total - filled))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="156" viewBox="0 0 860 156" fill="none">
  <defs>
    <style>
      .mono {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      .cmd {{ font-size: 12px; fill: #8B949E; }}
      .meta {{ font-size: 11px; fill: #6E7681; }}
      .key {{ font-size: 12px; fill: #8B949E; }}
      .val {{ font-size: 13px; font-weight: 600; fill: #E6EDF3; }}
      .bar {{ font-size: 12px; fill: #C9D1D9; }}
    </style>
  </defs>

  <!-- Card Background -->
  <rect x="0.5" y="0.5" width="859" height="155" rx="4" fill="#161B22" stroke="#30363D" />

  <!-- Header Line -->
  <text x="20" y="28" class="mono cmd">$ journalctl -u github-streak --since "{span_str}"</text>
  <text x="840" y="28" text-anchor="end" class="mono meta">{now_str}</text>
  <line x1="20" y1="40" x2="840" y2="40" stroke="#21262D" />

  <!-- Left Log Block -->
  <text x="20" y="66" class="mono key">current_streak</text>
  <text x="170" y="66" class="mono val">= {curr_str}</text>

  <text x="20" y="92" class="mono key">longest_streak</text>
  <text x="170" y="92" class="mono val">= {best_str}</text>

  <text x="20" y="118" class="mono key">contributions </text>
  <text x="170" y="118" class="mono val">= {total_str}</text>

  <!-- Vertical Divider -->
  <line x1="430" y1="54" x2="430" y2="136" stroke="#21262D" />

  <!-- Right Telemetry Block -->
  <text x="454" y="66" class="mono key">active_days   </text>
  <text x="604" y="66" class="mono val">= {active_str}</text>

  <text x="454" y="92" class="mono key">activity_map  </text>
  <text x="604" y="92" class="mono bar">[{bar_blocks}]</text>

  <text x="454" y="118" class="mono key">status        </text>
  <text x="604" y="118" class="mono val">= active (karie-212)</text>

  <!-- Footer Note -->
  <text x="20" y="143" class="mono meta"># auto-generated from data/contributions.json</text>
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
