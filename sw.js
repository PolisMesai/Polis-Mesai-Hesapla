// Polis Mesai Hesapla - service worker
const CACHE = 'polis-mesai-v20270102-365';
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
  // Maç/gemi verisi ve duyurular: önce ağdan taze al,
  // ağ yoksa saklanan kopya
  const tazeDosya = url.pathname.endsWith('/maclar.json') ? 'maclar.json'
    : url.pathname.endsWith('/gemiler.json') ? 'gemiler.json'
    : url.pathname.endsWith('/duyurular.txt') ? 'duyurular.txt' : null;
  if (tazeDosya) {
    e.respondWith(
      fetch(req).then((res) => {
        if (res && res.status === 200) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(tazeDosya, copy));
        }
        return res;
      }).catch(() => caches.match(tazeDosya))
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
