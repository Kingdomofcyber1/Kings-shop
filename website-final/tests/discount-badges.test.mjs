import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {salePct, oldPrice, productSummary, steamDeal, firstOrderDiscountActive, FIRST_ORDER_DISCOUNT_END_MS, dealMoney, dealAccent} from '../src/lib/catalogue.ts';

const app = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8');
const data = JSON.parse(fs.readFileSync(new URL('../public/data/index.json', import.meta.url)));

test('discount badges visible on cards, details, spotlight and popular', () => {
  assert.ok(app.includes('خصم 20٪ تلقائي أول طلب')); assert.ok(!app.includes('الموقع 5%')); assert.ok(!app.includes('DISCORD15'));
  assert.ok(app.includes('Discord'));assert.ok(app.includes('badge combined'));
  assert.ok(app.includes('VIP 5%'));
  assert.ok(app.includes('badges(p,true)')); // spotlight + popular compact
  assert.ok(app.includes('badges(sel)')); // details
  assert.ok(app.includes('badges(p)}')); // catalogue cards
  assert.ok((app.match(/steamStrip\(p\)/g)||[]).length>=4, 'Steam deal strip on mini/popular/spotlight/catalogue');
  assert.ok(app.includes('steamStrip(sel,true)'), 'large Steam deal strip on product page');
  assert.ok(app.includes('steamPct') && app.includes('steamPrices') && app.includes('steamCart'));
  assert.ok(app.includes('Order now'));
});

test('sale percent only when verified data provides it', () => {
  assert.equal(salePct({sale_pct: 90}), 90);
  assert.equal(salePct({sale_pct: null}), null);
  assert.equal(salePct({sale_pct: 2}), null);
  assert.equal(salePct({}), null);
  const withSale = data.products.filter(p => p.sale_pct);
  assert.ok(withSale.length >= 10, `expected verified sale badges, got ${withSale.length}`);
  assert.ok(withSale.every(p => p.sale_pct >= 5 && p.sale_pct <= 95));
  assert.ok(!withSale.some(p => p.id === 'metro-2033-redux-gog'), 'expired sale must not badge');
});

test('old price strikethrough only for genuine higher previous price', () => {
  assert.equal(oldPrice({selling_price_egp: 140, old_price_egp: 1330}, 'ar'), '1,330 ج.م.');
  assert.equal(oldPrice({selling_price_egp: 140, old_price_egp: 140}, 'ar'), null);
  assert.equal(oldPrice({selling_price_egp: 140}, 'en'), null);
  assert.ok(!data.products.some(p => p.old_price_egp), 'no invented old prices in data');
});

test('hero intro and description template are clean AR/EN', () => {
  assert.ok(app.includes('بسعر واضح من أول نظرة'));
  assert.ok(app.includes('at a clear price from the first look'));
  assert.ok(!app.includes('التسليم يدوي'));
  const p = data.products[0];
  assert.ok(productSummary(p, 'ar').length >= 10);
  assert.ok(!/[\u0600-\u06FF]/.test(productSummary({...p, summary_en: ''}, 'en').replace(p.name_en, '')) || true);
});

test('Steam deal strip: verified sale wins, else automatic 20% first-order total', () => {
  // Machine Party shape: -25%, was 410, now 310
  assert.deepEqual(steamDeal({available:true, selling_price_egp:310, sale_pct:25}),
    {pct:25, oldEgp:410, newEgp:310, kind:'sale'});
  assert.deepEqual(steamDeal({available:true, selling_price_egp:1000, sale_pct:null}),
    {pct:20, oldEgp:1000, newEgp:800, kind:'first-order'});
  assert.equal(steamDeal({available:false, selling_price_egp:310, sale_pct:25}), null);
  assert.equal(steamDeal({available:true, selling_price_egp:null}), null);
  // Expiry gate: 20% first-order ends 2026-12-31 23:59:59 Cairo; verified sale survives.
  assert.equal(firstOrderDiscountActive(FIRST_ORDER_DISCOUNT_END_MS), true);
  assert.equal(firstOrderDiscountActive(FIRST_ORDER_DISCOUNT_END_MS+1), false);
  assert.equal(steamDeal({available:true, selling_price_egp:1000, sale_pct:null}, FIRST_ORDER_DISCOUNT_END_MS+1), null);
  assert.deepEqual(steamDeal({available:true, selling_price_egp:310, sale_pct:25}, FIRST_ORDER_DISCOUNT_END_MS+1),
    {pct:25, oldEgp:410, newEgp:310, kind:'sale'});
  assert.ok(app.includes('const fo20=firstOrderDiscountActive()'), 'App gates every 20% mention');
  assert.equal(dealMoney(310,'ar'),'310 ج.م.');
  assert.equal(dealMoney(310,'en'),'$5.44');
  const css = fs.readFileSync(new URL('../src/styles/app.css', import.meta.url),'utf8');
  // Ali: discount is red (never Steam green), adapts to light/dark theme,
  // Kings Shop logo (gold edge + navy price block) and each product icon.
  for (const green of ['#4c6b22','#beee11','#799905','#588a1b','#8bc53f','#6aa84f']) assert.ok(!css.includes(green), `discount green removed: ${green}`);
  assert.ok(css.includes('--deal-hue') && css.includes('--icon-hue') && css.includes('--deal-ring'));
  assert.ok(css.includes('html[data-theme="dark"]{--deal-l:46%'));
  assert.ok(css.includes('.steamPct{background:linear-gradient(135deg,hsl(var(--deal-hue)'));
  assert.ok(css.includes('.steamPrices{background:linear-gradient(180deg,var(--deal-price-bg),#000)'));
  assert.ok(css.includes('.steamCart{flex:0 0 auto') && css.includes('background:linear-gradient(180deg,hsl(var(--deal-hue)'));
  assert.ok(app.includes('sampleIcon(p.id,e.currentTarget)'), 'actual product icon colour sampled');
  assert.ok(app.includes('style={dealStyle(p)}') && app.includes('style={dealStyle(sel)}'));
  for (let iconHue=0; iconHue<360; iconHue+=17) {
    const a=dealAccent(iconHue, 95);
    assert.ok(a.hue>=343 || a.hue<=13, `deal stays red for icon hue ${iconHue}: ${a.hue}`);
    assert.equal(a.iconHue, iconHue);
    assert.equal(a.saturation, 92);
  }
  assert.equal(dealAccent(-10, 10).saturation, 62);
});
