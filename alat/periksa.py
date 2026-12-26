#!/usr/bin/env python3
"""Memeriksa folder situs yang siap terbit, lewat server HTTP lokal.

    python3 alat/periksa.py

Tanpa library tambahan. Keluar dengan kode 1 jika ada kesalahan.
"""
import argparse
import json
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from functools import partial
from html import unescape
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import NamedTuple

AKAR = Path(__file__).resolve().parent.parent
SUBFOLDER = '/materi/'  # GitHub Pages menaruh situs di subfolder, jadi server uji juga
KOSONG = set('area base br col embed hr img input link meta source track wbr'.split())


# --- Membaca HTML ---------------------------------------------------------

class Elemen:
    def __init__(self, tag, atribut=()):
        self.tag, self.atribut, self.isi = tag, dict(atribut), []

    def semua(self, *tag):
        """Semua turunan, atau hanya yang tag-nya disebut, menurut urutan di halaman."""
        for anak in self.isi:
            if isinstance(anak, Elemen):
                if not tag or anak.tag in tag:
                    yield anak
                yield from anak.semua(*tag)

    def pertama(self, *tag):
        return next(self.semua(*tag), None)

    def id(self, nilai):
        return next((e for e in self.semua() if e.atribut.get('id') == nilai), None)

    def mentah(self):
        return ''.join(a if isinstance(a, str) else a.mentah() for a in self.isi)

    def teks(self):
        """Teks yang terlihat Murid, dengan spasi dirapikan."""
        def kumpul(e):
            for anak in e.isi:
                if isinstance(anak, str):
                    yield anak
                elif anak.tag not in ('script', 'style'):
                    yield from kumpul(anak)
        return ' '.join(''.join(kumpul(self)).split())


class Pembaca(HTMLParser):
    def __init__(self, sumber):
        super().__init__()
        self.akar = Elemen('')
        self.tumpukan, self.salah = [self.akar], []
        self.feed(sumber)
        self.close()
        for e in self.tumpukan[1:]:
            self.salah.append(f'tag <{e.tag}> tidak ditutup')

    def handle_starttag(self, tag, atribut):
        e = Elemen(tag, atribut)
        self.tumpukan[-1].isi.append(e)
        if tag not in KOSONG:
            self.tumpukan.append(e)

    def handle_startendtag(self, tag, atribut):
        self.tumpukan[-1].isi.append(Elemen(tag, atribut))

    def handle_endtag(self, tag):
        if tag not in [e.tag for e in self.tumpukan[1:]]:
            self.salah.append(f'baris {self.getpos()[0]}: </{tag}> tanpa pembuka')
            return
        while True:
            e = self.tumpukan.pop()
            if e.tag == tag:
                return
            self.salah.append(f'baris {self.getpos()[0]}: <{e.tag}> tidak ditutup sebelum </{tag}>')

    def handle_data(self, data):
        self.tumpukan[-1].isi.append(data)


# --- Situs lewat HTTP -----------------------------------------------------

class Tujuan(NamedTuple):
    """Tempat yang dituju sebuah tautan internal."""
    berkas: str
    anchor: str = ''


class Penyaji(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if not path.startswith(SUBFOLDER):
            return str(Path(self.directory) / 'di luar situs')
        return super().translate_path('/' + path[len(SUBFOLDER):])

    def log_message(self, *_):
        pass


class Situs:
    def __init__(self, folder):
        self.berkas = {b.relative_to(folder).as_posix() for b in folder.rglob('*')
                       if b.is_file() and b.name != '.DS_Store'}
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Penyaji, directory=str(folder)))
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.alamat = f'http://127.0.0.1:{self.server.server_port}{SUBFOLDER}'
        self.halaman = {}
        self.salah = []
        for nama in sorted(self.berkas):
            if nama.endswith('.html'):
                pembaca = Pembaca(self.ambil(nama).decode('utf-8'))
                self.halaman[nama] = pembaca.akar
                for pesan in pembaca.salah:
                    self.lapor(nama, pesan)

    def ambil(self, nama):
        with urllib.request.urlopen(self.alamat + urllib.parse.quote(nama)) as jawaban:
            return jawaban.read()

    def lapor(self, nama, pesan):
        self.salah.append((nama, pesan))

    def tujuan(self, dari, href):
        """Tujuan sebuah tautan internal yang wajar, selain itu None."""
        if urllib.parse.urlsplit(href).scheme or href.startswith('/'):
            return None
        penuh, anchor = urllib.parse.urldefrag(urllib.parse.urljoin(self.alamat + dari, href))
        if not penuh.startswith(self.alamat):
            return None
        nama = urllib.parse.unquote(urllib.parse.urlsplit(penuh).path)[len(SUBFOLDER):]
        if not nama or nama.endswith('/'):
            nama += 'index.html'
        return Tujuan(nama, urllib.parse.unquote(anchor))


