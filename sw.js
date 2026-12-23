// Polis Mesai Hesapla - service worker
const CACHE = 'polis-mesai-v20261223-205';
// Resimden okuma (OCR) motor dosyaları ayrı önbellekte durur:
// ilk okumada CDN'den alınır, sonraki okumalar internetsiz çalışır.
// Bu önbellek sürüm geçişlerinde silinmez.
const OCR_CACHE = 'polis-mesai-ocr-v1';
const OCR_HOSTS = ['cdn.jsdelivr.net', 'tessdata.projectnaptha.com'];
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
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE && k !== OCR_CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // OCR motor dosyaları: önce önbellek, yoksa ağdan alıp sakla
  if (OCR_HOSTS.indexOf(url.hostname) !== -1) {
    e.respondWith(
      caches.open(OCR_CACHE).then((c) => c.match(req).then((hit) => {
        if (hit) return hit;
        return fetch(req).then((res) => {
          if (res && (res.status === 200 || res.type === 'opaque')) {
            const copy = res.clone();
            c.put(req, copy);
          }
          return res;
        });
      }))
    );
    return;
  }
  if (url.origin !== self.location.origin) return;
  // Maç verisi: önce ağdan taze al, ağ yoksa saklanan kopya
  if (url.pathname.endsWith('/maclar.json')) {
    e.respondWith(
      fetch(req).then((res) => {
        if (res && res.status === 200) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put('maclar.json', copy));
        }
        return res;
      }).catch(() => caches.match('maclar.json'))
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
