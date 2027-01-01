const C='training-82d939e7',F=['./','index.html','manifest.json','icon.png'],WAIT=2500;
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
// github.io is shared with other apps, so only delete our own old caches
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('training-')&&n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
// network first, saved copy when offline or after WAIT ms
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
 const saved=()=>caches.open(C).then(c=>c.match(e.request,{ignoreSearch:true}));
 const net=fetch(e.request,{cache:'no-cache'}).then(async r=>{if(r.ok){const k=r.clone();await caches.open(C).then(c=>c.put(e.request,k))}return r});
 e.waitUntil(net.catch(()=>{}));
 const slow=new Promise(r=>setTimeout(r,WAIT)).then(saved).then(r=>r||net);
 e.respondWith(Promise.race([net.catch(async x=>{const r=await saved();if(r)return r;throw x}),slow]))});
