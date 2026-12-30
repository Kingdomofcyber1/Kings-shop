import test from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs';
const read=f=>fs.readFileSync(new URL('../'+f,import.meta.url),'utf8');
test('catalogue index is preloaded in parallel with the JS bundle',()=>{
  for(const f of ['index.html','ar/index.html','en/index.html']){
    assert.ok(read(f).includes('<link rel="preload" as="fetch" href="./data/index.json" crossorigin="anonymous">'),f+' preloads catalogue');
  }
});
test('catalogue fetch matches preload credentials so it is not downloaded twice',()=>{
  assert.ok(read('src/App.tsx').includes("fetch('./data/index.json',{cache:'no-cache',credentials:'omit'})"));
});
