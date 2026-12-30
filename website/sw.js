const C='ks-v19-20261230-island-no-layout-transition';
const SHELL=['./','./index.html','./offline-install.js','./manifest.webmanifest?v=20261226','./icons/apple-touch-icon.png?v=20261226','./icons/icon-192.png?v=20261226','./icons/icon-512.png?v=20261226','./icons/icon-maskable-192.png?v=20261226','./icons/icon-maskable-512.png?v=20261226'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>Promise.allSettled(SHELL.map(u=>c.add(u)))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
const ok=r=>r&&r.status===200&&r.type==='basic';
const put=(req,r)=>{if(ok(r)){const x=r.clone();caches.open(C).then(c=>c.put(req,x)).catch(()=>{})}return r};
const netFirst=(req,fallback)=>fetch(req,{credentials:'same-origin',redirect:'error'}).then(r=>put(req,r)).catch(async()=>await caches.match(req,{ignoreSearch:true})||(fallback?await caches.match(fallback):Promise.reject(new Error('offline'))));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);
 if(e.request.method!=='GET'||u.origin!==location.origin||e.request.headers.has('range'))return;
 // Navigation: network-first, cached page/shell offline.
 if(e.request.mode==='navigate'){e.respondWith(netFirst(e.request,'./index.html'));return}
 // Catalogue/data JSON: network-first WITH cache fallback, so the shop
 // browses fully offline from the last saved copy. The page banner warns
 // that offline prices are the last saved copy and ordering needs internet.
 if(/\/data\/[^/]+\.json$/.test(u.pathname)){e.respondWith(netFirst(e.request));return}
 // Hashed build assets: cache-first (immutable filenames).
 if(/\/assets\/[^/]+\.(?:js|css)$/.test(u.pathname)){
  e.respondWith(caches.match(e.request).then(hit=>hit||fetch(e.request,{credentials:'same-origin',redirect:'error'}).then(r=>put(e.request,r))));return}
 // Images: stale-while-revalidate.
 if(/\.(?:png|webp|svg|jpg|jpeg|gif|ico)$/.test(u.pathname)){
  e.respondWith(caches.open(C).then(async c=>{const hit=await c.match(e.request,{ignoreSearch:true});
   const net=fetch(e.request,{credentials:'same-origin',redirect:'error'}).then(r=>put(e.request,r)).catch(()=>hit);
   return hit||net}));return}
 // Other same-origin static: network-first, cache fallback.
 if(/\.(?:html|css|js|webmanifest|xml|txt)$/.test(u.pathname)||u.pathname.endsWith('/')){
  e.respondWith(netFirst(e.request));return}
});
