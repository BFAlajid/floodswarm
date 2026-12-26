const NAME = "lupad-a16fbca05be0", FILES = ["./","manifest.webmanifest","icon-192.png","icon-512.png","areas/around.txt","areas/city.txt","areas/north.txt","areas/south.txt"];
addEventListener("install", (e) => e.waitUntil(caches.open(NAME).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: "reload" }))))));
addEventListener("activate", (e) =>
  e.waitUntil(caches.keys().then((all) => Promise.all(all.filter((k) => k.startsWith("lupad-") && k !== NAME).map((k) => caches.delete(k))))));
addEventListener("fetch", (e) => {
  const [url] = e.request.url.split(/[?#]/);
  if (e.request.method !== "GET" || !url.startsWith(registration.scope)) return;
  const key = url === registration.scope || url === registration.scope + "index.html" ? "./" : e.request;
  e.respondWith(caches.open(NAME).then((c) => c.match(key, { ignoreSearch: true })).then((r) => r ?? fetch(e.request)));
});
