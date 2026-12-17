/* Holidle teaser: turns a Holidle promo box into the start of today's game.
 *
 * Any <aside class="holidle-promo" data-holidle-teaser="<placement>"> gets:
 *   - today's emoji (the puzzle's first clue), from /play/emojis.json;
 *   - a "Your first guess" box with holiday-name suggestions (from /play/names.json,
 *     loaded only when the box is used). Guessing opens /play/?g=<guess>, which plays it.
 * Someone who already played today sees how it went instead.
 * Same day math and localStorage keys as /play/ (holidle:game).
 */
(function () {
  var boxes = document.querySelectorAll('[data-holidle-teaser]');
  if (!boxes.length || !window.fetch) return;

  var css = document.createElement('style');
  css.textContent =
    '.holidle-teaser-form{display:flex;gap:8px;margin-top:10px;max-width:440px}' +
    '.holidle-teaser-form input{flex:1;min-width:0;padding:10px 12px;border:0;border-radius:10px;font:inherit;font-size:16px;color:#1f2937;background:#fff}' +
    '.holidle-teaser-form input:focus{outline:3px solid #f3e8ff;outline-offset:1px}' +
    '.holidle-teaser-form button{flex:none;padding:10px 16px;border:0;border-radius:10px;font:inherit;font-weight:700;cursor:pointer;color:#4c0d38;background:#fde68a}' +
    '.holidle-teaser-form button:hover,.holidle-teaser-form button:focus-visible{background:#fcd34d}' +
    '.holidle-teaser-clue{display:block;margin-top:4px;font-size:.8rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:rgba(255,255,255,.75)}' +
    '.holidle-teaser-msg{display:block;min-height:1.2em;margin-top:4px;font-size:.85rem;color:#fde68a}' +
    '@media (max-width:520px){.holidle-teaser-form{flex-direction:column}}';
  document.head.appendChild(css);

  function store(k) { try { return JSON.parse(localStorage.getItem('holidle:' + k)); } catch (e) { return null; } }
  function track(name, params) { try { if (window.gtag) window.gtag('event', name, params || {}); } catch (e) {} }
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (text) e.textContent = text;
    return e;
  }
  function norm(s) { return String(s).toLowerCase().replace(/[’']/g, "'").replace(/\s+/g, ' ').trim(); }

  var names = null, namesLoading = null, listCount = 0;
  function loadNames(list) {
    if (!namesLoading) {
      namesLoading = fetch('/play/names.json').then(function (r) { return r.json(); }).then(function (d) { names = d.n || []; return names; })
        .catch(function () { names = []; return names; });
    }
    namesLoading.then(function (n) {
      if (list.childElementCount) return;
      var frag = document.createDocumentFragment();
      n.forEach(function (name) { frag.appendChild(el('option', { value: name })); });
      list.appendChild(frag);
    });
  }

  fetch('/play/emojis.json').then(function (r) { return r.json(); }).then(function (d) {
    var now = new Date(), p = d.epoch.split('-').map(Number);
    var days = Math.floor((Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) - Date.UTC(p[0], p[1] - 1, p[2])) / 864e5);
    var num = Math.max(1, days + 1);
    var emoji = d.e[((num - 1) % d.e.length + d.e.length) % d.e.length];
    var game = store('game');
    var played = game && game.num === num ? game : null;
    boxes.forEach(function (box) { setUp(box, emoji, played); });
  }).catch(function () {});

  function setUp(box, emoji, played) {
    var placement = box.getAttribute('data-holidle-teaser') || 'teaser';
    var emojiEl = box.querySelector('.holidle-promo-emoji');
    var text = box.querySelector('.holidle-promo-text');
    var btn = box.querySelector('.holidle-promo-btn');
    if (emojiEl && emoji) emojiEl.textContent = emoji;
    if (!text) return;
    var title = text.querySelector('strong');

    // Already played today: show how it went instead of a guess box.
    if (played && played.status !== 'playing') {
      if (title) title.textContent = played.status === 'won'
        ? 'You solved today’s Holidle in ' + played.guesses.length + (played.guesses.length === 1 ? ' guess!' : ' guesses!')
        : 'Today’s Holidle got you. A new one is up at midnight.';
      if (btn) btn.textContent = 'See your result';
      return;
    }
    if (played && played.guesses && played.guesses.length) {
      if (title) title.textContent = 'You’re on guess ' + (played.guesses.length + 1) + ' of 5 in today’s Holidle';
      if (btn) btn.textContent = 'Keep playing';
      return;
    }

    if (title) title.textContent = 'What weird holiday is today’s Holidle?';
    var listId = 'holidle-names-' + (++listCount);
    var form = el('form', { class: 'holidle-teaser-form', action: '/play/', role: 'search' });
    var input = el('input', { type: 'text', name: 'g', list: listId, placeholder: 'Your first guess…', autocomplete: 'off',
      enterkeyhint: 'go', 'aria-label': 'Your first guess: type a holiday name' });
    var list = el('datalist', { id: listId });
    var go = el('button', { type: 'submit' }, 'Guess');
    var msg = el('span', { class: 'holidle-teaser-msg', 'aria-live': 'polite' });
    form.appendChild(input); form.appendChild(go); form.appendChild(list);
    var clue = el('span', { class: 'holidle-teaser-clue' }, 'Clue 1 of 5: the emoji');
    if (title) title.parentNode.insertBefore(clue, title.nextSibling); else text.insertBefore(clue, text.firstChild);
    text.appendChild(form);
    text.appendChild(msg);
    if (btn) btn.style.display = 'none'; // the Guess button opens the game too, even with no guess

    input.addEventListener('focus', function () { loadNames(list); }, { once: true });
    input.addEventListener('input', function () { msg.textContent = ''; });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var g = input.value.trim();
      if (names && names.length && g) {
        var hit = null, k = norm(g);
        for (var i = 0; i < names.length; i++) if (norm(names[i]) === k) { hit = names[i]; break; }
        if (!hit) { msg.textContent = 'Pick a holiday from the suggestions.'; input.focus(); return; }
        g = hit;
      }
      track('holidle_teaser_guess', { placement: placement, has_guess: !!g });
      location.href = '/play/?' + (g ? 'g=' + encodeURIComponent(g) + '&' : '') +
        'utm_source=site&utm_medium=' + encodeURIComponent(placement + '_guess') + '&utm_campaign=holidle';
    });
  }
})();
