#!/usr/bin/env python3
"""Re-skin to the app's "calendar page" look (Dec 28, 2026 website review, items 1, 3, 4, 6). Idempotent; run from the
repo root:  python3 reskin_2026_12.py   (running it twice changes nothing).

Every page that loads styles.css:
  - styles.css?v= bumped (the paper/dark-mode rewrite) and Fraunces loaded from Google Fonts (non-blocking);
  - theme-color becomes the paper color, with a dark-mode variant;
  - the header gets a Menu button: on phones the nav (and the Slack/Discord banner) folds into it;
  - inline-styled boxes (.cal-strip, the pack strip's "All 4 packs" line) lose their hard-coded light colors, so
    styles.css can theme them in dark mode.
Holiday pages (/holiday/<slug>/):
  - the old 11 KB inline <style> becomes holiday_card.critical_css() (paper tokens + the day's accent colors);
  - the hero becomes the app's calendar page card (holiday_card.card_band): weekday · month, big day number, binder
    holes, emoji medallion, tear line; the hidden badge image goes;
  - the "Why it matters" note, the header Slack/Discord banner, the calendar strip, the Holidle banner, the "Celebrate
    it at work" box and the bottom "Get the app" section go. Promos left: the app (store badges in the card) plus ONE
    secondary, the first of: shop/Etsy products, a Puzzle Otters pack strip, the teachers box, the puzzle-holiday box,
    the word-search strip, the marketing calendar box (days that are in the 2027 Marketing Calendar, MC_DAYS), or the
    plain Puzzle Otters strip. Titles, schema, FAQ and internal links are untouched.
"""
import datetime as dt
import glob
import html
import json
import re

import holiday_card as hc
from refresh_holiday_dates import load_dates

YEAR = 2027
CSS_VERSION = '20261228'
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com" />\n'
         '  <link id="ohc-fonts" rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&amp;display=swap" media="print" onload="this.media=\'all\'" />')
THEME = ('<meta name="theme-color" content="#fbf4ea" media="(prefers-color-scheme: light)" />\n'
         '  <meta name="theme-color" content="#16121c" media="(prefers-color-scheme: dark)" />')
TOGGLE = ('<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">'
          '<span class="nav-toggle-bars" aria-hidden="true"></span>Menu</button>')
TOGGLE_JS = ('<script>(function(h){var b=h.querySelector(".nav-toggle");if(!b)return;h.classList.add("nav-ready");'
             'b.addEventListener("click",function(){var o=h.classList.toggle("nav-open");b.setAttribute("aria-expanded",o?"true":"false");});})'
             '(document.currentScript.parentNode);</script>')

# Days in the 2027 Holiday Marketing Calendar and the industries each one is written for (from the PDF's sources,
# ~/Documents/holiday-marketing-calendar/content_h1.py + content_h2.py). Only the industries are public, not the ideas.
IND = {
    "all": "any business", "food": "restaurants and cafés", "bake": "bakeries", "bar": "bars and breweries",
    "retail": "shops", "pet": "pet businesses", "fit": "gyms and studios", "beauty": "salons and spas",
    "health": "health practices", "home": "home and real estate", "office": "offices", "books": "bookstores and libraries",
    "tech": "tech teams", "family": "family businesses",
}
MC_DAYS = json.loads(open('reskin_mc_days.json', encoding='utf-8').read())


CC_COLORS = [
    ('.cc-shop .cc-note { color: #64748b;', '.cc-shop .cc-note { color: var(--ink-2);'),
    ('border: 1px solid #e5e7eb; border-radius: 14px; background: #fff;', 'border: 1px solid var(--line); border-radius: 14px; background: var(--card);'),
    ('.cc-meta { color: #64748b;', '.cc-meta { color: var(--ink-2);'),
    ('.cc-meta b { color: #c2410c; }', '.cc-meta b { color: var(--acc-label, #a8401a); }'),
    ('background: #f1f5f9; }', 'background: var(--chip); }'),
]


