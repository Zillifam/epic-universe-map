const C='epic-10',F=['./','index.html','uor.js','manifest.json','icon.png','outfit.woff2'],WAIT=2500;let slow1=false;
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
// github.io is shared with other sites, so only delete our own old caches
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('epic-')&&n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
// network first, but after WAIT ms use the saved copy and let the download finish in the background
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
 const saved=()=>caches.open(C).then(c=>c.match(e.request,{ignoreSearch:true}));
 // waiting for put() means the whole file has arrived, not just its headers
 const net=fetch(e.request,{cache:'no-cache'}).then(async r=>{if(r.ok){const k=r.clone();await caches.open(C).then(c=>c.put(e.request,k))}return r});
 let done=false;e.waitUntil(net.then(()=>{done=true},()=>{done=true}));
 // if the page itself was slow, don't wait again for each of its files
 const page=e.request.mode==='navigate';if(page)slow1=false;
 const slow=new Promise(r=>setTimeout(r,!page&&slow1?0:WAIT)).then(()=>{if(page&&!done)slow1=true;return saved()}).then(r=>r||net);
 e.respondWith(Promise.race([net.catch(async x=>{const r=await saved();if(r)return r;throw x}),slow]))});
