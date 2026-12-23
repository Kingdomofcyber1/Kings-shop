import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {matchesSearch, searchScore, categoryLabel, durationLabel, accountLabel, warrantyLabel, price} from '../src/lib/catalogue.ts';

const dataUrl = fs.existsSync(new URL('../public/data/index.json', import.meta.url)) ? '../public/data/index.json' : '../dist/data/index.json';
const data = JSON.parse(fs.readFileSync(new URL(dataUrl, import.meta.url)));
const arabic = /[\u0600-\u06FF]/;

test('spoken Arabic search aliases find products', () => {
  for (const q of ['شات جي بي تي','كلود','ستيم','في بي ان','كانفا','كاب كات','بلايستيشن','بطاقة هدية','شريحة اليابان'])
    assert.ok(data.products.some(p => matchesSearch(p, q)), q);
  const gift = data.products.filter(p => matchesSearch(p, 'بطاقة هدية')).length;
  assert.ok(gift < 150, `gift-card search too broad: ${gift}`);
});

test('category labels are localized', () => {
  assert.equal(categoryLabel('Games', 'ar'), 'ألعاب');
  assert.equal(categoryLabel('Gift Cards', 'ar'), 'بطاقات هدايا');
  assert.equal(categoryLabel('Games', 'en'), 'Games');
  assert.equal(categoryLabel('All', 'ar'), 'الكل');
});

test('English duration/account/warranty labels contain no Arabic', () => {
  for (const p of data.products) {
    for (const label of [durationLabel(p.duration,'en'), accountLabel(p.account_type,'en'), warrantyLabel(p.warranty,'en')])
      assert.ok(!arabic.test(label), `${p.id}: ${label}`);
  }
});

test('summaries match their language', () => {
  for (const p of data.products) {
    assert.ok(p.summary_ar && arabic.test(p.summary_ar), p.id);
    assert.ok(p.summary_en && !arabic.test(p.summary_en), p.id);
    assert.ok(!arabic.test(p.name_en), p.id);
  }
});

test('currency labels never mix', () => {
  const p = data.products.find(x => x.selling_price_egp);
  assert.match(price(p, 'EGP', 'ar'), /جنيه$/);
  assert.ok(!price(p, 'EGP', 'ar').includes('$'));
  assert.match(price(p, 'USD', 'en'), /^\$/);
  assert.ok(!/جنيه|EGP/.test(price(p, 'USD', 'en')));
});

test('search relevance ranks name matches above summary mentions', () => {
  const base={category:'AI',summary_ar:'',summary_en:'',duration:'',account_type:'',warranty:'',available:true,featured_rank:0};
  const exact={...base,id:'chatgpt-plus',name_ar:'شات',name_en:'ChatGPT Plus'};
  const mention={...base,id:'other-tool',name_ar:'أداة',name_en:'Other Tool',summary_en:'works like chatgpt'};
  assert.ok(searchScore(exact,'chatgpt')>searchScore(mention,'chatgpt'));
  assert.ok(searchScore(exact,'شات جي بي تي')>searchScore(mention,'شات جي بي تي'));
  const hits=data.products.filter(p=>matchesSearch(p,'chatgpt'));
  const top=[...hits].sort((a,b)=>searchScore(b,'chatgpt')-searchScore(a,'chatgpt'))[0];
  assert.ok(/chatgpt/i.test(top.name_en+' '+top.id), top.id);
});
