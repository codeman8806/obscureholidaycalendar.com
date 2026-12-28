# Obscure Holiday Calendar: notes for Claude

This repo is the public website (www.obscureholidaycalendar.com, served from GitHub `codeman8806/obscureholidaycalendar.com`, behind Cloudflare) plus the Discord bot (`bot/`) and Slack bot (`slack-bot/`).

- **Pushing to `main` deploys everything.** The site updates within about a minute, and Railway redeploys both bots automatically.
- **The repo is PUBLIC.** Never commit secrets or paid downloads, such as the marketing calendar PDF.

## Source of truth

- **Holiday data lives in Firebase Realtime Database:** `https://gen-lang-client-0034763265-default-rtdb.firebaseio.com/`.
  - `holidays/<MM-DD>/<index>`: index 0 is the day's primary holiday, index 1 the alternate.
  - `floatingHolidays/<slug>`: holidays with a `dateRule` instead of a fixed date.
- **This repo can only read Firebase.** Write access is in `~/github/Curator`: `google-services.json` is a service-account key, used with `firebase_admin`. Run those scripts with plain `python3`, not `-I`. Back up the node before writing.
- **Every holiday entry must have a `slug`** that matches its page folder `holiday/<slug>/`. The mobile apps link to the site using it.

## Adding a new holiday: the full checklist

1. **Add it to Firebase** via Curator: name, emoji, description, funFacts and slug.
2. **Sync it down:**
   ```
   ./update_holidays_from_firebase.sh
   ```
   This updates `holidays.json`, `bot/holidays.json` and `slack-bot/holidays.json`, writes a `holidays_snapshot_*.json`, **and rebuilds the Holidle puzzles** (`play/puzzles.json`). Existing puzzle numbers never change; new holidays join the end of the queue.
   It also runs `apply_taglines.py` (see "Taglines" below), so a new batch of taglines lands on the pages; review and commit those page changes too.
3. **Hand-write the page** `holiday/<slug>/index.html` by copying a current holiday page as the template, with researched content.
   - Pages are hand-maintained. The old generators were deleted on purpose; don't recreate them.
   - Then run `python3 refresh_holiday_dates.py <coming year>`: besides the title/date bits it redraws the copied calendar page card (weekday, day number, month, the day's colors) for the new page's date.
   - Promos: keep the app badges in the card plus **one** secondary box (see "Look and promos" below); don't add the old Holidle/work/calendar boxes back.
   - Don't add AdSense; it was removed from the site on 2026-12-03.
4. **Update what the new page touches:**
   - the calendar grid (`holiday/index.html`);
   - the month guide in `articles/<month>/`;
   - "Also on this date" sibling links;
   - neighbouring days' "Continue your streak" links;
   - the sitemaps (`python3 generate_sitemaps.py`; static pages are listed in its `STATIC_PAGE_PATHS`).
   - its share image: `node tools/og/build_og_images.js <slug>` writes `assets/og/<slug>.jpg` and points the page's og:image/twitter:image at it (see `tools/og/README.md`).
5. **Commit and push.** Commit only the files from this change. Leave unrelated work-in-progress uncommitted; see "Paused work" below.

Mobile apps need no rebuild for a new holiday; they read Firebase directly.

## Taglines (2026-12-28)

- Holidays in Firebase can have an optional `tagline`: a punchy one-liner (≤ ~140 characters), added in batches (Dec 29–Feb 28 first). The `description` paragraph stays as it is.
- **`apply_taglines.py`** (idempotent; the sync script runs it) puts each tagline on its page, matched by slug:
  - a `<p class="cal-tagline">` lead line right under the card's `<h1>` (styled by `.cal-tagline` in `holiday_card.critical_css()`: Fraunces, the day's `--acc-label`);
  - meta description `<date sentence> <tagline>` when that fits in 160 characters, else the tagline alone (the title keeps the year and date); the Article/WebPage JSON-LD `description` matches it;
  - og:description and twitter:description = the tagline.
  - A holiday that loses its tagline gets the old description back and no lead line.
- The logic lives in `refresh_holiday_dates.process()`, so the December date refresh keeps taglines. `apply_taglines.py` runs that for every page at the year the page already shows, so it never moves a page to a new year.
- For a new hand-written page: run `refresh_holiday_dates.py` as usual; it adds the tagline too.
- The apps show the tagline under the holiday name on the Today card ("Tell me more" reveals the description and fun facts). The apps' notifications, widgets, share cards (and Siri/Spotlight on iOS) prefer it over the description.

