#!/usr/bin/env python3
"""Draw the GitHub contribution calendar as ASCII and put it in README.md.

Reads the public calendar at github.com/users/<user>/contributions (no token
needed) and replaces everything between the ascii-graph markers in README.md.
Standard library only, so the workflow needs no `pip install`.

    python3 scripts/ascii_graph.py            # update README.md
    python3 scripts/ascii_graph.py --print    # only print the block
"""
import datetime as dt
import html
import re
import sys
import urllib.request
from pathlib import Path

USER = "PM-KIRILL"
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- ascii-graph:start -->", "<!-- ascii-graph:end -->"
SHADES = "·░▒▓█"  # GitHub's levels 0..4
PROMPT = "<b>kirill@pm-kirill:~$</b>"


def fetch(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "ascii-graph", "X-Requested-With": "XMLHttpRequest"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def parse(page):
    """Returns {date: (level, count)} and the yearly total."""
    counts = {}
    for target, label in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"\s*(\d+)\s+contribution", label)
        counts[target] = int(m.group(1)) if m else 0
    days = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        date = re.search(r'data-date="([\d-]+)"', tag)
        level = re.search(r'data-level="(\d)"', tag)
        ident = re.search(r'id="([^"]+)"', tag)
        if date and level:
            day = dt.date.fromisoformat(date.group(1))
            days[day] = (int(level.group(1)), counts.get(ident.group(1) if ident else "", 0))
    total = re.search(r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)', page)
    total = int(total.group(1).replace(",", "")) if total else sum(c for _, c in days.values())
    return days, total


def streaks(days):
    longest = run = 0
    for day in sorted(days):
        run = run + 1 if days[day][1] > 0 else 0
        longest = max(longest, run)
    current = 0
    ordered = sorted(days, reverse=True)
    if ordered and days[ordered[0]][1] == 0:
        ordered = ordered[1:]  # today may simply not have started yet
    for day in ordered:
        if days[day][1] == 0:
            break
        current += 1
    return longest, current


def render(days, total):
    first, last = min(days), max(days)
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # back to Sunday
    weeks = (last - start).days // 7 + 1

    # month labels above the first week of each month, never overlapping
    label_row = [" "] * weeks
    starts = [w for w in range(weeks) if (start + dt.timedelta(weeks=w)).day <= 7]
    if starts and starts[0] >= 4:
        starts.insert(0, 0)  # the partial first month has room for its own label
    free_from = 0
    for w in starts:
        sunday = start + dt.timedelta(weeks=w)
        if w >= free_from and w + 3 <= weeks:
            name = sunday.strftime("%b")
            label_row[w:w + 3] = list(name)
            free_from = w + 4

    names = ["   ", "Mon", "   ", "Wed", "   ", "Fri", "   "]
    lines = ["      " + "".join(label_row).rstrip()]
    for wd in range(7):
        row = []
        for w in range(weeks):
            day = start + dt.timedelta(weeks=w, days=wd)
            row.append(SHADES[days[day][0]] if day in days else " ")
        lines.append(f"  {names[wd]} " + "".join(row).rstrip())

    longest, current = streaks(days)
    best_day, (_, best) = max(days.items(), key=lambda kv: kv[1][1])
    legend = "less " + " ".join(SHADES) + " more"
    lines += [
        "",
        f"  {legend}" + f"{total} contributions in the last year".rjust(weeks + 6 - len(legend) - 2),
        "",
        f"  longest streak .. {longest} day{'s' * (longest != 1)}",
        f"  current streak .. {current} day{'s' * (current != 1)}",
        f"  best day ........ {best_day.isoformat()} ({best} contribution{'s' * (best != 1)})",
        f"  updated ......... {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC",
    ]
    body = "\n".join(html.escape(line, quote=False) for line in lines)
    return f"<pre>\n{PROMPT} ./contrib --ascii --last-year\n\n{body}\n</pre>"


def main():
    days, total = parse(fetch(USER))
    if not days:
        sys.exit("no contribution days found: the calendar page changed?")
    block = render(days, total)
    if "--print" in sys.argv:
        print(block)
        return
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        sys.exit(f"markers {START} / {END} not found in {README}")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    README.write_text(f"{head}{START}\n{block}\n{END}{tail}", encoding="utf-8")


if __name__ == "__main__":
    main()
