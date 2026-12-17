#!/usr/bin/env python3
"""
Render a minimal streak card from data/contributions.json as a terminal-window
SVG: three number tiles and a large monthly-contributions bar chart.

Canvas is 840 x 660; change H below to make the card taller or shorter.
Count-up is a stack of pre-rendered frames toggled with SMIL <set>, since GitHub
runs SMIL/CSS inside <img> SVGs but never JS.

    python scripts/render_stats_svg.py [data.json] [output.svg]
"""
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data", "contributions.json")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "stats.svg")

BG = "#0d1117"
BG2 = "#111722"
TILE = "#161b22"
FRAME = "#30363d"
MUTED = "#7d8590"
INK = "#e6edf3"
GREEN = "#39d353"
BAR = "#26a641"

W, H = 840, 660                      # design units; lower H = shorter chart
SCALE = 0.75                         # displayed size = W*SCALE x H*SCALE (smaller = smaller card)
PAD = 20
TITLEBAR_H = 30
COLS = 3
GAP = 16
TILE_W = (W - PAD * 2 - GAP * (COLS - 1)) / COLS
TILE_H = 140
TILES_TOP = TITLEBAR_H + PAD + 4
CHART_TOP = TILES_TOP + TILE_H + GAP

# timing (seconds)
TILE_STAGGER = 0.15
SLIDE_DUR = 0.45
COUNT_DUR = 1.2
FRAMES = 16
BAR_START = TILE_STAGGER * COLS + 0.4
BAR_STAGGER = 0.06
BAR_DUR = 0.6

def short(d):
    d = datetime.date.fromisoformat(d)
    return f"{d:%b} {d.day}"   # portable "%b %-d" (no %-d on windows)


def span(s):
    return f'{short(s["start"])} – {short(s["end"])}' if s["length"] else "—"


data = json.load(open(SRC))
cur, lng = data["current_streak"], data["longest_streak"]

# (label, value, suffix, caption, accent)
tiles = [
    ("$ current streak", cur["length"], " days", span(cur), GREEN),
    ("$ longest streak", lng["length"], " days", span(lng), INK),
    ("$ contributions", data["total_contributions"], "", "in the last year", INK),
]


def fmt(v, like):
    return f"{v:,.1f}" if isinstance(like, float) else f"{int(round(v)):,}"


parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(W * SCALE)}" height="{round(H * SCALE)}" '
    f'viewBox="0 0 {W} {H}" '
    f'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">',
    '<style>'
    f'.t{{opacity:0;animation:in {SLIDE_DUR}s ease-out both}}'
    '@keyframes in{0%{opacity:0;transform:translateY(14px)}100%{opacity:1;transform:translateY(0)}}'
    f'.b{{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow {BAR_DUR}s ease-out both}}'
    '@keyframes grow{to{transform:scaleY(1)}}'
    '@media (prefers-reduced-motion: reduce){.t,.b{opacity:1!important;transform:none!important;animation:none!important}}'
    '</style>',
    f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
    f'<stop offset="0" stop-color="{BG2}"/><stop offset="1" stop-color="{BG}"/></linearGradient></defs>',
    f'<rect width="{W}" height="{H}" rx="12" fill="url(#bg)"/>',
    f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="none" stroke="{FRAME}"/>',
    f'<line x1="0" y1="{TITLEBAR_H}" x2="{W}" y2="{TITLEBAR_H}" stroke="{FRAME}"/>',
]
for i, dot in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
    parts.append(f'<circle cx="{PAD + i*16}" cy="{TITLEBAR_H/2}" r="5" fill="{dot}"/>')

