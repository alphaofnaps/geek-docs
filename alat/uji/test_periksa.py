"""Uji pemeriksa situs lewat perintahnya sendiri, terhadap salinan situs mini yang sengaja dirusak."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

UJI = Path(__file__).resolve().parent
AKAR = UJI.parent.parent


def periksa(*argumen):
    hasil = subprocess.run([sys.executable, str(AKAR / 'alat/periksa.py'), *map(str, argumen)],
                           capture_output=True, text=True)
    return hasil.returncode, hasil.stdout + hasil.stderr


class SitusSungguhan(unittest.TestCase):
    def test_situs_yang_terbit_lulus(self):
        kode, keluaran = periksa()
        self.assertEqual(kode, 0, keluaran)


class SitusMini(unittest.TestCase):
    def setUp(self):
        sementara = tempfile.TemporaryDirectory()
        self.addCleanup(sementara.cleanup)
        self.situs = Path(sementara.name) / 'situs'
        shutil.copytree(UJI / 'situs-mini', self.situs)
        shutil.copytree(AKAR / 'docs/aset', self.situs / 'aset')

    def ganti(self, berkas, lama, baru):
        jalur = self.situs / berkas
        isi = jalur.read_text(encoding='utf-8')
        self.assertIn(lama, isi, 'contoh kesalahan tidak lagi cocok dengan situs mini')
        jalur.write_text(isi.replace(lama, baru, 1), encoding='utf-8')

    def tulis(self, berkas, isi):
        jalur = self.situs / berkas
        jalur.parent.mkdir(parents=True, exist_ok=True)
        jalur.write_text(isi, encoding='utf-8')

    def jalankan(self):
        return periksa(self.situs, '--silabus', UJI / 'silabus-mini.json')

    def lulus(self):
        kode, keluaran = self.jalankan()
        self.assertEqual(kode, 0, keluaran)

    def gagal(self, berkas, pesan):
        """Pemeriksa gagal, dan ada satu baris yang menyebut berkas serta pesannya."""
        kode, keluaran = self.jalankan()
        self.assertEqual(kode, 1, keluaran)
        self.assertTrue(any(b.startswith(berkas + ':') and pesan in b for b in keluaran.splitlines()), keluaran)


class Tautan(SitusMini):
    def test_situs_yang_baru_sebagian_ditulis_lulus(self):
        self.lulus()

    def test_tautan_ke_halaman_yang_tidak_ada(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '99-hilang.html')
        self.gagal('pelajaran/03-index.html', '99-hilang.html')

    def test_tautan_ke_pelajaran_yang_belum_ditulis(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '02-git.html')
        self.gagal('pelajaran/03-index.html', '02-git.html')

    def test_huruf_besar_kecil_pada_tautan_dibedakan(self):
        self.ganti('pelajaran/03-index.html', 'href="01-terminal.html"', 'href="01-Terminal.html"')
        self.gagal('pelajaran/03-index.html', '01-Terminal.html')

    def test_anchor_yang_tidak_ada(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '01-terminal.html#k-hilang')
        self.gagal('pelajaran/03-index.html', '#k-hilang')

    def test_tautan_kosong(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '#')
        self.gagal('pelajaran/03-index.html', 'tautan kosong')

    def test_tautan_tidak_relatif(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '/index.html')
        self.gagal('pelajaran/03-index.html', 'tidak relatif')

    def test_tautan_keluar_dari_folder_situs(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '../../README.md')
        self.gagal('pelajaran/03-index.html', 'keluar dari folder situs')

    def test_file_unduhan_yang_tidak_ada(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '../praktik/index.zip')
        self.gagal('pelajaran/03-index.html', 'praktik/index.zip')

    def test_gambar_di_srcset_dan_poster_yang_tidak_ada(self):
        for elemen in ('<img src="../aset/situs.css" srcset="../aset/situs.css, ../aset/hilang.png 2x" alt="">',
                       '<video poster="../aset/hilang.png"></video>'):
            with self.subTest(elemen):
                self.tulis('pelajaran/03-index.html', (UJI / 'situs-mini/pelajaran/03-index.html').read_text(encoding='utf-8')
                           .replace('Penjelasan.', elemen))
                self.gagal('pelajaran/03-index.html', 'berkas yang tidak ada: ../aset/hilang.png')

    def test_gambar_di_stylesheet_yang_tidak_ada(self):
        self.tulis('aset/tambahan.css', '/* url(contoh.png) */ p { background: url("situs.css"), url(data:image/png;base64,AA==) }')
        self.lulus()
        self.tulis('aset/tambahan.css', 'p { background: url( "gambar/hilang.png" ) }')
        self.gagal('aset/tambahan.css', 'berkas yang tidak ada: gambar/hilang.png')

    def test_tautan_ke_komputer_penulis(self):
        asli = (UJI / 'situs-mini/pelajaran/03-index.html').read_text(encoding='utf-8')
        for alamat in ('http://localhost:8000/index.html', 'https://LOCALHOST/', 'http://127.0.0.1:8000/aset/situs.css', 'localhost:8000'):
            for elemen in (f'<a href="{alamat}">x</a>', f'<img src="{alamat}" alt="">'):
                with self.subTest(elemen):
                    self.tulis('pelajaran/03-index.html', asli.replace('Penjelasan.', elemen))
                    self.gagal('pelajaran/03-index.html', f'hanya ada di komputer sendiri: {alamat}')

    def test_alamat_localhost_di_stylesheet(self):
        self.tulis('aset/tambahan.css', 'p { background: url(http://localhost:8000/x.png) }')
        self.gagal('aset/tambahan.css', 'hanya ada di komputer sendiri: http://localhost:8000/x.png')

    def test_alamat_localhost_boleh_dibahas(self):
        self.ganti('pelajaran/03-index.html', 'Penjelasan.',
                   'Buka <code>http://localhost:3000</code>. <a href="https://localhost.example.com/">x</a> <pre>curl http://127.0.0.1:3000/</pre>')
        self.ganti('pelajaran/03-index.html', 'Benar begitu.', 'Buka http://localhost:3000.')
        self.lulus()


class DaftarPelajaran(SitusMini):
    def test_baris_belum_ditulis_padahal_halamannya_ada(self):
        self.ganti('index.html', '<a href="pelajaran/03-index.html">Index</a>',
                   'Index <span class="belum">belum ditulis</span>')
        self.gagal('index.html', '"belum ditulis" padahal pelajaran/03-index.html sudah ada')

    def test_baris_lembar_belum_ditulis_padahal_halamannya_ada(self):
        self.ganti('index.html', '<a href="lembar/01-perintah-linux.html">Perintah Linux</a>',
                   'Perintah Linux <span class="belum">belum ditulis</span>')
        self.gagal('index.html', '"belum ditulis" padahal lembar/01-perintah-linux.html sudah ada')

    def test_rujukan_ke_baris_padahal_halamannya_ada(self):
        self.ganti('pelajaran/03-index.html', 'href="01-terminal.html"', 'href="../index.html#p1"')
        self.gagal('pelajaran/03-index.html', 'arahkan ke pelajaran/01-terminal.html')

    def test_rujukan_ke_baris_lembar_padahal_halamannya_ada(self):
        self.ganti('pelajaran/01-terminal.html', '../lembar/01-perintah-linux.html', '../index.html#l1')
        self.gagal('pelajaran/01-terminal.html', 'arahkan ke lembar/01-perintah-linux.html')

    def test_tanda_belum_ditulis_hilang(self):
        self.ganti('index.html', 'Git <span class="belum">belum ditulis</span>', 'Git')
        self.gagal('index.html', 'p2: tanda "belum ditulis" hilang')

    def test_judul_berbeda_dari_silabus(self):
        self.ganti('index.html', '>Terminal</a>', '>Terminal Linux</a>')
        self.gagal('index.html', 'p1: judul')

    def test_kasus_berbeda_dari_silabus(self):
        self.ganti('index.html', 'Katalog melambat', 'Katalog cepat')
        self.gagal('index.html', 'p3: keterangan')

    def test_pelajaran_hilang_dari_daftar(self):
        self.ganti('index.html', '<li id="p2">Git <span class="belum">belum ditulis</span></li>', '')
        self.gagal('index.html', 'Pelajaran Dasar: urutan')

    def test_semua_baris_satu_kelompok_hilang(self):
        for kelompok in ('Babak 1: Toko kecil', 'Lembar Ringkasan'):
            with self.subTest(kelompok):
                isi = (UJI / 'situs-mini/index.html').read_text(encoding='utf-8')
                awal = isi.index('<li id=', isi.index(f'<h2>{kelompok}</h2>'))
                self.tulis('index.html', isi[:awal] + isi[isi.index('</ol>', awal):])
                self.gagal('index.html', f'{kelompok}: urutan')

    def test_pelajaran_di_kelompok_yang_salah(self):
        self.ganti('index.html', '<h2>Cerita Tambahan</h2>', '<h2>Babak 2: Toko ramai</h2>')
        self.gagal('index.html', 'kelompok')

    def test_nomor_yang_tampil_salah(self):
        self.ganti('index.html', '<ol start="3">', '<ol start="4">')
        self.gagal('index.html', 'Babak 1: Toko kecil: nomor')


class Silabus(SitusMini):
    def test_nama_berkas_di_luar_silabus(self):
        self.tulis('pelajaran/02-belajar-git.html', '<p>x</p>')
        self.gagal('pelajaran/02-belajar-git.html', 'tidak ada di silabus')

    def test_nomor_dan_babak(self):
        self.ganti('pelajaran/03-index.html', 'Babak 1: Toko kecil · Pelajaran 3', 'Babak 2: Toko ramai · Pelajaran 3')
        self.gagal('pelajaran/03-index.html', 'Babak 1: Toko kecil · Pelajaran 3 · Peran Utama: Developer')

    def test_peran_utama(self):
        self.ganti('pelajaran/03-index.html', 'Peran Utama: Developer', 'Peran Utama: DevOps')
        self.gagal('pelajaran/03-index.html', 'Peran Utama: Developer')

    def test_judul_halaman(self):
        self.ganti('pelajaran/03-index.html', '<h1>Index:', '<h1>Cache:')
        self.gagal('pelajaran/03-index.html', 'h1')

    def test_judul_tab(self):
        self.ganti('pelajaran/03-index.html', '<title>3. Index', '<title>4. Index')
        self.gagal('pelajaran/03-index.html', 'title')

    def test_prasyarat_kurang(self):
        self.ganti('pelajaran/03-index.html', ', <a href="../index.html#p2">2. Git</a></p>', '</p>')
        self.gagal('pelajaran/03-index.html', 'Prasyarat')

    def test_prasyarat_berlebih(self):
        self.ganti('pelajaran/04-postmortem.html', '>3. Index</a></p>',
                   '>3. Index</a>, <a href="01-terminal.html">1. Terminal</a></p>')
        self.gagal('pelajaran/04-postmortem.html', 'Prasyarat')

    def test_nama_prasyarat_tidak_cocok_dengan_tautannya(self):
        self.ganti('pelajaran/03-index.html', '>1. Terminal</a>', '>1. Docker</a>')
        self.gagal('pelajaran/03-index.html', 'Prasyarat')

    def test_pelajaran_sebelumnya(self):
        self.ganti('pelajaran/04-postmortem.html', '<a href="03-index.html"><span>Sebelumnya</span>3. Index</a>',
                   '<a href="01-terminal.html"><span>Sebelumnya</span>1. Terminal</a>')
        self.gagal('pelajaran/04-postmortem.html', 'Sebelumnya')

    def test_pelajaran_berikutnya(self):
        self.ganti('pelajaran/03-index.html', '<a href="04-postmortem.html"><span>Berikutnya</span>4. Postmortem</a>', '')
        self.gagal('pelajaran/03-index.html', 'Berikutnya')

    def test_pelajaran_asal_lembar(self):
        self.ganti('lembar/01-perintah-linux.html', '../pelajaran/01-terminal.html">1. Terminal',
                   '../pelajaran/03-index.html">3. Index')
        self.gagal('lembar/01-perintah-linux.html', 'pelajaran asal')

    def test_pelajaran_asal_tidak_menautkan_lembarnya(self):
        self.ganti('pelajaran/01-terminal.html', '../lembar/01-perintah-linux.html', 'https://example.com/')
        self.gagal('pelajaran/01-terminal.html', 'belum menautkan lembar/01-perintah-linux.html')


class CeritaTambahan(SitusMini):
    def test_pelajaran_cerita_utama_menautkan_cerita_tambahan(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', '05-graphql.html')
        self.gagal('pelajaran/03-index.html', 'Cerita Tambahan')

    def test_pelajaran_terakhir_cerita_utama_menautkan_barisnya(self):
        self.ganti('pelajaran/04-postmortem.html', 'https://developer.mozilla.org/', '../index.html#p6')
        self.gagal('pelajaran/04-postmortem.html', 'Cerita Tambahan')

    def test_lembar_cerita_utama_menautkan_lembar_cerita_tambahan(self):
        self.ganti('lembar/01-perintah-linux.html', '<td>Lihat pilihan', '<td><a href="../index.html#l2">Batas query</a> Lihat pilihan')
        self.gagal('lembar/01-perintah-linux.html', 'Cerita Tambahan')


class Bagian(SitusMini):
    def test_bagian_wajib_pelajaran_dengan_kasus(self):
        self.ganti('pelajaran/03-index.html', '<section id="pilihan"><h2>Pilihan yang tersedia</h2>',
                   '<section id="lain"><h2>Lain-lain</h2>')
        self.gagal('pelajaran/03-index.html', 'bagian "Pilihan yang tersedia"')

    def test_bagian_wajib_pelajaran_dasar(self):
        self.ganti('pelajaran/01-terminal.html', '<h2>Coba sendiri</h2>', '<h2>Coba yang termurah dulu</h2>')
        self.gagal('pelajaran/01-terminal.html', 'bagian "Coba sendiri"')

    def test_bagian_wajib_cerita_tambahan(self):
        self.ganti('pelajaran/05-graphql.html', '<h2>Kasus</h2>', '<h2>Tujuan</h2>')
        self.gagal('pelajaran/05-graphql.html', 'bagian "Kasus"')

    def test_urutan_bagian(self):
        self.ganti('pelajaran/03-index.html', '<section id="kasus"><h2>Kasus</h2>', '<section id="kasus"><h2>Konsep</h2>')
        self.ganti('pelajaran/03-index.html', '<section id="konsep"><h2>Konsep</h2>', '<section id="konsep"><h2>Kasus</h2>')
        self.gagal('pelajaran/03-index.html', 'bagian')

    def test_bagian_kosong(self):
        self.ganti('pelajaran/03-index.html', '<p>Penjelasan.</p>', '')
        self.gagal('pelajaran/03-index.html', 'bagian "Konsep" kosong')

    def test_bagian_tambahan_boleh_ada(self):
        self.ganti('pelajaran/03-index.html', '<section id="kuis">',
                   '<section id="praktik"><h2>Praktik</h2><p>Jalankan.</p></section><section id="kuis">')
        self.lulus()

    def test_pelajaran_dasar_tidak_punya_kasus(self):
        self.ganti('pelajaran/01-terminal.html', '<section id="konsep">',
                   '<section id="kasus"><h2>Kasus</h2><p>x</p></section><section id="konsep">')
        self.gagal('pelajaran/01-terminal.html', 'Pelajaran Dasar tidak punya bagian "Kasus"')

    def test_lembar_tidak_punya_kuis(self):
        self.ganti('lembar/01-perintah-linux.html', '<h2>Mengelola file</h2>', '<h2>Kuis</h2>')
        self.gagal('lembar/01-perintah-linux.html', 'tidak punya bagian "Kuis"')

    def test_lembar_tanpa_isi(self):
        jalur = self.situs / 'lembar/01-perintah-linux.html'
        isi = jalur.read_text(encoding='utf-8')
        jalur.write_text(isi[:isi.index('<section')] + isi[isi.rindex('</section>') + 10:], encoding='utf-8')
        self.gagal('lembar/01-perintah-linux.html', 'tidak punya bagian')

    def test_subbagian_tanpa_id_tidak_bisa_dibuka_dari_daftar_isi(self):
        self.ganti('pelajaran/01-terminal.html', '<h3 id="k-folder">', '<h3>')
        self.gagal('pelajaran/01-terminal.html', 'Folder: tempat file')

    def test_id_kembar(self):
        self.ganti('pelajaran/01-terminal.html', '<h3 id="k-tag">', '<h3 id="k-folder">')
        self.gagal('pelajaran/01-terminal.html', 'id kembar: k-folder')

    def test_tag_tidak_ditutup(self):
        self.ganti('pelajaran/03-index.html', 'Penjelasan.</p>', 'Penjelasan.')
        self.gagal('pelajaran/03-index.html', '<p> tidak ditutup')


class Kuis(SitusMini):
    def test_prasyarat_tanpa_soal_ulangan(self):
        self.ganti('pelajaran/03-index.html', 'Ulangan pelajaran 2:', 'Ulangan pelajaran 1:')
        self.gagal('pelajaran/03-index.html', 'Ulangan pelajaran 2:')

    def test_soal_ulangan_tanpa_pertanyaan(self):
        jalur = self.situs / 'pelajaran/03-index.html'
        isi = re.sub(r'(Ulangan pelajaran 2:)[^"]*', r'\1 ', jalur.read_text(encoding='utf-8'))
        jalur.write_text(isi, encoding='utf-8')
        self.gagal('pelajaran/03-index.html', 'belum ada soal "Ulangan pelajaran 2:')

    def test_soal_bukan_json(self):
        self.ganti('pelajaran/03-index.html', '"Benar begitu."],', '"Benar begitu.",')
        self.gagal('pelajaran/03-index.html', 'kuis bukan JSON')

    def test_jawaban_benar_di_luar_pilihan(self):
        self.ganti('pelajaran/03-index.html', '["Ya","Tidak"],0', '["Ya","Tidak"],2')
        self.gagal('pelajaran/03-index.html', 'soal 1')

    def test_soal_tanpa_penjelasan(self):
        self.ganti('pelajaran/03-index.html', '"Benar begitu."', '""')
        self.gagal('pelajaran/03-index.html', 'soal 1')

    def test_kuis_tanpa_soal(self):
        self.ganti('pelajaran/01-terminal.html', '<script type="application/json">', '<script type="application/json">[]</script><script type="text/plain">')
        self.gagal('pelajaran/01-terminal.html', 'kuis tidak punya soal')


class Kontak(SitusMini):
    def test_email_di_luar_example_com(self):
        self.ganti('pelajaran/03-index.html', 'Penjelasan.', 'Kirim ke wulan@sudutdapur.id.')
        self.gagal('pelajaran/03-index.html', 'wulan@sudutdapur.id')

    def test_domain_yang_hanya_mirip_example_com(self):
        self.ganti('pelajaran/03-index.html', 'Penjelasan.', 'Kirim ke wulan@example.com.id')
        self.gagal('pelajaran/03-index.html', 'wulan@example.com.id')

    def test_nama_git_bukan_pengecualian_untuk_email_biasa(self):
        self.ganti('pelajaran/03-index.html', 'Penjelasan.', 'Kirim ke git@gmail.com')
        self.gagal('pelajaran/03-index.html', 'git@gmail.com')

    def test_nomor_hp_yang_mungkin_milik_orang(self):
        for nomor in ('0812-3456-7890', '081234567890', '+62 812 3456 7890', '6281234567890', '(024) 555-1234', '0000-0000-12',
                      '0812–3456–7890', '+62 812–3456–7890', '(024) 555–1234', '0000–0000–12'):
            with self.subTest(nomor):
                self.tulis('pelajaran/03-index.html', (UJI / 'situs-mini/pelajaran/03-index.html').read_text(encoding='utf-8')
                           .replace('Penjelasan.', f'Hubungi {nomor}.'))
                self.gagal('pelajaran/03-index.html', nomor)

    def test_nomor_hp_di_dalam_tautan(self):
        self.ganti('pelajaran/03-index.html', 'https://developer.mozilla.org/', 'https://wa.me/6281234567890')
        self.gagal('pelajaran/03-index.html', 'nomor HP')

    def test_kontak_di_dalam_kuis_dan_file_unduhan(self):
        self.ganti('pelajaran/03-index.html', 'Benar begitu.', 'Tanya tika@contoh.id')
        self.tulis('praktik/index/data.sql', "INSERT INTO customers VALUES ('hendra@contoh.id');")
        self.gagal('pelajaran/03-index.html', 'tika@contoh.id')
        self.gagal('praktik/index/data.sql', 'hendra@contoh.id')

    def test_yang_mirip_kontak_boleh_ada(self):
        self.ganti('pelajaran/03-index.html', 'Penjelasan.',
                   'tika@example.com 0000-0000-0003 budi@203.0.113.10 git@github.com:contoh/toko.git ssh://git@gitlab.com/contoh/toko.git '
                   'import x from "@types/node"; redis@8.0.1 2030-12-01 08:12:33 Rp85.000 0.81234567891 500.000')
        self.lulus()


class SatuTampilan(SitusMini):
    def test_gaya_disalin_ke_halaman(self):
        self.ganti('pelajaran/03-index.html', '</head>', '<style>p{color:red}</style></head>')
        self.gagal('pelajaran/03-index.html', '<style>')

    def test_skrip_disalin_ke_halaman(self):
        self.ganti('pelajaran/03-index.html', '</body>', '<script>alert(1)</script></body>')
        self.gagal('pelajaran/03-index.html', '<script>')

    def test_gaya_bersama_tidak_dimuat(self):
        self.ganti('pelajaran/03-index.html', '<link rel="stylesheet" href="../aset/situs.css">', '')
        self.gagal('pelajaran/03-index.html', 'aset/situs.css')

    def test_skrip_bersama_tidak_dimuat(self):
        self.ganti('lembar/01-perintah-linux.html', '<script src="../aset/situs.js"></script>', '')
        self.gagal('lembar/01-perintah-linux.html', 'aset/situs.js')

    def test_aset_dari_pihak_lain(self):
        self.ganti('pelajaran/03-index.html', '</head>', '<link rel="stylesheet" href="https://fonts.example.com/x.css"></head>')
        self.gagal('pelajaran/03-index.html', 'pihak lain: https://fonts.example.com/x.css')

    def test_aset_dari_pihak_lain_di_srcset(self):
        self.ganti('pelajaran/03-index.html', 'Penjelasan.',
                   '<img src="../aset/situs.css" srcset="../aset/situs.css 1x, https://cdn.example.com/x.png 2x" alt="">')
        self.gagal('pelajaran/03-index.html', 'pihak lain: https://cdn.example.com/x.png')

    def test_aset_dari_pihak_lain_di_stylesheet(self):
        jalur = self.situs / 'aset/situs.css'
        jalur.write_text('@import url(//fonts.example.com/x.css);' + jalur.read_text(encoding='utf-8'), encoding='utf-8')
        self.gagal('aset/situs.css', 'pihak lain: //fonts.example.com/x.css')

    def test_halaman_tanpa_tautan_ke_daftar_pelajaran(self):
        jalur = self.situs / 'pelajaran/03-index.html'
        jalur.write_text(jalur.read_text(encoding='utf-8').replace('href="../index.html"', 'href="01-terminal.html"'), encoding='utf-8')
        self.gagal('pelajaran/03-index.html', 'daftar pelajaran')

    def test_tombol_mode_warna_dan_daftar_isi_hilang(self):
        self.ganti('pelajaran/03-index.html', 'id="tema"', 'id="warna"')
        self.ganti('pelajaran/03-index.html', '<ol id="toc"></ol>', '')
        self.gagal('pelajaran/03-index.html', 'id="tema"')
        self.gagal('pelajaran/03-index.html', 'id="toc"')


if __name__ == '__main__':
    unittest.main()