# --- Silabus --------------------------------------------------------------

BELUM = 'belum ditulis'


class Butir:
    """Satu pelajaran atau satu Lembar Ringkasan di silabus."""
    def __init__(self, data, kelompok, macam):
        self.no, self.judul, self.berkas = data['no'], data['judul'], data['berkas']
        self.kelompok, self.jenis, self.macam = kelompok['judul'], kelompok['jenis'], macam
        self.tambahan = self.jenis == 'tambahan'
        self.baris = ('p' if macam == 'pelajaran' else 'l') + str(self.no)
        self.keterangan = data.get('kasus') or data.get('dipakai') or ''
        self.peran = data.get('peran')
        self.rujukan = data['prasyarat'] if macam == 'pelajaran' else data['asal']
        # "(mengulang alur)" adalah catatan di daftar, jadi boleh dilepas di tempat lain.
        self.nama = {self.judul, self.judul.replace(' (mengulang alur)', '')}


class Silabus:
    def __init__(self, jalur):
        data = json.loads(jalur.read_text(encoding='utf-8'))
        self.kelompok = [(k['judul'], [Butir(d, k, macam) for d in k[macam]])
                         for bagian, macam in (('kelompok', 'pelajaran'), ('lembar', 'lembar')) for k in data[bagian]]
        self.semua = [b for _, isi in self.kelompok for b in isi]
        self.pelajaran = {b.no: b for b in self.semua if b.macam == 'pelajaran'}
        self.menurut_berkas = {b.berkas: b for b in self.semua}
        self.menurut_baris = {b.baris: b for b in self.semua}

    def yang_dituju(self, tuju):
        """Butir yang dituju sebuah tautan, lewat halamannya atau barisnya di daftar."""
        if tuju and tuju.berkas == 'index.html':
            return self.menurut_baris.get(tuju.anchor)
        return tuju and self.menurut_berkas.get(tuju.berkas)

    def halaman(self, situs):
        """(nama berkas, isi halaman, butir) untuk setiap halaman yang ada di silabus."""
        for nama, hal in situs.halaman.items():
            if nama in self.menurut_berkas:
                yield nama, hal, self.menurut_berkas[nama]


# --- Aturan ---------------------------------------------------------------

def alamat_di(e, *atribut):
    """Alamat di atribut yang disebut. Hanya srcset yang bisa memuat lebih dari satu."""
    for a in atribut:
        isi = e.atribut.get(a)
        if isi is None:
            continue
        if a == 'srcset':
            # Koma di dalam alamat, misalnya data:image/png;base64,..., bukan pemisah.
            yield from re.findall(r'[\s,]*(\S*[^\s,])(?:,|\s[^,]*|$)', isi)
        else:
            yield isi


def alamat_css(isi):
    """Alamat di url(...) dan @import, selain yang ada di komentar."""
    isi = re.sub(r'/\*.*?\*/', '', isi, flags=re.S)
    pola = r'(?:url\(|@import(?=\s*["\']))\s*(?:"([^"]*)"|\'([^\']*)\'|([^"\')\s]+))'
    return [''.join(alamat) for alamat in re.findall(pola, isi)]


def periksa_tautan(situs, silabus):
    """Semua tautan internal dan anchor mengarah ke tempat yang ada."""
    for nama, hal in situs.halaman.items():
        for e in hal.semua():
            for href in alamat_di(e, 'href', 'src', 'srcset', 'poster'):
                if href.strip() in ('', '#'):
                    situs.lapor(nama, f'tautan kosong pada <{e.tag}> "{e.teks()}"')
                else:
                    periksa_alamat(situs, nama, href)
    for nama in sorted(situs.berkas):
        if nama.endswith('.css'):
            for alamat in alamat_css(situs.ambil(nama).decode('utf-8')):
                if not alamat.startswith(('#', '//')):  # "//" dilaporkan sebagai aset dari pihak lain
                    periksa_alamat(situs, nama, alamat)


