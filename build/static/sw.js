// Puneri Katta service worker: shows reminder notifications and opens the app when tapped.
// Messages are data-only (title, body, url) so every browser, iPhone included, shows them the same way.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => {}); // network as normal; present so the app can be installed
self.addEventListener('push', e => {
  let d = {};
  try { const j = e.data ? e.data.json() : {}; d = j.data || j.notification || j; } catch (x) { d = { body: e.data && e.data.text() } }
  const title = d.title || 'Puneri Katta';
  e.waitUntil(self.registration.showNotification(title, {
    body: d.body || 'You have a reminder from your trust group.',
    icon: '/icon-192.png', badge: '/icon-192.png', tag: d.tag || 'pk-reminder', renotify: true,
    data: { url: d.url || '/#checkin' }
  }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.url) || '/', self.location.origin).href;
  e.waitUntil((async () => {
    const all = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const c of all) { if (c.url.startsWith(self.location.origin)) { await c.focus(); try { await c.navigate(url) } catch (x) {} return } }
    await self.clients.openWindow(url);
  })());
});
