#!/usr/bin/env python3
"""Put "<Holiday> <YEAR>" and that year's date into every /holiday/<slug>/ page.

Holiday pages are hand-written, but these date bits go stale every January, so this
script rewrites only them (nothing else on the page):

  - <title>, og:title, twitter:title   "National Cookie Day 2027 (Dec 4): History & Ideas"
  - meta / og / twitter description     "National Cookie Day 2027 is Saturday, December 4. ..."
    plus the Article and WebPage JSON-LD "description" (kept equal to the meta description);
    a holiday with a tagline gets it in the descriptions and under the card's <h1> (apply_taglines.py)
  - the answer box under the date pills <p class="date-answer">When is ... 2027? ...</p>
  - the FAQ "When is ...?" answer, visible and in the FAQPage JSON-LD:
    "... each year. In 2027 it falls on Saturday, December 4."
  - the static date pill / Quick facts date on floating pages (their JS still updates them)
  - the calendar page card at the top (weekday, day number, month, the day's colors): holiday_card.refresh()

Dates come from holidays.json: fixed MM-DD keys, and floatingHolidays dateRules resolved
with generate_sitemaps.resolve_date_rule (the same resolver build_feeds.py uses).
PAGE_DATES / PAGE_RULES below cover pages whose date isn't (or isn't correctly) in Firebase.

Run it once a year, in December, for the coming year, then review the diff:
    python3 refresh_holiday_dates.py 2028
It is idempotent: rerunning for the same year changes nothing.
"""
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

import holiday_card
from generate_sitemaps import resolve_date_rule

ROOT = Path(__file__).resolve().parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
MON_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SUFFIX = " | Obscure Holiday Calendar"
TITLE_MAX = 62
DESC_MAX = 160
DESC_TAIL = "Its history, fun facts and easy ways to celebrate."

# Pages whose date isn't in holidays.json (page-only holidays), or where Firebase still
# has the wrong fixed date. Remove an entry once Firebase is corrected.
PAGE_DATES = {
    "new-years-eve": (12, 31),
    "galentines-day": (2, 13),
    "ditch-new-years-resolutions-day": (1, 17),
    "ask-a-stupid-question-day": (9, 28),          # floatingHolidays entry has no dateRule
    "stay-home-because-youre-well-day": (11, 30),  # floatingHolidays entry has no dateRule
}
PAGE_RULES = {
}
# Display-name tweaks for the title/answer (the H1 stays as written).
TITLE_NAMES = {
    "dr-seuss-day": "Read Across America & Dr. Seuss Day",
    "national-nothing-day": "National Nothing Day",
}


def is_leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def leap_day_special(name, year):
    """February 29 holidays in a common year: point at the next leap day."""
    nxt = next(y for y in range(year, year + 9) if is_leap(y))
    d = dt.date(nxt, 2, 29)
    n = attr(name)
    return dict(
        title=f"{n} (Feb 29): History &amp; Ideas",
        desc_lead=f"{name} is February 29, so it skips {year}; the next one is {d:%A}, February 29, {nxt}.",
        answer=f"<strong>When is {n} {year}?</strong> {year} has no February 29, so the next one is {d:%A}, February 29, {nxt}.",
        faq_sentence=f"{year} has no February 29; the next one is {d:%A}, February 29, {nxt}.")


def special(slug, year):
    """Pages with no single date: returns dict(title, desc_lead, answer) or None."""
    if slug == "100th-day-of-school":
        return dict(
            title=f"100th Day of School {year}: When It Is &amp; Ideas",
            desc_lead=f"When is the 100th Day of School {year}? Most U.S. schools reach it in late January or February.",
            answer=f"<strong>When is the 100th Day of School {year}?</strong> It depends on your school&rsquo;s first day. "
                   f"Most U.S. schools reach it between late January and late February {year}.",
            faq=False)
    if slug == "national-running-backs-day":
        return dict(
            title=f"National Running Backs Day {year}: Date, History &amp; Ideas",
            desc_lead=f"When is National Running Backs Day {year}? NBC picks a Sunday Night Football game each fall; in 2026 it was October 11.",
            answer=f"<strong>When is National Running Backs Day {year}?</strong> It has no fixed date: NBC&rsquo;s Sunday Night Football "
                   f"picks a game each fall (in 2026 it was Sunday, October 11). Check back once NBC announces the {year} game.",
            faq=False)
    if slug == "teacher-appreciation-week":
        # First full week of May (Mon-Fri); National Teacher Day is its Tuesday.
        may1 = dt.date(year, 5, 1)
        mon = may1 + dt.timedelta(days=(7 - may1.weekday()) % 7)
        tue, fri = mon + dt.timedelta(days=1), mon + dt.timedelta(days=4)
        return dict(
            title=f"Teacher Appreciation Week {year} (May {mon.day}&ndash;{fri.day}): History &amp; Ideas",
            desc_lead=f"Teacher Appreciation Week {year} is May {mon.day}&ndash;{fri.day}, and National Teacher Day is Tuesday, May {tue.day}.",
            answer=f"<strong>When is Teacher Appreciation Week {year}?</strong> Monday, May {mon.day} to Friday, May {fri.day}, {year}. "
                   f"National Teacher Day is Tuesday, May {tue.day}, {year}.",
            faq=False)
    return None