## Holidle (daily game), live since 2026-12-07

- **Files:**
  - `play/index.html`: the game, a self-contained page.
  - `play/puzzles.json`: generated; don't hand-edit.
  - `build_game_puzzles.py`: the generator. It hides any fact word sharing a 4-letter root with the answer.
- **Puzzle #1 = 2026-12-07** (the `epoch` in puzzles.json). The puzzle rolls over at the player's local midnight. `?n=<number>` plays any puzzle as practice, without counting toward stats.
- **Linked from:** a "Holidle" nav link on every page, a homepage hero button, `/holidle` in the Discord bot and `/ohc-holidle` in the Slack bot.
- **Teaser (2026-12-16):** `play/teaser.js` turns any `<aside class="holidle-promo" data-holidle-teaser="<placement>">` into today's emoji plus a "Your first guess" box (suggestions from `play/names.json`, which `build_game_puzzles.py` writes). Guessing opens `/play/?g=<name>`, which plays it as guess 1 (`holidle_start` gets `from: teaser`). Players who already played see their result or progress instead. It's on the homepage, every month guide, the guides index and `/holiday/`; the holiday pages keep the plain banner. GA4 event: `holidle_teaser_guess`.
- **The mobile apps play it natively.** Android (`HolidleGame.kt`/`HolidleScreen.kt`) and iOS (`HolidleView.swift`) download `play/puzzles.json` from the live site. Keep its format backward compatible: same keys (`epoch`, `names[n,m,d]`, `puzzles[name,slug,m,d,emoji,facts,skeleton]`), never reorder or remove existing puzzles, and never change `epoch`. Otherwise app users get different puzzles or a broken game until they update.
- **GA4 events:** `holidle_start`, `holidle_complete`, `holidle_share`, `holidle_answer_click`.
- **Name risk:** "-dle" echoes NYT's Wordle trademark. If a cease-and-desist or a GitHub DMCA notice ever arrives, rename it the same day. Run a USPTO search before putting it in the app stores.

## Search titles

- Since 2026-12-25 every holiday page carries the coming year: title (also og:title and twitter:title) `<Name> 2027 (<Mon D>): History &amp; Ideas`, or `<Name> 2027 (<Mon D>)` for long names, kept to ~62 characters; description `<Name> 2027 is <Weekday>, <Month D>.` plus the Overview's first sentence (or a stock tail), under ~160 characters, also copied into the Article/WebPage JSON-LD; a `<p class="date-answer">When is <Name> 2027? ...</p>` box under the date pills; and "In 2027 it falls on ..." appended to the FAQ "When is" answer (visible and JSON-LD).
- **`refresh_holiday_dates.py <year>` writes all of that and nothing else.** Run it every December for the coming year (and after adding a page), then review the diff. It is idempotent. Its `PAGE_DATES`/`PAGE_RULES` cover pages whose date isn't (correctly) in Firebase; drop an entry once Firebase is fixed. Feb 29 holidays point at the next leap year; 100th Day, Teacher Appreciation Week and Running Backs Day have hand-written answers in `special()`.

## Bot promotion (2026-12-17)

- The month guides have a "Bring these holidays to work" box (`<aside class="work-promo">`, styles in `styles.css`) after the Holidle teaser. Holiday pages had a "Celebrate it at work" one until 2026-12-28 (removed in the promo cut; the nav still links both bots). Both link to `/slack-bot/` and `/discord-bot/`. GA4 event: `bot_promo_click {bot, placement}`.
- `/slack-bot/` targets "Slack holiday bot" searches. Its Add to Slack buttons send `slack_install_click {placement}`. Keep its FAQ JSON-LD in sync with the visible FAQ. The daily Slack post is name, emoji, description and link (no fun fact), so don't claim otherwise.
- The floating "Keep the streak going" panel (`.next-rail`, styled in `styles.css` since 2026-12-28) only shows at 1500px+ and sits beside the 820px card. Before 2026-12-17 it covered the right ~170px of the content on every desktop, including the Holidle button.
- `styles.css` is loaded as `styles.css?v=<date>`. Bump the version on every page when changing it, or Cloudflare serves the old file.

