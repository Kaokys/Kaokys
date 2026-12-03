"""Render the profile filmstrip from GitHub's public contribution calendar."""

import calendar
import re
from base64 import b64encode
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

CALENDAR_URL = "https://github.com/users/Kaokys/contributions"
OUTPUT = Path(__file__).resolve().parent.parent / "activity-filmstrip.svg"
FONT = Path(__file__).with_name("fonts") / "MonaSansVF.woff2"
LEVELS = range(5)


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
            if day in self.days or level not in LEVELS:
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
    font = b64encode(FONT.read_bytes()).decode("ascii")
    cells = []
    months = []
    for day, level in days:
        week, weekday = divmod((day - first).days + initial_weekday, 7)
        x = 63 + week * 13.7
        y = 67 + weekday * 13
        cells.append(f'<rect x="{x:.2f}" y="{y}" width="10.6" height="10.4" rx="1.6" class="level-{level}"/>')
        if day.day == 1 and 1 < week < 51:
            months.append(f'<text x="{x:.2f}" y="51">{calendar.month_abbr[day.month]}</text>')
    legend = [
        f'<rect x="{728 + index * 18}" y="181" width="12" height="12" rx="1.5" class="level-{index}"/>'
        for index in LEVELS
    ]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="210" viewBox="0 0 880 210" role="img" aria-labelledby="title desc">
<title id="title">Activity Filmstrip</title><desc id="desc">{total} GitHub contributions in the calendar ending {ending}.</desc>
<style>
  @font-face {{
    font-family: "Mona Sans VF";
    src: url("data:font/woff2;base64,{font}") format("woff2");
    font-weight: 200 900;
  }}
  :root {{
    color-scheme: light dark;
    font-family: "Mona Sans VF", -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    --surface: #fff;
    --strip: #f6f8fa;
    --border: #d1d9e0;
    --foreground: #1f2328;
    --muted: #59636e;
    --cell-outline: #1f23280d;
    --level-0: #eff2f5;
    --level-1: #aceebb;
    --level-2: #4ac26b;
    --level-3: #2da44e;
    --level-4: #116329;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --surface: #0d1117;
      --strip: #151b23;
      --border: #3d444d;
      --foreground: #f0f6fc;
      --muted: #9198a1;
      --cell-outline: #0104090d;
      --level-0: #151b23;
      --level-1: #033a16;
      --level-2: #196c2e;
      --level-3: #2ea043;
      --level-4: #56d364;
    }}
  }}
  .surface {{ fill: var(--surface); stroke: var(--border); }}
  .strip {{ fill: var(--strip); }}
  .perforation {{ fill: var(--border); }}
  .heading {{ fill: var(--foreground); }}
  .labels {{ fill: var(--muted); }}
  .cells rect {{ stroke: var(--cell-outline); }}
  .level-0 {{ fill: var(--level-0); }}
  .level-1 {{ fill: var(--level-1); }}
  .level-2 {{ fill: var(--level-2); }}
  .level-3 {{ fill: var(--level-3); }}
  .level-4 {{ fill: var(--level-4); }}
</style>
<defs><pattern id="perforations" width="19" height="4" patternUnits="userSpaceOnUse"><rect x="5" width="8" height="4" rx="1" class="perforation"/></pattern></defs>
<rect x=".5" y=".5" width="879" height="209" class="surface"/>
<rect x="1" y="57" width="878" height="109" class="strip"/>
<path d="M1 57h878v4H1zm0 105h878v4H1z" fill="url(#perforations)"/>
<g class="heading">
  <text x="23" y="31" font-size="19" font-weight="600">Activity Filmstrip</text>
  <text x="857" y="31" text-anchor="end" font-size="16">{total} contributions</text>
</g>
<g class="labels" font-size="13">
  {"".join(months)}
  <text x="23" y="89">Mon</text><text x="23" y="115">Wed</text><text x="23" y="141">Fri</text>
  <text x="23" y="191">Public activity · {ending}</text>
  <text x="698" y="191">Less</text><text x="824" y="191">More</text>
</g>
<g class="cells">
{"".join(cells)}
{"".join(legend)}
</g>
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