def load_dates(year):
    data = json.loads((ROOT / "holidays.json").read_text(encoding="utf-8"))
    dates, floating = {}, set()
    for mmdd, items in data["holidays"].items():
        for h in items:
            if h.get("slug"):
                dates[h["slug"]] = tuple(map(int, mmdd.split("-")))
    for key, h in data.get("floatingHolidays", {}).items():
        md = resolve_date_rule(h.get("dateRule"), year)
        if md:
            dates[h.get("slug") or key] = md
            floating.add(h.get("slug") or key)
    for slug, md in PAGE_DATES.items():
        dates[slug] = md
    for slug, rule in PAGE_RULES.items():
        dates[slug] = resolve_date_rule(rule, year)
        floating.add(slug)
    return dates, floating


def attr(s):
    """Text -> HTML attribute value (double-quoted)."""
    return html.escape(s, quote=True)


def build_title(name, d, year):
    md = f"{MON_ABBR[d.month - 1]} {d.day}"
    for t in (f"{name} {year} ({md}): History & Ideas{SUFFIX}",
              f"{name} {year} ({md}): History & Ideas",
              f"{name} {year} ({md})"):
        if len(t) <= TITLE_MAX:
            return t
    return f"{name} {year} ({md})"


LEAD_RE = re.compile(r"^(?:.+? \d{4} is (?:[A-Z][a-z]+day, )?[A-Z][a-z]+ \d{1,2}\.|"
                     r".+? is February 29, so it skips \d{4}; .+?\.|Teacher Appreciation Week \d{4} is .+?\.)\s+")
MONTH_DAY_RE = re.compile(r"\b(?:%s) \d" % "|".join(MONTHS))
# ", observed annually on December 4th," -> "" (only this exact comma-wrapped form)
DATE_CLAUSE_RE = re.compile(r", (?:which is |is )?(?:observed|celebrated|held|commemorated|recognized) "
                            r"(?:annually |each year |every year )?on (?:%s) \d{1,2}(?:st|nd|rd|th)?"
                            r"(?: each year| annually| every year)?," % "|".join(MONTHS))


def build_desc(lead, old_desc, overview):
    """lead + the Overview's first sentence if it fits and carries no date, else a stock tail."""
    rest = overview or LEAD_RE.sub("", old_desc, count=1).strip()
    m = re.match(r"(.+?[.!?])(?:\s+[A-Z\"]|$)", rest)
    first = DATE_CLAUSE_RE.sub("", m.group(1), count=1) if m else ""
    ok = (first and 40 <= len(first) and len(lead) + 1 + len(first) <= DESC_MAX and not first.endswith("...")
          and not MONTH_DAY_RE.search(first) and not re.search(r"\b(annually|each year|every year)\b", first)
          and not first.startswith(("Discover ", "Learn about ")))
    if not ok:
        first = DESC_TAIL
    return f"{lead} {first}"


def set_meta(s, key, value, prop=False):
    a = "property" if prop else "name"
    pat = re.compile(r'(<meta %s="%s" content=")[^"]*(" />)' % (a, re.escape(key)))
    s, n = pat.subn(lambda m: m.group(1) + value + m.group(2), s, count=1)
    return s, n


def year_sentence(year, d, floating):
    return f"In {year} {'that is' if floating else 'it falls on'} {d:%A}, {MONTHS[d.month - 1]} {d.day}."


YEAR_SENT_RE = re.compile(r" In \d{4} (?:it falls on|that is) [A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2}\.")


def page_name(s, slug):
    m = re.search(r'<h1 class="holiday-title">(.*?)</h1>', s, re.S)
    name = html.unescape(re.sub(r'<span class="holiday-emoji".*?</span>', "", m.group(1))).strip()
    return TITLE_NAMES.get(slug, name)


