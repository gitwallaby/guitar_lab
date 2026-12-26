// guitar_lab 版 202612261321 : 端末にしまった控えからすぐ開く。新しい版が出たら裏で入れ替える。
// 保管庫の名前は guitar_lab- で始め、ほかのアプリのものは消さない
var CACHE = "guitar_lab-202612261321";
var FILES = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];
self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return c.addAll(FILES.map(function (f) { return new Request(f, { cache: "reload" }); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k.indexOf("guitar_lab-") === 0 && k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (e) {
  var u = new URL(e.request.url), base = new URL("./", self.location.href);
  if (e.request.method !== "GET" || u.origin !== base.origin || u.pathname.indexOf(base.pathname) !== 0) return;
  e.respondWith(caches.open(CACHE).then(function (c) {
    return c.match(e.request, { ignoreSearch: true }).then(function (r) { return r || fetch(e.request); });
  }));
});