# ---------------------------------------------------------------- every page
def common(s):
    s = re.sub(r'styles\.css\?v=\d+', 'styles.css?v=' + CSS_VERSION, s)
    s = re.sub(r'(<link rel="stylesheet" href="/styles\.css)(" ?/?>)', r'\1?v=' + CSS_VERSION + r'\2', s)
    if 'id="ohc-fonts"' not in s:
        s = re.sub(r'(<link [^>]*href="/styles\.css[^>]*>)', lambda m: m.group(1) + '\n  ' + FONTS, s, count=1)
    if 'content="#16121c"' not in s:
        s = re.sub(r'<meta name="theme-color" content="[^"]*" ?/?>', lambda _: THEME, s, count=1)
    if 'class="nav-toggle"' not in s and '<nav class="nav-links">' in s:
        s = s.replace('<nav class="nav-links">', TOGGLE + '\n    <nav class="nav-links" id="site-nav">', 1)
        s = re.sub(r'(<nav class="nav-links" id="site-nav">.*?</nav>)', lambda m: m.group(1) + '\n    ' + TOGGLE_JS, s, count=1, flags=re.S)

    def unstyle(m):  # inline colors in the calendar strip and the pack strip's second line
        return re.sub(r' style="[^"]*"', '', m.group(0))
    s = re.sub(r'<aside class="cal-strip".*?</aside>', unstyle, s, flags=re.S)
    s = re.sub(r'<p style="margin:6px 0 0 14px;font-size:0\.88rem;color:#475569">.*?</p>',
               lambda m: unstyle(m).replace('<p>', '<p class="po-strip-more">', 1), s, flags=re.S)
    s = s.replace(' style="height:auto;border-radius:6px;border:1px solid #e5e7eb;background:#fff"', '')
    s = s.replace(' style="width:25px;border-radius:3px"', '')
    s = re.sub(r'(style="[^"]*?)color: ?#475569', r'\1color: var(--ink-2)', s)  # muted captions
    s = re.sub(r'(style="[^"]*?)border: 1px solid #ece9ff', r'\1border: 1px solid var(--line)', s)
    for a, b in CC_COLORS:  # the Etsy product boxes' inline <style> (9 holiday pages)
        s = s.replace(a, b)
    return s


# ---------------------------------------------------------------- holiday pages
def block(pattern):
    """Regex for one element plus its leading indentation/newline."""
    return re.compile(r'\n[ \t]*' + pattern, re.S)


NOTE_BAR = block(r'<div class="note-bar" role="note">.*?</div>\n')
BOT_BANNER = block(r'<div class="bot-banner">.*?</div>')
HERO_ASIDE = block(r'<aside class="hero-aside">.*?</aside>')
CAL_STRIP = block(r'<aside class="cal-strip".*?</aside>')
HOLIDLE = block(r'<aside class="holidle-promo".*?</aside>')
WORK = block(r'<aside class="work-promo".*?</aside>')
APP_CTA = block(r'<section class="section app-cta">.*?</section>')
PO_STRIP = block(r'<aside class="po-strip".*?</aside>')
PO_BOX = block(r'<aside class="po-promo[^"]*".*?</aside>')
MC_DAY = block(r'<aside class="mc-promo mc-day".*?</aside>')


def mc_box(slug, name):
    inds = [IND[c] for c in MC_DAYS[slug] if c != "all"][:2]
    who = " and ".join(inds) if inds else "any business"
    camp = slug.replace('-', '_')
    return f'''
      <aside class="mc-promo mc-day" aria-label="2027 Holiday Marketing Calendar">
        <span class="mc-promo-emoji" aria-hidden="true">📅</span>
        <div class="mc-promo-text">
          <strong>Posting about {name} for a business?</strong>
          <span>It&rsquo;s one of the 189 days in the 2027 Holiday Marketing Calendar, with a ready post idea, caption starter and hashtags (great for {who}).</span>
        </div>
        <a class="mc-promo-btn" href="/marketing-calendar/?utm_source=site&amp;utm_medium=holiday_page&amp;utm_campaign=mc_day_{camp}" onclick="window.gtag&amp;&amp;gtag('event','mc_promo_click',{{placement:'holiday_day',transport_type:'beacon'}})">See the calendar &middot; $19</a>
      </aside>'''


def pick_secondary(s, slug):
    strips = [m for m in PO_STRIP.finditer(s)]
    boxes = [m for m in PO_BOX.finditer(s)]
    if 'id="charmed-cardinal"' in s or 'id="shop-cta"' in s:
        return 'shop', None
    for m in strips:
        if 'aria-label="Puzzle Otters, daily holiday puzzles"' not in m.group(0):
            return 'pack', m
    for m in boxes:
        if 'po-teach' in m.group(0):
            return 'teach', m
    for m in boxes:
        if 'placement:"puzzle_holiday"' in m.group(0):
            return 'puzzle', m
    for m in strips:
        if 'holiday_top_ws' in m.group(0):
            return 'ws', m
    if MC_DAY.search(s):
        return 'mc', MC_DAY.search(s)
    if slug in MC_DAYS:
        return 'mc', None
    return 'strip', strips[0] if strips else None


