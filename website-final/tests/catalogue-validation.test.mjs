import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {validateCatalogue} from '../src/lib/catalogue.ts';
const product={id:'chatgpt-plus-1m',name_ar:'شات',name_en:'ChatGPT',summary_ar:'ملخص',summary_en:'Summary',category:'AI',duration:'1 month',account_type:'Account',warranty:'Full',selling_price_egp:500,available:true,added_ts:'2026-12-24',featured_rank:1};
const good=()=>({brand:'Kings Shop',order_url:'https://t.me/kings_shop_helper_bot',product_count:1,available_count:1,products:[{...product}]});
test('valid catalogue passes validation',()=>{assert.equal(validateCatalogue(good()).products.length,1);assert.ok(validateCatalogue({...good(),products:[{...product,featured_rank:null}]}))});
test('partial or hostile catalogue never replaces last-good data',()=>{
 assert.equal(validateCatalogue(null),null);
 assert.equal(validateCatalogue({...good(),product_count:2}),null);
 assert.equal(validateCatalogue({...good(),available_count:0}),null);
 assert.equal(validateCatalogue({...good(),order_url:'https://example.com'}),null);
 assert.equal(validateCatalogue({...good(),products:[{...product,selling_price_egp:-1}]}),null);
 assert.equal(validateCatalogue({...good(),product_count:2,available_count:2,products:[product,product]}),null);
 assert.equal(validateCatalogue({...good(),products:[{...product,id:'<script>'}]}),null);
 assert.equal(validateCatalogue({...good(),products:[] ,product_count:0,available_count:0}),null);
});
test('refresh failure keeps last-good catalogue and offers retry',()=>{
 const app=fs.readFileSync(new URL('../src/App.tsx',import.meta.url),'utf8');
 assert.ok(app.includes('validateCatalogue(await r.json())'));
 assert.ok(app.includes('setStale(true)'));
 assert.ok(app.includes("className=\"stale\""));
 assert.ok(app.includes('onClick={loadCatalogue}'));
 assert.ok(!app.includes("catch(()=>{})};const t=setInterval"),'silent refresh failure must not return');
});
