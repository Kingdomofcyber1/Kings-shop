const C='ks-v9-20261226-pwa-vip';
const SHELL=['./','./index.html','./manifest.webmanifest?v=20261226','./icons/apple-touch-icon.png?v=20261226','./icons/icon-192.png?v=20261226','./icons/icon-512.png?v=20261226'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>Promise.allSettled(SHELL.map(u=>c.add(u)))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);
 if(e.request.method!=='GET'||u.origin!==location.origin||e.request.headers.has('range'))return;
 // Prices/catalogue JSON: network-first, never cached (except image chunks
 // stale-while-revalidate below) so stale prices are never served.
 const imgData=/\/data\/images(?:-\d{2})?\.json$/.test(u.pathname);
 if(imgData){e.respondWith(caches.open(C).then(async c=>{const hit=await c.match(e.request);const net=fetch(e.request,{credentials:'same-origin',redirect:'error'}).then(r=>{if(r.status===200&&r.type==='basic')c.put(e.request,r.clone()).catch(()=>{});return r}).catch(()=>hit);return hit||net}));return}
 const cacheable=!u.search&&(/\.(?:html|css|js|webmanifest|svg|png|webp)$/.test(u.pathname)||u.pathname.endsWith('/'));
 e.respondWith(fetch(e.request,{credentials:'same-origin',redirect:'error'}).then(r=>{
  if(cacheable&&r.status===200&&r.type==='basic'){const x=r.clone();caches.open(C).then(c=>c.put(e.request,x)).catch(()=>{})}
  return r;
 }).catch(async()=>{
  if(e.request.mode==='navigate'){const shell=await caches.match('./index.html')||await caches.match('./');if(shell)return shell}
  return cacheable?caches.match(e.request):Promise.reject(new Error('offline'));
 }));
});
