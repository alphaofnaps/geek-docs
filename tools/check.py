#!/usr/bin/env python3
"""Memeriksa folder situs yang siap terbit, lewat server HTTP lokal.

    python3 tools/check.py

Tanpa library tambahan. Keluar dengan kode 1 jika ada kesalahan.
"""
import argparse
import json
import re
import sqlite3
import struct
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

from pack import archive_files, folder_files, is_published, open_archive

ROOT = Path(__file__).resolve().parent.parent
SUBFOLDER = '/materi/'  # GitHub Pages menaruh situs di subfolder, jadi server uji juga
MANIFEST = 'manifest.webmanifest'
VOID_TAGS = set('area base br col embed hr img input link meta source track wbr'.split())


# --- Membaca HTML ---------------------------------------------------------

class Element:
    def __init__(self, tag, attributes=()):
        self.tag, self.attributes, self.children = tag, dict(attributes), []

    def find_all(self, *tag):
        """Semua turunan, atau hanya yang tag-nya disebut, menurut urutan di halaman."""
        for child in self.children:
            if isinstance(child, Element):
                if not tag or child.tag in tag:
                    yield child
                yield from child.find_all(*tag)

    def find(self, *tag):
        return next(self.find_all(*tag), None)

    def id(self, value):
        return next((e for e in self.find_all() if e.attributes.get('id') == value), None)

    def raw_text(self):
        return ''.join(a if isinstance(a, str) else a.raw_text() for a in self.children)

    def text(self):
        """Teks yang terlihat Murid, dengan spasi dirapikan."""
        def collect(e):
            for child in e.children:
                if isinstance(child, str):
                    yield child
                elif child.tag not in ('script', 'style'):
                    yield from collect(child)
        return ' '.join(''.join(collect(self)).split())


class PageParser(HTMLParser):
    def __init__(self, source_html):
        super().__init__()
        self.root = Element('')
        self.stack, self.errors = [self.root], []
        self.feed(source_html)
        self.close()
        for e in self.stack[1:]:
            self.errors.append(f'tag <{e.tag}> tidak ditutup')

    def handle_starttag(self, tag, attributes):
        e = Element(tag, attributes)
        self.stack[-1].children.append(e)
        if tag not in VOID_TAGS:
            self.stack.append(e)

    def handle_startendtag(self, tag, attributes):
        self.stack[-1].children.append(Element(tag, attributes))

    def handle_endtag(self, tag):
        if tag not in [e.tag for e in self.stack[1:]]:
            self.errors.append(f'baris {self.getpos()[0]}: </{tag}> tanpa pembuka')
            return
        while True:
            e = self.stack.pop()
            if e.tag == tag:
                return
            self.errors.append(f'baris {self.getpos()[0]}: <{e.tag}> tidak ditutup sebelum </{tag}>')

    def handle_data(self, data):
        self.stack[-1].children.append(data)


# --- Situs lewat HTTP -----------------------------------------------------

class Target(NamedTuple):
    """Tempat yang dituju sebuah tautan internal."""
    file: str
    anchor: str = ''


class SiteHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if not path.startswith(SUBFOLDER):
            return str(Path(self.directory) / 'di luar situs')
        return super().translate_path('/' + path[len(SUBFOLDER):])

    def log_message(self, *_):
        pass


class Site:
    def __init__(self, folder):
        self.folder = folder
        self.files = {path.relative_to(folder).as_posix() for path in folder.rglob('*') if is_published(path)}
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SiteHandler, directory=str(folder)))
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}{SUBFOLDER}'
        self.pages = {}
        self.errors = []
        for name in sorted(self.files):
            if name.endswith('.html'):
                parser = PageParser(self.fetch(name).decode('utf-8'))
                self.pages[name] = parser.root
                for message in parser.errors:
                    self.report(name, message)

    def fetch(self, name):
        with urllib.request.urlopen(self.url + urllib.parse.quote(name)) as response:
            return response.read()

    def report(self, name, message):
        self.errors.append((name, message))

    def resolve_link(self, source, href):
        """Tujuan sebuah tautan internal yang wajar, selain itu None."""
        if urllib.parse.urlsplit(href).scheme or href.startswith('/'):
            return None
        full_url, anchor = urllib.parse.urldefrag(urllib.parse.urljoin(self.url + source, href))
        if not full_url.startswith(self.url):
            return None
        name = urllib.parse.unquote(urllib.parse.urlsplit(full_url).path)[len(SUBFOLDER):]
        if not name or name.endswith('/'):
            name += 'index.html'
        return Target(name, urllib.parse.unquote(anchor))


# --- Silabus --------------------------------------------------------------

UNWRITTEN = 'belum ditulis'


