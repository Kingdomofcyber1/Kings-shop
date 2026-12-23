import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {parseFavorites, storageGet, storageSet} from '../src/lib/catalogue.ts';

test('corrupted or hostile favorites storage never crashes the catalogue', () => {
  assert.deepEqual(parseFavorites(null), []);
  assert.deepEqual(parseFavorites('not-json{{{'), []);
  assert.deepEqual(parseFavorites('{"a":1}'), []);
  assert.deepEqual(parseFavorites('"steam-eg-1"'), []);
  assert.deepEqual(parseFavorites('["steam-eg-1","<script>","steam-eg-1",42,null,"a b","ok_id-2"]'), ['steam-eg-1','ok_id-2']);
  assert.equal(parseFavorites(JSON.stringify(Array.from({length:900},(_,i)=>'p-'+i))).length, 500);
});

test('blocked storage (private mode / webview) degrades to no persistence', () => {
  const orig = globalThis.localStorage;
  Object.defineProperty(globalThis, 'localStorage', {configurable:true, get(){ throw new Error('blocked'); }});
  try {
    assert.equal(storageGet('ks-blocked-probe'), null);
    assert.doesNotThrow(() => storageSet('ks-blocked-probe', '["steam-eg-1"]'));
    assert.equal(storageGet('ks-blocked-probe'), '["steam-eg-1"]', 'in-memory fallback keeps the session working');
  } finally {
    if (orig === undefined) delete globalThis.localStorage;
    else Object.defineProperty(globalThis, 'localStorage', {configurable:true, value:orig});
  }
});

test('App never touches raw localStorage', () => {
  const app = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8');
  assert.ok(!app.includes('localStorage'), 'all storage must go through storageGet/storageSet');
  assert.ok(app.includes('parseFavorites(storageGet('), 'favorites must be parsed defensively');
});
