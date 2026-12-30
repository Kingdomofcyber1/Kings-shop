import test from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs';
const css=fs.readFileSync(new URL('../src/styles/app.css',import.meta.url),'utf8');
test('island does not transition layout properties',()=>{
  assert.ok(!/\.island\{transition:[^}]*\b(width|padding|height|top|left|margin)\b/.test(css),'no layout-property transition on .island');
  assert.ok(!/transition:[^;}]*\bwidth\s+\./.test(css),'no width transition anywhere');
});
