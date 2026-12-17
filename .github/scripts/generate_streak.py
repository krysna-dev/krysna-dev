
from datetime import date, datetime, timedelta, timezone
from html import escape
from urllib.request import Request, urlopen
import json
import os

USERNAME = "krysna-dev"
OUTPUT = "profile/streak.svg"


def fetch_contributions():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is missing.")

    now = datetime.now(timezone.utc)
    today = now.date()
    start = today - timedelta(days=365)

    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """

    payload = {
        "query": query,
        "variables": {
            "login": USERNAME,
            "from": start.isoformat() + "T00:00:00Z",
            "to": now.isoformat(),
        },
    }

    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "KRYSNA-GitHub-Streak",
        },
        method="POST",
    )

    with urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if result.get("errors"):
        raise RuntimeError(f"GitHub API error: {result['errors']}")

    user = result.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{USERNAME}' was not found.")

    contributions = {}

    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]

    for week in weeks:
        for item in week["contributionDays"]:
            contributions[date.fromisoformat(item["date"])] = int(
                item["contributionCount"]
            )

    if len(contributions) < 300:
        raise RuntimeError("Incomplete contribution calendar received.")

    return contributions, today


def calculate_streaks(data, today):
    first = min(data)
    last = max(data)

    cursor = min(today, last)

    # If today has no contribution yet, check yesterday.
    if data.get(cursor, 0) == 0:
        cursor -= timedelta(days=1)

    current = 0

    while cursor >= first and data.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)

    longest = 0
    running = 0
    day = first

    while day <= last:
        if data.get(day, 0) > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

        day += timedelta(days=1)

    return current, longest


def create_card(current, longest, updated):
    current_unit = "DAY" if current == 1 else "DAYS"
    longest_unit = "DAY" if longest == 1 else "DAYS"

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
width="520" height="154" viewBox="0 0 520 154"
role="img" aria-labelledby="title desc">

<title id="title">KRYSNA GitHub Contribution Streak</title>
<desc id="desc">Current streak: {current} days. Longest streak: {longest} days.</desc>

<rect x="1" y="1" width="518" height="152"
rx="10" fill="#0D1117" stroke="#30363D"/>

<text x="24" y="31" fill="#C9D1D9"
font-family="Arial,sans-serif" font-size="15"
font-weight="600">CONTRIBUTION STREAK</text>

<text x="24" y="83" fill="#58A6FF"
font-family="Arial,sans-serif" font-size="38"
font-weight="700">{current}</text>

<text x="24" y="108" fill="#8B949E"
font-family="Arial,sans-serif" font-size="12">
{current_unit} CURRENT STREAK</text>

<line x1="260" y1="49" x2="260" y2="119"
stroke="#30363D"/>

<text x="290" y="83" fill="#C9D1D9"
font-family="Arial,sans-serif" font-size="38"
font-weight="700">{longest}</text>

<text x="290" y="108" fill="#8B949E"
font-family="Arial,sans-serif" font-size="12">
{longest_unit} LONGEST STREAK</text>

<text x="24" y="137" fill="#6E7681"
font-family="Arial,sans-serif" font-size="10">
GitHub contribution calendar · Updated {escape(updated.isoformat())}
</text>

</svg>"""


def main():
    data, today = fetch_contributions()

    current, longest = calculate_streaks(data, today)

    os.makedirs("profile", exist_ok=True)

    temporary = OUTPUT + ".tmp"

    with open(temporary, "w", encoding="utf-8") as file:
        file.write(create_card(current, longest, today))

    os.replace(temporary, OUTPUT)

    print(f"Current streak: {current} days")
    print(f"Longest streak: {longest} days")
    print(f"Updated: {today}")


if __name__ == "__main__":
    main()
