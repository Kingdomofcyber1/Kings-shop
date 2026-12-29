/* Kings Shop — offline + install-on-device (vanilla, CSP-safe: no inline
   handlers, no <style> element; styles set via CSSOM only). */
(function () {
  'use strict';
  var SCRIPT_SRC = document.currentScript && document.currentScript.src;
  var CACHE = 'ks-v11-20261229-pill-collapse';
  var DISMISS_KEY = 'ksInstallDismissedAt';
  var READY_KEY = 'ksOfflineReady';
  var DATA = ['./data/index.json','./data/images.json','./data/price-notifications.json','./data/recent-purchases.json',
    './data/details-ai.json','./data/details-api.json','./data/details-design.json','./data/details-entertainment.json',
    './data/details-esim.json','./data/details-games.json','./data/details-gift-cards.json','./data/details-services.json',
    './data/details-visa.json'];
  for (var i = 1; i <= 19; i++) DATA.push('./data/images-' + (i < 10 ? '0' : '') + i + '.json');
  var SHELL = ['./','./index.html','./ar/','./en/','./offline-install.js','./manifest.webmanifest?v=20261226',
    './icons/icon-192.png?v=20261226','./icons/icon-512.png?v=20261226','./icons/apple-touch-icon.png?v=20261226'];

  function lang() { return (document.documentElement.lang || 'ar').toLowerCase().indexOf('en') === 0 ? 'en' : 'ar'; }
  var T = {
    ar: { install: '📲 ثبّت التطبيق', offline: 'أنت أوفلاين — بتصفح آخر نسخة محفوظة على جهازك، الأسعار والطلب يحتاجوا نت للتأكيد',
      title: '📲 ثبّت Kings Shop على جهازك',
      android: 'أندرويد (Chrome): دوس ⋮ وبعدين «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية».',
      ios: 'آيفون (Safari): دوس زر المشاركة وبعدين «إضافة إلى الشاشة الرئيسية».',
      desktop: 'كمبيوتر (Chrome/Edge): دوس أيقونة التثبيت في شريط العنوان.',
      download: '⬇ نزّل للتصفح أوفلاين', saving: '⬇ بيتحفظ…', ready: '✓ جاهز أوفلاين — الكتالوج محفوظ على جهازك',
      fail: 'معرفناش نحفظ دلوقتي — اتأكد من النت ودوس تاني.', close: 'إغلاق', dismiss: 'إخفاء' },
    en: { install: '📲 Install app', offline: 'You are offline — browsing the last copy saved on this device. Prices and ordering need internet to confirm.',
      title: '📲 Install Kings Shop on this device',
      android: 'Android (Chrome): tap ⋮ then “Install app” (or Add to Home screen).',
      ios: 'iPhone (Safari): tap Share then “Add to Home Screen”.',
      desktop: 'Desktop (Chrome/Edge): click the install icon in the address bar.',
      download: '⬇ Download for offline', saving: '⬇ Saving…', ready: '✓ Offline ready — catalogue saved on this device',
      fail: 'Could not save yet — check your connection and tap again.', close: 'Close', dismiss: 'Dismiss' }
  };
  function t() { return T[lang()]; }
  function standalone() {
    return window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
  }
  function dismissed() {
    try { var v = +localStorage.getItem(DISMISS_KEY); return v && (Date.now() - v) < 14 * 864e5; } catch (e) { return false; }
  }
  function css(el, props) { for (var k in props) el.style[k] = props[k]; return el; }
  function el(tag, text) { var n = document.createElement(tag); if (text) n.textContent = text; return n; }

  var deferred = null;
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); deferred = e; sync(); });
  window.addEventListener('appinstalled', function () { deferred = null; sync(); });

  /* Offline banner */
  var banner = css(el('div'), { position: 'fixed', top: '0', left: '0', right: '0', zIndex: '9998',
    background: '#7c2d12', color: '#fff7ed', font: '600 13px system-ui,sans-serif', textAlign: 'center',
    padding: 'calc(6px + env(safe-area-inset-top)) 12px 6px', display: 'none' });
  banner.setAttribute('role', 'status');
  document.body.appendChild(banner);

  /* Floating install button + dismiss */
  var wrap = css(el('div'), { position: 'fixed', zIndex: '9997', display: 'flex', gap: '8px', alignItems: 'center',
    bottom: 'calc(84px + env(safe-area-inset-bottom))', insetInlineEnd: '12px' });
  var btn = css(el('button'), { background: 'linear-gradient(135deg,#b8860b,#d4af37)', color: '#1a1205', border: '0',
    borderRadius: '999px', padding: '10px 16px', font: '800 14px system-ui,sans-serif', cursor: 'pointer',
    boxShadow: '0 6px 20px rgba(0,0,0,.35)' });
  btn.type = 'button';
  var x = css(el('button', '✕'), { background: 'rgba(13,15,18,.85)', color: '#f6f7f9', border: '0', borderRadius: '999px',
    width: '44px', height: '44px', font: '700 13px system-ui,sans-serif', cursor: 'pointer' });
  x.type = 'button';
  wrap.className='ks-install-pill'; wrap.appendChild(btn); wrap.appendChild(x);
  document.body.appendChild(wrap);

  /* Instructions / download modal */
  var modal = css(el('div'), { position: 'fixed', inset: '0', zIndex: '9999', background: 'rgba(2,6,23,.72)',
    display: 'none', alignItems: 'center', justifyContent: 'center', padding: '16px' });
  modal.setAttribute('role', 'dialog'); modal.setAttribute('aria-modal', 'true');
  var card = css(el('div'), { background: '#0d0f12', color: '#f6f7f9', border: '1px solid #d4af37', borderRadius: '16px',
    maxWidth: '420px', width: '100%', padding: '20px', font: '400 15px/1.6 system-ui,sans-serif',
    boxShadow: '0 20px 60px rgba(0,0,0,.5)' });
  var h = css(el('h3'), { margin: '0 0 10px', color: '#d4af37' });
  var pA = el('p'), pI = el('p'), pD = el('p'), status = css(el('p'), { color: '#cbd5e1', minHeight: '1.2em' });
  [pA, pI, pD, status].forEach(function (p) { p.style.margin = '6px 0'; });
  var dl = css(el('button'), { background: 'linear-gradient(135deg,#b8860b,#d4af37)', color: '#1a1205', border: '0',
    borderRadius: '999px', padding: '10px 16px', font: '800 14px system-ui,sans-serif', cursor: 'pointer', marginTop: '8px' });
  dl.type = 'button';
  var close = css(el('button'), { background: 'transparent', color: '#f6f7f9', border: '1px solid #475569',
    borderRadius: '999px', padding: '9px 16px', font: '700 14px system-ui,sans-serif', cursor: 'pointer',
    marginTop: '8px', marginInlineStart: '8px' });
  close.type = 'button';
  card.appendChild(h); card.appendChild(pA); card.appendChild(pI); card.appendChild(pD);
  card.appendChild(dl); card.appendChild(close); card.appendChild(status);
  modal.appendChild(card);
  document.body.appendChild(modal);

  /* Pill overlap fix (2026-12-29 Gemini harsh review): the full-label fixed
     pill covered edge-card price/discount areas while scrolling the
     catalogue. Past the hero it collapses to a small round icon button
     (full label kept in aria-label/title, expands again near the top or on
     hover/focus), so it never sits over prices at full width. Dismiss (✕,
     14 days) unchanged. */
  var pillCompact = false;
  function paintPill() {
    var L = t();
    btn.textContent = pillCompact ? '📲' : L.install;
    btn.setAttribute('aria-label', L.install); btn.title = L.install;
    btn.style.padding = pillCompact ? '10px 12px' : '10px 16px';
    btn.style.opacity = pillCompact ? '.92' : '1';
  }
  function onScrollPill() {
    var c = pillCompact ? window.scrollY > 380 : window.scrollY > 500;
    if (c !== pillCompact) { pillCompact = c; paintPill(); }
  }
  window.addEventListener('scroll', onScrollPill, { passive: true });
  wrap.addEventListener('mouseenter', function () { if (pillCompact && window.matchMedia('(hover: hover)').matches) { pillCompact = false; paintPill(); } });
  wrap.addEventListener('focusin', function () { if (pillCompact) { pillCompact = false; paintPill(); } });

  function sync() {
    var L = t(), rtl = lang() === 'ar';
    document.documentElement.dir = document.documentElement.dir || (rtl ? 'rtl' : 'ltr');
    paintPill(); x.setAttribute('aria-label', L.dismiss); x.title = L.dismiss;
    banner.textContent = L.offline;
    banner.style.display = navigator.onLine ? 'none' : 'block';
    wrap.style.display = (standalone() || dismissed()) ? 'none' : 'flex';
    h.textContent = L.title; pA.textContent = L.android; pI.textContent = L.ios; pD.textContent = L.desktop;
    close.textContent = L.close;
    var ready = false;
    try { ready = localStorage.getItem(READY_KEY) === '1'; } catch (e) {}
    dl.textContent = ready ? L.ready : L.download;
    card.dir = rtl ? 'rtl' : 'ltr';
  }
  btn.addEventListener('click', function () {
    if (deferred) { deferred.prompt(); deferred.userChoice.then(function () { deferred = null; sync(); }).catch(function () {}); }
    else { sync(); modal.style.display = 'flex'; }
  });
  x.addEventListener('click', function () {
    try { localStorage.setItem(DISMISS_KEY, String(Date.now())); } catch (e) {}
    sync();
  });
  close.addEventListener('click', function () { modal.style.display = 'none'; });
  modal.addEventListener('click', function (e) { if (e.target === modal) modal.style.display = 'none'; });
  dl.addEventListener('click', function () {
    var L = t();
    if (!('caches' in window)) { status.textContent = L.fail; return; }
    dl.disabled = true; dl.textContent = L.saving; status.textContent = '';
    /* Resolve against this script's folder so /ar/ and /en/ pages cache the
       shop root shell+data, not their own subfolder copies. */
    var base = new URL('.', SCRIPT_SRC || location.href);
    var urls = SHELL.concat(DATA).map(function (u) { return new URL(u, base).href; });
    /* Also cache the hashed JS/CSS this page actually loaded. */
    document.querySelectorAll('script[src],link[rel="stylesheet"][href]').forEach(function (n) {
      var u = n.src || n.href; if (u && u.indexOf(location.origin) === 0) urls.push(u);
    });
    caches.open(CACHE).then(function (c) {
      return Promise.allSettled(urls.map(function (u) { return c.add(u); }));
    }).then(function (res) {
      var okCount = res.filter(function (r) { return r.status === 'fulfilled'; }).length;
      dl.disabled = false;
      if (okCount >= SHELL.length) {
        try { localStorage.setItem(READY_KEY, '1'); } catch (e) {}
        status.textContent = L.ready; sync();
      } else { status.textContent = L.fail; sync(); }
    }).catch(function () { dl.disabled = false; status.textContent = L.fail; sync(); });
  });
  window.addEventListener('online', sync);
  window.addEventListener('offline', sync);
  if (window.MutationObserver) {
    new MutationObserver(sync).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  }
  sync();
})();
