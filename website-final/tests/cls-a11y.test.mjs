import test from 'node:test';import assert from 'node:assert';import fs from 'node:fs';
const s=fs.readFileSync(new URL('../src/App.tsx',import.meta.url),'utf8');
const css=fs.readFileSync(new URL('../src/styles/app.css',import.meta.url),'utf8');
test('hidden spotlight slides are inert, images dimensioned, skip target focusable, CLS skeleton reserved',()=>{
 assert.ok(s.includes('aria-hidden={i!==spot} inert={i!==spot}'),'hidden slide focusables removed');
 assert.ok(s.includes('width={400} height={400} fetchPriority'),'spot image dimensions');
 assert.ok(s.includes('width={160} height={160}'),'thumb dimensions');
 assert.ok(s.includes('<section id="catalog" className="catalog" tabIndex={-1}>'),'skip target focusable');
 assert.ok(s.includes("document.getElementById('catalog')?.focus()"),'skip link focuses catalogue');
 assert.ok(s.includes('spotSkeleton')&&css.includes('.spotSlideSkeleton{min-height:210px'),'reserved spotlight space');
});
test('skip link target exists on home, eyebrow contrast, no meta frame-ancestors console error',()=>{
 const idx=fs.readFileSync(new URL('../index.html',import.meta.url),'utf8');
 assert.ok(s.includes('<a className="skip" href="#main"'),'skip href target in DOM');
 assert.ok(s.includes('<main id="main" tabIndex={-1}>'),'main landmark focusable');
 assert.ok(css.includes('.hero .eyebrow{color:#7a5200}'),'eyebrow AA dark gold on light');
 assert.ok(css.includes('html[data-theme="dark"] .hero .eyebrow{color:#ffd34d}'),'eyebrow AA bright gold on dark');
 assert.ok(!idx.includes('frame-ancestors'),'meta CSP has no ignored frame-ancestors');
 assert.ok(s.includes('alt=""/></a>')||s.includes('width={40} height={40} alt=""/>'),'brand img decorative alt');
});

test('placeholder tile category label full opacity for AA contrast (PageSpeed a11y 96 fix)',()=>{
 assert.ok(css.includes('.tile small{font-size:.68rem;font-weight:700;opacity:1;white-space:normal}'),'tile small opacity 1');
 assert.ok(!css.includes('.tile small{font-size:.68rem;font-weight:700;opacity:.75'),'no faded tile label');
});

test('forced-colors support and catalogue search input parity (2026-12-30)',()=>{
 assert.ok(css.includes('@media(forced-colors:active)'),'forced-colors block');
 assert.ok(css.includes('border:1px solid CanvasText'),'card borders in forced colors');
 assert.ok(css.includes('outline:3px solid Highlight'),'focus outline in forced colors');
 assert.ok(s.includes('name="catalogue-search" enterKeyHint="search" autoComplete="off"'),'catalogue search input parity with hero');
});
