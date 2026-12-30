"""
Fetch public GitHub contribution calendar for a user without a token.
Writes data/contributions.json with raw days + derived stats.

Usage:
    python scripts/fetch_contributions.py [username]
"""
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "contributions.json")
USERNAME = sys.argv[1] if len(sys.argv) > 1 else "avrojitduttaj"

URL = f"https://github.com/users/{USERNAME}/contributions"
HEADERS = {"User-Agent": "profile-readme-bot"}

resp = requests.get(URL, headers=HEADERS, timeout=20)
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

# Map tooltip text ("5 contributions on Jan 12th." or "No contributions on ...") by cell id
tooltips = {}
for tt in soup.find_all("tool-tip"):
    for_id = tt.get("for")
    if for_id:
        text = tt.get_text(" ", strip=True)
        m = re.match(r"(\d+)\s+contribution", text)
        tooltips[for_id] = int(m.group(1)) if m else 0

days = []
for td in soup.find_all("td", class_="ContributionCalendar-day"):
    date_str = td.get("data-date")
    if not date_str:
        continue
    level = int(td.get("data-level", 0))
    cell_id = td.get("id", "")
    count = tooltips.get(cell_id, 0)
    days.append({"date": date_str, "count": count, "level": level})

days.sort(key=lambda d: d["date"])

# Header total (GitHub's canonical count, which can differ slightly from sum of days)
total_header = soup.find("h2", id="js-contribution-activity-description")
total_from_header = None
if total_header:
    m = re.search(r"([\d,]+)\s+contribution", total_header.get_text())
    if m:
        total_from_header = int(m.group(1).replace(",", ""))

total_sum = sum(d["count"] for d in days)
total = total_from_header if total_from_header is not None else total_sum

# Derived stats: best day, longest streak, current streak, monthly totals
best_day = max(days, key=lambda d: d["count"]) if days else {"date": "", "count": 0}

longest_streak = 0
running = 0
for d in days:
    if d["count"] > 0:
        running += 1
        if running > longest_streak:
            longest_streak = running
    else:
        running = 0

# Current streak: walk backward from today (allow today to be 0 if day isn't over yet)
current_streak = 0
idx = len(days) - 1
if idx >= 0 and days[idx]["count"] == 0:
    idx -= 1
while idx >= 0 and days[idx]["count"] > 0:
    current_streak += 1
    idx -= 1

monthly = defaultdict(int)
for d in days:
    monthly[d["date"][:7]] += d["count"]

payload = {
    "username": USERNAME,
    "generated_at": datetime.utcnow().isoformat() + "Z",
    "total": total,
    "current_streak": current_streak,
    "longest_streak": longest_streak,
    "best_day": best_day,
    "monthly": dict(sorted(monthly.items())),
    "days": days,
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2)

print(
    f"wrote {OUT}: {len(days)} days, {total} contributions, "
    f"current streak {current_streak}, longest {longest_streak}"
)