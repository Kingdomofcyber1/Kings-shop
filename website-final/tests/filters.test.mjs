import test from 'node:test';import assert from 'node:assert';import fs from 'node:fs';
const app=fs.readFileSync(new URL('../src/App.tsx',import.meta.url),'utf8');
test('budget and sort filters are always visible, not hidden in details',()=>{assert.ok(!app.includes('<details className="filters"'));assert.ok(app.includes('className="filters" role="group"'));assert.ok(app.includes('setBudget(+e.target.value);setLimit(48)'));assert.ok(app.includes('setSort(e.target.value);setLimit(48)'))});
