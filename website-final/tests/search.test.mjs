import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {matchesSearch,searchScore,normalize,editDistance} from '../src/lib/catalogue.ts';
const cat=JSON.parse(fs.readFileSync(new URL('../dist/data/index.json',import.meta.url),'utf8'));
const find=q=>cat.products.filter(p=>matchesSearch(p,q));
const ids=q=>find(q).map(p=>p.id);
test('Spotify findable by every spelling Ali/customers use, all variants',()=>{
 for(const q of ['سبوتيفاي','سوبتاي','سبوتيفي','spotify','Spotify','spotfy','سبوتفاي']){
  const got=ids(q);
  assert.ok(got.includes('pre-made-spotify-acc-3m'),`${q} -> ${got}`);
  assert.ok(got.includes('spotify-redeem-link-3m'),`${q} -> ${got}`);
 }
});
test('Arabic transliteration synonyms for common brands',()=>{
 const cases={'شات جي بي تي':'chatgpt','جيميناي':'gemini','كانفا':'canva','تليجرام':'telegram','ستيم':'steam','يوتيوب':'youtube'};
 for(const[q,brand]of Object.entries(cases))assert.ok(find(q).some(p=>p.id.includes(brand)||normalize(p.name_en).includes(brand)),q);
 // Discord synonym mapping stays, even when every Discord product is paused/out of stock.
 assert.ok(matchesSearch({id:'discord-nitro-3m',name_ar:'',name_en:'Discord Nitro',category:'',summary_ar:'',summary_en:'',duration:'3m',account_type:'',warranty:''},'ديسكورد'));
 assert.equal(find('ديسكورد').some(p=>p.id.includes('discord')),cat.products.some(p=>p.id.includes('discord')));
 assert.equal(find('نتفليكس').length,0,'Netflix is excluded from the catalogue');
});
test('Arabic letter normalization: ة/ه ي/ى إ/ا tatweel and Arabic digits',()=>{
 assert.equal(normalize('مدرسة'),'مدرسه');assert.equal(normalize('على'),'علي');
 assert.equal(normalize('إسلام'),'اسلام');assert.equal(normalize('سبوتيــفاي'),'سبوتيفاي');
 assert.equal(normalize('٣ شهور'),'3 شهور');
 assert.ok(ids('سبوتيفاي ٣').includes('pre-made-spotify-acc-3m'));
});
test('typo tolerance is bounded and exact matches rank first',()=>{
 assert.equal(editDistance('spotfy','spotify'),1);
 assert.equal(editDistance('chatgtp','chatgpt'),1);
 assert.ok(find('chatgtp').some(p=>p.id.includes('chatgpt')));
 assert.equal(find('zzzzqqqq').length,0);
 const spot=find('spotify').sort((a,b)=>searchScore(b,'spotify')-searchScore(a,'spotify'));
 assert.ok(spot[0].id.includes('spotify'));
});
test('prominent homepage search box with suggestions and header button',()=>{
 const app=fs.readFileSync(new URL('../src/App.tsx',import.meta.url),'utf8');
 const css=fs.readFileSync(new URL('../src/styles/app.css',import.meta.url),'utf8');
 for(const x of ['heroSearch','heroSuggest','heroChips','headerSearchBtn','سبوتيفاي'])assert.ok(app.includes(x),x);
 for(const x of ['.heroSearchBox{','.heroSuggest{','border:2px solid var(--gold)'])assert.ok(css.includes(x),x);
});
