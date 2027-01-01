// Penyimpan halaman untuk dibaca tanpa internet. Letaknya di folder teratas agar menjangkau semua halaman.
// Cara mencabutnya jika bermasalah ada di README.md.
const CACHE_NAME = 'geek-docs';
const COURSE_LIST = 'index.html';
const FIRST_COURSE = 'sudut-dapur/';  // pemilik semua alamat lama, sebelum ada beberapa kursus
const SYNC_TIME = 'sync-time';  // bukan halaman, hanya catatan kapan simpanan terakhir diperiksa
const SYNC_INTERVAL = 24 * 60 * 60 * 1000;
const NETWORK_WAIT = 3000;
const SLOW_NETWORK_PAUSE = 30000;

const addressOf = path => new URL(path, registration.scope).href;

addEventListener('install', () => skipWaiting());
// Versi baru memeriksa ulang simpanan dari awal, karena susunan halamannya bisa berubah.
addEventListener('activate', event => event.waitUntil((async () => {
  const cache = await caches.open(CACHE_NAME);
  await cache.delete(addressOf(SYNC_TIME));
  await cache.delete(addressOf(COURSE_LIST));
  await clients.claim();
})()));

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
  const path = new URL(url).pathname.slice(new URL(registration.scope).pathname.length).replace(/(^|\/)$/, '$1index.html');
  // Alamat lama diarahkan di sini juga, agar tetap bisa dibuka tanpa internet.
  if (/^(lessons|sheets)\/.+\.html$/.test(path)) return event.respondWith(Response.redirect(addressOf(FIRST_COURSE + path)));
  // Arsip Praktik dan berkas lain tetap diurus browser.
  if (!/^(index\.html|manifest\.webmanifest|assets\/.+|[^/]+\/(index\.html|(lessons|sheets)\/.+))$/.test(path)) return;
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
<p>Kamu sedang tanpa internet, dan halaman ini belum tersimpan di perangkatmu. Sambungkan internet lalu muat ulang, atau buka <a href="${addressOf(COURSE_LIST)}">daftar kursus</a>.</p>
</main>
</body>
</html>`, { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
}

// Menyimpan semua halaman yang ditautkan daftar kursus dan daftar pelajaran tiap kursus, paling sering sekali sehari.
async function syncIfDue() {
  const cache = await caches.open(CACHE_NAME);
  const lastSync = await cache.match(addressOf(SYNC_TIME));
  if (lastSync && Date.now() - Number(await lastSync.text()) < SYNC_INTERVAL) return;

  const lists = [addressOf(COURSE_LIST)], linked = new Set();
  // Daftar kursus menambahkan daftar pelajaran tiap kursus ke antrean ini.
  for (const address of lists) {
    const list = await fetch(address, { cache: 'no-cache' });
    if (!list.ok) return;
    const html = await list.clone().text();
    await cache.put(address, list);
    for (const match of html.matchAll(/(?:href|src)="([^"#:]+)/g)) {
      const link = new URL(match[1], address).href;
      if (!link.endsWith('/index.html')) linked.add(link);
      else if (!lists.includes(link)) lists.push(link);
    }
  }

  const waiting = [...linked];
  const wanted = new Set([...waiting, ...lists, addressOf(SYNC_TIME)]);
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
