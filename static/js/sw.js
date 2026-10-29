// Service Worker — Nimbus PWA
const CACHE_NAME = 'nimbus-v3';
const STATIC_ASSETS = [
    '/static/css/tailwind.min.css',
    '/static/css/custom.css',
    '/static/js/htmx.min.js',
    '/static/manifest.json',
    '/static/icons/icon-192.png',
];

// CDNs que devem ser cacheados após primeiro uso
const CDN_CACHE = 'nimbus-cdn-v2';
const CDN_ORIGINS = [
    'fonts.googleapis.com',
    'fonts.gstatic.com',
];

// Install: cache de assets estáticos locais
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => cache.addAll(STATIC_ASSETS))
            .then(() => self.skipWaiting())
    );
});

// Activate: limpa caches antigos
self.addEventListener('activate', (event) => {
    const validCaches = [CACHE_NAME, CDN_CACHE];
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(keys.filter((k) => !validCaches.includes(k)).map((k) => caches.delete(k)))
        ).then(() => self.clients.claim())
    );
});

// Fetch: estratégia baseada no tipo de recurso
self.addEventListener('fetch', (event) => {
    const url = new URL(event.request.url);

    if (event.request.mode === 'navigate') {
        // HTML: network-first (conteúdo dinâmico)
        event.respondWith(
            fetch(event.request).catch(() => caches.match('/'))
        );
    } else if (CDN_ORIGINS.some((origin) => url.hostname === origin)) {
        // CDN externo: cache-first, fallback para rede (stale-while-revalidate)
        event.respondWith(
            caches.open(CDN_CACHE).then((cache) =>
                cache.match(event.request).then((cached) => {
                    const fetchPromise = fetch(event.request).then((response) => {
                        if (response.ok) {
                            cache.put(event.request, response.clone());
                        }
                        return response;
                    }).catch(() => cached);

                    return cached || fetchPromise;
                })
            )
        );
    } else {
        // Assets locais: cache-first, fallback para rede
        event.respondWith(
            caches.match(event.request).then((cached) => cached || fetch(event.request))
        );
    }
});
