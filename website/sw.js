const C='ks-v7-20261226-official-logo-icons';
self.addEventListener('install',e=>e.waitUntil(self.skipWaiting()));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);
 if(e.request.method!=='GET'||u.origin!==location.origin||e.request.headers.has('range'))return;
 // Network-first for freshness. Cache only successful static assets/images;
 // catalogue/detail JSON is never cached, so stale prices cannot be served
 // offline and the cache cannot grow with every data publish.
 const cacheable=!u.search&&/\.(?:html|css|js|webmanifest|svg|png|webp)$/.test(u.pathname)||u.pathname.endsWith('/');
 e.respondWith(fetch(e.request,{credentials:'same-origin',redirect:'error'}).then(r=>{
  if(cacheable&&r.status===200&&r.type==='basic'){const x=r.clone();caches.open(C).then(c=>c.put(e.request,x)).catch(()=>{})}
  return r;
 }).catch(()=>cacheable?caches.match(e.request):Promise.reject(new Error('offline'))));
});