class SyllabusItem:
    """Satu pelajaran atau satu Lembar Ringkasan di silabus."""
    def __init__(self, data, group, page_type, folder):
        self.no, self.title = data.get('no'), data['judul']
        self.path = data['berkas']  # di dalam folder kursus
        self.file = f'{folder}/{self.path}'
        self.data_file = f'{folder}/data/{Path(self.path).stem}.sqlite'
        self.group, self.kind, self.page_type = group['judul'], group['jenis'], page_type
        self.is_extra = self.kind == 'tambahan'
        self.row = ('p' if page_type == 'pelajaran' else 'l') + str(self.no)
        self.description = data.get('kasus') or data.get('dipakai') or ''
        self.role = data.get('peran')
        self.data = data.get('data')  # jumlah baris dan total yang dijanjikan file data
        self.references = data['prasyarat'] if page_type == 'pelajaran' else data['asal']
        # "(mengulang alur)" adalah catatan di daftar, jadi boleh dilepas di tempat lain.
        self.titles = {self.title, self.title.replace(' (mengulang alur)', '')}


class Course:
    """Satu kursus di silabus, dengan folder dan daftar pelajarannya sendiri."""
    def __init__(self, data):
        self.folder, self.title, self.summary, self.audience = data['folder'], data['judul'], data['isi'], data['untuk']
        self.home = f'{self.folder}/index.html'
        self.groups = [(group['judul'], [SyllabusItem(d, group, page_type, self.folder) for d in group[page_type]])
                       for key, page_type in (('kelompok', 'pelajaran'), ('lembar', 'lembar')) for group in data[key]]
        self.items = [item for _, items in self.groups for item in items]
        self.lessons = {item.no: item for item in self.items if item.page_type == 'pelajaran'}
        # Pelajaran tanpa nomor, yang tidak tampil di daftar dan hanya ditemukan lewat alamat atau pencarian.
        group = data.get('tak_terdaftar', {'pelajaran': []})
        self.unlisted = [SyllabusItem(d, group, 'pelajaran', self.folder) for d in group['pelajaran']]
        self.by_file = {item.file: item for item in self.items + self.unlisted}
        self.by_row = {item.row: item for item in self.items}

    def find_target(self, target):
        """Butir yang dituju sebuah tautan, lewat halamannya atau barisnya di daftar."""
        if target and target.file == self.home:
            return self.by_row.get(target.anchor)
        return target and self.by_file.get(target.file)

    def pages(self, site):
        """(nama berkas, isi halaman, butir) untuk setiap halaman yang ada di silabus."""
        for name, page in site.pages.items():
            if name in self.by_file:
                yield name, page, self.by_file[name]


class Syllabus:
    def __init__(self, path):
        self.courses = [Course(data) for data in json.loads(path.read_text(encoding='utf-8'))['kursus']]


# --- Aturan ---------------------------------------------------------------

def urls_in(e, *attributes):
    """Alamat di atribut yang disebut. Hanya srcset yang bisa memuat lebih dari satu."""
    for a in attributes:
        value = e.attributes.get(a)
        if value is None:
            continue
        if a == 'srcset':
            # Koma di dalam alamat, misalnya data:image/png;base64,..., bukan pemisah.
            yield from re.findall(r'[\s,]*(\S*[^\s,])(?:,|\s[^,]*|$)', value)
        else:
            yield value


