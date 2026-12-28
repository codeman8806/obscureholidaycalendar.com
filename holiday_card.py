#!/usr/bin/env python3
"""The "calendar page" card at the top of every /holiday/<slug>/ page, matching the app's CalendarPageCard.

Used by reskin_2026_12.py (one-time page cleanup) and refresh_holiday_dates.py (every December), so the card's
weekday, day number, month and colors follow the same date as the title and the "When is" answer.

The colors port the Android app (obscure-holiday-calendar-android-studio):
  - HolidayBackground.kt: the 14 holiday palettes (light, mid, deep) and holidayPaletteIndex(year, month, day, position)
  - ui/theme/OhcTokens.kt: OhcPaperLight/OhcPaperDark and holidayAccent(), which nudges the accent colors until
    they reach WCAG AA (4.6:1) on the card, in light and dark mode.
Each page gets its own palette as CSS custom properties in its critical <style> block (see critical_css()).
"""
import datetime as dt
import json
import re
from pathlib import Path

PALETTES = [  # name, light, mid, deep (HolidayBackground.kt)
    ("Sunset", 0xF2994A, 0xD9435A, 0x5B1E5F), ("Ocean", 0x2F80ED, 0x1F4FB8, 0x13235E),
    ("Berry", 0xE8487B, 0xA8236A, 0x4A1240), ("Indigo", 0x5C6BC0, 0x3949AB, 0x1A1F5E),
    ("Mint", 0x26A69A, 0x2E7D6E, 0x173F3F), ("Grape", 0x9B51E0, 0x6A3AB8, 0x2B1A5E),
    ("Ember", 0xEB5E28, 0xB83220, 0x4D1414), ("Lagoon", 0x17A2B8, 0x13798F, 0x0D3B54),
    ("Gold", 0xE0A526, 0xC0661F, 0x5A2A12), ("Lime", 0x7CB342, 0x3E8E41, 0x1B4D2E),
    ("Coral", 0xFF7A59, 0xE04E6A, 0x5A1E4B), ("Plum", 0xC2508F, 0x8E3B83, 0x3D1A4A),
    ("Sky", 0x4FA3E0, 0x3C6FC4, 0x232F73), ("Forest", 0x34A26B, 0x1C7259, 0x0F3D3A),
]
POSITION_OFFSETS = [0, 7, 3, 10, 5, 12]
CARD_LIGHT, CARD_DARK, ON_ACCENT_DARK, WHITE = 0xFFFDF8, 0x221C2B, 0x2A1A0A, 0xFFFFFF
# The web also puts accent text on the chip fill (FAQ, related links), the darkest light surface, so it's checked too.
CHIP_LIGHT, CHIP_DARK = 0xF3E9DA, 0x2B2534
TARGET = 4.6
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def palette_index(d, position=0):
    days = (d - dt.date(1970, 1, 1)).days
    return (days + POSITION_OFFSETS[max(position, 0) % len(POSITION_OFFSETS)]) % len(PALETTES)


def _lum(c):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c >> 16 & 255) + 0.7152 * lin(c >> 8 & 255) + 0.0722 * lin(c & 255)


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def blend(bottom, top, alpha):
    def mix(sh):
        return int(round((bottom >> sh & 255) * (1 - alpha) + (top >> sh & 255) * alpha))
    return mix(16) << 16 | mix(8) << 8 | mix(0)


def ensure(color, bg, towards, target=TARGET):
    t, c = 0.0, color
    while contrast(c, bg) < target and t < 1:
        t += 0.02
        c = blend(color, towards, min(t, 1))
    return c


def accent(index):
    """CSS variables for palette [index]: the band colors plus text/button accents for light and dark mode."""
    _, l, m, d = PALETTES[index % len(PALETTES)]
    hx = lambda c: "#%06x" % c
    light = dict(label=ensure(ensure(m, CARD_LIGHT, d), CHIP_LIGHT, d), btn=d, on="#fff")
    tonal = blend(CARD_DARK, l, 0.16)
    acc = l
    for bg in (CARD_DARK, ON_ACCENT_DARK, tonal, CHIP_DARK):
        acc = ensure(acc, bg, WHITE)
    return {
        "light": hx(l), "mid": hx(m), "deep": hx(d),
        "label": hx(light["label"]), "btn": hx(d), "on": "#fff",
        "label_dk": hx(acc), "btn_dk": hx(acc), "on_dk": hx(ON_ACCENT_DARK),
        "wash": "%d,%d,%d" % (l >> 16, l >> 8 & 255, l & 255),
    }


CRITICAL_MARK = "/* ohc-paper critical: written by holiday_card.py */"