def cleanup_promos(s, slug, name):
    kind, keep = pick_secondary(s, slug)
    kept = keep.group(0) if keep else None
    for rx in (PO_STRIP, PO_BOX, MC_DAY):
        s = rx.sub(lambda m: m.group(0) if m.group(0) == kept else '', s)
    if kind == 'mc' and not MC_DAY.search(s):
        s = s.replace('\n      <section class="section">\n        <h2>Quick facts</h2>',
                      mc_box(slug, name) + '\n\n      <section class="section">\n        <h2>Quick facts</h2>', 1)
    for rx in (CAL_STRIP, HOLIDLE, WORK, APP_CTA, NOTE_BAR, BOT_BANNER):
        s = rx.sub('', s)
    return s, kind


CRIT_OLD = re.compile(r'<!-- Critical above-the-fold CSS -->\s*<style>.*?</style>', re.S)
HERO_OPEN = re.compile(r'<header class="hero">\s*<div class="hero-content">')
DATE_ANSWER_STYLE = ' style="margin:0 0 14px;padding:10px 14px;border-radius:12px;background:#fff;border:1px solid var(--border);border-left:4px solid var(--brand-purple);color:#1f2533;line-height:1.45"'


def holiday_page(s, slug, dates, pos, stats):
    name = html.unescape(re.sub(r'<span class="holiday-emoji".*?</span>', '',
                                re.search(r'<h1 class="holiday-title">(.*?)</h1>', s, re.S).group(1))).strip()
    if 'holiday-page' not in re.search(r'<body[^>]*>', s).group(0):
        s = s.replace('<body class="page">', '<body class="page holiday-page">', 1)
        s = CRIT_OLD.sub(lambda _: '<style>\n    ' + hc.CRITICAL_MARK + '\n  </style>', s, count=1)
        s = HERO_OPEN.sub('<header class="hero cal-page">\n        <div class="cal-band"></div><div class="cal-tear" aria-hidden="true"></div>\n'
                          '        <div class="hero-content cal-body">', s, count=1)
        s = HERO_ASIDE.sub('', s, count=1)
        s = s.replace(DATE_ANSWER_STYLE, '')
        s, kind = cleanup_promos(s, slug, html.escape(name, quote=False))
        stats[kind] = stats.get(kind, 0) + 1
    s = re.sub(r'\n(?:[ \t]*\n){2,}', '\n\n', s)  # blank runs left by the removed boxes
    return css_after_critical(hc.refresh(s, slug, YEAR, dates, pos))


CSS_LINKS = re.compile(r'\n[ \t]*<link rel="preload" href="/styles\.css[^>]*>(?:\n[ \t]*<link rel="preconnect" href="https://fonts\.googleapis\.com" />\n[ \t]*<link id="ohc-fonts"[^>]*>)?')


def css_after_critical(s):
    """styles.css (and the font) load after the inline critical block, so styles.css wins where both set a rule."""
    crit = hc.STYLE_RE.search(s)
    link = CSS_LINKS.search(s)
    if not crit or not link or link.start() > crit.start():
        return s
    links = link.group(0)
    s = s[:link.start()] + s[link.end():]
    end = hc.STYLE_RE.search(s).end()
    return s[:end] + links + s[end:]


def main():
    dates, _ = load_dates(YEAR)
    pos = hc.positions()
    changed, stats = 0, {}
    for f in sorted(glob.glob('**/*.html', recursive=True)):
        if f.startswith(('node_modules/', 'bot/', 'slack-bot/node_modules/', 'play/')):
            continue
        with open(f, encoding='utf-8') as fh:
            s = fh.read()
        if 'styles.css' not in s:
            continue
        t = common(s)
        if f.startswith('holiday/') and f.count('/') == 2:
            t = holiday_page(t, f.split('/')[1], dates, pos, stats)
        if t != s:
            with open(f, 'w', encoding='utf-8') as fh:
                fh.write(t)
            changed += 1
    print(f'updated {changed} pages; secondary promo per holiday page: {stats}')


if __name__ == '__main__':
    main()
