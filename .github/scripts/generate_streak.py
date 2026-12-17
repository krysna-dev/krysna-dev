
from datetime import date, timedelta
from html import escape
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
import os
import re
import time

USERNAME = "krysna-dev"
OUTPUT = "profile/streak.svg"


def fetch_calendar():
    url = (
        f"https://github.com/users/{USERNAME}/contributions"
        f"?to={date.today().isoformat()}"
    )

    request = Request(
        url,
        headers={
            "User-Agent": "KRYSNA-GitHub-Streak/1.0",
            "Accept": "image/svg+xml",
        },
    )

    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                return response.read()
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


def get_contributions(svg):
    root = ET.fromstring(svg)
    contributions = {}

    for element in root.iter():
        if element.tag.split("}")[-1] != "rect":
            continue

        day = element.get("data-date")
        if not day:
            continue

        count = element.get("data-count")

        if count is None:
            label = element.get("aria-label", "")
            match = re.search(r"(\d+)\s+contributions?", label, re.I)

            if match:
                count = match.group(1)
            elif "no contributions" in label.lower():
                count = "0"
            else:
                continue

        try:
            contributions[date.fromisoformat(day)] = int(count)
        except ValueError:
            continue

    if len(contributions) < 300:
        raise ValueError(
            f"Only {len(contributions)} contribution dates found. "
            "Refusing to generate an unreliable card."
        )

    return contributions


def calculate_streaks(data):
    first = min(data)
    last = max(data)

    days = {}
    current = first

    while current <= last:
        days[current] = data.get(current, 0)
        current += timedelta(days=1)

    # Longest streak
    longest = 0
    run = 0

    for count in days.values():
        if count > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    # Current streak: today is allowed to be incomplete.
    cursor = last

    if days[cursor] == 0:
        cursor -= timedelta(days=1)

    current_streak = 0

    while cursor >= first and days.get(cursor, 0) > 0:
        current_streak += 1
        cursor -= timedelta(days=1)

    return current_streak, longest, last


def create_card(current, longest, updated):
    current_unit = "DAY" if current == 1 else "DAYS"
    longest_unit = "DAY" if longest == 1 else "DAYS"

    return f'''<svg xmlns="http://www.w3.org/2000/svg"
width="520" height="154" viewBox="0 0 520 154"
role="img" aria-labelledby="title desc">

<title id="title">KRYSNA GitHub Contribution Streak</title>
<desc id="desc">Current streak: {current} days. Longest streak: {longest} days.</desc>

<rect x="1" y="1" width="518" height="152"
rx="10" fill="#0D1117" stroke="#30363D"/>

<text x="24" y="31" fill="#C9D1D9"
font-family="Arial, sans-serif" font-size="15"
font-weight="600">CONTRIBUTION STREAK</text>

<text x="24" y="83" fill="#58A6FF"
font-family="Arial, sans-serif" font-size="38"
font-weight="700">{current}</text>

<text x="24" y="108" fill="#8B949E"
font-family="Arial, sans-serif" font-size="12">
{current_unit} CURRENT STREAK</text>

<line x1="260" y1="49" x2="260" y2="119"
stroke="#30363D"/>

<text x="290" y="83" fill="#C9D1D9"
font-family="Arial, sans-serif" font-size="38"
font-weight="700">{longest}</text>

<text x="290" y="108" fill="#8B949E"
font-family="Arial, sans-serif" font-size="12">
{longest_unit} LONGEST STREAK</text>

<text x="24" y="137" fill="#6E7681"
font-family="Arial, sans-serif" font-size="10">
GitHub contribution calendar · Updated {escape(updated.isoformat())}
</text>

</svg>'''


def main():
    svg = fetch_calendar()
    data = get_contributions(svg)

    current, longest, updated = calculate_streaks(data)

    os.makedirs("profile", exist_ok=True)

    temporary = OUTPUT + ".tmp"

    with open(temporary, "w", encoding="utf-8") as file:
        file.write(create_card(current, longest, updated))

    os.replace(temporary, OUTPUT)

    print(f"Current streak: {current} days")
    print(f"Longest streak: {longest} days")
    print(f"Updated: {updated}")


if __name__ == "__main__":
    main()
