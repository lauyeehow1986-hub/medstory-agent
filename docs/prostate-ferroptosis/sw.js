const CACHE_NAME = "medstory-prostate-ferroptosis-43165685-v09";
const PRECACHE_URLS = [
  "./index.html",
  "./styles.css",
  "./app.js",
  "./story-data.json",
  "./handout.html",
  "./handout.js",
  "./manifest.webmanifest",
  "./handout_zh-Hans.html",
  "./handout_ms.html",
  "./handout_ar.html",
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
const RUNTIME_VIDEO_URLS = [
  "./video/story_en.mp4",
  "./video/story_zh-Hans.mp4",
  "./video/story_ms.mp4",
  "./video/story_ar.mp4"
];

function isRuntimeVideoUrl(reqUrl) {
  try {
    const u = new URL(reqUrl);
    return RUNTIME_VIDEO_URLS.some((rel) => {
      const clean = rel.replace(/^\.\//, "");
      return u.pathname.endsWith("/" + clean) || u.pathname.endsWith(clean);
    });
  } catch (_e) {
    return false;
  }
}

async function buildRangeResponse(cached, rangeHeader) {
  const buf = await cached.arrayBuffer();
  const total = buf.byteLength;
  const match = /^bytes=(\d*)-(\d*)$/i.exec((rangeHeader || "").trim());
  if (!match) {
    return new Response(buf, { status: 200, headers: { "Content-Type": cached.headers.get("Content-Type") || "application/octet-stream", "Accept-Ranges": "bytes", "Content-Length": String(total) } });
  }
  let start = match[1] ? parseInt(match[1], 10) : 0;
  let end = match[2] ? parseInt(match[2], 10) : total - 1;
  if (!match[1] && match[2]) {
    start = Math.max(0, total - parseInt(match[2], 10));
    end = total - 1;
  }
  end = Math.min(end, total - 1);
  if (Number.isNaN(start) || Number.isNaN(end) || start < 0 || start >= total || start > end) {
    return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${total}` } });
  }
  const sliced = buf.slice(start, end + 1);
  return new Response(sliced, {
    status: 206,
    statusText: "Partial Content",
    headers: {
      "Content-Type": cached.headers.get("Content-Type") || "application/octet-stream",
      "Accept-Ranges": "bytes",
      "Content-Range": `bytes ${start}-${end}/${total}`,
      "Content-Length": String(sliced.byteLength),
    },
  });
}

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
  const rangeHeader = event.request.headers.get("range");
  event.respondWith(
    caches.match(event.request, { ignoreSearch: true }).then((cached) => {
      if (cached) {
        return rangeHeader ? buildRangeResponse(cached, rangeHeader) : cached;
      }
      return fetch(event.request).then((resp) => {
        if (resp && resp.status === 200 && !rangeHeader && isRuntimeVideoUrl(event.request.url)) {
          const clone = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone)).catch(() => {});
        }
        return resp;
      });
    })
  );
});
