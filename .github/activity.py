"""Refresh the profile chart using GitHub CLI and the standard library."""
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def api(*args):
    return json.loads(subprocess.check_output(["gh", "api", *args]))


today = datetime.now(timezone.utc).date()
months = [today.replace(year=today.year + (i // 12), month=i % 12 + 1, day=1)
          for i in range(today.month - 12, today.month)]
query = """
query($start: DateTime!, $end: DateTime!) {
  user(login: "lzhgus") {
    contributionsCollection(from: $start, to: $end) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""
data = api("graphql", "-f", "query=" + query, "-f", f"start={months[0]}T00:00:00Z",
           "-f", f"end={today}T23:59:59Z")
weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
counts = Counter()
active = 0
for week in weeks:
    for day in week["contributionDays"]:
        count = day["contributionCount"]
        counts[day["date"][:7]] += count
        active += count > 0

pages = api("--paginate", "--slurp", "users/lzhgus/repos?type=owner&per_page=100")
stars = sum(repo["stargazers_count"] for page in pages for repo in page if not repo["fork"])
values = [counts[m.strftime("%Y-%m")] for m in months]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="300" viewBox="0 0 840 300">',
       '<rect width="840" height="300" rx="16" fill="#edf7f4"/>',
       '<g font-family="Arial, sans-serif" fill="#102f41" font-size="21">']
for x, number, label in [(30, sum(values), "Contributions"), (315, active, "Active days"),
                         (577, stars, "Stars · non-forks")]:
    svg.append(f'<text x="{x}" y="49" font-size="34" font-weight="bold">{number:,}</text>'
               f'<text x="{x}" y="75" fill="#375765">{label}</text>')
svg.append(f'<text x="30" y="114" fill="#215d60">Monthly contributions · {months[0]:%b %Y} – {today:%b %d, %Y} UTC</text>')
for i, (month, value) in enumerate(zip(months, values)):
    x = 62 + 65 * i
    height = round(101 * value / max(1, max(values)))
    color = "#18567a" if i == 11 else "#46a497"
    svg.append(f'<rect x="{x-21}" y="{252-height}" width="42" height="{height}" rx="4" fill="{color}"/>'
               f'<text x="{x}" y="{243-height}" text-anchor="middle">{value}</text>'
               f'<text x="{x}" y="280" text-anchor="middle" fill="#375765">{month:%b}</text>')
svg.append("</g></svg>")
Path("assets/activity.svg").write_text("\n".join(svg) + "\n")
