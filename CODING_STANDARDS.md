# Standar penulisan kode dan halaman

Berlaku untuk semua isi `docs/` dan `tools/`. Susunan folder dan cara menambah halaman ada di [README.md](README.md); letak arti istilah ada di [GLOSSARY-MAP.md](GLOSSARY-MAP.md).

Aturan bertanda **[otomatis]** dijaga `just check`. Aturan lain diperiksa saat review.

## Prinsip

- Situs statis: HTML, CSS, dan JavaScript biasa. Tanpa generator, langkah build, server, akun, atau analitik.
- Tanpa font, skrip, gaya, atau gambar dari pihak lain. **[otomatis]** untuk aset yang dimuat halaman dan CSS.
- Semua tautan internal relatif, karena GitHub Pages dapat menaruh situs di subfolder. **[otomatis]**
- Tampilan dan perilaku diubah di satu tempat: `docs/assets/site.css` dan `docs/assets/site.js`. Tag `<style>` dan `<script>` tidak ditulis di halaman, kecuali JSON kuis. **[otomatis]**
- Pengecualian untuk `site.js` adalah `docs/assets/moved.js`, yang hanya dimuat halaman pengarah di alamat lama. Skrip itu membawa pembaca ke alamat baru beserta bagian yang dituju, misalnya `#k-ttl`, dan halaman pengarah tidak memerlukan `site.js`. **[otomatis]**
- Pilih cara paling sederhana yang cukup. Jangan menambah pilihan atau lapisan untuk kebutuhan yang belum ada.

## Penamaan

- Nama fungsi, variabel, dan class memakai bahasa Inggris, misalnya `setupQuiz`, `check_links`, `.warning`.
- Nama folder dan berkas juga bahasa Inggris, misalnya `lessons/` dan `tools/check.py`.
- Yang terlihat Murid tetap bahasa Indonesia: teks, nama halaman seperti `01-perintah-linux.html`, dan `id` bagian yang muncul di alamat, misalnya `#sumber`.
- Istilah di teks mengikuti GLOSSARY.md dan glosarium kursusnya di `glossary/`, termasuk daftar _Avoid_.
- Nama menjelaskan isinya. Satu huruf hanya untuk lingkup beberapa baris yang jelas artinya.
- Nama berkas halaman diambil dari `tools/syllabus.json`, bukan dikarang. **[otomatis]**

## HTML

Halaman baru disalin dari kerangka yang disebut di README, lalu diisi.

**Semua pelajaran dan lembar**

- Setiap `<section>` punya `id` dan `<h2>`, dan setiap `<h3>` punya `id`. Daftar isi dibentuk dari situ; teks sesudah titik dua di `<h3>` tidak ikut tampil. **[otomatis]** untuk `id` dan `<h2>`.
- `id` tidak kembar dalam satu halaman. **[otomatis]**
- `<header>` hanya memuat tautan Prasyarat, atau pelajaran asal pada lembar. **[otomatis]**
- Halaman yang belum ditulis dirujuk ke barisnya di daftar, misalnya `../index.html#p16` atau `../index.html#l1`. Begitu halamannya ada, rujukan itu diganti. **[otomatis]**
- Tabel di pelajaran dibungkus `<div class="scroll">`, agar di HP hanya tabelnya yang bergeser.
- Pakai elemen yang bermakna: `<button>` untuk aksi, `<a>` untuk pindah, `<table>` hanya untuk data. Semua yang bisa diklik harus bisa dipakai dengan keyboard.

**Pelajaran**

- `<h1>` berisi judul di silabus, boleh diikuti ": penjelasan". `<title>` berisi nomor, titik, lalu isi `<h1>`. **[otomatis]**
- Bagian wajib, berurutan **[otomatis]**:
  - Pelajaran Dasar: Tujuan, Konsep, Coba sendiri, Kuis, Sumber dan lanjutan.
  - Pelajaran dengan Kasus: Kasus, Pilihan yang tersedia, Coba yang termurah dulu, Konsep, Kuis, Sumber dan lanjutan.
- Bagian tambahan seperti Praktik atau Dokumen boleh ada, asalkan urutan bagian wajib tetap. Dokumen ditaruh antara Konsep dan Kuis, dan langkah atau barisnya bernomor.
- Pelajaran SQL dengan Kasus punya bagian tambahan Coba sendiri, `<section id="coba-sendiri">`, tepat sebelum Kuis, sesudah Dokumen jika ada. Bagian ini diberi tanda "boleh dilewati, butuh laptop", dan berisi tautan file data, query dari Konsep, satu atau dua perubahan kecil, serta hasilnya. Kuis tetap bisa dijawab tanpanya. Cara memasang aplikasinya cukup ditautkan ke Pelajaran Dasar yang membahasnya.
- Selalu ada dua tautan pindah. Jika tidak ada pelajaran sebelum atau sesudahnya, tautkan daftar pelajaran. **[otomatis]**
- Pelajaran Tak Terdaftar tidak bernomor, tidak punya tautan pindah, dan tidak ditautkan dari daftar atau cerita utama. Cara menambahkannya ada di README. **[otomatis]** kecuali soal tautan pindah.
- Cerita utama tidak menautkan ke Cerita Tambahan. **[otomatis]**