KOMPUTER_SENDIRI = re.compile(r'\s*(?:[a-z]+://|//)?(?:localhost|127(?:\.\d+){3})(?![\w.-])', re.I)


def periksa_alamat(situs, nama, href):
    if KOMPUTER_SENDIRI.match(href):
        situs.lapor(nama, f'tautan ke alamat yang hanya ada di komputer sendiri: {href}')
    elif href.startswith('/'):
        situs.lapor(nama, f'tautan tidak relatif: {href}')
    elif urllib.parse.urlsplit(href).scheme:
        return
    else:
        tuju = situs.tujuan(nama, href)
        if not tuju:
            situs.lapor(nama, f'tautan keluar dari folder situs: {href}')
        elif tuju.berkas not in situs.berkas:
            situs.lapor(nama, f'tautan ke berkas yang tidak ada: {href}')
        elif tuju.anchor and tuju.berkas in situs.halaman and not situs.halaman[tuju.berkas].id(tuju.anchor):
            situs.lapor(nama, f'anchor tidak ada: {href}')


def periksa_daftar(situs, silabus):
    """Isi dan urutan daftar pelajaran sesuai silabus, dan tanda "belum ditulis" sesuai kenyataan."""
    nama = 'index.html'
    if nama not in situs.halaman:
        return situs.lapor(nama, 'daftar pelajaran tidak ada')
    tampil, judul = {}, ''
    for e in situs.halaman[nama].semua('h2', 'ol'):
        if e.tag == 'h2':
            judul = e.teks()
        else:
            baris = [li for li in e.semua('li') if li.atribut.get('id')]
            tampil[judul] = (int(e.atribut.get('start', 1)), baris)
    harus = [k for k, _ in silabus.kelompok]
    if list(tampil) != harus:
        situs.lapor(nama, f'kelompok atau urutannya berbeda dari silabus: {", ".join(tampil)}')
    for judul, butir in silabus.kelompok:
        mulai, baris = tampil.get(judul, (0, []))
        if [li.atribut['id'] for li in baris] != [b.baris for b in butir]:
            situs.lapor(nama, f'{judul}: urutan atau jumlah baris berbeda dari silabus')
            continue
        if mulai != butir[0].no:
            situs.lapor(nama, f'{judul}: nomor yang tampil mulai dari {mulai}, seharusnya {butir[0].no}')
        for li, b in zip(baris, butir):
            periksa_baris(situs, li, b)


def periksa_baris(situs, li, b):
    lapor = partial(situs.lapor, 'index.html')
    keterangan = ' '.join(d.teks() for d in li.semua('div'))
    judul = li.teks()[:len(li.teks()) - len(keterangan)].strip()
    ditandai = judul.endswith(BELUM)
    judul = judul[:-len(BELUM)].strip() if ditandai else judul
    if judul != b.judul:
        lapor(f'{b.baris}: judul "{judul}", di silabus "{b.judul}"')
    if keterangan != b.keterangan:
        lapor(f'{b.baris}: keterangan "{keterangan}", di silabus "{b.keterangan}"')
    if b.berkas in situs.berkas:
        if ditandai:
            lapor(f'{b.baris}: "{BELUM}" padahal {b.berkas} sudah ada')
        elif [situs.tujuan('index.html', a.atribut.get('href', '')) for a in li.semua('a')] != [Tujuan(b.berkas)]:
            lapor(f'{b.baris}: harus menautkan {b.berkas}')
    elif not ditandai:
        lapor(f'{b.baris}: tanda "{BELUM}" hilang padahal {b.berkas} tidak ada')