## Puzzle Otters promotion (2026-12-20)

- (Holiday pages since 2026-12-28: see "Look and promos" below; they keep at most one Puzzle Otters element.) Month guides and the homepage have a "Meet Puzzle Otters" box (`<aside class="po-promo">`, styles in `styles.css`), right after the work-promo box (on the homepage, after the Holidle teaser). Buttons: "Play free" (puzzleotters.com/daily with `utm_source=obscureholidaycalendar&utm_campaign=<placement>`) and "iPhone app" (App Store id6847216812). GA4 event: `po_promo_click {target, placement}`.
- Since 2026-12-21, higher up too, because almost nobody scrolled down to the box (it sat ~5.5 phone screens down):
  - Holiday pages have a slim one-line `<aside class="po-strip">` right after the Overview section (placement `holiday_top`); since 2026-12-28 it's their only PO element (no lower box).
  - 12 puzzle/word/game holidays (crossword, puzzle, Scrabble, dictionary, thesaurus, grammar, train your brain, tongue twister, video game, card playing, both Morse code days) have the full box right under the hero instead (placement `puzzle_holiday`), with no strip and no lower box. A new holiday in that theme should get the same treatment.
  - The holiday library (`/holiday/`) has the full box above the month grid (placement `library`).
  - Judge the placements by `po_promo_click` placement in GA4 after a few weeks, then drop the ones that don't earn clicks.
- Holidle's result card keeps its OHC app button first, with a small Puzzle Otters link under it (`placement: holidle`).
- Holidays that have a Puzzle Otters word search page (puzzleotters.com/word-search/<slug>, one per aired daily set) point their promo at it: the strip says "Play the free <holiday> word search" (`holiday_top_ws`), and on puzzle holidays the box's button says "Play the word search" (`puzzle_holiday_ws`). The puzzle-otters repo's `tools/web/make-word-search-pages.js` makes those edits here; commit and push them after running it.
- The bots' scheduled daily posts link to puzzleotters.com/daily (since 2026-12-21): Discord adds a "🦦 Play today's puzzles" button (`utm_source=discord&utm_campaign=daily_post`, hidden when a Premium server turned branding off); Slack adds a line under the post (`utm_source=slack`, hidden when promotions are off). Slash-command replies don't get it.
- When the Android app is on Google Play, add a Play button to the box.

## Look and promos (2026-12-28)

