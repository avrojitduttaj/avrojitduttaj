"""
Render GitHub contribution data as an animated "Round the Year" radial ring SVG
(7 concentric rings for weekdays Sun->Sat, 1 spoke per week, revealed by a
sweeping radar hand inside a terminal window frame).

Usage:
    python scripts/render_heatmap_svg.py
    $env:STATIC="1"; python scripts/render_heatmap_svg.py   # frozen preview
"""
import json
import math
import os
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(HERE, "..", "data", "contributions.json")
OUT = os.path.join(HERE, "..", "contrib-heatmap.svg")
STATIC = bool(os.environ.get("STATIC"))

# Match ASCII portrait & neofetch card dark palette
BG = "#0d1117"
BG2 = "#111722"
FRAME = "#30363d"
TITLE_TEXT = "#7d8590"
TEXT = "#c9d1d9"
MUTED = "#8b949e"
ACCENT = "#39d353"

# GitHub dark-mode green ramp (level 0 -> 4)
PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

with open(INP, "r", encoding="utf-8") as f:
    data = json.load(f)

days = data["days"]
total = data["total"]
cur_streak = data["current_streak"]
long_streak = data["longest_streak"]
best_day = data["best_day"]

# Group days into Sunday-start weeks
weeks = []
current_week = [None] * 7
for d in days:
    dt = datetime.strptime(d["date"], "%Y-%m-%d")
    # Convert Python weekday (Mon=0..Sun=6) to Sun=0..Sat=6
    sun_idx = (dt.weekday() + 1) % 7
    if sun_idx == 0 and any(current_week):
        weeks.append(current_week)
        current_week = [None] * 7
    current_week[sun_idx] = d
if any(current_week):
    weeks.append(current_week)

NUM_WEEKS = len(weeks)

# Canvas & ring geometry
W, H = 720, 590
TITLEBAR_H = 30
CX, CY = W / 2, (H + TITLEBAR_H) / 2 - 14
R_INNER = 112.0
RING_STEP = 17.5
RING_GAP = 3.0
SPOKE_GAP_DEG = 0.75

SWEEP_DUR = 3.2  # seconds for the radar hand to sweep the full year


def polar(r: float, angle_deg: float):
    # -90 deg puts week 0 at 12 o'clock and sweeps clockwise
    rad = math.radians(angle_deg - 90.0)
    return CX + r * math.cos(rad), CY + r * math.sin(rad)


def arc_tile_path(r_in: float, r_out: float, a0: float, a1: float) -> str:
    x0, y0 = polar(r_out, a0)
    x1, y1 = polar(r_out, a1)
    x2, y2 = polar(r_in, a1)
    x3, y3 = polar(r_in, a0)
    return (
        f"M {x0:.2f} {y0:.2f} "
        f"A {r_out:.2f} {r_out:.2f} 0 0 1 {x1:.2f} {y1:.2f} "
        f"L {x2:.2f} {y2:.2f} "
        f"A {r_in:.2f} {r_in:.2f} 0 0 0 {x3:.2f} {y3:.2f} Z"
    )


parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
    f'viewBox="0 0 {W} {H}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">',
    "<defs>"
    f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
    f'<stop offset="0" stop-color="{BG2}"/><stop offset="1" stop-color="{BG}"/>'
    "</linearGradient>"
    '<radialGradient id="centerGlow" cx="50%" cy="50%" r="50%">'
    '<stop offset="0%" stop-color="#39d353" stop-opacity="0.10"/>'
    '<stop offset="70%" stop-color="#39d353" stop-opacity="0.02"/>'
    '<stop offset="100%" stop-color="#39d353" stop-opacity="0"/>'
    "</radialGradient>"
    '<filter id="handGlow" x="-30%" y="-30%" width="160%" height="160%">'
    '<feGaussianBlur stdDeviation="2.5" result="blur"/>'
    "<feMerge><feMergeNode in=\"blur\"/><feMergeNode in=\"SourceGraphic\"/></feMerge>"
    "</filter>"
    "</defs>",
    # Terminal window frame
    f'<rect width="{W}" height="{H}" rx="12" fill="url(#bg)"/>',
    f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="none" stroke="{FRAME}" stroke-width="1"/>',
    f'<line x1="0" y1="{TITLEBAR_H}" x2="{W}" y2="{TITLEBAR_H}" stroke="{FRAME}"/>',
]

# macOS window dots + title
for i, col in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
    parts.append(f'<circle cx="{20 + i * 16}" cy="{TITLEBAR_H / 2}" r="5" fill="{col}"/>')
parts.append(
    f'<text x="{W / 2}" y="{TITLEBAR_H / 2 + 4}" fill="{TITLE_TEXT}" font-size="12" '
    f'text-anchor="middle">avrojitduttaj@github: ~$ ./contributions.sh</text>'
)

# Subtle center ambient glow + inner/outer guide circles
r_outer_edge = R_INNER + 7 * RING_STEP
parts.append(f'<circle cx="{CX}" cy="{CY}" r="{R_INNER - 4:.1f}" fill="url(#centerGlow)"/>')
parts.append(
    f'<circle cx="{CX}" cy="{CY}" r="{R_INNER - 8:.1f}" '
    f'fill="none" stroke="{FRAME}" stroke-width="1" opacity="0.65"/>'
)
parts.append(
    f'<circle cx="{CX}" cy="{CY}" r="{r_outer_edge + 10:.1f}" '
    f'fill="none" stroke="{FRAME}" stroke-width="1" stroke-dasharray="3 5" opacity="0.6"/>'
)

