// Service Worker — Nimbus PWA
const CACHE_NAME = 'nimbus-v1';
const STATIC_ASSETS = [
    '/static/css/custom.css',
    '/static/manifest.json',
];

// Install: cache de assets estáticos
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => cache.addAll(STATIC_ASSETS))
            .then(() => self.skipWaiting())
    );
});

// Activate: limpa caches antigos
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
        ).then(() => self.clients.claim())
    );
});

// Fetch: network-first para HTML, cache-first para assets
self.addEventListener('fetch', (event) => {
    if (event.request.mode === 'navigate') {
        // HTML: sempre busca da rede (conteúdo dinâmico)
        event.respondWith(
            fetch(event.request).catch(() => caches.match('/'))
        );
    } else {
        // Assets: cache primeiro, fallback para rede
        event.respondWith(
            caches.match(event.request).then((cached) => cached || fetch(event.request))
        );
    }
});

// Push: exibe notificação recebida do servidor
self.addEventListener('push', (event) => {
    let data = { title: 'Nimbus', body: '' };
    try {
        data = event.data.json();
    } catch (e) {
        data.body = event.data ? event.data.text() : '';
    }

    event.waitUntil(
        self.registration.showNotification(data.title, {
            body: data.body,
            icon: '/static/icons/icon-192.png',
            badge: '/static/icons/icon-192.png',
            vibrate: [200, 100, 200],
        })
    );
});

// Notification click: abre o app
self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    event.waitUntil(
        clients.matchAll({ type: 'window' }).then((clientList) => {
            for (const client of clientList) {
                if (client.url.includes('/') && 'focus' in client) {
                    return client.focus();
                }
            }
            return clients.openWindow('/');
        })
    );
});