- **The site looks like the app's "calendar page" design.** `styles.css` holds the tokens from the Android app's `OhcPaperLight`/`OhcPaperDark` (`ui/theme/OhcTokens.kt`): cream paper `#FBF4EA` with an 18px dot grid, ink `#3B2A1F`, card `#FFFDF8`, chip `#F3E9DA`, Fraunces headings (Google Fonts), and a full dark mode via `prefers-color-scheme`. Tokens sit in `:where(:root)`, so a page's own `:root` wins. Use the tokens (`var(--ink)`, `--ink-2`, `--card`, `--chip`, `--line`, `--acc-label`, `--acc-btn`/`--acc-on`) in new CSS, never hard-coded light colors, or dark mode breaks. Every pair is WCAG AA in both modes.
- **Holiday pages** open with the app's CalendarPageCard in HTML/CSS: `holiday_card.py` writes the band (weekday · month year, big day number, binder holes, emoji medallion, tear line) and the page's critical inline `<style>` (paper tokens + that day's palette: the 14 palettes and `holidayPaletteIndex` from `HolidayBackground.kt`, accents nudged to 4.5:1 like `holidayAccent()`). The date is the coming year's (same as the title); `refresh_holiday_dates.py` redraws it each December. Pages with no single date (100th Day, Running Backs Day, Teacher Appreciation Week) have hand-set bands in `holiday_card.special_band()`.
- **Promos on holiday pages: the app (store badges in the card) plus ONE secondary**, picked by `reskin_2026_12.py` in this order: Etsy/shop products (`#charmed-cardinal`, `#shop-cta`) > a Puzzle Otters pack strip > the teachers box (`po-teach`) > the puzzle-holiday box (`placement:"puzzle_holiday"`) > the word-search strip (`holiday_top_ws`) > the marketing calendar box (`mc-promo mc-day`, on the 189 days in the 2027 calendar, listed in `reskin_mc_days.json` with their industries; only the industries are public, never the post ideas) > the plain Puzzle Otters strip (`po-strip`, `holiday_top`). Removed 2026-12-28: "Why it matters", the header Slack/Discord banner, the calendar strip, the Holidle banner, the work box, the lower PO box and the bottom "Get the app" section. The word-search tool in puzzle-otters still finds the strip and the puzzle-holiday button; on marketing-calendar days there is no strip, so a new word search won't auto-link there.
- **Header:** a Menu button (`.nav-toggle`, inline script after the nav) folds the nav and the Slack/Discord banner on screens up to 1100px; desktop keeps one row (the tagline hides below 1320px to make room).
- `reskin_2026_12.py` is idempotent (rerun = no change). It also handles the Fraunces link, theme-color, the toggle and inline colors on every page.
- **Holidle** (`/play/`) uses the same palette (its own `:root`, light + dark), the site header and `styles.css`, and has WebApplication/Game JSON-LD. Its game script is unchanged.

## Other conventions

- **GA4** ID is `G-JTLDP7FMGV`.
- **GA4 consent mode (2026-12-27):** every page's gtag block sets two `gtag('consent', 'default', …)` lines right before `gtag('js', …)`: EEA + UK + Switzerland (`region: [...]`, 32 country codes) default to all four types denied (GA4 sends cookieless pings, no banner); everywhere else `analytics_storage: 'granted'` (unchanged). New pages copied from a current page get it automatically; keep both lines above `gtag('config')`. Same block on puzzleotters.com, scoreboardwithtimer.com and thecharmedcardinal.com.
- **Contact email** is `support@obscureholidaycalendar.com` (Zoho Mail, since 2026-12-17). Use it for any new page, store listing or bot contact. The old address was retired from the site.
- **The Charmed Cardinal** (the owner's wife's Etsy shop) has product boxes (`#charmed-cardinal`) on 9 holiday pages. If a product is delisted, remove its box.
- **Marketing calendar (live since 2026-12-22):** `/marketing-calendar/` sells the 2027 Holiday Marketing Calendar PDF ($19 business, $49 agency license, since 2026-12-25; was $12) through a Stripe Payment Link in the Obscure Holiday Calendar Stripe account. After payment, Stripe redirects to an unlisted download page on puzzleotters.com (`web/dl/<random>/` in the private puzzle-otters repo, which holds the PDF), because this repo is public. Never put the PDF or the download page's address here. The PDF's sources are in `~/Documents/holiday-marketing-calendar/`. The homepage footer links the sales page.

## Calendar feed, website widget and home page SEO (2026-12-23)

- **`/calendar/`** lets people subscribe to `calendar/obscure-holidays.ics` (the day's primary holiday) or `calendar/obscure-holidays-all.ics` (every holiday) in Google, Apple or Outlook. **`/embed/`** gives site owners a "today's weird holiday" widget: `embed/today.js` (shadow DOM; the snippet's own credit link stays in light DOM as a backlink), reading `embed/days.json`. The iframe version is `/embed/card/` (noindex; `?theme=dark&show=one`).
- **`build_feeds.py`** writes all three data files from holidays.json. `update_holidays_from_firebase.sh` runs it, so adding a holiday updates them. Fixed dates repeat yearly with RRULE; floating holidays are written out for this year plus the next 4, so **rerun it at least once a year** (any sync does).
- GA4 events: `calendar_subscribe {app, feed}`, `calendar_cta_click {placement}`, `embed_copy {kind}`. Widget and feed clicks arrive with `utm_medium=widget` / `utm_medium=ics`.
- Every page's footer links both pages. Month guides and `/holiday/` have a `.cal-strip` line (styled in `styles.css` since 2026-12-28; holiday pages no longer have it).
- **Home page:** the today/this-week lists are filled in by JS, so the static "Weird, rare and funny holidays worth knowing" section plus the FAQ (with FAQPage JSON-LD) give Google real text for "rare/weird/funny holidays" searches. Keep the FAQ JSON-LD in sync with the visible FAQ.
- Month guide titles (January–November) are `Weird &amp; Obscure Holidays in <Month>: All N, Day by Day`. December kept its old title on purpose because it was ranking top 3 during its season; switch it after January.
