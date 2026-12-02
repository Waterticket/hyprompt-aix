'use strict';
const CACHE_PREFIX = 'kicklog-pwa-' + {{ scope|tojson }} + '-';
const CACHE_NAME = CACHE_PREFIX + {{ version|tojson }};
const OFFLINE_URL = {{ offline_url|tojson }};
const ASSETS = {{ assets|tojson }};
const ASSET_URLS = new Set(ASSETS.map(path => new URL(path, self.location.origin).href));

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll([OFFLINE_URL, ...ASSETS])));
  // Updates wait for existing windows to close, preserving in-progress forms.
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(key => key.startsWith(CACHE_PREFIX) && key !== CACHE_NAME)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        // Always request current records and CSRF tokens; never cache application HTML.
        return await fetch(request);
      } catch {
        const cache = await caches.open(CACHE_NAME);
        return (await cache.match(OFFLINE_URL)) || Response.error();
      }
    })());
  } else if (ASSET_URLS.has(request.url)) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      return (await cache.match(request)) || fetch(request);
    })());
  }
});
