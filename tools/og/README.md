# Holiday share images (og:image)

Every `holiday/<slug>/index.html` has its own 1200x630 "calendar page" share image at
`assets/og/<slug>.jpg`, used by `og:image` and `twitter:image` (with width, height and alt tags).

## New holiday page

After copying an existing page and filling it in (including the `date-answer` box; run
`refresh_holiday_dates.py` first if needed):

```
node tools/og/build_og_images.js <slug>
```

It reads the name and emoji from `<h1 class="holiday-title">` and the date from the first
"Weekday, Month D, YYYY" in `<p class="date-answer">`, renders `assets/og/<slug>.jpg`, and
rewrites the page's og:image/twitter:image tags (the copied page still points at the page it was
copied from until you run this). Commit the page, the .jpg and `assets/og/manifest.json`.

## Every December

After `refresh_holiday_dates.py <year>`, run `node tools/og/build_og_images.js` with no
arguments. It only re-renders pages whose name, emoji, date or template changed (hashes in
`manifest.json`), so a second run changes nothing. `--force` re-renders everything.

## Notes

- Needs Playwright: `./node_modules` if present, otherwise `~/github/puzzle-otters/node_modules`.
  Fonts (Fraunces, Manrope) load from Google Fonts, so it needs network; emoji are Apple Color Emoji.
- Pages without a plain date (100th Day of School, National Running Backs Day, Teacher
  Appreciation Week) are in `SPECIAL` in the script; edit those each year if the text changes.
- National Couch Cleaning Day keeps its hand-made image (`CUSTOM` in the script).
- Each JPEG is kept under 90 KB (quality steps down if needed). The design is `template.html`.
