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
            if isinstance(item, dict):
                date = item.get("date")
                count = item.get("count", item.get("contributions", 0))
                if date:
                    days.append((str(date), int(count)))
    elif isinstance(raw, dict):
        if "days" in raw and isinstance(raw["days"], list):
            for item in raw["days"]:
                date = item.get("date")
                count = item.get("count", item.get("contributions", 0))
                if date:
                    days.append((str(date), int(count)))
        else:
            for k, v in raw.items():
                if isinstance(v, (int, float)) and len(k) == 10 and k[4] == "-":
                    days.append((k, int(v)))

    days.sort(key=lambda x: x[0])
    return days


def compute_stats(days: list[tuple[str, int]]) -> dict:
    if not days:
        return {
            "total": 0,
            "current_streak": 0,
            "longest_streak": 0,
            "active_days": 0,
            "range_label": "no data",
        }

    total = sum(c for _, c in days)
    active_days = sum(1 for _, c in days if c > 0)

    longest = 0
    run = 0
    for _, c in days:
        if c > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    current = 0
    # Nếu ngày cuối cùng chưa commit (0), lùi lại 1 ngày để không mất streak trong ngày
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1

    start_date = days[0][0]
    end_date = days[-1][0]
    return {
        "total": total,
        "current_streak": current,
        "longest_streak": longest,
        "active_days": active_days,
        "range_label": f"{start_date} -> {end_date}",
    }


def render_svg(stats: dict) -> str:
    updated_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    total = f"{stats['total']:,}"
    curr = str(stats["current_streak"])
    longest = str(stats["longest_streak"])
    active = str(stats["active_days"])
    range_label = stats["range_label"]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="168" viewBox="0 0 860 168" fill="none">
  <defs>
    <style>
      .mono {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      .title {{ font-size: 12px; fill: #8B949E; }}
      .label {{ font-size: 11px; fill: #8B949E; letter-spacing: 0.08em; }}
      .value {{ font-size: 30px; font-weight: 700; fill: #E6EDF3; }}
      .value-accent {{ font-size: 30px; font-weight: 700; fill: #F0F6FC; }}
      .sub {{ font-size: 11px; fill: #6E7681; }}
      .muted {{ font-size: 11px; fill: #6E7681; }}
    </style>
  </defs>

  <!-- Outer Terminal Card -->
  <rect x="0.5" y="0.5" width="859" height="167" rx="4" fill="#161B22" stroke="#30363D" />

  <!-- Top Bar -->
  <rect x="1" y="1" width="858" height="32" rx="3" fill="#0D1117" />
  <line x1="1" y1="33" x2="859" y2="33" stroke="#30363D" />

  <!-- Window Controls (Muted Dark-Gray) -->
  <circle cx="18" cy="17" r="4" fill="#484F58" />
  <circle cx="32" cy="17" r="4" fill="#484F58" />
  <circle cx="46" cy="17" r="4" fill="#484F58" />

  <text x="64" y="21" class="mono title">karie@github ~/stats --streak</text>
  <text x="842" y="21" text-anchor="end" class="mono muted">{range_label}</text>

  <!-- Dividers -->
  <line x1="215" y1="54" x2="215" y2="144" stroke="#21262D" />
  <line x1="430" y1="54" x2="430" y2="144" stroke="#21262D" />
  <line x1="645" y1="54" x2="645" y2="144" stroke="#21262D" />

  <!-- Column 1: Total Contributions -->
  <text x="107" y="72" text-anchor="middle" class="mono label">TOTAL</text>
  <text x="107" y="112" text-anchor="middle" class="mono value">{total}</text>
  <text x="107" y="136" text-anchor="middle" class="mono sub">contributions</text>

  <!-- Column 2: Current Streak -->
  <text x="322" y="72" text-anchor="middle" class="mono label">CURRENT STREAK</text>
  <text x="322" y="112" text-anchor="middle" class="mono value-accent">{curr}d</text>
  <text x="322" y="136" text-anchor="middle" class="mono sub">consecutive days</text>

  <!-- Column 3: Longest Streak -->
  <text x="537" y="72" text-anchor="middle" class="mono label">LONGEST STREAK</text>
  <text x="537" y="112" text-anchor="middle" class="mono value">{longest}d</text>
  <text x="537" y="136" text-anchor="middle" class="mono sub">personal best</text>

  <!-- Column 4: Active Days -->
  <text x="752" y="72" text-anchor="middle" class="mono label">ACTIVE DAYS</text>
  <text x="752" y="112" text-anchor="middle" class="mono value">{active}</text>
  <text x="752" y="136" text-anchor="middle" class="mono sub">updated {updated_at[:10]}</text>
</svg>
"""


def main() -> None:
    days = load_days(DATA_PATH)
    stats = compute_stats(days)
    svg = render_svg(stats)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Generated {OUT_PATH} -> {stats}")


if __name__ == "__main__":
    main()
