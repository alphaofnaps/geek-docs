# Materi Belajar Perusahaan

Situs kursus berbahasa Indonesia: HTML, CSS, dan JavaScript biasa, tanpa langkah build. Istilahnya ada di [GLOSSARY.md](GLOSSARY.md).

## Susunan folder

| Letak | Isi |
|---|---|
| `docs/` | Situs yang terbit. Namanya `docs` karena GitHub Pages hanya bisa menerbitkan folder akar atau `docs` langsung dari sebuah branch. |
| `docs/index.html` | Daftar pelajaran dan Lembar Ringkasan |
| `docs/aset/` | Satu stylesheet dan satu skrip untuk semua halaman |
| `docs/pelajaran/NN-nama.html` | Satu pelajaran, misalnya `29-cache.html` |
| `docs/lembar/NN-nama.html` | Satu Lembar Ringkasan, misalnya `01-perintah-linux.html` |
| `docs/praktik/` | Folder unduhan Praktik |
| `alat/silabus.json` | Urutan, judul, Prasyarat, dan nama berkas setiap halaman |
| `alat/periksa.py` | Pemeriksa situs; ujinya di `alat/uji/` |

## Menjalankan dan memeriksa

Butuh Python 3.9 atau lebih baru, tanpa library tambahan.

```sh
python3 -m http.server 8000 -d docs      # buka http://localhost:8000
python3 alat/periksa.py                  # periksa seluruh situs
python3 -m unittest discover -s alat/uji # uji pemeriksanya
```

## Menambah halaman

1. Ambil nama berkasnya dari `alat/silabus.json`.
2. Salin kerangka: `docs/pelajaran/29-cache.html` untuk pelajaran dengan Kasus, `alat/uji/situs-mini/pelajaran/01-terminal.html` untuk Pelajaran Dasar, atau `alat/uji/situs-mini/lembar/01-perintah-linux.html` untuk Lembar Ringkasan.
3. Di `docs/index.html`, ganti tanda "belum ditulis" dengan tautan.
4. Jalankan pemeriksa. Rujukan lama ke baris daftar, seperti `../index.html#p16`, akan dilaporkan agar diarahkan ke halaman barunya.

Halaman yang belum ditulis dirujuk ke barisnya di daftar: `#p16` untuk pelajaran 16, `#l1` untuk lembar 1.