def critical_css(index):
    """The page's only inline <style>: paper tokens, the day's accent, and what's above the fold (header + card)."""
    a = accent(index)
    return f"""<style>
    {CRITICAL_MARK}
    :root {{
      --acc-light: {a['light']}; --acc-mid: {a['mid']}; --acc-deep: {a['deep']}; --acc-wash: {a['wash']};
      --acc-label: {a['label']}; --acc-btn: {a['btn']}; --acc-on: {a['on']};
      --paper: #fbf4ea; --dot: rgba(90,60,30,.10); --card: #fffdf8; --ink: #3b2a1f; --ink-2: #6b5a4a;
      --line: rgba(59,42,31,.14); --chip: #f3e9da; --card-shadow: rgba(120,79,30,.22); --wash-alpha: .22;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --acc-label: {a['label_dk']}; --acc-btn: {a['btn_dk']}; --acc-on: {a['on_dk']};
        --paper: #16121c; --dot: rgba(255,255,255,.06); --card: #221c2b; --ink: #f4ede4; --ink-2: #b7aec2;
        --line: rgba(255,255,255,.10); --chip: #2b2534; --card-shadow: rgba(0,0,0,.55); --wash-alpha: .28;
      }}
    }}
    html {{ color-scheme: light dark; }}
    body {{ margin: 0; color: var(--ink); font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; line-height: 1.6;
      background: radial-gradient(ellipse 120% 420px at 50% 0, rgba(var(--acc-wash), var(--wash-alpha)), transparent 70%),
        radial-gradient(circle, var(--dot) 1.25px, transparent 1.6px) 0 0 / 18px 18px, var(--paper); }}
    .site-header {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px 18px; max-width: 1120px; margin: 0 auto; padding: 14px 16px; }}
    .brand {{ display: inline-flex; gap: 10px; align-items: center; text-decoration: none; color: var(--ink); }}
    .brand-mark {{ width: 44px; height: 44px; border-radius: 12px; }}
    .brand-text {{ display: flex; flex-direction: column; }}
    .brand-name {{ font-weight: 800; color: var(--ink); }}
    .brand-tagline {{ font-size: .86rem; color: var(--ink-2); }}
    .nav-links a {{ color: var(--ink); font-weight: 600; text-decoration: none; }}
    .nav-toggle {{ display: none; }}
    @media (max-width: 1100px) {{ .nav-ready .nav-toggle {{ display: inline-flex; }} .nav-ready .nav-links, .nav-ready > .bot-banner {{ display: none; }} .nav-ready.nav-open .nav-links {{ display: flex; }} }}
    @media (max-width: 1320px) {{ .brand-tagline {{ display: none; }} }}
    .page-wrap {{ max-width: 1120px; margin: 0 auto; padding: 4px 12px 42px; }}
    .holiday-card {{ position: relative; max-width: 820px; margin: 0 auto; background: var(--card); border-radius: 28px; box-shadow: 0 14px 34px var(--card-shadow); }}
    .cal-band {{ position: relative; min-height: 150px; padding: 32px 22px 12px; border-radius: 28px 28px 0 0; color: #fff;
      background: linear-gradient(rgba(0,0,0,.14), rgba(0,0,0,.14)), linear-gradient(135deg, var(--acc-mid) 0%, var(--acc-mid) 35%, var(--acc-deep) 100%); }}
    .cal-top {{ margin: 0; font-size: 12px; line-height: 16px; letter-spacing: 2.5px; font-weight: 700; text-transform: uppercase; text-shadow: 0 2px 4px rgba(0,0,0,.25); }}
    .cal-day {{ margin: 0; font-family: "Fraunces", Georgia, "Times New Roman", serif; font-weight: 800; font-size: 76px; line-height: 84px; text-shadow: 0 5px 16px rgba(0,0,0,.25); }}
    .cal-hole {{ position: absolute; top: 10px; width: 14px; height: 14px; border-radius: 50%; background: var(--paper); box-shadow: inset 0 1.3px 0 rgba(0,0,0,.32); }}
    .cal-hole:first-of-type {{ left: calc(50% - 69px); }} .cal-hole:nth-of-type(2) {{ left: calc(50% + 55px); }}
    .cal-medal {{ position: absolute; right: 18px; bottom: -34px; z-index: 2; width: 96px; height: 96px; border-radius: 50%; display: grid; place-items: center;
      font-size: 50px; line-height: 1; background: radial-gradient(circle, rgba(var(--acc-wash), .28) 0, transparent 66%), var(--card); box-shadow: 0 6px 16px rgba(0,0,0,.18); }}
    .cal-tear {{ height: 2px; background: repeating-linear-gradient(90deg, var(--line) 0 5px, transparent 5px 9px); }}
    .cal-body {{ padding: 30px 22px 18px; }}
    .cal-body .eyebrow {{ margin: 0 0 4px; color: var(--acc-label); font-size: 11px; letter-spacing: 1.8px; font-weight: 700; text-transform: uppercase; }}
    .holiday-title {{ margin: 0 110px 8px 0; font-family: "Fraunces", Georgia, serif; font-weight: 800; font-size: clamp(1.9rem, 1.6vw + 1.4rem, 2.6rem); line-height: 1.1; color: var(--ink); overflow-wrap: anywhere; }}
    .holiday-title .holiday-emoji {{ display: none; }}
    .cal-tagline {{ margin: 0 0 14px; max-width: 46ch; font-family: "Fraunces", Georgia, serif; font-weight: 600; font-size: 1.22rem; line-height: 1.4; color: var(--acc-label); text-wrap: pretty; }}
  </style>"""


