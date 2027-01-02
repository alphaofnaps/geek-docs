# Materi Belajar Perusahaan

Koleksi kursus berbahasa Indonesia, masing-masing dengan jalur dan ceritanya sendiri: HTML, CSS, dan JavaScript biasa, tanpa langkah build. Letak istilah umum dan istilah tiap kursus ada di [GLOSSARY-MAP.md](GLOSSARY-MAP.md).

## Susunan folder

| Letak | Isi |
|---|---|
| `docs/` | Situs yang terbit. Namanya `docs` karena GitHub Pages hanya bisa menerbitkan folder akar atau `docs` langsung dari sebuah branch. |
| `docs/index.html` | Daftar kursus |
| `docs/KURSUS/` | Satu kursus, misalnya `docs/sudut-dapur/` |
| `docs/KURSUS/index.html` | Daftar pelajaran dan Lembar Ringkasan kursus itu |
| `docs/assets/` | Satu stylesheet dan satu skrip, `site.js`, untuk semua halaman. Pengecualiannya `moved.js`, yang hanya dipakai halaman pengarah di alamat lama agar bagian yang dituju ikut terbawa |
| `docs/manifest.webmanifest` | Nama, ikon, dan pintasan saat situs dipasang sebagai aplikasi |
| `docs/sw.js` | Penyimpan halaman untuk dibaca tanpa internet |
| `docs/KURSUS/lessons/NN-nama.html` | Satu pelajaran, misalnya `29-cache.html` |
| `docs/KURSUS/sheets/NN-nama.html` | Satu Lembar Ringkasan, misalnya `01-perintah-linux.html` |
| `docs/KURSUS/practice/NN-nama/` | Isi satu Praktik, beserta data latihannya |
| `docs/KURSUS/practice/NN-nama.tar.gz` | Arsip yang diunduh Murid, dibuat dari folder itu dengan `just pack` |
| `docs/KURSUS/data/NN-nama.sqlite` | File data siap buka untuk satu pelajaran SQL, diunduh lewat tautan biasa. NN-nama sama dengan nama berkas pelajarannya, misalnya `03-tabel-dan-sql-dasar.sqlite`. |
| `docs/lessons/`, `docs/sheets/` | Pengarah dari alamat lama Sudut Dapur ke `docs/sudut-dapur/`. Jangan dihapus, dan jangan ditambah untuk halaman baru. |
| `GLOSSARY.md` | Istilah yang berlaku di semua kursus |
| `glossary/KURSUS.md` | Istilah milik satu kursus, misalnya `glossary/sudut-dapur.md` |
| `tools/syllabus.json` | Daftar kursus, lalu urutan, judul, Prasyarat, dan nama berkas setiap halamannya, serta jumlah baris dan total file datanya |
| `tools/pack.py` | Pembuat arsip unduhan Praktik |
| `tools/data.py` | Pembuat file data SQLite untuk pelajaran SQL |
| `tools/check.py` | Pemeriksa situs; ujinya di `tools/tests/` |

## Menjalankan dan memeriksa

Butuh Python 3.9 atau lebih baru, tanpa library tambahan.

```sh
python3 -m http.server 8000 -d docs         # buka http://localhost:8000
python3 tools/pack.py                       # buat ulang arsip unduhan Praktik
python3 tools/data.py                       # buat ulang file data pelajaran SQL
python3 tools/check.py                      # periksa seluruh situs
python3 -m unittest discover -s tools/tests # uji pemeriksanya
```

## Menambah kursus

1. Tambahkan kursusnya di `kursus` dalam `tools/syllabus.json`: `folder`, `judul`, `isi`, `untuk`, lalu `kelompok` dan `lembar`. Nomor pelajaran dan lembar mulai lagi dari 1.
2. Buat `docs/KURSUS/index.html` dengan menyalin `docs/sudut-dapur/index.html`. Pelajaran yang belum ada diberi tanda "belum ditulis".
3. Tambahkan kursusnya ke daftar di `docs/index.html`, dengan gambar sampul berupa garis SVG, lalu beri warna sampulnya di `docs/assets/site.css` lewat `id` kursus itu. Pencarian dan simpanan offline membacanya dari situ.
4. Tulis istilah khusus kursusnya di `glossary/KURSUS.md`, lalu daftarkan di `GLOSSARY-MAP.md`.
5. Jalankan pemeriksa.

## Menambah halaman

1. Ambil nama berkasnya dari `tools/syllabus.json`.
2. Salin kerangka: `docs/sudut-dapur/lessons/29-cache.html` untuk pelajaran dengan Kasus, `tools/tests/mini-site/sudut-dapur/lessons/01-terminal.html` untuk Pelajaran Dasar, atau `tools/tests/mini-site/sudut-dapur/sheets/01-perintah-linux.html` untuk Lembar Ringkasan.
3. Di `index.html` kursusnya, ganti tanda "belum ditulis" dengan tautan.
4. Jalankan pemeriksa. Rujukan lama ke baris daftar, seperti `../index.html#p16`, akan dilaporkan agar diarahkan ke halaman barunya.

