#!/usr/bin/env node
// Builds a 1200x630 "calendar page" share image for every holiday page and
// points the page's og:image / twitter:image at it.
//
//   node tools/og/build_og_images.js            # all pages (skips unchanged)
//   node tools/og/build_og_images.js <slug> ... # just these pages
//   node tools/og/build_og_images.js --force    # re-render everything
//
// Reads each holiday/<slug>/index.html: name + emoji from the <h1 class="holiday-title">,
// date from the first "Weekday, Month D, YYYY" in <p class="date-answer"> (so run
// refresh_holiday_dates.py first each December). Writes assets/og/<slug>.jpg (<= 90 KB)
// and records an input hash in assets/og/manifest.json, so a second run changes nothing.
// Needs Playwright: uses ./node_modules if present, else ~/github/puzzle-otters/node_modules.
'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const os = require('os');

const ROOT = path.resolve(__dirname, '..', '..');
const OUT = path.join(ROOT, 'assets', 'og');
const MANIFEST = path.join(OUT, 'manifest.json');
const TEMPLATE = path.join(__dirname, 'template.html');
const SITE = 'https://www.obscureholidaycalendar.com';
const MAX_BYTES = 90 * 1024;
// Pages that keep a hand-made share image (only the meta width/height/alt is managed).
const CUSTOM = { 'national-couch-cleaning-day': '/assets/social/national-couch-cleaning-day-og.png' };
// Pages whose date isn't a single "Weekday, Month D, YYYY".
const SPECIAL = {
  '100th-day-of-school': { weekday: 'School day', num: '100', month: 'Jan–Feb', when: 'The 100th day of school, 2027' },
  'national-running-backs-day': { weekday: 'Sunday', num: 'TBA', month: 'Fall 2027', when: 'A Sunday Night Football game, fall 2027' },
  'teacher-appreciation-week': { weekday: 'Week of', num: '3', month: 'May', when: 'May 3–7, 2027' },
};

function loadPlaywright() {
  const tries = ['playwright', path.join(os.homedir(), 'github/puzzle-otters/node_modules/playwright')];
  for (const t of tries) { try { return require(t); } catch (_) {} }
  throw new Error('Playwright not found: npm i playwright (or keep ~/github/puzzle-otters/node_modules)');
}

const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", rsquo: '’', lsquo: '‘', rdquo: '”', ldquo: '“', ndash: '–', mdash: '—', nbsp: ' ', eacute: 'é', hellip: '…' };
const decode = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) =>
  e[0] === '#' ? String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10)) : (ENT[e] ?? m));
const attr = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

function readPage(slug) {
  const file = path.join(ROOT, 'holiday', slug, 'index.html');
  const html = fs.readFileSync(file, 'utf8');
  const h1 = html.match(/<h1 class="holiday-title">([\s\S]*?)<\/h1>/);
  if (!h1) throw new Error(`${slug}: no <h1 class="holiday-title">`);
  const emoji = (h1[1].match(/<span class="holiday-emoji"[^>]*>([^<]*)<\/span>/) || [])[1] || '';
  const name = decode(h1[1].replace(/<span class="holiday-emoji"[\s\S]*?<\/span>/, '').replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
  let card = SPECIAL[slug];
  if (!card) {
    const ans = (html.match(/<p class="date-answer"[^>]*>([\s\S]*?)<\/p>/) || [])[1] || '';
    const d = decode(ans.replace(/<strong>[\s\S]*?<\/strong>/, '')).match(/(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), ([A-Z][a-z]+) (\d{1,2}), (\d{4})/);
    if (!d) throw new Error(`${slug}: no date in <p class="date-answer"> (add it to SPECIAL in ${path.basename(__filename)})`);
    card = { weekday: d[1], num: d[3], month: d[2], when: `${d[1]}, ${d[2]} ${d[3]}, ${d[4]}` };
  }
  return { file, html, data: { name, emoji, ...card } };
}

// Keep og:image / twitter:image (+ width/height/alt) in one canonical block.
function updateMeta(html, imgUrl, alt) {
  const a = attr(alt);
  html = html.replace(/[ \t]*<meta property="og:image:(width|height|alt)"[^>]*>\r?\n?/g, '')
             .replace(/[ \t]*<meta name="twitter:image:alt"[^>]*>\r?\n?/g, '');
  let n = 0;
  html = html.replace(/([ \t]*)<meta property="og:image" content="[^"]*" \/>/, (m, ind) => { n++;
    return `${ind}<meta property="og:image" content="${imgUrl}" />\n${ind}<meta property="og:image:width" content="1200" />\n` +
           `${ind}<meta property="og:image:height" content="630" />\n${ind}<meta property="og:image:alt" content="${a}" />`; });
  html = html.replace(/([ \t]*)<meta name="twitter:image" content="[^"]*" \/>/, (m, ind) => { n++;
    return `${ind}<meta name="twitter:image" content="${imgUrl}" />\n${ind}<meta name="twitter:image:alt" content="${a}" />`; });
  if (n !== 2) throw new Error('og:image or twitter:image meta tag missing');
  return html;
}