def card_band(d, emoji, label=None, top=None):
    """The band: weekday · month year, the big day number, binder holes and the emoji medallion.
    label/top override the number/top line for pages without a single date."""
    full = f"{d:%A}, {MONTHS[d.month - 1]} {d.day}, {d.year}" if d else (top or "")
    top_line = top or f"{d:%A} · {MONTHS[d.month - 1]} {d.year}"
    num = label or str(d.day)
    medal = f'<span class="cal-medal" aria-hidden="true">{emoji}</span>' if emoji else ""
    return (f'<div class="cal-band" role="img" aria-label="{full}">'
            f'<span class="cal-hole"></span><span class="cal-hole"></span>'
            f'<p class="cal-top" aria-hidden="true">{top_line}</p><p class="cal-day" aria-hidden="true">{num}</p>{medal}</div>'
            f'<div class="cal-tear" aria-hidden="true"></div>')


BAND_RE = re.compile(r'<div class="cal-band".*?<div class="cal-tear" aria-hidden="true"></div>', re.S)
STYLE_RE = re.compile(r'<style>\s*' + re.escape(CRITICAL_MARK) + r'.*?</style>', re.S)


def page_emoji(s):
    m = re.search(r'<span class="holiday-emoji" aria-hidden="true">(.*?)</span>', s)
    return m.group(1).strip() if m else ""


def apply(s, d, position=0, label=None, top=None):
    """Writes the band and the critical CSS for date d into an already-converted page (idempotent)."""
    pal_date = d or dt.date(2027, 1, 1)
    s = STYLE_RE.sub(lambda _: critical_css(palette_index(pal_date, position)), s, count=1)
    s = BAND_RE.sub(lambda _: card_band(d, page_emoji(s), label, top), s, count=1)
    return s


def special_band(slug, year):
    """(date_or_None, label, top) for pages with no single date (see refresh_holiday_dates.special)."""
    if slug == "100th-day-of-school":
        return None, "100", f"School day · Jan–Feb {year}"
    if slug == "national-running-backs-day":
        return None, "TBA", f"A fall Sunday · {year}"
    if slug == "teacher-appreciation-week":
        may1 = dt.date(year, 5, 1)
        mon = may1 + dt.timedelta(days=(7 - may1.weekday()) % 7)
        return mon, f"{mon.day}–{mon.day + 4}", f"Mon–Fri · May {year}"
    return None


def card_date(slug, year, dates):
    """(date, label, top) for the card: the page's date in [year] (dates = refresh_holiday_dates.load_dates),
    Feb 29 -> the next leap day, special pages per special_band(), or a starred placeholder if there's no date."""
    sp = special_band(slug, year)
    if sp:
        return sp
    if slug not in dates:
        return None, "★", f"Every year · {year}"
    m, d = dates[slug]
    y = year
    if (m, d) == (2, 29):
        while not (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)):
            y += 1
    return dt.date(y, m, d), None, None


def positions():
    """slug -> index within its day in holidays.json (0 = the day's primary), which offsets the palette like the app."""
    data = json.loads((Path(__file__).resolve().parent / "holidays.json").read_text(encoding="utf-8"))
    return {h["slug"]: i for items in data["holidays"].values() for i, h in enumerate(items) if h.get("slug")}


def refresh(s, slug, year, dates, pos):
    """Re-dates an already-converted page's card (refresh_holiday_dates.py calls this every December)."""
    if 'class="cal-band"' not in s:
        return s
    d, label, top = card_date(slug, year, dates)
    return apply(s, d, pos.get(slug, 0), label, top)


if __name__ == "__main__":
    for i, p in enumerate(PALETTES):
        a = accent(i)
        print(p[0], a, round(contrast(int(a['label'][1:], 16), CARD_LIGHT), 2), round(contrast(int(a['label_dk'][1:], 16), CARD_DARK), 2))