Halaman yang belum ditulis dirujuk ke barisnya di daftar: `#p16` untuk pelajaran 16, `#l1` untuk lembar 1.

### Pelajaran yang tidak tampil di daftar

Pelajaran seperti `docs/sudut-dapur/lessons/speed-reading.html` hanya ditemukan lewat alamat atau pencarian. Isinya bukan rahasia.

1. Catat di `tak_terdaftar` milik kursusnya dalam `tools/syllabus.json`, tanpa nomor.
2. Pakai kerangka pelajaran dengan Kasus, dengan `<body class="unlisted">` dan tanpa tautan pindah pelajaran. Kelas itu mencegah tautan "Lanjutkan" di daftar tertimpa.
3. Tambahkan `<link rel="help" href="lessons/nama.html" title="Judul">` di `<head>` `index.html` kursusnya. Pencarian dan simpanan offline membacanya dari situ.

## Menambah Praktik

1. Taruh berkasnya di `docs/KURSUS/practice/NN-nama/`, lalu jalankan `just pack`. Ulangi setiap kali isinya berubah, dan commit folder beserta arsipnya.
2. Tulis perintah unduh di halaman pelajarannya. Skrip bersama mengganti `ALAMAT-SITUS` dengan alamat situs yang sedang dibuka:

   ```html
   <pre>mkdir NN-nama &amp;&amp; curl -fsSL <span class="site-address">ALAMAT-SITUS</span>/KURSUS/practice/NN-nama.tar.gz | tar xz &amp;&amp; cd NN-nama</pre>
   <noscript><p class="note">JavaScript di browsermu mati, jadi ganti <code>ALAMAT-SITUS</code> dengan alamat halaman ini, dari <code>https://</code> sampai sebelum <code>/KURSUS/</code>.</p></noscript>
   ```

3. Coba Praktik dari hasil unduhan di folder lain, bukan di `docs/`, agar berkas hasil latihan tidak ikut terbit.

## Menambah atau mengubah file data

File data adalah database SQLite yang dibuat `tools/data.py`, tidak diubah dengan tangan.

1. Di `tools/syllabus.json`, tulis isi yang dijanjikan pada `data` milik pelajarannya: `baris` memuat semua tabel dan jumlah barisnya, `total` memuat query dan hasilnya menurut cerita.
2. Di `tools/data.py`, tulis fungsi pembuat tabelnya, lalu daftarkan di `BUILDERS` dengan nama filenya.
3. Jalankan `just data`. Isi tabelnya harus sama setiap kali dijalankan. Jika berbeda dari janji di silabus, file tidak ditulis.
4. Jalankan lagi semua query di halaman pelajarannya dan cocokkan hasilnya. Tulis ukuran file di samping tautan unduhnya.
5. Commit skrip beserta filenya. Pemeriksa membuka file yang terbit dan mencocokkannya dengan silabus; test memastikan isinya sama dengan hasil skrip.

Jika isinya sudah sama, file tidak ditulis ulang, karena byte-nya bisa berbeda antarversi SQLite.

## Aplikasi dan simpanan offline

Situs bisa dipasang lewat menu browser dengan nama Geek Docs. Pemasangan dilakukan dari daftar kursus, karena hanya `docs/index.html` yang menautkan manifest.

- `docs/sw.js` menyimpan daftar pelajaran setiap kursus di `docs/index.html` dan semua halaman yang ditautkannya, termasuk yang hanya ada di `<head>`, jadi halaman baru ikut tersimpan tanpa daftar terpisah.
- Versi internet selalu didahulukan. Simpanan dipakai jika internet mati atau lebih dari 3 detik tidak menjawab.
- Semua simpanan diperiksa ulang paling sering sekali sehari, saat situs dibuka.
- Pencarian membaca halaman yang tersimpan saat pertama dibuka, jadi tidak ada berkas indeks yang perlu dibuat. Isi kuis tidak ikut dicari.
- Arsip Praktik tidak disimpan, karena diunduh dengan `curl`.
- File data di `docs/KURSUS/data/` juga tidak disimpan. Mengunduhnya butuh internet.

Jika `sw.js` bermasalah, menghapus berkasnya tidak cukup: yang lama bisa tetap aktif di perangkat Murid. Ganti seluruh isinya dengan ini, lalu terbitkan:

```js
addEventListener('install', () => skipWaiting());
addEventListener('activate', event => event.waitUntil(caches.delete('geek-docs').then(() => registration.unregister())));
```

Biarkan versi itu terbit sampai perbaikannya siap, agar Murid yang lama tidak berkunjung juga mendapatkannya.

## Sumber ikon

Ikon aplikasi memakai logo [Ghostty](https://ghostty.org) dari [selfh.st/icons](https://github.com/selfhst/icons), berlisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). PNG di `docs/assets/` dibuat dari `icon.svg`. Latarnya transparan, kecuali `icon-180.png` untuk iPhone yang berlatar putih, karena iPhone mengganti latar transparan dengan hitam.
