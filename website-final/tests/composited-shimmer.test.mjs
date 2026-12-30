import test from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs';
const css=fs.readFileSync(new URL('../src/styles/app.css',import.meta.url),'utf8');
test('spotlight shimmer is composited (transform, not background-position)',()=>{
  assert.ok(!/@keyframes spotShimmer\{[^}]*background-position/.test(css),'no background-position keyframe');
  assert.ok(css.includes('.spotSlideSkeleton::after'),'shimmer overlay exists');
  assert.ok(css.includes('@keyframes spotShimmer{to{transform:translateX(100%)}}'),'transform keyframe');
  assert.ok(css.includes('.spotSlideSkeleton{min-height:210px'),'reserved space kept');
});
