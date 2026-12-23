/*! "Today's weird holiday" widget · Obscure Holiday Calendar · https://www.obscureholidaycalendar.com/embed/
 *
 * Paste on any site:
 *   <div class="ohc-today"><a href="https://www.obscureholidaycalendar.com/">Weird holidays today from Obscure Holiday Calendar</a></div>
 *   <script src="https://www.obscureholidaycalendar.com/embed/today.js" async></script>
 *
 * Options (attributes on the div):
 *   data-theme="light" | "dark" | "auto" (default auto: follows the visitor's system setting)
 *   data-show="all" (default: today's holiday plus the day's other holidays) | "one"
 *   data-width="320px" (default: fills its container up to 420px)
 * Shows the visitor's own local date. Styles live in a shadow root, so the host page's CSS can't break it.
 */
(function () {
  "use strict";
  var me = document.currentScript;
  var BASE = (me && me.src) ? me.src.replace(/\/embed\/today\.js.*$/, "") : "https://www.obscureholidaycalendar.com";
  var SITE = "https://www.obscureholidaycalendar.com";
  var dataPromise = null;

  function load() {
    if (!dataPromise) {
      dataPromise = fetch(BASE + "/embed/days.json").then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      });
    }
    return dataPromise;
  }

  function pad(n) { return (n < 10 ? "0" : "") + n; }

  function holidaysFor(data, now) {
    var mmdd = pad(now.getMonth() + 1) + "-" + pad(now.getDate());
    var iso = now.getFullYear() + "-" + mmdd;
    return (data.d[mmdd] || []).concat(data.f[iso] || []);
  }

  function firstEmoji(s) { // some holidays carry several emoji; the card shows one
    s = String(s || "").trim();
    if (!s) return "🎉";
    if (window.Intl && Intl.Segmenter) {
      var it = new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(s)[Symbol.iterator]().next();
      if (!it.done) return it.value.segment;
    }
    return s;
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }

  var CSS =
    ":host{display:block;max-width:var(--ohc-width,420px);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}" +
    ".c{--bg:#fff;--fg:#0f172a;--mu:#64748b;--bd:#e2e8f0;--ac:#6d28d9;--soft:#f5f3ff;border:1px solid var(--bd);border-radius:16px;background:var(--bg);color:var(--fg);padding:16px 18px 12px;box-shadow:0 6px 20px rgba(15,23,42,.07);line-height:1.4}" +
    ".dark{--bg:#111827;--fg:#f8fafc;--mu:#94a3b8;--bd:#334155;--ac:#c4b5fd;--soft:#1e1b4b}" +
    "@media (prefers-color-scheme:dark){.auto{--bg:#111827;--fg:#f8fafc;--mu:#94a3b8;--bd:#334155;--ac:#c4b5fd;--soft:#1e1b4b}}" +
    ".k{font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--mu);margin:0 0 8px}" +
    ".m{display:flex;gap:12px;align-items:center;text-decoration:none;color:inherit}" +
    ".e{font-size:40px;line-height:1;flex:none}" +
    ".n{font-size:20px;font-weight:800;margin:0;color:var(--fg)}" +
    ".m:hover .n{color:var(--ac);text-decoration:underline}" +
    ".more{margin:12px 0 0;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:6px}" +
    ".more a{display:inline-block;background:var(--soft);color:var(--ac);font-size:13px;font-weight:600;padding:4px 10px;border-radius:999px;text-decoration:none}" +
    ".more a:hover{text-decoration:underline}" +
    ".f{margin-top:12px;padding-top:8px;border-top:1px solid var(--bd);font-size:12px;color:var(--mu)}" +
    "::slotted(a){color:var(--mu)!important;font-size:12px!important;text-decoration:none!important}" +
    "::slotted(a:hover){text-decoration:underline!important}";

  function link(slug, host) {
    return SITE + "/holiday/" + slug + "/?utm_source=" + encodeURIComponent(host || "embed") +
      "&utm_medium=widget&utm_campaign=embed_today";
  }

  function render(el, data) {
    var now = new Date();
    var list = holidaysFor(data, now);
    var show = el.getAttribute("data-show") === "one" ? 1 : 4;
    var theme = (el.getAttribute("data-theme") || "auto").toLowerCase();
    var host = location.hostname.replace(/^www\./, "");
    var dateText = now.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" });
    var html = '<div class="c ' + (theme === "dark" ? "dark" : theme === "light" ? "" : "auto") + '">' +
      '<p class="k">Today is ' + esc(dateText) + "</p>";
    if (list.length) {
      var top = list[0];
      html += '<a class="m" target="_blank" rel="noopener" href="' + link(top[2], host) + '">' +
        '<span class="e" aria-hidden="true">' + esc(firstEmoji(top[1])) + '</span><p class="n">' + esc(top[0]) + "</p></a>";
      if (show > 1 && list.length > 1) {
        html += '<ul class="more" aria-label="Also today">';
        list.slice(1, show).forEach(function (h) {
          html += '<li><a target="_blank" rel="noopener" href="' + link(h[2], host) + '">' + esc((h[1] ? h[1] + " " : "") + h[0]) + "</a></li>";
        });
        html += "</ul>";
      }
    } else {
      html += '<a class="m" target="_blank" rel="noopener" href="' + SITE + '/holiday/"><span class="e">🎉</span><p class="n">See today’s fun holidays</p></a>';
    }
    html += '<div class="f"><slot></slot></div></div>';
    el.shadowRoot.innerHTML = "<style>" + CSS + "</style>" + html;
  }

  function init() {
    var els = document.querySelectorAll(".ohc-today:not([data-ohc-ready])");
    if (!els.length) return;
    Array.prototype.forEach.call(els, function (el) {
      el.setAttribute("data-ohc-ready", "1");
      if (!el.attachShadow) return; // very old browsers keep the plain link
      if (!el.querySelector("a")) { // keep a visible credit even if the snippet's link was removed
        el.innerHTML = '<a href="' + SITE + '/">Weird holidays today from Obscure Holiday Calendar</a>';
      }
      var w = el.getAttribute("data-width");
      el.attachShadow({ mode: "open" });
      if (w) el.style.setProperty("--ohc-width", w);
      el.shadowRoot.innerHTML = "<style>" + CSS + '</style><div class="c auto"><p class="k">Today’s holiday…</p><div class="f"><slot></slot></div></div>';
    });
    load().then(function (data) {
      Array.prototype.forEach.call(els, function (el) { if (el.shadowRoot) render(el, data); });
    }).catch(function () { /* leave the credit link; nothing else to do */ });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
