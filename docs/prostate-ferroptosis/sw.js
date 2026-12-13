const CACHE_NAME = "medstory-prostate-ferroptosis-43165685-v07";
const PRECACHE_URLS = [
  "./index.html",
  "./styles.css",
  "./app.js",
  "./story-data.json",
  "./handout.html",
  "./manifest.webmanifest",
  "./handout_zh-Hans.html",
  "./handout_ms.html",
  "./handout_ar.html",
  "./video/story_en.mp4",
  "./video/story_zh-Hans.mp4",
  "./video/story_ms.mp4",
  "./video/story_ar.mp4",
  "./video/story_en.vtt",
  "./video/story_zh-Hans.vtt",
  "./video/story_ms.vtt",
  "./video/story_ar.vtt",
  "./audio/en_plain.vtt",
  "./audio/en_easy_read.vtt",
  "./audio/zh-Hans_plain.vtt",
  "./audio/zh-Hans_easy_read.vtt",
  "./audio/ms_plain.vtt",
  "./audio/ms_easy_read.vtt",
  "./audio/ar_plain.vtt",
  "./audio/ar_easy_read.vtt"
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request))
  );
});