def periksa_silabus(situs, silabus):
    """Nama berkas, nomor, judul, Prasyarat, dan tautan sebelumnya/berikutnya sesuai silabus."""
    for nama in situs.halaman:
        if nama not in silabus.menurut_berkas and nama != 'index.html' and not nama.startswith('praktik/'):
            situs.lapor(nama, 'nama berkas tidak ada di silabus')
    for nama, hal, b in silabus.halaman(situs):
        lapor = partial(situs.lapor, nama)
        kepala = hal.pertama('header') or Elemen('header')
        h1 = (hal.pertama('h1') or Elemen('h1')).teks()
        title = (hal.pertama('title') or Elemen('title')).teks()
        asal = [silabus.pelajaran[n] for n in b.rujukan]
        if b.macam == 'pelajaran':
            if not any(h1 == n or h1.startswith(n + ':') for n in b.nama):
                lapor(f'h1 "{h1}" harus "{b.judul}", boleh diikuti titik dua dan penjelasan')
            if title != f'{b.no}. {h1}':
                lapor(f'title "{title}" harus "{b.no}. {h1}"')
            label = f'{b.kelompok} · Pelajaran {b.no}' + (f' · Peran Utama: {b.peran}' if b.peran else '')
            if label not in [e.teks() for e in kepala.semua()]:
                lapor(f'di atas judul harus tertulis "{label}"')
            periksa_rujukan(situs, nama, kepala, asal, 'Prasyarat')
            periksa_pindah(situs, silabus, nama, hal, b)
        else:
            if h1 != b.judul:
                lapor(f'h1 "{h1}" harus "{b.judul}"')
            if title != f'{b.judul} · Lembar Ringkasan':
                lapor(f'title "{title}" harus "{b.judul} · Lembar Ringkasan"')
            periksa_rujukan(situs, nama, kepala, asal, 'pelajaran asal')
            for p in asal:
                if p.berkas in situs.halaman and Tujuan(nama) not in semua_tujuan(situs, p.berkas):
                    situs.lapor(p.berkas, f'belum menautkan {nama}, lembar yang merangkumnya')


def semua_tujuan(situs, nama, elemen=None):
    return [situs.tujuan(nama, a.atribut.get('href', '')) for a in (elemen or situs.halaman[nama]).semua('a')]


def letak(situs, b):
    """Tujuan yang benar untuk menautkan sebuah butir: halamannya, atau barisnya jika belum ditulis."""
    return Tujuan(b.berkas) if b.berkas in situs.berkas else Tujuan('index.html', b.baris)


def periksa_rujukan(situs, nama, kepala, butir, sebutan):
    ada = list(zip(semua_tujuan(situs, nama, kepala), [a.teks() for a in kepala.semua('a')]))
    cocok = len(ada) == len(butir) and all(
        tuju == letak(situs, b) and teks in {f'{b.no}. {n}' for n in b.nama} for (tuju, teks), b in zip(ada, butir))
    if not cocok:
        harus = ', '.join(f'{b.no}. {b.judul}' for b in butir) or 'tidak ada'
        situs.lapor(nama, f'{sebutan} di bawah judul harus: {harus}, masing-masing dengan tautannya')


def periksa_pindah(situs, silabus, nama, hal, b):
    nav = next((n for n in hal.semua('nav') if n.atribut.get('aria-label') == 'Pindah pelajaran'), Elemen('nav'))
    tautan = {a.teks(): t for a, t in zip(nav.semua('a'), semua_tujuan(situs, nama, nav))}
    for kata, no in (('Sebelumnya', b.no - 1), ('Berikutnya', b.no + 1)):
        lain = silabus.pelajaran.get(no)
        if lain and lain.tambahan and not b.tambahan:
            lain = None  # cerita utama tamat tanpa menyebut Cerita Tambahan
        if lain:
            if not any(tautan.get(f'{kata}{lain.no}. {n}') == letak(situs, lain) for n in lain.nama):
                situs.lapor(nama, f'{kata} harus menautkan "{lain.no}. {lain.judul}"')
        elif len(tautan) != 2 or Tujuan('index.html') not in tautan.values():
            situs.lapor(nama, f'{kata} tidak ada, jadi harus menautkan daftar pelajaran')


def periksa_rujukan_basi(situs, silabus):
    """Rujukan ke baris di daftar diarahkan ke halamannya begitu halaman itu ada."""
    for nama in situs.halaman:
        for tuju in semua_tujuan(situs, nama):
            b = silabus.yang_dituju(tuju)
            if b and tuju.berkas == 'index.html' and b.berkas in situs.berkas:
                situs.lapor(nama, f'rujukan ke index.html#{b.baris} sudah basi, arahkan ke {b.berkas}')


def periksa_cerita_tambahan(situs, silabus):
    """Cerita utama tidak menautkan ke Cerita Tambahan."""
    for nama, _, dari in silabus.halaman(situs):
        if dari.tambahan:
            continue
        for tuju in semua_tujuan(situs, nama):
            b = silabus.yang_dituju(tuju)
            if b and b.tambahan:
                situs.lapor(nama, f'cerita utama menautkan ke Cerita Tambahan: {b.no}. {b.judul}')