**Diagram**

- SVG ditulis di dalam halaman, tanpa library, paling lebar 640 px, di dalam `<div class="scroll">`. Di HP ukurannya tetap dan hanya gambarnya yang bergeser.
- Warna memakai `currentColor` dan variabel di `:root`. Arti tidak pernah hanya dibawa warna.
- `role="img"` dan `aria-label` menyebut jenis, judul, pelaku, dan letak versi kalimatnya.
- Tepat sesudahnya ada `<details class="ref">` berisi langkah, hubungan, atau pesan yang sama dalam `<ol class="steps">`. Nomornya sama dengan di gambar, agar bisa ditunjuk kuis.
- Hanya memakai notasi yang sudah dijelaskan di halaman itu atau di pelajaran sebelumnya.
- Ikon kecil di tabel simbol memakai `aria-hidden="true"`, karena namanya sudah tertulis di kolom sebelahnya.

**Lembar Ringkasan**

- Memakai `<body class="sheet">` dan `<table class="commands">`, satu baris per perintah.
- Di kolom pertama: `<code>` untuk perintah (mendapat ikon salin), `<kbd>` untuk tombol, `<samp>` untuk pesan error.
- `<span class="linux-only">Linux</span>` menandai perintah yang tidak berlaku di macOS. `<span class="warning">` hanya untuk hal yang merusak atau membocorkan.
- Lembar tanpa perintah boleh memakai `<b>` di kolom pertama, dan tabel biasa jika kolomnya lebih dari dua.
- Hanya memuat hal yang sudah diajarkan. Tiap bagian menautkan pelajaran asalnya, dan pelajaran asal menautkan lembarnya. **[otomatis]** untuk tautan dari pelajaran asal.
- Paling banyak dua halaman A4. Jika lebih, kurangi isinya, jangan kecilkan hurufnya.

## Kuis

Ditulis sebagai JSON di dalam `<section id="kuis">`:

```
[pertanyaan, [pilihan, ...], indeks jawaban benar, penjelasan]
```

- Indeks dimulai dari 0. **[otomatis]** untuk bentuk soal.
- Teks tampil apa adanya, jadi tulis `<p>` tanpa `&lt;`. Hanya `</script>` yang ditulis `<\/script>`.
- Tiap Prasyarat punya minimal satu soal yang diawali "Ulangan pelajaran N:". **[otomatis]**
- Soal menguji setiap hal penting, dan bisa dijawab hanya dengan membaca halamannya.
- Letak jawaban benar bervariasi, dan penjelasannya menyebut alasan.

## Kursus

- Setiap kursus punya satu folder di `docs/`, dan halamannya tidak dipakai bersama kursus lain. Yang dipakai bersama hanya `docs/assets/`.
- Daftar kursus di `docs/index.html` sesuai `tools/syllabus.json`. **[otomatis]**
- Alamat yang sudah terbit tetap bisa dibuka. Halaman lama mengarahkan ke halaman barunya. **[otomatis]** untuk tujuan pengarah yang sudah ada.

## CSS

- Warna yang berbeda antara mode terang dan gelap memakai variabel di `:root`. Nilai gelap ditulis di dua tempat, jadi ubah keduanya.
- Satu aturan per baris, dikelompokkan dengan komentar pendek.
- Periksa setiap perubahan di mode terang, mode gelap, lebar HP, dan cetak.

## JavaScript

- Tanpa library dan tanpa variabel global.
- Satu fungsi per perilaku. Fungsi itu berhenti dengan tenang jika elemennya tidak ada di halaman.
- Teks dari halaman atau kuis dimasukkan lewat `textContent`. `innerHTML` hanya untuk ikon yang ditulis di dalam skrip.
- `docs/sw.js` hanya mengurus simpanan offline. Setiap perubahan di sana diuji saat online, tanpa internet, dan dengan internet lambat.
- Catatan di perangkat Murid hanya mode warna, pelajaran terakhir (satu per kursus dan satu untuk semua), dan kecepatan suara. Jawaban, skor, centang, dan kecepatan Baca Cepat tidak disimpan.
- Halaman tetap bisa dibaca jika `localStorage` atau clipboard ditolak browser.

