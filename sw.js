const CACHE_NAME = 'lifeos-pwa-v9';   // v9: the boundary-vs-control carousel deck, cached for offline
const APP_SHELL = [
  './',
  './index.html',
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
  './content/bank.json',
  './boundary-vs-control.html'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(async (cache) => {
      // One missing file must never block the whole offline install.
      await Promise.all(
        APP_SHELL.map((url) => cache.add(url).catch(() => null))
      );
      // Optional files: cached only if they exist.
      await cache.add('./telos_voice.json').catch(() => null);
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // Never cache GitHub API calls — always fetch live
  if (url.hostname === 'api.github.com') return;

  // Anything that is not this app is not ours to cache or intercept — the local Ollama
  // calls in particular must go straight to the machine.
  if (url.origin !== self.location.origin) return;

  // Network-first for HTML so app updates arrive automatically, fallback to offline cache
  if (req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          return res;
        })
        .catch(() => caches.match('./index.html'))
    );
    return;
  }

  // Cache-first for static app icons/manifest
  event.respondWith(
    caches.match(req).then((cached) => cached || fetch(req))
  );
});
