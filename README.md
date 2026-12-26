# Materi Belajar Perusahaan

Situs kursus berbahasa Indonesia: HTML, CSS, dan JavaScript biasa, tanpa langkah build. Istilahnya ada di [GLOSSARY.md](GLOSSARY.md).

## Susunan folder

| Letak | Isi |
|---|---|
| `docs/` | Situs yang terbit. Namanya `docs` karena GitHub Pages hanya bisa menerbitkan folder akar atau `docs` langsung dari sebuah branch. |
| `docs/index.html` | Daftar pelajaran dan Lembar Ringkasan |
| `docs/assets/` | Satu stylesheet dan satu skrip untuk semua halaman |
| `docs/lessons/NN-nama.html` | Satu pelajaran, misalnya `29-cache.html` |
| `docs/sheets/NN-nama.html` | Satu Lembar Ringkasan, misalnya `01-perintah-linux.html` |
| `docs/practice/NN-nama/` | Isi satu Praktik, beserta data latihannya |
| `docs/practice/NN-nama.tar.gz` | Arsip yang diunduh Murid, dibuat dari folder itu dengan `just pack` |
| `tools/syllabus.json` | Urutan, judul, Prasyarat, dan nama berkas setiap halaman |
| `tools/pack.py` | Pembuat arsip unduhan Praktik |
| `tools/check.py` | Pemeriksa situs; ujinya di `tools/tests/` |

## Menjalankan dan memeriksa

Butuh Python 3.9 atau lebih baru, tanpa library tambahan.

```sh
python3 -m http.server 8000 -d docs         # buka http://localhost:8000
python3 tools/pack.py                       # buat ulang arsip unduhan Praktik
python3 tools/check.py                      # periksa seluruh situs
python3 -m unittest discover -s tools/tests # uji pemeriksanya
```

## Menambah halaman

1. Ambil nama berkasnya dari `tools/syllabus.json`.
2. Salin kerangka: `docs/lessons/29-cache.html` untuk pelajaran dengan Kasus, `tools/tests/mini-site/lessons/01-terminal.html` untuk Pelajaran Dasar, atau `tools/tests/mini-site/sheets/01-perintah-linux.html` untuk Lembar Ringkasan.
3. Di `docs/index.html`, ganti tanda "belum ditulis" dengan tautan.
4. Jalankan pemeriksa. Rujukan lama ke baris daftar, seperti `../index.html#p16`, akan dilaporkan agar diarahkan ke halaman barunya.

Halaman yang belum ditulis dirujuk ke barisnya di daftar: `#p16` untuk pelajaran 16, `#l1` untuk lembar 1.

## Menambah Praktik

1. Taruh berkasnya di `docs/practice/NN-nama/`, lalu jalankan `just pack`. Ulangi setiap kali isinya berubah, dan commit folder beserta arsipnya.
2. Tulis perintah unduh di halaman pelajarannya. Skrip bersama mengganti `ALAMAT-SITUS` dengan alamat situs yang sedang dibuka:

   ```html
   <pre>mkdir NN-nama &amp;&amp; curl -fsSL <span class="site-address">ALAMAT-SITUS</span>/practice/NN-nama.tar.gz | tar xz &amp;&amp; cd NN-nama</pre>
   <noscript><p class="note">JavaScript di browsermu mati, jadi ganti <code>ALAMAT-SITUS</code> dengan alamat halaman ini, dari <code>https://</code> sampai sebelum <code>/lessons/</code>.</p></noscript>
   ```

3. Coba Praktik dari hasil unduhan di folder lain, bukan di `docs/practice/`, agar berkas hasil latihan tidak ikut terbit.
