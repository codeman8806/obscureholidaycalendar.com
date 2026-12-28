#!/usr/bin/env python3
"""Show each holiday's tagline (Firebase `tagline`, synced into holidays.json) on its page.

For every /holiday/<slug>/ page whose holiday has a tagline:
  - the calendar page card gets it as the lead line, right under the <h1>:
        <p class="cal-tagline">Apple, pecan, or chicken pot? ...</p>   (styled in styles.css)
  - meta description = "<date sentence> <tagline>" when that fits in 160 characters, else the
    tagline alone (the title already carries the year and date); the Article/WebPage JSON-LD
    "description" stays equal to it
  - og:description and twitter:description = the tagline (punchier for link previews)
A page whose holiday has no tagline (or lost it) gets the old date-sentence description back and
no tagline line.

The description work happens inside refresh_holiday_dates.process(), so the yearly December
date refresh keeps taglines too. This script just runs that for every page at the year the
page already shows (read from its <title> or date-answer box), so it never moves a page to a new year.

Run it after every sync that brings in new taglines (update_holidays_from_firebase.sh does):
    python3 apply_taglines.py
It is idempotent: a second run changes nothing.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DESC_MAX = 160
TAGLINE_RE = re.compile(r'\n[ \t]*<p class="cal-tagline">.*?</p>', re.S)
H1_RE = re.compile(r'<h1 class="holiday-title">.*?</h1>', re.S)

_cache = None


def load_taglines():
    """{slug: tagline} from holidays.json (fixed and floating holidays)."""
    global _cache
    if _cache is None:
        data = json.loads((ROOT / "holidays.json").read_text(encoding="utf-8"))
        out = {}
        for items in data.get("holidays", {}).values():
            for h in (items if isinstance(items, list) else items.values()):
                if h and h.get("slug") and (h.get("tagline") or "").strip():
                    out.setdefault(h["slug"], " ".join(h["tagline"].split()))
        for key, h in data.get("floatingHolidays", {}).items():
            if h and (h.get("tagline") or "").strip():
                out.setdefault(h.get("slug") or key, " ".join(h["tagline"].split()))
        _cache = out
    return _cache


def describe(slug, lead, desc):
    """(meta description, social description) for a page. `lead` is the plain-text date
    sentence, `desc` the description refresh_holiday_dates would use without a tagline."""
    tagline = load_taglines().get(slug)
    if not tagline:
        return desc, desc
    combo = f"{lead} {tagline}"
    return (combo if len(combo) <= DESC_MAX else tagline), tagline


def set_card_line(s, slug):
    """Put the tagline right under the card's <h1> (or remove a stale one)."""
    s = TAGLINE_RE.sub("", s)
    tagline = load_taglines().get(slug)
    if tagline:
        line = f'\n          <p class="cal-tagline">{html.escape(tagline, quote=False)}</p>'
        s = H1_RE.sub(lambda m: m.group(0) + line, s, count=1)
    return s


def main():
    import holiday_card
    import refresh_holiday_dates as rhd

    pos = holiday_card.positions()
    by_year = {}
    changed = unchanged = 0
    problems = []
    for path in sorted((ROOT / "holiday").glob("*/index.html")):
        slug = path.parent.name
        text = path.read_text(encoding="utf-8")
        # The page's year: from the title, or (Feb 29 pages in a non-leap year) the "When is X 2027?" box.
        m = (re.search(r"<title>[^<]*?\b(20\d\d)\b", text)
             or re.search(r'<p class="date-answer"><strong>When is [^<]*?\b(20\d\d)\?', text))
        if not m:
            problems.append(f"no year in the title of {slug}")
            continue
        year = int(m.group(1))
        if year not in by_year:
            by_year[year] = rhd.load_dates(year)
        dates, floating = by_year[year]
        res, err = rhd.process(path, slug, dates, floating, year, pos)
        if err:
            problems.append(err)
        elif res:
            changed += 1
        else:
            unchanged += 1
    with_tag = sum((ROOT / "holiday" / s / "index.html").exists() for s in load_taglines())
    print(f"taglines: {len(load_taglines())} in holidays.json, {with_tag} with a page; "
          f"{changed} pages changed, {unchanged} unchanged")
    for p in problems:
        print("  PROBLEM:", p)


if __name__ == "__main__":
    main()