def css_urls(css):
    """Alamat di url(...) dan @import, selain yang ada di komentar."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    pattern = r'(?:url\(|@import(?=\s*["\']))\s*(?:"([^"]*)"|\'([^\']*)\'|([^"\')\s]+))'
    return [''.join(url) for url in re.findall(pattern, css)]


def check_links(site, syllabus):
    """Semua tautan internal dan anchor mengarah ke tempat yang ada."""
    for name, page in site.pages.items():
        for e in page.find_all():
            for href in urls_in(e, 'href', 'src', 'srcset', 'poster'):
                if href.strip() in ('', '#'):
                    site.report(name, f'tautan kosong pada <{e.tag}> "{e.text()}"')
                else:
                    check_url(site, name, href)
    for name, url in stylesheet_urls(site):
        if not url.startswith(('#', '//')):  # "//" dilaporkan sebagai aset dari pihak lain
            check_url(site, name, url)


def stylesheet_urls(site):
    """(nama berkas CSS, alamat yang dimuatnya)."""
    for name in sorted(site.files):
        if name.endswith('.css'):
            for url in css_urls(site.fetch(name).decode('utf-8')):
                yield name, url


LOCAL_ADDRESS = re.compile(r'\s*(?:[a-z]+://|//)?(?:localhost|127(?:\.\d+){3})(?![\w.-])', re.I)


def check_url(site, name, href):
    if LOCAL_ADDRESS.match(href):
        site.report(name, f'tautan ke alamat yang hanya ada di komputer sendiri: {href}')
    elif href.startswith('/'):
        site.report(name, f'tautan tidak relatif: {href}')
    elif urllib.parse.urlsplit(href).scheme:
        return
    else:
        target = site.resolve_link(name, href)
        if not target:
            site.report(name, f'tautan keluar dari folder situs: {href}')
        elif target.file not in site.files:
            site.report(name, f'tautan ke berkas yang tidak ada: {href}')
        elif target.anchor and target.file in site.pages and not site.pages[target.file].id(target.anchor):
            site.report(name, f'anchor tidak ada: {href}')


def check_course_list(site, syllabus):
    """Halaman depan menampilkan semua kursus menurut urutan silabus, dengan jumlah pelajaran yang benar."""
    report = partial(site.report, 'index.html')
    if 'index.html' not in site.pages:
        return report('daftar kursus tidak ada')
    courses = next((ul for ul in site.pages['index.html'].find_all('ul') if ul.attributes.get('class') == 'courses'), Element('ul'))
    rows = list(courses.find_all('li'))
    if [li.attributes.get('id') for li in rows] != [course.folder for course in syllabus.courses]:
        return report(f'id dan urutan kursus harus: {", ".join(course.folder for course in syllabus.courses)}')
    for li, course in zip(rows, syllabus.courses):
        links = list(zip([a.text() for a in li.find_all('a')], link_targets(site, 'index.html', li)))
        if links != [(course.title, Target(course.home))]:
            report(f'{course.folder}: harus menautkan "{course.title}" ke {course.home}')
        expected = [course.summary, f'Untuk {course.audience} · {len(course.lessons)} pelajaran']
        if [p.text() for p in li.find_all('p')] != expected:
            report(f'{course.folder}: keterangan harus "{expected[0]}" lalu "{expected[1]}"')


def check_page_names(site, syllabus):
    """Setiap halaman dikenal: daftar kursus, halaman sebuah kursus, isi Praktik, atau pengarah di alamat lama."""
    known = {'index.html'}.union(*({course.home, *course.by_file} for course in syllabus.courses))
    for name in site.pages:
        if name not in known and not is_moved(name) and not re.match('[^/]+/practice/', name):
            site.report(name, 'nama berkas tidak ada di silabus')


FIRST_COURSE = 'sudut-dapur'  # pemilik semua alamat lama, sebelum ada beberapa kursus


def is_moved(name):
    """Halaman di alamat lama, yang isinya hanya mengarahkan ke alamat baru."""
    return name.startswith(('lessons/', 'sheets/'))


def check_moved_pages(site, syllabus):
    """Alamat lama mengarah ke halaman yang sama di folder kursusnya, dengan atau tanpa JavaScript."""
    for name, page in site.pages.items():
        if not is_moved(name):
            continue
        new, address = Target(f'{FIRST_COURSE}/{name}'), f'../{FIRST_COURSE}/{name}'
        canonical = [e.attributes.get('href') for e in page.find_all('link') if e.attributes.get('rel') == 'canonical']
        refresh = [e.attributes.get('content') for e in page.find_all('meta') if e.attributes.get('http-equiv') == 'refresh']
        if new.file not in site.files or canonical != [address] or refresh != [f'0; url={address}'] or link_targets(site, name) != [new]:
            site.report(name, f'harus mengarahkan ke {new.file} lewat canonical, refresh, dan tautan')
        if [site.resolve_link(name, e.attributes.get('src', '')) for e in page.find_all('script')] != [Target('assets/moved.js')]:
            site.report(name, 'harus memuat assets/moved.js saja')


def check_lesson_list(site, course):
    """Isi dan urutan daftar pelajaran sesuai silabus, dan tanda "belum ditulis" sesuai kenyataan."""
    name = course.home
    if name not in site.pages:
        return site.report(name, 'daftar pelajaran tidak ada')
    if (site.pages[name].find('h1') or Element('h1')).text() != course.title:
        site.report(name, f'h1 harus "{course.title}"')
    if Target('index.html') not in link_targets(site, name):
        site.report(name, 'tidak ada tautan ke daftar kursus')
    shown, title = {}, ''
    for e in site.pages[name].find_all('h2', 'ol'):
        if e.tag == 'h2':
            title = e.text()
        else:
            rows = [li for li in e.find_all('li') if li.attributes.get('id')]
            shown[title] = (int(e.attributes.get('start', 1)), rows)
    expected = [k for k, _ in course.groups]
    if list(shown) != expected:
        site.report(name, f'kelompok atau urutannya berbeda dari silabus: {", ".join(shown)}')
    for title, items in course.groups:
        first_number, rows = shown.get(title, (0, []))
        if [li.attributes['id'] for li in rows] != [item.row for item in items]:
            site.report(name, f'{title}: urutan atau jumlah baris berbeda dari silabus')
            continue
        if first_number != items[0].no:
            site.report(name, f'{title}: nomor yang tampil mulai dari {first_number}, seharusnya {items[0].no}')
        for li, item in zip(rows, items):
            check_row(site, course, li, item)


def check_row(site, course, li, item):
    report = partial(site.report, course.home)
    description = ' '.join(d.text() for d in li.find_all('div'))
    title = li.text()[:len(li.text()) - len(description)].strip()
    marked = title.endswith(UNWRITTEN)
    title = title[:-len(UNWRITTEN)].strip() if marked else title
    if title != item.title:
        report(f'{item.row}: judul "{title}", di silabus "{item.title}"')
    if description != item.description:
        report(f'{item.row}: keterangan "{description}", di silabus "{item.description}"')
    if item.file in site.files:
        if marked:
            report(f'{item.row}: "{UNWRITTEN}" padahal {item.path} sudah ada')
        elif [site.resolve_link(course.home, a.attributes.get('href', '')) for a in li.find_all('a')] != [Target(item.file)]:
            report(f'{item.row}: harus menautkan {item.path}')
    elif not marked:
        report(f'{item.row}: tanda "{UNWRITTEN}" hilang padahal {item.path} tidak ada')


def check_syllabus(site, course):
    """Nomor, judul, Prasyarat, dan tautan sebelumnya/berikutnya sesuai silabus."""
    for name, page, item in course.pages(site):
        report = partial(site.report, name)
        header = page.find('header') or Element('header')
        h1 = (page.find('h1') or Element('h1')).text()
        page_title = (page.find('title') or Element('title')).text()
        sources = [course.lessons[n] for n in item.references]
        if item.page_type == 'pelajaran':
            if not any(h1 == n or h1.startswith(n + ':') for n in item.titles):
                report(f'h1 "{h1}" harus "{item.title}", boleh diikuti titik dua dan penjelasan')
            expected_title = f'{item.no}. {h1}' if item.no else item.title + h1[len(item.title):]
            if page_title != expected_title:
                report(f'title "{page_title}" harus "{expected_title}"')
            label = item.group + (f' · Pelajaran {item.no}' if item.no else '') + (f' · Peran Utama: {item.role}' if item.role else '')
            if label not in [e.text() for e in header.find_all()]:
                report(f'di atas judul harus tertulis "{label}"')
            check_references(site, course, name, header, sources, 'Prasyarat')
            if item.no:
                check_pager(site, course, name, page, item)
        else:
            if h1 != item.title:
                report(f'h1 "{h1}" harus "{item.title}"')
            if page_title != f'{item.title} · Lembar Ringkasan':
                report(f'title "{page_title}" harus "{item.title} · Lembar Ringkasan"')
            check_references(site, course, name, header, sources, 'pelajaran asal')
            for lesson in sources:
                if lesson.file in site.pages and Target(name) not in link_targets(site, lesson.file):
                    site.report(lesson.file, f'belum menautkan {item.path}, lembar yang merangkumnya')


def check_unlisted_lessons(site, course):
    """Pelajaran tak terdaftar tidak tampil di daftar, tetapi dikenali pencarian, simpanan offline, dan tautan "Lanjutkan"."""
    unlisted = {item.file: item for item in course.unlisted}
    for name, page, item in course.pages(site):
        marked = 'unlisted' in (page.find('body') or Element('body')).attributes.get('class', '').split()
        if marked != (name in unlisted):
            site.report(name, f'<body class="unlisted"> {"hanya untuk" if marked else "wajib di"} pelajaran yang tidak tampil di daftar')
    if course.home not in site.pages:
        return
    announced = {site.resolve_link(course.home, e.attributes.get('href', '')): e.attributes.get('title')
                 for e in site.pages[course.home].find_all('link') if e.attributes.get('rel') == 'help'}
    for item in course.unlisted:
        if item.file in site.files and announced.get(Target(item.file)) != item.title:
            site.report(course.home, f'di <head> harus ada <link rel="help" href="{item.path}" title="{item.title}">')
        if item.file in {target.file for target in link_targets(site, course.home) if target}:
            site.report(course.home, f'{item.file} tidak boleh tampil di daftar')


def link_targets(site, name, element=None):
    return [site.resolve_link(name, a.attributes.get('href', '')) for a in (element or site.pages[name]).find_all('a')]


def location_of(site, course, item):
    """Tujuan yang benar untuk menautkan sebuah butir: halamannya, atau barisnya jika belum ditulis."""
    return Target(item.file) if item.file in site.files else Target(course.home, item.row)


def check_references(site, course, name, header, items, label):
    found = list(zip(link_targets(site, name, header), [a.text() for a in header.find_all('a')]))
    matches = len(found) == len(items) and all(
        target == location_of(site, course, item) and text in {f'{item.no}. {n}' for n in item.titles} for (target, text), item in zip(found, items))
    if not matches:
        expected = ', '.join(f'{item.no}. {item.title}' for item in items) or 'tidak ada'
        site.report(name, f'{label} di bawah judul harus: {expected}, masing-masing dengan tautannya')


def check_pager(site, course, name, page, item):
    nav = next((n for n in page.find_all('nav') if n.attributes.get('aria-label') == 'Pindah pelajaran'), Element('nav'))
    links = {a.text(): t for a, t in zip(nav.find_all('a'), link_targets(site, name, nav))}
    for direction, no in (('Sebelumnya', item.no - 1), ('Berikutnya', item.no + 1)):
        neighbour = course.lessons.get(no)
        if neighbour and neighbour.is_extra and not item.is_extra:
            neighbour = None  # cerita utama tamat tanpa menyebut Cerita Tambahan
        if neighbour:
            if not any(links.get(f'{direction}{neighbour.no}. {n}') == location_of(site, course, neighbour) for n in neighbour.titles):
                site.report(name, f'{direction} harus menautkan "{neighbour.no}. {neighbour.title}"')
        elif len(links) != 2 or Target(course.home) not in links.values():
            site.report(name, f'{direction} tidak ada, jadi harus menautkan daftar pelajaran')


def check_stale_references(site, course):
    """Rujukan ke baris di daftar diarahkan ke halamannya begitu halaman itu ada."""
    for name in site.pages:
        for target in link_targets(site, name):
            item = course.find_target(target)
            if item and target.file == course.home and item.file in site.files:
                site.report(name, f'rujukan ke index.html#{item.row} sudah basi, arahkan ke {item.path}')


def check_extra_stories(site, course):
    """Cerita utama tidak menautkan ke Cerita Tambahan."""
    for name, _, source in course.pages(site):
        if source.is_extra:
            continue
        for target in link_targets(site, name):
            item = course.find_target(target)
            if item and item.is_extra:
                site.report(name, f'cerita utama menautkan ke Cerita Tambahan: {item.no}. {item.title}')


FOUNDATION_SECTIONS = ['Tujuan', 'Konsep', 'Coba sendiri', 'Kuis', 'Sumber dan lanjutan']
CASE_SECTIONS = ['Kasus', 'Pilihan yang tersedia', 'Coba yang termurah dulu', 'Konsep', 'Kuis', 'Sumber dan lanjutan']


def section_title(section):
    """Judul section tanpa penjelasan sesudah titik dua: "Konsep: cache" menjadi "Konsep"."""
    return (section.find('h2') or Element('h2')).text().split(':')[0]


def check_sections(site, course):
    """Bagian wajib ada, berurutan, berisi, dan bisa dibuka dari daftar isi."""
    for name, page, item in course.pages(site):
        report = partial(site.report, name)
        sections = list(page.find_all('section'))
        titles = [section_title(section) for section in sections]
        if item.page_type == 'lembar':
            required, forbidden = [], ['Kasus', 'Kuis']
            if not sections:
                report('lembar tidak punya bagian')
        elif item.kind == 'dasar':
            required, forbidden = FOUNDATION_SECTIONS, ['Kasus', 'Pilihan yang tersedia', 'Coba yang termurah dulu']
        else:
            required, forbidden = CASE_SECTIONS, []
        missing = [title for title in required if title not in titles]
        for title in missing:
            report(f'bagian "{title}" tidak ada')
        if not missing and [title for title in titles if title in required] != required:
            report(f'urutan bagian harus: {", ".join(required)}')
        for title in forbidden:
            if title in titles:
                report(f'{"Pelajaran Dasar" if item.kind == "dasar" else "lembar"} tidak punya bagian "{title}"')
        for section, title in zip(sections, titles):
            if not title:
                report(f'bagian "{section.attributes.get("id", "tanpa id")}" tidak punya h2')
            elif title != 'Kuis' and section.text() == section.find('h2').text():
                report(f'bagian "{title}" kosong')
            for e in [section, *section.find_all('h3')]:
                if not e.attributes.get('id'):
                    report(f'"{title if e is section else e.text()}" butuh id agar bisa dibuka dari daftar isi')


def check_quiz(site, course):
    """Soal terbaca, bisa dijawab, dan tiap Prasyarat punya soal ulangan."""
    for name, page, item in course.pages(site):
        if item.page_type != 'pelajaran':
            continue
        report = partial(site.report, name)
        quiz = page.id('kuis') or Element('section')
        data = next((s for s in quiz.find_all('script') if s.attributes.get('type') == 'application/json'), None)
        try:
            questions = json.loads(data.raw_text()) if data else []
        except ValueError as e:
            report(f'kuis bukan JSON yang benar: {e}')
            continue
        if not questions:
            report('kuis tidak punya soal; tulis JSON di dalam <section id="kuis">')
            continue
        for number, question in enumerate(questions, 1):
            if not is_valid_question(question):
                report(f'soal {number} harus [pertanyaan, [pilihan, ...], indeks jawaban benar, penjelasan]')
        for n in item.references:
            prefix = f'Ulangan pelajaran {n}:'
            if not any(is_valid_question(question) and question[0].startswith(prefix) for question in questions):
                report(f'belum ada soal "{prefix} ..." untuk Prasyarat {n}')


def is_valid_question(question):
    """[pertanyaan, [pilihan, ...], indeks jawaban benar, penjelasan]"""
    def has_text(value):
        return isinstance(value, str) and bool(value.strip())
    if not (isinstance(question, list) and len(question) == 4):
        return False
    text, options, answer, explanation = question
    return (has_text(text) and has_text(re.sub(r'^Ulangan pelajaran \d+:', '', text)) and has_text(explanation)
            and isinstance(options, list) and len(options) >= 2 and all(map(has_text, options))
            and type(answer) is int and 0 <= answer < len(options))


def data_problems(path, promise):
    """Yang berbeda antara sebuah file data SQLite dan isi yang dijanjikan silabus."""
    connection = sqlite3.connect(f'{path.resolve().as_uri()}?mode=ro&immutable=1', uri=True)
    try:
        status, = connection.execute('PRAGMA integrity_check(1)').fetchone()
        if status != 'ok':
            return [f'tidak bisa dibuka dengan utuh: {status}']
        tables = [name for name, in connection.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view') ORDER BY name")]
        if tables != sorted(promise['baris']):
            return [f'berisi tabel {", ".join(tables) or "tidak ada"}; seharusnya {", ".join(sorted(promise["baris"]))}']
        problems = []
        for table, expected in promise['baris'].items():
            count, = connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()
            if count != expected:
                problems.append(f'tabel {table} berisi {count} baris, seharusnya {expected}')
        for query, expected in promise['total'].items():
            total, = connection.execute(query).fetchone()
            if total != expected:
                problems.append(f'{query} menghasilkan {total}, seharusnya {expected}')
        return problems
    except sqlite3.DatabaseError as error:
        return [f'tidak bisa dibuka sebagai database SQLite: {error}']
    finally:
        connection.close()


def check_data(site, course):
    """File data yang terbit bisa dibuka, dan jumlah baris serta totalnya sesuai cerita di silabus."""
    promised = {item.data_file: item for item in course.lessons.values() if item.data}
    for name, item in promised.items():
        if name in site.files:
            for problem in data_problems(site.folder / name, item.data):
                site.report(name, problem)
        elif item.file in site.files:
            site.report(name, 'file data belum ada; jalankan just data')
    for name in site.files:
        if name.startswith(f'{course.folder}/data/') and name not in promised:
            site.report(name, 'file data tidak ada di silabus')


EMAIL = re.compile(r'[\w.+-]+@(?:[\w-]+\.)+[A-Za-z]{2,}(?![\w-])')
FICTIONAL_EMAIL = re.compile(r'.+@(?:[\w-]+\.)*example\.com|git@(?:github\.com|gitlab\.com|bitbucket\.org)', re.I)  # git@ di sini alamat SSH
# Nomor bisa ditulis dengan tanda hubung (-) atau tanda pisah (–).
PHONE = re.compile(r'(?<![\w.,–-])(?:\+62[\s–-]?\d|62[\s–-]?8|0[\s–-]?8)(?:[\s.–-]?\d){7,11}(?!\d)'
                   r'|\(0\d{2,3}\)\s?\d(?:[\s–-]?\d){5,8}'
                   r'|(?<![\d–-])0000[–-]\d[\d–-]*')
FICTIONAL_PHONE = re.compile(r'0000-0000-\d{4}')


def downloaded_files(site):
    """(nama, isi) setiap berkas yang terbit, termasuk yang ada di dalam arsip Praktik."""
    for name in sorted(site.files):
        yield name, site.fetch(name)
    for name in practice_archives(site):
        try:
            members = open_archive(site.fetch(name))
        except ValueError:
            continue  # dilaporkan oleh check_practice
        for member, content in members:
            yield f'{name}/{member.name}', content


def check_contacts(site, syllabus):
    """Email dan nomor HP di semua berkas teks, termasuk unduhan, jelas fiktif."""
    for name, content in downloaded_files(site):
        try:
            text = unescape(content.decode('utf-8'))
        except UnicodeDecodeError:
            continue  # gambar atau berkas biner lain
        for pattern, fictional, label in ((EMAIL, FICTIONAL_EMAIL, 'email harus memakai example.com'),
                                          (PHONE, FICTIONAL_PHONE, 'nomor HP harus berpola 0000-0000-0001')):
            for match in pattern.finditer(text):
                if not fictional.fullmatch(match[0]):
                    site.report(name, f'{label}: {match[0]}')


PRACTICE_NAME = re.compile(r'\d\d-[a-z0-9]+(?:-[a-z0-9]+)*')


def check_practice(site, syllabus):
    """Setiap folder Praktik punya arsip unduhan yang sama isinya dan hanya menulis ke foldernya sendiri."""
    folders = {match[1] for match in (re.match(r'([^/]+/practice/[^/]+)/', name) for name in site.files) if match}
    for folder in sorted(folders):
        if not PRACTICE_NAME.fullmatch(folder.split('/')[-1]):
            site.report(folder, 'nama folder Praktik harus berbentuk NN-nama, huruf kecil tanpa spasi')
        if f'{folder}.tar.gz' not in site.files:
            site.report(f'{folder}.tar.gz', 'arsip unduhan belum ada; jalankan just pack')
    for name in practice_archives(site):
        folder = name[:-len('.tar.gz')]
        folder_name = folder.split('/')[-1]
        try:
            members = open_archive(site.fetch(name))
        except ValueError as e:
            site.report(name, f'arsip tidak bisa dibuka ({e}); jalankan just pack')
            continue
        for member, _ in members:
            path = member.name.split('/')
            if path[0] != folder_name or '..' in path or not (member.isreg() or member.isdir()):
                site.report(name, f'isi arsip tidak aman: {member.name}; hanya berkas biasa di dalam {folder_name}/ yang boleh')
        if folder not in folders:
            site.report(name, f'foldernya tidak ada: {folder}/')
        elif archive_files(members) != folder_files(site.folder / folder):
            site.report(name, 'isi arsip berbeda dari foldernya; jalankan just pack')


def check_download_commands(site, syllabus):
    """Perintah unduh menolak folder yang sudah ada, memakai alamat situs yang sebenarnya, dan arsipnya ada."""
    for name, page in site.pages.items():
        practice = name.split('/')[0] + '/practice'
        for block in page.find_all('pre', 'code'):
            for line in block.raw_text().splitlines():
                archive = re.search(r'/practice/([^/\s]+)\.tar\.gz', line)
                if not archive:
                    continue
                folder = archive[1]
                expected = f'mkdir {folder} && curl -fsSL ALAMAT-SITUS/{practice}/{folder}.tar.gz | tar xz && cd {folder}'
                addresses = [e.text() for e in block.find_all('span') if e.attributes.get('class') == 'site-address']
                if line.strip() != expected or 'ALAMAT-SITUS' not in addresses:
                    site.report(name, f'perintah unduh harus "{expected}", dengan '
                                      '<span class="site-address">ALAMAT-SITUS</span>')
                if f'{practice}/{folder}.tar.gz' not in site.files:
                    site.report(name, f'perintah mengunduh berkas yang tidak ada: {practice}/{folder}.tar.gz')
                if not any('ALAMAT-SITUS' in e.text() for e in page.find_all('noscript')):
                    site.report(name, 'tulis di <noscript> bahwa ALAMAT-SITUS harus diganti dengan alamat situs ini')


def practice_archives(site):
    return sorted(name for name in site.files if re.fullmatch(r'[^/]+/practice/[^/]+\.tar\.gz', name))


def check_shared_assets(site, syllabus):
    """Tampilan dan perilaku datang dari satu stylesheet dan satu skrip."""
    for name, page in site.pages.items():
        if is_moved(name):
            continue  # aturannya sendiri ada di check_moved_pages
        loaded = {site.resolve_link(name, e.attributes.get('href') or e.attributes.get('src') or '')
                  for e in page.find_all('link', 'script')}
        for asset in ('assets/site.css', 'assets/site.js'):
            if Target(asset) not in loaded:
                site.report(name, f'{asset} tidak dimuat')


def check_inline_code(site, syllabus):
    """Gaya dan skrip tidak ditulis di halaman, kecuali JSON kuis."""
    for name, page in site.pages.items():
        for e in page.find_all('style', 'script'):
            is_quiz = e.attributes.get('type') == 'application/json'
            if e.tag == 'style' or 'src' not in e.attributes and not is_quiz:
                site.report(name, f'<{e.tag}> tidak boleh ditulis di halaman; pindahkan ke folder assets')


EXTERNAL_ADDRESS = re.compile(r'(https?:)?//')


def check_external_assets(site, syllabus):
    """Tidak ada font, skrip, gaya, atau gambar dari pihak lain, di halaman maupun di CSS."""
    loaded = [(name, url) for name, page in site.pages.items() for e in page.find_all()
              for url in urls_in(e, 'src', 'srcset', 'poster', 'data', *(['href'] if e.tag == 'link' else []))]
    for name, url in (*loaded, *stylesheet_urls(site)):
        if EXTERNAL_ADDRESS.match(url):
            site.report(name, f'aset dari pihak lain: {url}')


def check_unique_ids(site, syllabus):
    """Id tidak kembar dalam satu halaman."""
    for name, page in site.pages.items():
        ids = page_ids(page)
        for i in sorted({i for i in ids if ids.count(i) > 1}):
            site.report(name, f'id kembar: {i}')


def check_navigation(site, course):
    """Pelajaran dan lembar menautkan daftar pelajaran, dan punya elemen yang dicari skrip bersama."""
    for name, page in site.pages.items():
        if name not in course.by_file:
            continue
        if Target(course.home) not in link_targets(site, name):
            site.report(name, 'tidak ada tautan ke daftar pelajaran')
        ids = page_ids(page)
        for i in ('tema', 'daftar', 'isi', 'toc'):
            if i not in ids:
                site.report(name, f'elemen id="{i}" untuk skrip bersama tidak ada')


def check_app(site, syllabus):
    """Situs bisa dipasang sebagai aplikasi: manifest, ikon, dan service worker lengkap."""
    links = {(e.attributes.get('rel'), site.resolve_link('index.html', e.attributes.get('href') or ''))
             for e in site.pages['index.html'].find_all('link')}
    if ('manifest', Target(MANIFEST)) not in links:
        site.report('index.html', f'{MANIFEST} tidak ditautkan')
    if not any(rel == 'apple-touch-icon' and target and target.file in site.files for rel, target in links):
        site.report('index.html', 'ikon untuk iPhone (apple-touch-icon) tidak ditautkan atau berkasnya tidak ada')
    if 'sw.js' not in site.files:
        site.report('sw.js', 'tidak ada; harus di folder teratas agar menjangkau semua halaman')
    if MANIFEST not in site.files:
        site.report(MANIFEST, 'tidak ada')
        return
    try:
        manifest = json.loads(site.fetch(MANIFEST))
    except ValueError as error:
        site.report(MANIFEST, f'bukan JSON yang benar: {error}')
        return
    for key in ('name', 'short_name'):
        if not manifest.get(key):
            site.report(MANIFEST, f'{key} kosong')
    for url in [manifest.get('start_url', ''), *(s['url'] for s in manifest.get('shortcuts', []))]:
        target = site.resolve_link(MANIFEST, url)
        page = target and site.pages.get(target.file)
        if not page or target.anchor and not page.id(target.anchor):
            site.report(MANIFEST, f'halaman tidak ada, atau alamatnya tidak relatif: "{url}"')
    check_app_icons(site, manifest.get('icons', []))


def check_app_icons(site, icons):
    """Ikon PNG ada, ukurannya sesuai yang ditulis, dan ukuran yang diminta browser tersedia."""
    for icon in icons:
        target = site.resolve_link(MANIFEST, icon['src'])
        if not target or target.file not in site.files:
            site.report(MANIFEST, f'ikon tidak ada: {icon["src"]}')
        elif target.file.endswith('.png'):
            width, height = struct.unpack('>II', site.fetch(target.file)[16:24])
            if icon.get('sizes') != f'{width}x{height}':
                site.report(MANIFEST, f'{icon["src"]} berukuran {width}x{height}, tetapi ditulis {icon.get("sizes")}')
    for size in ('192x192', '512x512'):
        if size not in [icon.get('sizes') for icon in icons]:
            site.report(MANIFEST, f'ikon {size} belum ada')


def page_ids(page):
    return [e.attributes['id'] for e in page.find_all() if e.attributes.get('id')]


SITE_RULES = [check_links, check_course_list, check_page_names, check_moved_pages, check_contacts, check_practice,
              check_download_commands, check_shared_assets, check_inline_code, check_external_assets, check_unique_ids, check_app]
COURSE_RULES = [check_lesson_list, check_syllabus, check_unlisted_lessons, check_stale_references, check_extra_stories,
                check_sections, check_quiz, check_data, check_navigation]


def main():
    parser = argparse.ArgumentParser(description='Memeriksa folder situs yang siap terbit.')
    parser.add_argument('site', metavar='situs', nargs='?', type=Path, default=ROOT / 'docs')
    parser.add_argument('--silabus', dest='syllabus', type=Path, default=ROOT / 'tools/syllabus.json')
    arguments = parser.parse_args()
    syllabus = Syllabus(arguments.syllabus)
    site = Site(arguments.site.resolve())
    try:
        for rule in SITE_RULES:
            rule(site, syllabus)
        for course in syllabus.courses:
            for rule in COURSE_RULES:
                rule(site, course)
    finally:
        site.server.shutdown()
    for name, message in site.errors:
        print(f'{name}: {message}')
    if site.errors:
        print(f'\n{len(site.errors)} kesalahan.')
        return 1
    print(f'Lulus: {len(site.pages)} halaman diperiksa.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
