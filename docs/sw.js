// Penyimpan halaman untuk dibaca tanpa internet. Letaknya di folder teratas agar menjangkau semua halaman.
// Cara mencabutnya jika bermasalah ada di README.md.
const CACHE_NAME = 'geek-docs';
const LESSON_LIST = 'index.html';
const SYNC_TIME = 'sync-time';  // bukan halaman, hanya catatan kapan simpanan terakhir diperiksa
const SYNC_INTERVAL = 24 * 60 * 60 * 1000;
const NETWORK_WAIT = 3000;
const SLOW_NETWORK_PAUSE = 30000;

const addressOf = path => new URL(path, registration.scope).href;

addEventListener('install', () => skipWaiting());
addEventListener('activate', event => event.waitUntil(clients.claim()));

// Halaman mengirim pesan ini setiap kali selesai dimuat.
let runningSync;
addEventListener('message', event => {
  if (event.data !== 'sync') return;
  runningSync ||= syncIfDue().catch(() => {}).finally(() => { runningSync = undefined; });
  event.waitUntil(runningSync);
});

addEventListener('fetch', event => {
  const { method, url } = event.request;
  if (method !== 'GET' || !url.startsWith(registration.scope)) return;
  const path = new URL(url).pathname.slice(new URL(registration.scope).pathname.length) || LESSON_LIST;
  // Arsip Praktik dan berkas lain tetap diurus browser.
  if (!/^(index\.html|manifest\.webmanifest|(lessons|sheets|assets)\/.+)$/.test(path)) return;
  event.respondWith(networkFirst(event, addressOf(path)));
});

// Versi internet didahulukan. Simpanan dipakai jika internet mati, terlalu lama, atau servernya bermasalah.
let slowUntil = 0;
async function networkFirst(event, address) {
  const cache = await caches.open(CACHE_NAME);
  const network = fetch(event.request).then(response => {
    if (response.ok && !response.redirected) event.waitUntil(cache.put(address, response.clone()).catch(() => {}));
    return response;
  }).catch(() => undefined);
  event.waitUntil(network);

  const saved = await cache.match(address);
  if (!saved) return await network || (event.request.mode === 'navigate' ? notSavedPage() : Response.error());
  // Sesudah sekali menunggu terlalu lama, gaya dan skrip halaman itu tidak ikut ditunggu.
  if (Date.now() < slowUntil) return saved;
  const response = await Promise.race([network, waitForNetwork()]);
  if (response === 'slow') slowUntil = Date.now() + SLOW_NETWORK_PAUSE;
  return response instanceof Response && response.status < 500 ? response : saved;
}

const waitForNetwork = () => new Promise(resolve => { setTimeout(resolve, NETWORK_WAIT, 'slow'); });

function notSavedPage() {
  return new Response(`<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Halaman belum tersimpan</title>
<link rel="stylesheet" href="${addressOf('assets/site.css')}">
<script src="${addressOf('assets/site.js')}"></script>
</head>
<body>
<main>
<h1>Halaman belum tersimpan</h1>
<p>Kamu sedang tanpa internet, dan halaman ini belum tersimpan di perangkatmu. Sambungkan internet lalu muat ulang, atau buka <a href="${addressOf(LESSON_LIST)}">daftar pelajaran</a>.</p>
</main>
</body>
</html>`, { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
}

// Menyimpan semua halaman yang ditautkan daftar pelajaran, paling sering sekali sehari.
async function syncIfDue() {
  const cache = await caches.open(CACHE_NAME);
  const lastSync = await cache.match(addressOf(SYNC_TIME));
  if (lastSync && Date.now() - Number(await lastSync.text()) < SYNC_INTERVAL) return;

  const list = await fetch(addressOf(LESSON_LIST), { cache: 'no-cache' });
  if (!list.ok) return;
  const html = await list.clone().text();
  const linked = [...html.matchAll(/(?:href|src)="([^"#:]+)/g)].map(match => addressOf(match[1]));
  await cache.put(addressOf(LESSON_LIST), list);

  const waiting = [...new Set(linked)].filter(address => address !== addressOf(LESSON_LIST));
  const wanted = new Set([...waiting, addressOf(LESSON_LIST), addressOf(SYNC_TIME)]);
  let complete = true;
  const saveNext = async () => {
    while (waiting.length) {
      const address = waiting.shift();
      try {
        const response = await fetch(address, { cache: 'no-cache' });
        if (response.ok) await cache.put(address, response);
        else if (response.status >= 500) complete = false;
      } catch {
        complete = false;
      }
    }
  };
  await Promise.all(Array.from({ length: 6 }, saveNext));
  // Yang gagal dicoba lagi saat halaman berikutnya dibuka.
  if (!complete) return;
  for (const request of await cache.keys()) {
    if (!wanted.has(request.url)) await cache.delete(request);
  }
  await cache.put(addressOf(SYNC_TIME), new Response(String(Date.now())));
}
