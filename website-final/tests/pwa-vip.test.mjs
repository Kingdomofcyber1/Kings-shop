import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const manifest = JSON.parse(readFileSync(new URL('../public/manifest.webmanifest', import.meta.url), 'utf8'));
const sw = readFileSync(new URL('../public/sw.js', import.meta.url), 'utf8');
const vip = readFileSync(new URL('../src/InstallVip.tsx', import.meta.url), 'utf8');
const app = readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8');
const css = readFileSync(new URL('../src/styles/app.css', import.meta.url), 'utf8');

test('iOS install meta + official apple-touch-icon', () => {
  for (const t of ['apple-mobile-web-app-capable','apple-mobile-web-app-status-bar-style','apple-mobile-web-app-title','mobile-web-app-capable','apple-touch-icon.png?v=20261226','viewport-fit=cover']) assert.ok(html.includes(t), t);
  assert.match(html, /theme-color" media="\(prefers-color-scheme: dark\)"/);
});
test('manifest standalone, shortcuts, maskable icons', () => {
  assert.equal(manifest.display, 'standalone');
  assert.ok(manifest.display_override.includes('standalone'));
  assert.deepEqual(manifest.shortcuts.map(s => s.url), ['./#catalog','./#gifts','./#support']);
  assert.ok(manifest.icons.some(i => i.purpose === 'maskable' && i.sizes === '512x512'));
});
test('install card: iOS steps, Android fallback, dismiss, explicit notifications', () => {
  for (const t of ['إضافة إلى الشاشة الرئيسية','Add to Home Screen','beforeinstallprompt','appinstalled','requestPermission','navigator.vibrate','ks-install-vip-dismissed-until','isStandalone']) assert.ok((vip + app).includes(t), t);
  assert.doesNotMatch(vip, /requestPermission\(\)[\s\S]{0,40}useEffect/);
});
test('service worker offline shell + catalogue cached for offline browsing (Ali 2026-12-26)', () => {
  assert.match(sw, /ks-v19-20261230-island-no-layout-transition/);
  assert.match(sw, /SHELL/);
  assert.match(sw, /mode==='navigate'/);
  assert.match(sw, /offline-install\.js/); // install/offline UI precached; banner warns offline prices are last saved copy
});
test('safe-area install card above bottom nav', () => {
  assert.match(css, /\.installVip\{[^}]*safe-area-inset/);
  assert.match(css, /--bottom-nav-clear/);
});
test('install pill collapses on scroll so it never covers prices (2026-12-29)', () => {
  const pill = readFileSync(new URL('../public/offline-install.js', import.meta.url), 'utf8');
  assert.match(pill, /pillCompact/);
  assert.match(pill, /scrollY > 500/);
  assert.match(pill, /scrollY > 380/); // hysteresis
  assert.match(pill, /hover: hover/);
  assert.match(pill, /width: '44px', height: '44px'/);
  assert.match(pill, /btn\.setAttribute\('aria-label', L\.install\)/);
  assert.match(pill, /addEventListener\('scroll', onScrollPill, \{ passive: true \}\)/);
  assert.match(css, /scroll-padding-bottom:calc\(148px/);
});
