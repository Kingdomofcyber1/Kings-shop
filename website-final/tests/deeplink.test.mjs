import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {isValidProductId, productShareUrl} from '../src/lib/catalogue.ts';
test('product deep-link ids are allowlisted (no XSS/proto reflection)', () => {
  for (const ok of ['google-ai-pro-1y-invite','a_1-B','x'.repeat(120)]) assert.equal(isValidProductId(ok), true, ok);
  for (const bad of ['','__proto__ ','<script>alert(1)</script>','a b','a/b','a?x=1','a#x','x'.repeat(121),'constructor()','%3Cscript%3E'])
    assert.equal(isValidProductId(bad), false, bad);
});
test('share url carries only the immutable product id', () => {
  assert.equal(productShareUrl('steam-eg-1','https://example.com/website/?product=old&price=9#catalog'),'https://example.com/website/?product=steam-eg-1');
  assert.equal(productShareUrl('<script>','https://example.com/website/?product=x'),'https://example.com/website/');
});
test('sheet history, escape, share fallback and mobile FAQ order wired', () => {
  const app = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8');
  for (const needle of ['popstate','Escape','navigator.share','navigator.clipboard.writeText',"execCommand('copy')",'history.pushState','history.replaceState'])
    assert.ok(app.includes(needle), needle);
  const css = fs.readFileSync(new URL('../src/styles/app.css', import.meta.url), 'utf8');
  assert.ok(css.includes('#faq{order:5}'), 'FAQ must not jump above catalogue on mobile');
});
test('persona pills clear stale search/budget and show active state', () => {
  const app = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8');
  const persona = app.slice(app.indexOf('personas.map'), app.indexOf('personas.map') + 500);
  for (const needle of ["setQ('')", 'setBudget(0)', 'setOnly(true)', "setSort('featured')", 'setLimit(48)', 'aria-pressed={category===c'])
    assert.ok(persona.includes(needle), needle);
  const css = fs.readFileSync(new URL('../src/styles/app.css', import.meta.url), 'utf8');
  assert.ok(css.includes('.personas button.active'), 'persona active style');
});

test('footer carries every official channel link',()=>{const app=fs.readFileSync(new URL('../src/App.tsx',import.meta.url),'utf8');for(const u of ['t.me/Kings_Shop_1111','t.me/KingsShopEN','whatsapp.com/channel/0029Vb9iMoe3GJOwIhgpP834','discord.gg/rAF735xDK3','tiktok.com/@kings_shop57','youtube.com/@kings_shop57'])assert.ok(app.includes(u),u)});
