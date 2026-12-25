#!/usr/bin/env python3
"""Build the calendar subscription feeds and the embed widget's data from holidays.json.

Outputs (all served by GitHub Pages):
  calendar/obscure-holidays.ics      one featured holiday a day (the first holiday listed for each date)
  calendar/obscure-holidays-all.ics  every holiday (2-3 most days)
  embed/days.json                    compact data for embed/today.js

Fixed-date holidays repeat yearly (RRULE), so the feeds never run out. Floating holidays
(Thanksgiving, Tight Ends Day...) are written as single events for this year + the next 4,
so rerun this whenever holidays change (update_holidays_from_firebase.sh does) or at least yearly.
"""
import datetime as dt
import json
import pathlib

from generate_sitemaps import resolve_date_rule

ROOT = pathlib.Path(__file__).resolve().parent
SITE = "https://www.obscureholidaycalendar.com"
YEARS_AHEAD = 5
FIRST_YEAR = 2026  # fixed holidays start here (old enough that nobody sees gaps)
EXTRAS = ("Play today's Holidle: https://www.obscureholidaycalendar.com/play/?utm_source=calendar" + "\n"
          "Today's Puzzle Otters puzzles: https://puzzleotters.com/daily?utm_source=calendar")


def first_sentence(text, limit=240):
    text = " ".join((text or "").split())
    for end in (". ", "! ", "? "):
        i = text.find(end)
        if 0 < i < limit:
            return text[: i + 1]
    return text[:limit].rsplit(" ", 1)[0] + "…" if len(text) > limit else text


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    """RFC 5545: lines over 75 octets continue on the next line after a space."""
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur.decode("utf-8"))
            cur = b""
        cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n ".join(out)


def event(uid, start, h, rrule=None):
    url = f"{SITE}/holiday/{h['slug']}/?utm_source=calendar&utm_medium=ics&utm_campaign=subscribe"
    nxt = start + dt.timedelta(days=1)
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}@obscureholidaycalendar.com",
        f"DTSTAMP:{STAMP}",
        f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
        f"DTEND;VALUE=DATE:{nxt:%Y%m%d}",
    ]
    if rrule:
        lines.append(rrule)
    lines += [
        f"SUMMARY:{esc((h.get('emoji') or '').strip() + ' ' + h['name']).strip()}",
        f"DESCRIPTION:{esc(first_sentence(h.get('description')) + chr(10) + chr(10) + 'Story, fun facts and ways to celebrate: ' + url + chr(10) + chr(10) + EXTRAS)}",
        f"URL:{url}",
        "TRANSP:TRANSPARENT",  # all-day "free" so it never blocks your schedule
        "END:VEVENT",
    ]
    return lines


def calendar(name, desc, events):
    head = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Obscure Holiday Calendar//Holiday feed//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{esc(name)}",
        f"X-WR-CALDESC:{esc(desc)}",
        "X-WR-TIMEZONE:America/New_York",
        "REFRESH-INTERVAL;VALUE=DURATION:P1D",
        "X-PUBLISHED-TTL:P1D",
    ]
    return "\r\n".join(fold(l) for l in head + events + ["END:VCALENDAR"]) + "\r\n"


def main():
    global STAMP
    data = json.loads((ROOT / "holidays.json").read_text())
    STAMP = "20261223T000000Z"  # fixed so reruns only change the file when holidays change
    this_year = dt.date.today().year

    featured, every = [], []
    days = {}
    for mmdd, items in sorted(data["holidays"].items()):
        m, d = map(int, mmdd.split("-"))
        year = FIRST_YEAR
        while True:  # 02-29 needs a leap year to start on
            try:
                start = dt.date(year, m, d)
                break
            except ValueError:
                year += 1
        rrule = "RRULE:FREQ=YEARLY" if (m, d) != (2, 29) else "RRULE:FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=29"
        for i, h in enumerate(items):
            if not h.get("slug") or not h.get("name"):
                continue
            ev = event(f"{h['slug']}-{mmdd}", start, h, rrule)
            every += ev
            if i == 0:
                featured += ev
            days.setdefault(mmdd, []).append([h["name"], (h.get("emoji") or "").strip(), h["slug"]])

    floating = {}
    for slug, h in data.get("floatingHolidays", {}).items():
        h = dict(h, slug=h.get("slug") or slug)
        if not h.get("name"):
            continue
        for y in range(this_year, this_year + YEARS_AHEAD):
            md = resolve_date_rule(h.get("dateRule"), y)
            if not md:
                continue
            start = dt.date(y, *md)
            ev = event(f"{h['slug']}-{y}", start, h)
            every += ev
            featured += ev
            floating.setdefault(start.isoformat(), []).append([h["name"], (h.get("emoji") or "").strip(), h["slug"]])

    cal = ROOT / "calendar"
    cal.mkdir(exist_ok=True)
    (cal / "obscure-holidays.ics").write_bytes(calendar(
        "Obscure Holidays",
        "One weird, fun or obscure holiday every day, from obscureholidaycalendar.com",
        featured).encode("utf-8"))
    (cal / "obscure-holidays-all.ics").write_bytes(calendar(
        "Obscure Holidays (all)",
        "Every weird, fun and obscure holiday, 2-3 a day, from obscureholidaycalendar.com",
        every).encode("utf-8"))

    emb = ROOT / "embed"
    emb.mkdir(exist_ok=True)
    (emb / "days.json").write_text(json.dumps({"d": days, "f": dict(sorted(floating.items()))},
                                              ensure_ascii=False, separators=(",", ":")))
    n_feat = sum(1 for l in featured if l == "BEGIN:VEVENT")
    n_all = sum(1 for l in every if l == "BEGIN:VEVENT")
    print(f"feeds: {n_feat} featured events, {n_all} total; embed: {len(days)} days, {len(floating)} floating dates")


if __name__ == "__main__":
    main()
