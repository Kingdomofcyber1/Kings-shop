import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {isSteamProduct, steamRegionNote} from '../src/lib/catalogue.ts';
const base={id:'x',name_en:'X',name_ar:'س'};
test('steam detection covers id, English and Arabic names only',()=>{
  assert.equal(isSteamProduct({...base,id:'game-steam-eg'}),true);
  assert.equal(isSteamProduct({...base,name_en:'Game — Steam Gift'}),true);
  assert.equal(isSteamProduct({...base,name_ar:'لعبة ستيم'}),true);
  assert.equal(isSteamProduct({...base,id:'chatgpt-plus',name_en:'ChatGPT Plus'}),false);
});
test('steam note states Egypt/MENA-only price and Store Country check before payment',()=>{
  for(const note of [steamRegionNote('ar'),steamRegionNote('en')]){
    assert.match(note,/MENA/); assert.match(note,/Store Country/); assert.match(note,/Account Details/); assert.match(note,/VPN/);
  }
  assert.match(steamRegionNote('ar'),/قبل أي دفع/);
  assert.match(steamRegionNote('en'),/before any payment/);
  assert.doesNotMatch(steamRegionNote('en'),/instant/i);
});
test('sheet renders the steam note conditionally',()=>{
  const app=fs.readFileSync(new URL('../src/App.tsx',import.meta.url),'utf8');
  assert.ok(app.includes('isSteamProduct(sel)&&<p className="regionNote"'));
  assert.ok(app.includes('steamRegionNote(lang)'));
});
