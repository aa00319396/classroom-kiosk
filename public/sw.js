/* Monitor Board V3.3 offline shell. No student or attendance data is cached. */
'use strict';
const CACHE_VERSION='monitor-board-shell-v3.3.0';
const CACHE_PREFIX='monitor-board-shell-';
const SHELL=['./','./index.html','./manifest.webmanifest','./icon.svg'];
self.addEventListener('install',event=>{
  event.waitUntil((async()=>{
    const cache=await caches.open(CACHE_VERSION);
    await cache.addAll(SHELL);
    await self.skipWaiting();
  })());
});
self.addEventListener('activate',event=>{
  event.waitUntil((async()=>{
    const keys=await caches.keys();
    await Promise.all(keys.filter(key=>key.startsWith(CACHE_PREFIX)&&key!==CACHE_VERSION).map(key=>caches.delete(key)));
    await self.clients.claim();
  })());
});
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET')return;
  const url=new URL(event.request.url);
  if(url.origin!==self.location.origin)return;
  const isShell=event.request.mode==='navigate'||url.pathname.endsWith('/index.html')||url.pathname.endsWith('/manifest.webmanifest')||url.pathname.endsWith('/icon.svg');
  if(!isShell)return;
  event.respondWith((async()=>{
    const cache=await caches.open(CACHE_VERSION);
    try{
      const response=await fetch(event.request,{cache:'no-store'});
      if(response.ok){await cache.put(event.request,response.clone());return response;}
      const cached=await cache.match(event.request,{ignoreSearch:true});
      return cached||response;
    }catch(e){
      const cached=await cache.match(event.request,{ignoreSearch:true})
        ||await cache.match('./index.html')
        ||await cache.match('./');
      return cached||Response.error();
    }
  })());
});