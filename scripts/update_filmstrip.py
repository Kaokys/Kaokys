"""Render the profile filmstrip from GitHub's public contribution calendar."""

import calendar
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

CALENDAR_URL = "https://github.com/users/Kaokys/contributions"
OUTPUT = Path(__file__).resolve().parent.parent / "activity-filmstrip.svg"
COLORS = ("#353044", "#67577a", "#9b83ab", "#cab0d5", "#f4dfff")


class ContributionCalendar(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.days: dict[date, int] = {}
        self.heading: list[str] = []
        self.in_heading = False
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h2" and attrs.get("id") == "js-contribution-activity-description":
            self.in_heading = True
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            day = date.fromisoformat(attrs["data-date"])
            level = int(attrs["data-level"])
            if day in self.days or not 0 <= level < len(COLORS):
                raise ValueError("Unexpected calendar cell")
            self.days[day] = level

    def handle_endtag(self, tag):
        if tag == "h2":
            self.in_heading = False

    def handle_data(self, data):
        if self.in_heading:
            self.heading.append(data)

    def activity(self):
        total = re.search(r"([\d,]+)\s+contributions?\b", " ".join(self.heading))
        days = sorted(self.days.items())
        if not total or not 360 <= len(days) <= 373:
            raise ValueError("GitHub did not return a complete calendar")
        if (days[-1][0] - days[0][0]).days != len(days) - 1:
            raise ValueError("GitHub calendar is missing dates")
        return days, total[1]


def render_filmstrip(days: list[tuple[date, int]], total: str) -> str:
    first = days[0][0]
    last = days[-1][0]
    ending = f"{calendar.month_abbr[last.month]} {last.day}, {last.year}"
    initial_weekday = (first.weekday() + 1) % 7
    cells = []
    months = []
    for day, level in days:
        week, weekday = divmod((day - first).days + initial_weekday, 7)
        x = 63 + week * 13.7
        y = 67 + weekday * 13
        cells.append(f'<rect x="{x:.2f}" y="{y}" width="10.6" height="10.4" rx="1.6" fill="{COLORS[level]}"/>')
        if day.day == 1 and 1 < week < 51:
            months.append(f'<text x="{x:.2f}" y="51">{calendar.month_abbr[day.month]}</text>')
    legend = [
        f'<rect x="{728 + index * 18}" y="181" width="12" height="12" rx="1.5" fill="{color}" stroke="#796e86" stroke-width=".6"/>'
        for index, color in enumerate(COLORS)
    ]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="210" viewBox="0 0 880 210" role="img" aria-labelledby="title desc">
<title id="title">Activity Filmstrip</title><desc id="desc">{total} GitHub contributions in the calendar ending {ending}.</desc>
<defs><pattern id="perforations" width="19" height="4" patternUnits="userSpaceOnUse"><rect x="5" width="8" height="4" rx="1" fill="#8b7ca0"/></pattern></defs>
<rect x=".5" y=".5" width="879" height="209" fill="#211d2c" stroke="#796e86"/>
<rect x="1" y="57" width="878" height="109" fill="#17131e"/>
<path d="M1 57h878v4H1zm0 105h878v4H1z" fill="url(#perforations)"/>
<g font-family="Segoe UI, sans-serif" fill="#f8f4ee">
  <text x="23" y="31" font-family="Consolas, monospace" font-size="19" font-weight="700">ACTIVITY FILMSTRIP</text>
  <text x="857" y="31" text-anchor="end" font-size="16">{total} contributions</text>
</g>
<g font-family="Segoe UI, sans-serif" font-size="13" fill="#d5cbdc">
  {"".join(months)}
  <text x="23" y="89">Mon</text><text x="23" y="115">Wed</text><text x="23" y="141">Fri</text>
  <text x="23" y="191">Public activity · {ending}</text>
  <text x="698" y="191">Less</text><text x="824" y="191">More</text>
</g>
{"".join(cells)}
{"".join(legend)}
</svg>
"""


def main() -> None:
    request = Request(CALENDAR_URL, headers={"User-Agent": "Kaokys profile contribution filmstrip"})
    with urlopen(request, timeout=30) as response:
        calendar_html = response.read(2_000_000).decode("utf-8")
    days, total = ContributionCalendar(calendar_html).activity()
    OUTPUT.write_text(render_filmstrip(days, total), encoding="utf-8", newline="\n")
    print(f"Rendered {len(days)} days through {days[-1][0]} ({total} public contributions)")


if __name__ == "__main__":
    main()
