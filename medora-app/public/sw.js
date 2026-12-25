// Medora's service worker. Its only job is the share target: receive files (or a link) shared from another app,
// keep them in this phone's cache until the app takes them (it deletes them at once), and open the app.
// It does not cache the app or intercept anything else.
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()))

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url)
  if (event.request.method !== 'POST' || url.pathname !== '/share-target') return
  event.respondWith((async () => {
    try {
      const form = await event.request.formData()
      const cache = await caches.open('medora-share')
      let i = 0
      for (const f of form.getAll('files')) {
        if (typeof f === 'string') continue
        await cache.put(`/shared/${Date.now()}-${i++}`, new Response(f, { headers: { 'content-type': f.type || 'application/octet-stream', 'x-name': encodeURIComponent(f.name || 'shared-file') } }))
      }
      const link = [form.get('url'), form.get('text')].find((v) => typeof v === 'string' && /(https:\/\/|shlink:\/|shc:\/)/i.test(v))
      if (!i && link) await cache.put('/shared/link', new Response(String(link).match(/(https:\/\/\S+|shlink:\/\S+|shc:\/\S+)/i)?.[0] ?? String(link)))
    } catch { /* nothing usable was shared: the app opens as usual */ }
    return Response.redirect('/?shared=1', 303)
  })())
})