def process(path, slug, dates, floating, year, pos=None):
    s = path.read_text(encoding="utf-8")
    orig = s
    name = page_name(s, slug)
    sp = special(slug, year)
    if sp is None and dates.get(slug) == (2, 29) and not is_leap(year):
        sp = leap_day_special(name, year)
    if sp is None and slug not in dates:
        return None, f"no date for {slug}"
    if sp:
        title_html = sp["title"]
        lead = sp["desc_lead"]
        answer = sp["answer"]
        d = None
    else:
        m, day = dates[slug]
        d = dt.date(year, m, day)
        title_html = attr(build_title(name, d, year))
        lead = f"{name} {year} is {d:%A}, {MONTHS[m - 1]} {day}."
        answer = (f"<strong>When is {attr(name)} {year}?</strong> {d:%A}, {MONTHS[m - 1]} {day}, {year}"
                  + (" (in U.S. time zones)." if slug in ("winter-solstice", "national-daylight-appreciation-day") else "."))

    # --- title
    s = re.sub(r"<title>.*?</title>", lambda _: f"<title>{title_html}</title>", s, count=1, flags=re.S)
    s, _ = set_meta(s, "og:title", title_html, prop=True)
    s, _ = set_meta(s, "twitter:title", title_html)

    # --- description (meta, og, twitter, JSON-LD Article/WebPage)
    old_attr = re.search(r'<meta name="description" content="([^"]*)"', s).group(1)
    old_desc = html.unescape(old_attr)
    ov = re.search(r'id="overview">\s*<h2>Overview</h2>\s*<p>(.*?)</p>', s, re.S)
    ov_text = html.unescape(re.sub(r"<[^>]+>", "", ov.group(1))).strip() if ov else ""
    new_desc = f"{html.unescape(lead)} {DESC_TAIL}" if sp else build_desc(html.unescape(lead), old_desc, ov_text)
    # A holiday with a tagline (apply_taglines.py): it leads the card and the descriptions.
    import apply_taglines
    new_desc, social_desc = apply_taglines.describe(slug, html.unescape(lead), new_desc)
    s = apply_taglines.set_card_line(s, slug)
    new_attr = attr(new_desc)
    for key, prop, value in (("description", False, new_attr), ("og:description", True, attr(social_desc)),
                             ("twitter:description", False, attr(social_desc))):
        s, _ = set_meta(s, key, value, prop)
    new_json = json.dumps(new_desc, ensure_ascii=False)

    def ld_block(m):
        block = m.group(0)
        if re.search(r'^\{\s*"@context": "https://schema.org",\s*"@type": "(?:Article|WebPage)"', m.group(1)):
            block = re.sub(r'"description": "(?:[^"\\]|\\.)*"', lambda _: f'"description": {new_json}', block, count=1)
        return block

    s = re.sub(r'<script type="application/ld\+json">\s*(.*?)</script>', ld_block, s, flags=re.S)

    # --- answer box under the date pills
    box = f'<p class="date-answer">{answer}</p>'  # styled in styles.css
    if 'class="date-answer"' in s:
        s = re.sub(r'<p class="date-answer"[^>]*>.*?</p>', lambda _: box, s, count=1, flags=re.S)
    else:
        s, n = re.subn(r'(<div class="meta-line">.*?</div>\n)', lambda m: m.group(1) + "          " + box + "\n", s, count=1, flags=re.S)
        if not n:
            return None, f"no meta-line in {slug}"

    # --- FAQ "When is ...?" answer (visible + JSON-LD)
    if not sp or sp.get("faq", True):
        sent = sp["faq_sentence"] if sp else year_sentence(year, d, slug in floating)

        def fix_answer(text):
            text = YEAR_SENT_RE.sub("", text)
            text = re.sub(r" \d{4} has no February 29; the next one is [^.]+\.", "", text)
            return text + " " + sent

        s = re.sub(r'(<dt>When is [^<]*</dt><dd>)(.*?)(</dd>)', lambda m: m.group(1) + fix_answer(m.group(2)) + m.group(3), s, count=1)
        s = re.sub(r'("name": "When is [^"]*",\s*"acceptedAnswer": \{\s*"@type": "Answer",\s*"text": ")((?:[^"\\]|\\.)*)(")',
                   lambda m: m.group(1) + fix_answer(m.group(2)) + m.group(3), s, count=1)

    # --- static date on floating pages (their script still swaps in the next date)
    if d is not None and slug in floating:
        label = f"{MONTHS[d.month - 1]} {d.day}, {year}"
        s = re.sub(r'(<span class="pill" id="floating-date-pill">)(?:[A-Z][a-z]+ \d{1,2}(?:, \d{4})?)(</span>)',
                   lambda m: m.group(1) + label + m.group(2), s, count=1)
        s = re.sub(r'(<span id="floating-date-fact">)(?:[A-Z][a-z]+ \d{1,2})(</span>)',
                   lambda m: m.group(1) + f"{MONTHS[d.month - 1]} {d.day}" + m.group(2), s, count=1)
    # empty date pill (a few pages lost theirs to the old slug bug)
    if slug in dates:
        pm, pd = dates[slug]
        s = s.replace('<span class="pill"></span>', f'<span class="pill">{MONTHS[pm - 1]} {pd}</span>', 1)

    # --- the calendar page card
    s = holiday_card.refresh(s, slug, year, dates, pos if pos is not None else holiday_card.positions())

    if s != orig:
        path.write_text(s, encoding="utf-8")
        return True, None
    return False, None


def main():
    year = int(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today().year + (dt.date.today().month == 12)
    dates, floating = load_dates(year)
    pos = holiday_card.positions()
    changed = unchanged = 0
    problems = []
    for path in sorted((ROOT / "holiday").glob("*/index.html")):
        slug = path.parent.name
        res, err = process(path, slug, dates, floating, year, pos)
        if err:
            problems.append(err)
        elif res:
            changed += 1
        else:
            unchanged += 1
    print(f"{year}: {changed} pages changed, {unchanged} unchanged")
    for p in problems:
        print("  PROBLEM:", p)


if __name__ == "__main__":
    main()