DASAR = ['Tujuan', 'Konsep', 'Coba sendiri', 'Kuis', 'Sumber dan lanjutan']
KASUS = ['Kasus', 'Pilihan yang tersedia', 'Coba yang termurah dulu', 'Konsep', 'Kuis', 'Sumber dan lanjutan']


def judul_bagian(bagian):
    """Judul section tanpa penjelasan sesudah titik dua: "Konsep: cache" menjadi "Konsep"."""
    return (bagian.pertama('h2') or Elemen('h2')).teks().split(':')[0]


def periksa_bagian(situs, silabus):
    """Bagian wajib ada, berurutan, berisi, dan bisa dibuka dari daftar isi."""
    for nama, hal, b in silabus.halaman(situs):
        lapor = partial(situs.lapor, nama)
        bagian = list(hal.semua('section'))
        judul = [judul_bagian(s) for s in bagian]
        if b.macam == 'lembar':
            wajib, terlarang = [], ['Kasus', 'Kuis']
            if not bagian:
                lapor('lembar tidak punya bagian')
        elif b.jenis == 'dasar':
            wajib, terlarang = DASAR, ['Kasus', 'Pilihan yang tersedia', 'Coba yang termurah dulu']
        else:
            wajib, terlarang = KASUS, []
        hilang = [w for w in wajib if w not in judul]
        for w in hilang:
            lapor(f'bagian "{w}" tidak ada')
        if not hilang and [j for j in judul if j in wajib] != wajib:
            lapor(f'urutan bagian harus: {", ".join(wajib)}')
        for t in terlarang:
            if t in judul:
                lapor(f'{"Pelajaran Dasar" if b.jenis == "dasar" else "lembar"} tidak punya bagian "{t}"')
        for s, j in zip(bagian, judul):
            if not j:
                lapor(f'bagian "{s.atribut.get("id", "tanpa id")}" tidak punya h2')
            elif j != 'Kuis' and s.teks() == s.pertama('h2').teks():
                lapor(f'bagian "{j}" kosong')
            for e in [s, *s.semua('h3')]:
                if not e.atribut.get('id'):
                    lapor(f'"{j if e is s else e.teks()}" butuh id agar bisa dibuka dari daftar isi')


def periksa_kuis(situs, silabus):
    """Soal terbaca, bisa dijawab, dan tiap Prasyarat punya soal ulangan."""
    for nama, hal, b in silabus.halaman(situs):
        if b.macam != 'pelajaran':
            continue
        lapor = partial(situs.lapor, nama)
        kuis = hal.id('kuis') or Elemen('section')
        data = next((s for s in kuis.semua('script') if s.atribut.get('type') == 'application/json'), None)
        try:
            soal = json.loads(data.mentah()) if data else []
        except ValueError as e:
            lapor(f'kuis bukan JSON yang benar: {e}')
            continue
        if not soal:
            lapor('kuis tidak punya soal; tulis JSON di dalam <section id="kuis">')
            continue
        for i, s in enumerate(soal, 1):
            if not soal_benar(s):
                lapor(f'soal {i} harus [pertanyaan, [pilihan, ...], indeks jawaban benar, penjelasan]')
        for n in b.rujukan:
            awalan = f'Ulangan pelajaran {n}:'
            if not any(soal_benar(s) and s[0].startswith(awalan) for s in soal):
                lapor(f'belum ada soal "{awalan} ..." untuk Prasyarat {n}')


def soal_benar(s):
    def berisi(t):
        return isinstance(t, str) and bool(t.strip())
    return (isinstance(s, list) and len(s) == 4 and berisi(s[0]) and berisi(s[3])
            and berisi(re.sub(r'^Ulangan pelajaran \d+:', '', s[0]))
            and isinstance(s[1], list) and len(s[1]) >= 2 and all(map(berisi, s[1]))
            and type(s[2]) is int and 0 <= s[2] < len(s[1]))


