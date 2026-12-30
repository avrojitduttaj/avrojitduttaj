"""
Generate a neofetch-style profile info card SVG (info-card.svg) that matches
avrojit-ascii.svg in palette, typography, and SMIL animation style.

Usage:
    python scripts/make_info_card.py
    $env:STATIC="1"; python scripts/make_info_card.py   # frozen preview
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "info-card.svg")
STATIC = bool(os.environ.get("STATIC"))

# Match avrojit-ascii.svg palette
BG = "#0d1117"
BG2 = "#111722"
FRAME = "#30363d"
TITLE_TEXT = "#7d8590"
INK = "#c9d1d9"
MUTED = "#8b949e"

ACCENT_BLUE = "#58a6ff"
ACCENT_GREEN = "#3fb950"
ACCENT_PURPLE = "#bc8cff"
ACCENT_AMBER = "#d29922"
ACCENT_CYAN = "#39c5cf"

# Card layout
W = 580
PAD = 22
TITLEBAR_H = 30
LINE_H = 23
SECTION_GAP = 12

# Profile story (keep stats out — the contribution graph handles numbers)
HEADER_USER = "avrojitduttaj@github"
HEADER_RULE = "───────────────────────"

ROWS = [
    ("Now", "SWE Intern @ GetCollab · B.Tech IT '29 @ DJSCE", ACCENT_BLUE),
    ("Prev", "Top DJSCE Contributor @ GSSoC '26 · Hacktoberfest '26", ACCENT_GREEN),
    ("Stack", "Python · Go · TypeScript · Next.js · FastAPI · Postgres", ACCENT_PURPLE),
    ("AI/ML", "LangChain · Ollama · Gemma · Whisper · pgvector · Temporal", ACCENT_CYAN),
    ("Focus", "Local-first AI agents, backend systems & open source", ACCENT_AMBER),
]

HIGHLIGHTS_TITLE = "Highlights"
HIGHLIGHTS = [
    ("• NecroGit", "legacy code & git-history AST analyzer"),
    ("• ReplyLater", "local-first email triage & Temporal workflows"),
    ("• CashFlowLens", "privacy-first AI cash-flow copilot (Gemma 3)"),
    ("• GrassRoute", "outdoor discovery & OSM/Valhalla mission engine"),
    ("• HearthLore", "family recipes & oral-history preservation"),
]

SWATCHES = ["#ff5f56", "#ffbd2e", "#27c93f", "#58a6ff", "#bc8cff", "#39c5cf", "#c9d1d9", "#484f58"]

# Compute dynamic height
body_top = TITLEBAR_H + 26
header_h = LINE_H * 2 + 4
rows_h = len(ROWS) * LINE_H
highlights_h = SECTION_GAP + LINE_H + len(HIGHLIGHTS) * (LINE_H - 1)
swatches_h = SECTION_GAP + 24
H = body_top + header_h + rows_h + highlights_h + swatches_h + PAD


def anim_attrs(delay: float, y_from: float, y_to: float) -> str:
    """Return SMIL fade + slight slide-up animation elements."""
    if STATIC:
        return ""
    return (
        f'<animate attributeName="opacity" from="0" to="1" '
        f'begin="{delay:.2f}s" dur="0.35s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" '
        f'from="0 {y_from:.1f}" to="0 {y_to:.1f}" '
        f'begin="{delay:.2f}s" dur="0.35s" fill="freeze"/>'
    )


def group_open(delay: float) -> str:
    if STATIC:
        return "<g>"
    return f'<g opacity="0">{anim_attrs(delay, 6, 0)}'


parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
    f'viewBox="0 0 {W} {H}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">',
    '<defs>'
    f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
    f'<stop offset="0" stop-color="{BG2}"/><stop offset="1" stop-color="{BG}"/>'
    f'</linearGradient></defs>',
    # Window frame
    f'<rect width="{W}" height="{H}" rx="12" fill="url(#bg)"/>',
    f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="none" stroke="{FRAME}" stroke-width="1"/>',
    f'<line x1="0" y1="{TITLEBAR_H}" x2="{W}" y2="{TITLEBAR_H}" stroke="{FRAME}"/>',
]

# macOS window dots + title
for i, col in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
    parts.append(f'<circle cx="{PAD + i * 16}" cy="{TITLEBAR_H / 2}" r="5" fill="{col}"/>')
parts.append(
    f'<text x="{W / 2}" y="{TITLEBAR_H / 2 + 4}" fill="{TITLE_TEXT}" font-size="12" '
    f'text-anchor="middle">avrojitduttaj@github: ~$ neofetch</text>'
)

# Header: user@host + rule
y = body_top
parts.append(group_open(0.05))
parts.append(
    f'<text x="{PAD}" y="{y}" fill="{ACCENT_BLUE}" font-size="13.5" font-weight="700">'
    f'{html.escape(HEADER_USER)}</text>'
)
y += LINE_H - 4
parts.append(
    f'<text x="{PAD}" y="{y}" fill="{FRAME}" font-size="12">'
    f'{html.escape(HEADER_RULE)}</text>'
)
parts.append("</g>")

# Info rows
y += LINE_H + 4
KEY_X = PAD
VAL_X = PAD + 74
for idx, (key, val, col) in enumerate(ROWS):
    delay = 0.14 + idx * 0.08
    parts.append(group_open(delay))
    parts.append(
        f'<text x="{KEY_X}" y="{y}" fill="{col}" font-size="12.5" font-weight="700">'
        f'{html.escape(key)}</text>'
    )
    parts.append(
        f'<text x="{KEY_X + 54}" y="{y}" fill="{MUTED}" font-size="12.5">:</text>'
    )
    parts.append(
        f'<text x="{VAL_X}" y="{y}" fill="{INK}" font-size="12.2">'
        f'{html.escape(val)}</text>'
    )
    parts.append("</g>")
    y += LINE_H

# Highlights section
y += SECTION_GAP
parts.append(group_open(0.56))
parts.append(
    f'<text x="{PAD}" y="{y}" fill="{ACCENT_PURPLE}" font-size="13" font-weight="700">'
    f'{html.escape(HIGHLIGHTS_TITLE)}</text>'
)
parts.append("</g>")
y += LINE_H

for idx, (name, desc) in enumerate(HIGHLIGHTS):
    delay = 0.64 + idx * 0.07
    parts.append(group_open(delay))
    parts.append(
        f'<text x="{PAD}" y="{y}" fill="{ACCENT_GREEN}" font-size="12.2" font-weight="600">'
        f'{html.escape(name)}</text>'
    )
    parts.append(
        f'<text x="{PAD + 118}" y="{y}" fill="{MUTED}" font-size="12">'
        f'— {html.escape(desc)}</text>'
    )
    parts.append("</g>")
    y += LINE_H - 1

# Terminal color swatches
y += SECTION_GAP
parts.append(group_open(1.02))
for i, col in enumerate(SWATCHES):
    parts.append(
        f'<rect x="{PAD + i * 26}" y="{y}" width="18" height="14" rx="3" fill="{col}"/>'
    )
parts.append("</g>")

parts.append("</svg>")

svg = "".join(parts)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print(f"wrote {OUT} ({len(svg)} bytes)")