## Aplikasi

- Manifest, ikon, dan service worker lengkap, dan alamat di manifest relatif. **[otomatis]**
- Tag manifest dan ikon hanya ada di `docs/index.html`.

## Python

- Python 3.9 ke atas, hanya library bawaan.
- Satu fungsi per aturan, dengan docstring yang menyebut aturannya.
- Pesan kesalahan menyebut apa yang salah dan apa yang seharusnya.
- Nomor, judul, dan Prasyarat dibaca dari `tools/syllabus.json`, tidak ditulis ulang di kode.

## Test

- Aturan baru di pemeriksa dimulai dari test yang gagal, di `tools/tests/test_check.py`.
- Test merusak salinan `mini-site`, menjalankan perintah pemeriksa, lalu membaca hasilnya. Fungsi internal tidak diuji langsung.
- Sertakan juga contoh yang mirip kesalahan tetapi harus lulus.
- Test gagal hanya jika Murid dirugikan, bukan karena nama class atau susunan kode berubah.
- Alat pengendali browser tidak masuk git.

## Isi dan contoh kode

- Bahasa Indonesia sederhana, istilah teknis bahasa Inggris, dan Murid disapa "kamu". Istilah baru dijelaskan di bagian tempat ia muncul.
- Satu hal dibahas lengkap di satu pelajaran. Pelajaran lain mengingatkan dalam satu sampai tiga kalimat, dengan tautan.
- Setiap perintah dan kode dijalankan sebelum ditulis, dan hasilnya disalin dari situ. Yang tidak bisa dijalankan dicatat di tiket.
- Di Konsep, `$` menandai perintah dan baris di bawahnya adalah hasil. Di Coba sendiri, perintah ditulis tanpa `$` agar bisa disalin, lalu diikuti hasilnya. Blok dengan baris `$` tidak mendapat ikon salin. Blok di Konsep yang memang untuk disalin juga tanpa `$`: langkah latihan di dalam pelajaran, dan urutan pemasangan yang panjang atau memuat isi file.
- Latihan tidak boleh mengubah file Murid di luar folder latihan, termasuk jika folder dengan nama yang sama sudah ada.
- Perintah yang merusak atau membocorkan selalu diberi peringatan.
- Setiap angka kinerja menyebut asalnya: diukur (beserta lingkungannya) atau estimasi cerita.
- Tautan sumber dibuka dulu sebelum dicantumkan, dan sumbernya gratis serta tepercaya.

## Praktik

- Satu folder mandiri per Praktik, `docs/KURSUS/practice/NN-nama/`, dengan arsip `NN-nama.tar.gz` di sebelahnya. Arsip dibuat dengan `just pack`, tidak dengan tangan. **[otomatis]** untuk arsip yang belum ada, berbeda dari foldernya, atau memuat alamat di luar foldernya.
- Perintah unduh selalu berbentuk seperti di README. `mkdir` di depannya gagal jika nama itu sudah ada, sehingga tidak ada yang diunduh atau ditimpa, dan `cd` tidak masuk ke folder lama. **[otomatis]**
- Halaman menjelaskan apa yang dilakukan jika `mkdir` gagal atau unduhan terputus.

## File data

- File SQLite untuk pelajaran SQL dibuat dengan `just data`, tidak dengan tangan. Tabel, jumlah baris, dan total ceritanya ditulis di `tools/syllabus.json`. **[otomatis]** untuk file yang belum ada, tidak bisa dibuka, atau berbeda dari silabus.
- Hanya memuat tabel yang sudah dijelaskan sampai pelajaran itu, tanpa jejak masalah yang baru muncul nanti.
- Hasil query di halaman disalin dari file yang terbit.

## Data dan keamanan

- Semua orang dan data fiktif. Email memakai `example.com` dan nomor HP berpola `0000-0000-0001`, termasuk di berkas unduhan. **[otomatis]** kecuali isi file SQLite.
- Alamat IP server contoh memakai rentang dokumentasi, misalnya `203.0.113.10`.
- Password, OTP, token, nomor kartu lengkap, dan CVV tidak muncul di contoh layar, respons API, atau log. Nomor HP dan email di log disamarkan atau diganti ID pelanggan.
- Hapus nama pengguna dan nama komputer asli dari hasil yang disalin.

## Sebelum commit

1. `just verify` lulus.
2. Halaman yang berubah dibuka di browser: lebar HP, mode gelap, kuis, dan ikon salin jika ada.
3. Lembar yang berubah dicetak ke PDF dan tetap paling banyak dua halaman.
4. Pesan commit berbentuk `feat: ...`, `fix: ...`, `refactor: ...`, `docs: ...`, atau `chore: ...`, dalam bahasa Inggris.