# Month labels & tick marks around the outside (deduplicated at 12 o'clock seam)
seen_months = set()
placed_angles = []
deg_per_week = 360.0 / NUM_WEEKS
for wi, wk in enumerate(weeks):
    first_day = next((d for d in wk if d), None)
    if not first_day:
        continue
    ym = first_day["date"][:7]
    if ym not in seen_months:
        seen_months.add(ym)
        angle = wi * deg_per_week + deg_per_week / 2
        # Skip label if too close to an existing one (prevents Dec/Dec overlap at 12 o'clock)
        too_close = any(
            min(abs(angle - pa), 360.0 - abs(angle - pa)) < 18.0
            for pa in placed_angles
        )
        if too_close:
            continue
        placed_angles.append(angle)
        mon_label = datetime.strptime(ym, "%Y-%m").strftime("%b")
        tx0, ty0 = polar(r_outer_edge + 6, angle)
        tx1, ty1 = polar(r_outer_edge + 12, angle)
        parts.append(
            f'<line x1="{tx0:.1f}" y1="{ty0:.1f}" x2="{tx1:.1f}" y2="{ty1:.1f}" '
            f'stroke="{MUTED}" stroke-width="1" opacity="0.5"/>'
        )
        lx, ly = polar(r_outer_edge + 26, angle)
        parts.append(
            f'<text x="{lx:.1f}" y="{ly + 4:.1f}" fill="{MUTED}" font-size="10.5" '
            f'text-anchor="middle">{mon_label}</text>'
        )

# Draw curved arc tiles (7 rings x NUM_WEEKS spokes)
for wi, wk in enumerate(weeks):
    a0 = wi * deg_per_week + SPOKE_GAP_DEG / 2
    a1 = (wi + 1) * deg_per_week - SPOKE_GAP_DEG / 2
    delay = (wi / NUM_WEEKS) * SWEEP_DUR

    for di, day in enumerate(wk):
        if not day:
            continue
        r_in = R_INNER + di * RING_STEP
        r_out = r_in + RING_STEP - RING_GAP
        level = max(0, min(4, day["level"]))
        color = PALETTE[level]
        path_d = arc_tile_path(r_in, r_out, a0, a1)

        if STATIC:
            parts.append(f'<path d="{path_d}" fill="{color}"/>')
        else:
            parts.append(
                f'<path d="{path_d}" fill="{color}" opacity="0">'
                f'<title>{day["date"]}: {day["count"]} contributions</title>'
                f'<animate attributeName="opacity" from="0" to="1" '
                f'begin="{delay:.3f}s" dur="0.22s" fill="freeze"/>'
                f"</path>"
            )

# Sweeping radar hand (fades out after finishing one lap)
if not STATIC:
    parts.append(
        f'<line x1="{CX}" y1="{CY - R_INNER + 10:.1f}" x2="{CX}" y2="{CY - r_outer_edge - 6:.1f}" '
        f'stroke="{ACCENT}" stroke-width="2" stroke-linecap="round" filter="url(#handGlow)" opacity="0.95">'
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {CX} {CY}" to="360 {CX} {CY}" dur="{SWEEP_DUR:.2f}s" fill="freeze"/>'
        f'<animate attributeName="opacity" values="0.95;0.95;0" keyTimes="0;0.94;1" '
        f'dur="{SWEEP_DUR + 0.3:.2f}s" fill="freeze"/>'
        f"</line>"
    )

# Center readout
parts.append(
    f'<text x="{CX}" y="{CY - 12}" fill="{TEXT}" font-size="32" font-weight="700" '
    f'text-anchor="middle">{total:,}</text>'
)
parts.append(
    f'<text x="{CX}" y="{CY + 9}" fill="{MUTED}" font-size="11.5" '
    f'text-anchor="middle">contributions · last year</text>'
)
parts.append(
    f'<text x="{CX}" y="{CY + 29}" fill="{ACCENT}" font-size="11" '
    f'text-anchor="middle">streak {cur_streak}d · best {long_streak}d</text>'
)

# Bottom legend + best day footer
foot_y = H - 20
parts.append(
    f'<text x="24" y="{foot_y}" fill="{MUTED}" font-size="11">'
    f'peak: <tspan fill="{TEXT}">{best_day["date"]}</tspan> ({best_day["count"]} commits)</text>'
)
parts.append(
    f'<text x="{CX}" y="{foot_y}" fill="{MUTED}" font-size="10.5" text-anchor="middle">'
    f'rings: Sun → Sat</text>'
)

lx = W - 150
parts.append(f'<text x="{lx - 8}" y="{foot_y}" fill="{MUTED}" font-size="10.5" text-anchor="end">Less</text>')
for i, col in enumerate(PALETTE):
    parts.append(f'<rect x="{lx + i * 16}" y="{foot_y - 10}" width="12" height="12" rx="2.5" fill="{col}"/>')
parts.append(f'<text x="{lx + len(PALETTE) * 16 + 4}" y="{foot_y}" fill="{MUTED}" font-size="10.5">More</text>')

parts.append("</svg>")

svg = "".join(parts)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print(f"wrote {OUT} ({len(svg)} bytes)")