async function main() {
  const args = process.argv.slice(2);
  const force = args.includes('--force');
  const only = args.filter((a) => !a.startsWith('--'));
  const slugs = (only.length ? only : fs.readdirSync(path.join(ROOT, 'holiday'))
    .filter((s) => fs.existsSync(path.join(ROOT, 'holiday', s, 'index.html')))).sort();
  fs.mkdirSync(OUT, { recursive: true });
  const manifest = fs.existsSync(MANIFEST) ? JSON.parse(fs.readFileSync(MANIFEST, 'utf8')) : {};
  const tplHash = crypto.createHash('sha1').update(fs.readFileSync(TEMPLATE)).digest('hex').slice(0, 10);

  let browser, page, rendered = 0, pagesChanged = 0;
  for (const slug of slugs) {
    const { file, html, data } = readPage(slug);
    const alt = `Calendar page for ${data.name}: ${data.when}`;
    let imgPath;
    if (CUSTOM[slug]) {
      imgPath = CUSTOM[slug];
    } else {
      imgPath = `/assets/og/${slug}.jpg`;
      const jpg = path.join(OUT, `${slug}.jpg`);
      const hash = crypto.createHash('sha1').update(tplHash + JSON.stringify(data)).digest('hex').slice(0, 16);
      if (force || manifest[slug] !== hash || !fs.existsSync(jpg)) {
        if (!browser) {
          const { chromium } = loadPlaywright();
          browser = await chromium.launch();
          page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
          await page.goto('file://' + TEMPLATE, { waitUntil: 'networkidle' });
          await page.evaluate(() => document.fonts.ready);
        }
        await page.evaluate((d) => window.render(d), data);
        let buf;
        for (const q of [76, 70, 64, 56, 48]) {
          buf = await page.screenshot({ type: 'jpeg', quality: q });
          if (buf.length <= MAX_BYTES) break;
        }
        if (buf.length > MAX_BYTES) console.warn(`warning: ${slug}.jpg is ${buf.length} bytes`);
        fs.writeFileSync(jpg, buf);
        manifest[slug] = hash;
        rendered++;
      }
    }
    const next = updateMeta(html, SITE + imgPath, alt);
    if (next !== html) { fs.writeFileSync(file, next); pagesChanged++; }
  }
  if (browser) await browser.close();
  const sorted = Object.fromEntries(Object.keys(manifest).sort().map((k) => [k, manifest[k]]));
  const out = JSON.stringify(sorted, null, 1) + '\n';
  if (!fs.existsSync(MANIFEST) || fs.readFileSync(MANIFEST, 'utf8') !== out) fs.writeFileSync(MANIFEST, out);
  console.log(`${slugs.length} pages checked, ${rendered} images rendered, ${pagesChanged} pages updated`);
}

main().catch((e) => { console.error(e.message || e); process.exit(1); });
