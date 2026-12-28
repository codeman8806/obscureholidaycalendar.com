#!/usr/bin/env python3
"""Sitewide fixes from the Dec 27, 2026 website review. Idempotent; run from the repo root:  python3 sitefix_2026_12.py

Every page:
  - the header logo is a 2 KB 96px WebP (assets/app-icon-96.webp) instead of the 311 KB app-icon.png;
  - the primary nav gets "2027 Marketing Calendar"; Instagram and Privacy move to the footer (only on pages that have
    the site footer, so no page loses its Privacy link);
  - the Puzzle Otters promo says three quick puzzles (Trail, Guess, Pond) plus a bonus board, not "four";
  - styles.css?v= is bumped so Cloudflare serves the new store-badge rules.
Holiday pages (/holiday/<slug>/):
  - "Updated 2026-12-25" reads "Updated Dec 25, 2026";
  - "People also viewed" (a JS copy of "Related holidays") and "Related holidays" become one "Related holidays"
    section, in the mid-page spot, filled in the HTML instead of by JS.
"""
import datetime
import glob
import re

CSS_VERSION = '20261228'  # keep in step with reskin_2026_12.py (rerunning this must not roll the version back)
MC_LINK = '<a href="/marketing-calendar/">2027 Marketing Calendar</a>'
IG_FOOTER = '<a href="https://instagram.com/obscureholidaycalendar" target="_blank" rel="noopener">Instagram</a>'

PROMO_TEXT = [
    ('into four quick puzzles: a word search, a mini crossword and more.',
     'into three quick puzzles (Otter Trail, Otter Guess and Otter Pond), plus a bonus board.'),
    ('Play today&rsquo;s free Puzzle Otters set: four quick holiday puzzles.',
     'Play today&rsquo;s free Puzzle Otters set: three quick holiday puzzles and a bonus board.'),
    ('has four holiday puzzles a day to solve with friends.',
     'has three holiday puzzles a day to solve with friends.'),
]


def fix_nav(s):
    m = re.search(r'(<nav class="nav-links"[^>]*>)(.*?)(</nav>)', s, re.S)
    if not m:
        return s
    body = m.group(2)
    if 'href="/marketing-calendar/"' not in body:
        indent = re.search(r'\n([ \t]*)<a ', body)
        ind = indent.group(1) if indent else '      '
        anchor = re.search(r'<a href="/play/">Holidle</a>', body) or re.search(r'<a href="/articles/">Articles</a>', body)
        if anchor:
            body = body[:anchor.end()] + '\n' + ind + MC_LINK + body[anchor.end():]
    if 'class="site-footer"' in s:
        body = re.sub(r'\n[ \t]*<a class="ig-link"[^>]*>Instagram</a>', '', body)
        body = re.sub(r'\n[ \t]*<a href="/privacy/">Privacy</a>', '', body)
    return s[:m.start(2)] + body + s[m.end(2):]


def fix_footer(s):
    m = re.search(r'(<footer class="site-footer">)(.*?)(</footer>)', s, re.S)
    if not m or 'instagram.com/obscureholidaycalendar' in m.group(2):
        return s
    body = m.group(2)
    p = re.search(r'\n([ \t]*)<a href="/privacy/">Privacy</a>', body)
    if not p:
        return s
    body = body[:p.start()] + '\n' + p.group(1) + IG_FOOTER + body[p.start():]
    return s[:m.start(2)] + body + s[m.end(2):]


def fix_updated(s):
    def nice(m):
        d = datetime.date.fromisoformat(m.group(1))
        return 'pill-secondary">Updated ' + d.strftime('%b ') + str(d.day) + d.strftime(', %Y') + '<'
    return re.sub(r'pill-secondary">Updated (\d{4}-\d{2}-\d{2})<', nice, s)


def merge_related(s):
    mid = re.search(r'\n[ \t]*<section class="section" id="related-mid">.*?</section>\n', s, re.S)
    rel = re.search(r'\n[ \t]*<section class="section" id="related">\s*<h2>Related holidays</h2>\s*<ul class="link-list">(.*?)</ul>\s*</section>\n', s, re.S)
    if not mid or not rel:
        return s
    items = rel.group(1).strip()
    if items:
        new_mid = ('\n      <section class="section" id="related-mid">\n        <h2>Related holidays</h2>\n'
                   '        <ul class="link-list">\n          ' + items + '\n        </ul>\n      </section>\n')
        quick = '<a href="#related-mid">Related holidays</a>'
    else:
        new_mid, quick = '\n', ''
    # Replace the later section first so the earlier offsets stay valid.
    first, second = sorted([(mid, new_mid), (rel, '\n')], key=lambda t: t[0].start())
    s = s[:second[0].start()] + second[1] + s[second[0].end():]
    s = s[:first[0].start()] + first[1] + s[first[0].end():]
    if quick:
        s = s.replace('<a href="#related-mid">People also viewed</a>', quick)
    else:
        s = re.sub(r'\n[ \t]*<a href="#related-mid">People also viewed</a>', '', s)
    return s


def main():
    changed = 0
    for f in sorted(glob.glob('**/*.html', recursive=True)):
        if f.startswith(('node_modules/', 'bot/', 'slack-bot/node_modules/')):
            continue
        with open(f, encoding='utf-8') as fh:
            s = fh.read()
        t = s.replace('<img src="/assets/app-icon.png" alt="Obscure Holiday Calendar icon" class="brand-mark" />',
                      '<img src="/assets/app-icon-96.webp" alt="Obscure Holiday Calendar icon" class="brand-mark" width="46" height="46" />')
        t = fix_nav(t)
        t = fix_footer(t)
        for a, b in PROMO_TEXT:
            t = t.replace(a, b)
        t = re.sub(r'styles\.css\?v=\d+', 'styles.css?v=' + CSS_VERSION, t)
        if f.startswith('holiday/') and f.count('/') == 2:
            t = fix_updated(t)
            t = merge_related(t)
        if t != s:
            with open(f, 'w', encoding='utf-8') as fh:
                fh.write(t)
            changed += 1
    print(f'updated {changed} pages')


if __name__ == '__main__':
    main()
