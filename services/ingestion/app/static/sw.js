// Service worker for the installable test app. It caches NOTHING (no documents, no answers are stored).
// Its one job: receive files shared from other apps (Android "Share" menu -> POST /demo/share) and hand them
// to the page, in memory only.
let shared = null;
let release = null;

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "POST" || url.pathname !== "/demo/share") return; // everything else: network
  event.respondWith((async () => {
    const fd = await event.request.formData();
    const text = [fd.get("title"), fd.get("text"), fd.get("url")].filter(Boolean).join(" ");
    shared = { files: fd.getAll("files").filter((f) => f && f.size), text };
    // keep this worker alive until the page has taken the files (or 60 s pass)
    event.waitUntil(new Promise((resolve) => { release = resolve; setTimeout(resolve, 60000); })
      .then(() => { shared = null; }));
    return Response.redirect("/demo?shared=1", 303);
  })());
});

self.addEventListener("message", (event) => {
  if (event.data !== "get-shared" || !event.ports[0]) return;
  event.ports[0].postMessage(shared || { files: [], text: "" });
  shared = null;
  if (release) release();
});