EMAIL = re.compile(r'[\w.+-]+@(?:[\w-]+\.)+[A-Za-z]{2,}(?![\w-])')
EMAIL_FIKTIF = re.compile(r'.+@(?:[\w-]+\.)*example\.com|git@(?:github\.com|gitlab\.com|bitbucket\.org)', re.I)  # git@ di sini alamat SSH
# Nomor bisa ditulis dengan tanda hubung (-) atau tanda pisah (–).
NOMOR = re.compile(r'(?<![\w.,–-])(?:\+62[\s–-]?\d|62[\s–-]?8|0[\s–-]?8)(?:[\s.–-]?\d){7,11}(?!\d)'
                   r'|\(0\d{2,3}\)\s?\d(?:[\s–-]?\d){5,8}'
                   r'|(?<![\d–-])0000[–-]\d[\d–-]*')
NOMOR_FIKTIF = re.compile(r'0000-0000-\d{4}')


def periksa_kontak(situs, silabus):
    """Email dan nomor HP di semua berkas teks, termasuk unduhan, jelas fiktif."""
    for nama in sorted(situs.berkas):
        try:
            isi = unescape(situs.ambil(nama).decode('utf-8'))
        except UnicodeDecodeError:
            continue  # gambar atau berkas biner lain
        for pola, fiktif, sebutan in ((EMAIL, EMAIL_FIKTIF, 'email harus memakai example.com'),
                                      (NOMOR, NOMOR_FIKTIF, 'nomor HP harus berpola 0000-0000-0001')):
            for cocok in pola.finditer(isi):
                if not fiktif.fullmatch(cocok[0]):
                    situs.lapor(nama, f'{sebutan}: {cocok[0]}')


def periksa_kerangka(situs, silabus):
    """Tampilan dan perilaku datang dari satu stylesheet dan satu skrip, tanpa aset pihak lain."""
    for nama, hal in situs.halaman.items():
        lapor = partial(situs.lapor, nama)
        dimuat = {situs.tujuan(nama, e.atribut.get('href') or e.atribut.get('src') or '')
                  for e in hal.semua('link', 'script')}
        for aset in ('aset/situs.css', 'aset/situs.js'):
            if Tujuan(aset) not in dimuat:
                lapor(f'{aset} tidak dimuat')
        for e in hal.semua():
            if e.tag == 'style' or e.tag == 'script' and 'src' not in e.atribut and e.atribut.get('type') != 'application/json':
                lapor(f'<{e.tag}> tidak boleh ditulis di halaman; pindahkan ke folder aset')
            for alamat in alamat_di(e, 'src', 'srcset', 'poster', 'data', *(['href'] if e.tag == 'link' else [])):
                if re.match(r'(https?:)?//', alamat):
                    lapor(f'aset dari pihak lain: {alamat}')
        ids = [e.atribut['id'] for e in hal.semua() if e.atribut.get('id')]
        for i in sorted({i for i in ids if ids.count(i) > 1}):
            lapor(f'id kembar: {i}')
        if nama in silabus.menurut_berkas:
            if Tujuan('index.html') not in semua_tujuan(situs, nama):
                lapor('tidak ada tautan ke daftar pelajaran')
            for i in ('tema', 'daftar', 'isi', 'toc'):
                if i not in ids:
                    lapor(f'elemen id="{i}" untuk skrip bersama tidak ada')
    for nama in sorted(situs.berkas):
        if nama.endswith('.css'):
            for alamat in alamat_css(situs.ambil(nama).decode('utf-8')):
                if re.match(r'(https?:)?//', alamat):
                    situs.lapor(nama, f'aset dari pihak lain: {alamat}')


ATURAN = [periksa_tautan, periksa_daftar, periksa_silabus, periksa_rujukan_basi, periksa_cerita_tambahan,
          periksa_bagian, periksa_kuis, periksa_kontak, periksa_kerangka]


def main():
    p = argparse.ArgumentParser(description='Memeriksa folder situs yang siap terbit.')
    p.add_argument('situs', nargs='?', type=Path, default=AKAR / 'docs')
    p.add_argument('--silabus', type=Path, default=AKAR / 'alat/silabus.json')
    a = p.parse_args()
    silabus = Silabus(a.silabus)
    situs = Situs(a.situs.resolve())
    try:
        for aturan in ATURAN:
            aturan(situs, silabus)
    finally:
        situs.server.shutdown()
    for nama, pesan in situs.salah:
        print(f'{nama}: {pesan}')
    if situs.salah:
        print(f'\n{len(situs.salah)} kesalahan.')
        return 1
    print(f'Lulus: {len(situs.halaman)} halaman diperiksa.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
