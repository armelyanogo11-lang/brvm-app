// Service worker de l'app BRVM : fonctionne hors ligne avec les derniers cours téléchargés.
const V='brvm-bc4f11f270';
const CORE=['./','index.html','lw.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-180.png','favicon-32.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V&&k!=='brvm-data'&&k!=='brvm-fonts').map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){e.respondWith(caches.open('brvm-fonts').then(c=>c.match(r).then(m=>m||fetch(r).then(x=>{c.put(r,x.clone());return x}))));return}
 if(u.origin!==location.origin)return;
 // page et cours : réseau d'abord (données fraîches), sinon copie locale
 const cache=u.pathname.includes('/data/')?'brvm-data':V;
 e.respondWith(fetch(r).then(x=>{if(x.ok){const y=x.clone();caches.open(cache).then(c=>c.put(r,y))}return x}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('index.html'))))});