# ---- number tiles (label + number only) ------------------------------------
for i, (label, value, suffix, caption, accent) in enumerate(tiles):
    x = PAD + i * (TILE_W + GAP)
    y = TILES_TOP
    start = i * TILE_STAGGER
    count_start = start + SLIDE_DUR * 0.6

    parts.append(f'<g class="t" style="animation-delay:{start:.2f}s">')
    parts.append(f'<rect x="{x:.1f}" y="{y}" width="{TILE_W:.1f}" height="{TILE_H}" rx="10" '
                 f'fill="{TILE}" stroke="{FRAME}"/>')
    parts.append(f'<text x="{x+24:.1f}" y="{y+36}" fill="{MUTED}" font-size="20">{label}</text>')

    # count-up frames: ease-out so it decelerates into the real number
    num_y = y + 88
    for k in range(1, FRAMES + 1):
        p = k / FRAMES
        v = value * (1 - (1 - p) ** 3)
        t_on = count_start + COUNT_DUR * (k - 1) / FRAMES
        t_off = count_start + COUNT_DUR * k / FRAMES
        anim = f'<set attributeName="opacity" to="1" begin="{t_on:.3f}s"/>'
        if k < FRAMES:
            anim += f'<set attributeName="opacity" to="0" begin="{t_off:.3f}s"/>'
        parts.append(
            f'<text x="{x+24:.1f}" y="{num_y}" opacity="0" font-size="52" font-weight="700" fill="{accent}">'
            f'{fmt(v, value)}<tspan font-size="24" font-weight="400" fill="{MUTED}">{suffix}</tspan>'
            f'{anim}</text>'
        )
    parts.append(f'<text x="{x+24:.1f}" y="{y+120}" fill="{MUTED}" font-size="18">{caption}</text>')
    parts.append('</g>')

# ---- monthly bars ----------------------------------------------------------
monthly = data["monthly"]
chart_x, chart_w = PAD, W - PAD * 2
chart_h = H - PAD - CHART_TOP
plot_top = CHART_TOP + 56
plot_bot = CHART_TOP + chart_h - 44
plot_l, plot_r = chart_x + 24, chart_x + chart_w - 24

# panel + faint gridlines (no axis text)
parts.append(f'<g class="t" style="animation-delay:{BAR_START - 0.3:.2f}s">')
parts.append(f'<rect x="{chart_x}" y="{CHART_TOP}" width="{chart_w}" height="{chart_h}" rx="10" '
             f'fill="{TILE}" stroke="{FRAME}"/>')
for frac in (0.25, 0.5, 0.75, 1.0):
    gy = plot_bot - (plot_bot - plot_top) * frac
    parts.append(f'<line x1="{plot_l}" y1="{gy:.1f}" x2="{plot_r}" y2="{gy:.1f}" '
                 f'stroke="{FRAME}" stroke-dasharray="3 6" opacity="0.7"/>')
parts.append(f'<line x1="{plot_l}" y1="{plot_bot}" x2="{plot_r}" y2="{plot_bot}" stroke="{FRAME}"/>')
parts.append('</g>')

slot = (plot_r - plot_l) / max(len(monthly), 1)
bar_w = slot * 0.62
peak = max((m["total"] for m in monthly), default=0) or 1
for i, m in enumerate(monthly):
    h = max(2, (plot_bot - plot_top) * m["total"] / peak)
    bx = plot_l + i * slot + (slot - bar_w) / 2
    fill = GREEN if m["total"] == peak else BAR
    delay = BAR_START + i * BAR_STAGGER
    parts.append(f'<rect class="b" x="{bx:.1f}" y="{plot_bot - h:.1f}" width="{bar_w:.1f}" height="{h:.1f}" '
                 f'rx="3" fill="{fill}" style="animation-delay:{delay:.2f}s"/>')
    mon = datetime.date.fromisoformat(m["month"] + "-01").strftime("%b")
    parts.append(f'<text x="{bx + bar_w/2:.1f}" y="{plot_bot + 28}" fill="{MUTED}" font-size="16" '
                 f'text-anchor="middle">{mon}</text>')
    if m["total"] == peak:
        parts.append(f'<text class="t" style="animation-delay:{delay + BAR_DUR:.2f}s" x="{bx + bar_w/2:.1f}" '
                     f'y="{plot_bot - h - 12:.1f}" fill="{INK}" font-size="18" text-anchor="middle">{peak:,}</text>')

parts.append('</svg>')
svg = "".join(parts)
open(OUT, "w", encoding="utf-8").write(svg)
print(f"wrote {OUT}: {round(W*SCALE)} x {round(H*SCALE)}, {len(svg)//1024} KB")
