// Polis Mesai Hesapla - service worker
const CACHE = 'polis-mesai-v20270101-319';
const CORE = [
  './',
  'index.html',
  'manifest.webmanifest',
  'icon-48.png',
  'icon-192.png',
  'icon-512.png',
  'apple-touch-icon.png',
  'tanitim-poster.jpg'
];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  // Maç verisi: önce ağdan taze al, ağ yoksa saklanan kopya
  if (url.pathname.endsWith('/maclar.json') || url.pathname.endsWith('/gemiler.json')) {
    e.respondWith(
      fetch(req).then((res) => {
        if (res && res.status === 200) {
          const copy = res.clone();
          const ad = url.pathname.endsWith('/gemiler.json') ? 'gemiler.json' : 'maclar.json';
          caches.open(CACHE).then((c) => c.put(ad, copy));
        }
        return res;
      }).catch(() => caches.match(url.pathname.endsWith('/gemiler.json') ? 'gemiler.json' : 'maclar.json'))
    );
    return;
  }
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put('index.html', copy));
        return res;
      }).catch(() => caches.match('index.html'))
    );
    return;
  }
  e.respondWith(
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      if (res && res.status === 200) {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy));
      }
      return res;
    }))
  );
});
