"""Uji pemeriksa situs lewat perintahnya sendiri, terhadap salinan situs mini yang sengaja dirusak."""
import gzip
import io
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parent.parent


def run_command(*arguments, tool='check.py'):
    result = subprocess.run([sys.executable, str(ROOT / 'tools' / tool), *map(str, arguments)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


class RealSite(unittest.TestCase):
    def test_published_site_passes(self):
        code, output = run_command()
        self.assertEqual(code, 0, output)


class MiniSite(unittest.TestCase):
    DATA_FILE = 'sudut-dapur/data/03-index.sqlite'
    DATA = """CREATE TABLE pesanan (id INTEGER PRIMARY KEY, total INTEGER);
              INSERT INTO pesanan VALUES (1, 45000), (2, 65000), (3, 35000);"""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.site = Path(temporary.name) / 'situs'
        shutil.copytree(TESTS_DIR / 'mini-site', self.site)
        shutil.copytree(ROOT / 'docs/assets', self.site / 'assets')
        for name in ('manifest.webmanifest', 'sw.js'):
            shutil.copy(ROOT / 'docs' / name, self.site / name)
        self.write_data()

    def write_data(self, extra=''):
        path = self.site / self.DATA_FILE
        path.parent.mkdir(exist_ok=True)
        path.unlink(missing_ok=True)
        connection = sqlite3.connect(path)
        connection.executescript(self.DATA + extra)
        connection.close()

    def replace(self, file, old, new):
        path = self.site / file
        content = path.read_text(encoding='utf-8')
        self.assertIn(old, content, 'contoh kesalahan tidak lagi cocok dengan situs mini')
        path.write_text(content.replace(old, new, 1), encoding='utf-8')

    def write(self, file, content):
        path = self.site / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')

    def run_checker(self):
        return run_command(self.site, '--silabus', TESTS_DIR / 'mini-syllabus.json')

    def passes(self):
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)

    def fails(self, file, message):
        """Pemeriksa gagal, dan ada satu baris yang menyebut berkas serta pesannya."""
        code, output = self.run_checker()
        self.assertEqual(code, 1, output)
        self.assertTrue(any(line.startswith(file + ':') and message in line for line in output.splitlines()), output)


class Links(MiniSite):
    def test_partly_written_site_passes(self):
        self.passes()

    def test_link_to_missing_page(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '99-hilang.html')
        self.fails('sudut-dapur/lessons/03-index.html', '99-hilang.html')

    def test_link_to_unwritten_lesson(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '02-git.html')
        self.fails('sudut-dapur/lessons/03-index.html', '02-git.html')

    def test_links_are_case_sensitive(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'href="01-terminal.html"', 'href="01-Terminal.html"')
        self.fails('sudut-dapur/lessons/03-index.html', '01-Terminal.html')

    def test_missing_anchor(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '01-terminal.html#k-hilang')
        self.fails('sudut-dapur/lessons/03-index.html', '#k-hilang')

    def test_empty_link(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '#')
        self.fails('sudut-dapur/lessons/03-index.html', 'tautan kosong')

    def test_non_relative_link(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '/index.html')
        self.fails('sudut-dapur/lessons/03-index.html', 'tidak relatif')

    def test_link_outside_site_folder(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '../../../README.md')
        self.fails('sudut-dapur/lessons/03-index.html', 'keluar dari folder situs')

    def test_missing_download(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '../practice/index.zip')
        self.fails('sudut-dapur/lessons/03-index.html', 'practice/index.zip')

    def test_missing_image_in_srcset_and_poster(self):
        for element in ('<img src="../../assets/site.css" srcset="../../assets/site.css, ../../assets/hilang.png 2x" alt="">',
                       '<video poster="../../assets/hilang.png"></video>'):
            with self.subTest(element):
                self.write('sudut-dapur/lessons/03-index.html', (TESTS_DIR / 'mini-site/sudut-dapur/lessons/03-index.html').read_text(encoding='utf-8')
                           .replace('Penjelasan.', element))
                self.fails('sudut-dapur/lessons/03-index.html', 'berkas yang tidak ada: ../../assets/hilang.png')

    def test_missing_image_in_stylesheet(self):
        self.write('assets/tambahan.css', '/* url(contoh.png) */ p { background: url("site.css"), url(data:image/png;base64,AA==) }')
        self.passes()
        self.write('assets/tambahan.css', 'p { background: url( "gambar/hilang.png" ) }')
        self.fails('assets/tambahan.css', 'berkas yang tidak ada: gambar/hilang.png')

    def test_link_to_authors_computer(self):
        original = (TESTS_DIR / 'mini-site/sudut-dapur/lessons/03-index.html').read_text(encoding='utf-8')
        for url in ('http://localhost:8000/index.html', 'https://LOCALHOST/', 'http://127.0.0.1:8000/assets/site.css', 'localhost:8000'):
            for element in (f'<a href="{url}">x</a>', f'<img src="{url}" alt="">'):
                with self.subTest(element):
                    self.write('sudut-dapur/lessons/03-index.html', original.replace('Penjelasan.', element))
                    self.fails('sudut-dapur/lessons/03-index.html', f'hanya ada di komputer sendiri: {url}')

    def test_localhost_address_in_stylesheet(self):
        self.write('assets/tambahan.css', 'p { background: url(http://localhost:8000/x.png) }')
        self.fails('assets/tambahan.css', 'hanya ada di komputer sendiri: http://localhost:8000/x.png')

    def test_localhost_address_may_be_discussed(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Penjelasan.',
                   'Buka <code>http://localhost:3000</code>. <a href="https://localhost.example.com/">x</a> <pre>curl http://127.0.0.1:3000/</pre>')
        self.replace('sudut-dapur/lessons/03-index.html', 'Benar begitu.', 'Buka http://localhost:3000.')
        self.passes()


class Courses(MiniSite):
    """Daftar kursus di halaman depan, dan alamat lama dari sebelum ada beberapa kursus."""
    def test_course_missing_from_list(self):
        self.replace('index.html', 'id="sudut-dapur"', 'id="lain"')
        self.fails('index.html', 'sudut-dapur')

    def test_course_title_differs_from_syllabus(self):
        self.replace('index.html', '>Sudut Dapur</a>', '>Toko</a>')
        self.fails('index.html', 'Sudut Dapur')

    def test_course_link(self):
        self.replace('index.html', 'href="sudut-dapur/index.html"', 'href="sudut-dapur/lessons/03-index.html"')
        self.fails('index.html', 'sudut-dapur/index.html')

    def test_lesson_count(self):
        self.replace('index.html', '6 pelajaran', '5 pelajaran')
        self.fails('index.html', '6 pelajaran')

    def test_course_heading(self):
        self.replace('sudut-dapur/index.html', '<h1>Sudut Dapur</h1>', '<h1>Toko</h1>')
        self.fails('sudut-dapur/index.html', 'h1')

    def test_course_without_link_to_course_list(self):
        self.replace('sudut-dapur/index.html', '<a href="../index.html">← Daftar kursus</a>', '')
        self.fails('sudut-dapur/index.html', 'daftar kursus')

    def test_lesson_outside_any_course(self):
        self.write('kursus-lain/lessons/01-baru.html', '<p>x</p>')
        self.fails('kursus-lain/lessons/01-baru.html', 'tidak ada di silabus')

    def test_old_address_without_new_page(self):
        self.write('lessons/99-hilang.html', '<p>x</p>')
        self.fails('lessons/99-hilang.html', 'sudut-dapur/lessons/99-hilang.html')

    def test_old_address_leads_to_another_page(self):
        original = (self.site / 'lessons/03-index.html').read_text(encoding='utf-8')
        new = '../sudut-dapur/lessons/03-index.html'
        for old in (f'rel="canonical" href="{new}"', f'url={new}', f'<a href="{new}"'):
            with self.subTest(old):
                self.write('lessons/03-index.html', original.replace(old, old.replace('03-index', '01-terminal')))
                self.fails('lessons/03-index.html', 'harus mengarahkan ke')

    def test_old_address_without_redirect_script(self):
        self.replace('lessons/03-index.html', '<script src="../assets/moved.js"></script>', '')
        self.fails('lessons/03-index.html', 'assets/moved.js')


class LessonList(MiniSite):
    def test_lesson_row_marked_unwritten_but_page_exists(self):
        self.replace('sudut-dapur/index.html', '<a href="lessons/03-index.html">Index</a>',
                   'Index <span class="unwritten">belum ditulis</span>')
        self.fails('sudut-dapur/index.html', '"belum ditulis" padahal lessons/03-index.html sudah ada')

    def test_sheet_row_marked_unwritten_but_page_exists(self):
        self.replace('sudut-dapur/index.html', '<a href="sheets/01-perintah-linux.html">Perintah Linux</a>',
                   'Perintah Linux <span class="unwritten">belum ditulis</span>')
        self.fails('sudut-dapur/index.html', '"belum ditulis" padahal sheets/01-perintah-linux.html sudah ada')

    def test_reference_to_lesson_row_but_page_exists(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'href="01-terminal.html"', 'href="../index.html#p1"')
        self.fails('sudut-dapur/lessons/03-index.html', 'arahkan ke lessons/01-terminal.html')

    def test_reference_to_sheet_row_but_page_exists(self):
        self.replace('sudut-dapur/lessons/01-terminal.html', '../sheets/01-perintah-linux.html', '../index.html#l1')
        self.fails('sudut-dapur/lessons/01-terminal.html', 'arahkan ke sheets/01-perintah-linux.html')

    def test_unwritten_mark_missing(self):
        self.replace('sudut-dapur/index.html', 'Git <span class="unwritten">belum ditulis</span>', 'Git')
        self.fails('sudut-dapur/index.html', 'p2: tanda "belum ditulis" hilang')

    def test_title_differs_from_syllabus(self):
        self.replace('sudut-dapur/index.html', '>Terminal</a>', '>Terminal Linux</a>')
        self.fails('sudut-dapur/index.html', 'p1: judul')

    def test_case_differs_from_syllabus(self):
        self.replace('sudut-dapur/index.html', 'Katalog melambat', 'Katalog cepat')
        self.fails('sudut-dapur/index.html', 'p3: keterangan')

    def test_lesson_missing_from_list(self):
        self.replace('sudut-dapur/index.html', '<li id="p2">Git <span class="unwritten">belum ditulis</span></li>', '')
        self.fails('sudut-dapur/index.html', 'Pelajaran Dasar: urutan')

    def test_all_rows_of_a_group_missing(self):
        for group in ('Babak 1: Toko kecil', 'Lembar Ringkasan'):
            with self.subTest(group):
                content = (TESTS_DIR / 'mini-site/sudut-dapur/index.html').read_text(encoding='utf-8')
                start = content.index('<li id=', content.index(f'<h2>{group}</h2>'))
                self.write('sudut-dapur/index.html', content[:start] + content[content.index('</ol>', start):])
                self.fails('sudut-dapur/index.html', f'{group}: urutan')

    def test_lesson_in_wrong_group(self):
        self.replace('sudut-dapur/index.html', '<h2>Cerita Tambahan</h2>', '<h2>Babak 2: Toko ramai</h2>')
        self.fails('sudut-dapur/index.html', 'kelompok')

    def test_wrong_displayed_number(self):
        self.replace('sudut-dapur/index.html', '<ol start="3">', '<ol start="4">')
        self.fails('sudut-dapur/index.html', 'Babak 1: Toko kecil: nomor')


class SyllabusRules(MiniSite):
    def test_file_name_not_in_syllabus(self):
        self.write('sudut-dapur/lessons/02-belajar-git.html', '<p>x</p>')
        self.fails('sudut-dapur/lessons/02-belajar-git.html', 'tidak ada di silabus')

    def test_number_and_act(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Babak 1: Toko kecil · Pelajaran 3', 'Babak 2: Toko ramai · Pelajaran 3')
        self.fails('sudut-dapur/lessons/03-index.html', 'Babak 1: Toko kecil · Pelajaran 3 · Peran Utama: Developer')

    def test_main_role(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Peran Utama: Developer', 'Peran Utama: DevOps')
        self.fails('sudut-dapur/lessons/03-index.html', 'Peran Utama: Developer')

    def test_page_heading(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<h1>Index:', '<h1>Cache:')
        self.fails('sudut-dapur/lessons/03-index.html', 'h1')

    def test_tab_title(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<title>3. Index', '<title>4. Index')
        self.fails('sudut-dapur/lessons/03-index.html', 'title')

    def test_missing_prerequisite(self):
        self.replace('sudut-dapur/lessons/03-index.html', ', <a href="../index.html#p2">2. Git</a></p>', '</p>')
        self.fails('sudut-dapur/lessons/03-index.html', 'Prasyarat')

    def test_extra_prerequisite(self):
        self.replace('sudut-dapur/lessons/04-postmortem.html', '>3. Index</a></p>',
                   '>3. Index</a>, <a href="01-terminal.html">1. Terminal</a></p>')
        self.fails('sudut-dapur/lessons/04-postmortem.html', 'Prasyarat')

    def test_prerequisite_name_does_not_match_its_link(self):
        self.replace('sudut-dapur/lessons/03-index.html', '>1. Terminal</a>', '>1. Docker</a>')
        self.fails('sudut-dapur/lessons/03-index.html', 'Prasyarat')

    def test_previous_lesson(self):
        self.replace('sudut-dapur/lessons/04-postmortem.html', '<a href="03-index.html"><span>Sebelumnya</span>3. Index</a>',
                   '<a href="01-terminal.html"><span>Sebelumnya</span>1. Terminal</a>')
        self.fails('sudut-dapur/lessons/04-postmortem.html', 'Sebelumnya')

    def test_next_lesson(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<a href="04-postmortem.html"><span>Berikutnya</span>4. Postmortem</a>', '')
        self.fails('sudut-dapur/lessons/03-index.html', 'Berikutnya')

    def test_source_lesson_of_sheet(self):
        self.replace('sudut-dapur/sheets/01-perintah-linux.html', '../lessons/01-terminal.html">1. Terminal',
                   '../lessons/03-index.html">3. Index')
        self.fails('sudut-dapur/sheets/01-perintah-linux.html', 'pelajaran asal')

    def test_source_lesson_does_not_link_to_its_sheet(self):
        self.replace('sudut-dapur/lessons/01-terminal.html', '../sheets/01-perintah-linux.html', 'https://example.com/')
        self.fails('sudut-dapur/lessons/01-terminal.html', 'belum menautkan sheets/01-perintah-linux.html')


class ExtraStories(MiniSite):
    def test_main_story_lesson_links_to_extra_story(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', '05-graphql.html')
        self.fails('sudut-dapur/lessons/03-index.html', 'Cerita Tambahan')

    def test_last_main_story_lesson_links_to_extra_story_row(self):
        self.replace('sudut-dapur/lessons/04-postmortem.html', 'https://developer.mozilla.org/', '../index.html#p6')
        self.fails('sudut-dapur/lessons/04-postmortem.html', 'Cerita Tambahan')

    def test_main_story_sheet_links_to_extra_story_sheet(self):
        self.replace('sudut-dapur/sheets/01-perintah-linux.html', '<td>Lihat pilihan', '<td><a href="../index.html#l2">Batas query</a> Lihat pilihan')
        self.fails('sudut-dapur/sheets/01-perintah-linux.html', 'Cerita Tambahan')


class UnlistedLessons(MiniSite):
    """Halaman yang tidak tampil di daftar, dan hanya ditemukan lewat alamat atau pencarian."""
    def test_page_not_announced_to_search_and_offline_copy(self):
        self.replace('sudut-dapur/index.html', '<link rel="help" href="lessons/skimming.html" title="Skimming">', '')
        self.fails('sudut-dapur/index.html', 'lessons/skimming.html')

    def test_title_shown_in_search_results(self):
        self.replace('sudut-dapur/index.html', 'title="Skimming"', 'title="Membaca"')
        self.fails('sudut-dapur/index.html', 'Skimming')

    def test_page_shown_in_lesson_list(self):
        self.replace('sudut-dapur/index.html', '</main>', '<p><a href="lessons/skimming.html">Skimming</a></p></main>')
        self.fails('sudut-dapur/index.html', 'tidak boleh tampil')

    def test_page_replaces_last_lesson(self):
        self.replace('sudut-dapur/lessons/skimming.html', '<body class="unlisted">', '<body>')
        self.fails('sudut-dapur/lessons/skimming.html', 'unlisted')

    def test_listed_lesson_is_not_remembered(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<body>', '<body class="unlisted">')
        self.fails('sudut-dapur/lessons/03-index.html', 'unlisted')

    def test_page_heading_and_tab_title(self):
        self.replace('sudut-dapur/lessons/skimming.html', '<h1>Skimming', '<h1>Membaca')
        self.fails('sudut-dapur/lessons/skimming.html', 'h1')
        self.fails('sudut-dapur/lessons/skimming.html', 'title')

    def test_required_sections_and_quiz(self):
        self.replace('sudut-dapur/lessons/skimming.html', '<h2>Kasus</h2>', '<h2>Cerita</h2>')
        self.fails('sudut-dapur/lessons/skimming.html', '"Kasus" tidak ada')

    def test_main_story_links_to_unlisted_page(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', 'skimming.html')
        self.fails('sudut-dapur/lessons/03-index.html', 'Cerita Tambahan')

    def test_page_not_written_yet(self):
        (self.site / 'sudut-dapur/lessons/skimming.html').unlink()
        self.replace('sudut-dapur/index.html', '<link rel="help" href="lessons/skimming.html" title="Skimming">', '')
        self.passes()


class Sections(MiniSite):
    def test_required_sections_of_case_lesson(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<section id="pilihan"><h2>Pilihan yang tersedia</h2>',
                   '<section id="lain"><h2>Lain-lain</h2>')
        self.fails('sudut-dapur/lessons/03-index.html', 'bagian "Pilihan yang tersedia"')

    def test_required_sections_of_foundation_lesson(self):
        self.replace('sudut-dapur/lessons/01-terminal.html', '<h2>Coba sendiri</h2>', '<h2>Coba yang termurah dulu</h2>')
        self.fails('sudut-dapur/lessons/01-terminal.html', 'bagian "Coba sendiri"')

    def test_required_sections_of_extra_story(self):
        self.replace('sudut-dapur/lessons/05-graphql.html', '<h2>Kasus</h2>', '<h2>Tujuan</h2>')
        self.fails('sudut-dapur/lessons/05-graphql.html', 'bagian "Kasus"')

    def test_section_order(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<section id="kasus"><h2>Kasus</h2>', '<section id="kasus"><h2>Konsep</h2>')
        self.replace('sudut-dapur/lessons/03-index.html', '<section id="konsep"><h2>Konsep</h2>', '<section id="konsep"><h2>Kasus</h2>')
        self.fails('sudut-dapur/lessons/03-index.html', 'bagian')

    def test_empty_section(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<p>Penjelasan.</p>', '')
        self.fails('sudut-dapur/lessons/03-index.html', 'bagian "Konsep" kosong')

    def test_extra_section_is_allowed(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<section id="kuis">',
                   '<section id="praktik"><h2>Praktik</h2><p>Jalankan.</p></section><section id="kuis">')
        self.passes()

    def test_foundation_lesson_has_no_case(self):
        self.replace('sudut-dapur/lessons/01-terminal.html', '<section id="konsep">',
                   '<section id="kasus"><h2>Kasus</h2><p>x</p></section><section id="konsep">')
        self.fails('sudut-dapur/lessons/01-terminal.html', 'Pelajaran Dasar tidak punya bagian "Kasus"')

    def test_sheet_has_no_quiz(self):
        self.replace('sudut-dapur/sheets/01-perintah-linux.html', '<h2>Mengelola file</h2>', '<h2>Kuis</h2>')
        self.fails('sudut-dapur/sheets/01-perintah-linux.html', 'tidak punya bagian "Kuis"')

    def test_sheet_without_sections(self):
        path = self.site / 'sudut-dapur/sheets/01-perintah-linux.html'
        content = path.read_text(encoding='utf-8')
        path.write_text(content[:content.index('<section')] + content[content.rindex('</section>') + 10:], encoding='utf-8')
        self.fails('sudut-dapur/sheets/01-perintah-linux.html', 'tidak punya bagian')

    def test_subsection_without_id_is_unreachable_from_contents(self):
        self.replace('sudut-dapur/lessons/01-terminal.html', '<h3 id="k-folder">', '<h3>')
        self.fails('sudut-dapur/lessons/01-terminal.html', 'Folder: tempat file')

    def test_duplicate_id(self):
        self.replace('sudut-dapur/lessons/01-terminal.html', '<h3 id="k-tag">', '<h3 id="k-folder">')
        self.fails('sudut-dapur/lessons/01-terminal.html', 'id kembar: k-folder')

    def test_unclosed_tag(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Penjelasan.</p>', 'Penjelasan.')
        self.fails('sudut-dapur/lessons/03-index.html', '<p> tidak ditutup')


class Quiz(MiniSite):
    def test_prerequisite_without_review_question(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Ulangan pelajaran 2:', 'Ulangan pelajaran 1:')
        self.fails('sudut-dapur/lessons/03-index.html', 'Ulangan pelajaran 2:')

    def test_review_question_without_text(self):
        path = self.site / 'sudut-dapur/lessons/03-index.html'
        content = re.sub(r'(Ulangan pelajaran 2:)[^"]*', r'\1 ', path.read_text(encoding='utf-8'))
        path.write_text(content, encoding='utf-8')
        self.fails('sudut-dapur/lessons/03-index.html', 'belum ada soal "Ulangan pelajaran 2:')

    def test_quiz_is_not_json(self):
        self.replace('sudut-dapur/lessons/03-index.html', '"Benar begitu."],', '"Benar begitu.",')
        self.fails('sudut-dapur/lessons/03-index.html', 'kuis bukan JSON')

    def test_correct_answer_outside_options(self):
        self.replace('sudut-dapur/lessons/03-index.html', '["Ya","Tidak"],0', '["Ya","Tidak"],2')
        self.fails('sudut-dapur/lessons/03-index.html', 'soal 1')

    def test_question_without_explanation(self):
        self.replace('sudut-dapur/lessons/03-index.html', '"Benar begitu."', '""')
        self.fails('sudut-dapur/lessons/03-index.html', 'soal 1')

    def test_quiz_without_questions(self):
        self.replace('sudut-dapur/lessons/01-terminal.html', '<script type="application/json">', '<script type="application/json">[]</script><script type="text/plain">')
        self.fails('sudut-dapur/lessons/01-terminal.html', 'kuis tidak punya soal')


class Contacts(MiniSite):
    def test_email_outside_example_com(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Penjelasan.', 'Kirim ke wulan@sudutdapur.id.')
        self.fails('sudut-dapur/lessons/03-index.html', 'wulan@sudutdapur.id')

    def test_domain_that_only_resembles_example_com(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Penjelasan.', 'Kirim ke wulan@example.com.id')
        self.fails('sudut-dapur/lessons/03-index.html', 'wulan@example.com.id')

    def test_git_user_does_not_exempt_ordinary_email(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Penjelasan.', 'Kirim ke git@gmail.com')
        self.fails('sudut-dapur/lessons/03-index.html', 'git@gmail.com')

    def test_phone_number_that_may_be_real(self):
        for number in ('0812-3456-7890', '081234567890', '+62 812 3456 7890', '6281234567890', '(024) 555-1234', '0000-0000-12',
                      '0812–3456–7890', '+62 812–3456–7890', '(024) 555–1234', '0000–0000–12'):
            with self.subTest(number):
                self.write('sudut-dapur/lessons/03-index.html', (TESTS_DIR / 'mini-site/sudut-dapur/lessons/03-index.html').read_text(encoding='utf-8')
                           .replace('Penjelasan.', f'Hubungi {number}.'))
                self.fails('sudut-dapur/lessons/03-index.html', number)

    def test_phone_number_in_link(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'https://developer.mozilla.org/', 'https://wa.me/6281234567890')
        self.fails('sudut-dapur/lessons/03-index.html', 'nomor HP')

    def test_contacts_in_quiz_and_downloads(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Benar begitu.', 'Tanya tika@contoh.id')
        self.write('sudut-dapur/practice/index/data.sql', "INSERT INTO customers VALUES ('hendra@contoh.id');")
        self.fails('sudut-dapur/lessons/03-index.html', 'tika@contoh.id')
        self.fails('sudut-dapur/practice/index/data.sql', 'hendra@contoh.id')

    def test_contact_lookalikes_are_allowed(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Penjelasan.',
                   'tika@example.com 0000-0000-0003 budi@203.0.113.10 git@github.com:contoh/toko.git ssh://git@gitlab.com/contoh/toko.git '
                   'import x from "@types/node"; redis@8.0.1 2030-12-01 08:12:33 Rp85.000 0.81234567891 500.000')
        self.passes()


class PracticeDownloads(MiniSite):
    ARCHIVE = 'sudut-dapur/practice/03-index.tar.gz'
    COMMAND = ('mkdir 03-index &amp;&amp; curl -fsSL <span class="site-address">ALAMAT-SITUS</span>'
               '/sudut-dapur/practice/03-index.tar.gz | tar xz &amp;&amp; cd 03-index')
    NOTE = '<noscript><p class="note">Ganti ALAMAT-SITUS dengan alamat situs ini.</p></noscript>'

    def setUp(self):
        super().setUp()
        self.write('sudut-dapur/practice/03-index/README.txt', 'Mulai dari sini.\n')
        self.write('sudut-dapur/practice/03-index/sql/data.sql', 'SELECT 1;\n')

    def pack(self):
        code, output = run_command(self.site, tool='pack.py')
        self.assertEqual(code, 0, output)

    def test_archive_missing_until_packed(self):
        self.fails(self.ARCHIVE, 'just pack')
        self.pack()
        self.passes()

    def test_archive_stale_after_folder_changes(self):
        def changed():
            self.write('sudut-dapur/practice/03-index/sql/data.sql', 'SELECT 2;\n')

        def added():
            self.write('sudut-dapur/practice/03-index/baru.txt', 'x')

        def removed():
            (self.site / 'sudut-dapur/practice/03-index/README.txt').unlink()

        def made_executable():
            (self.site / 'sudut-dapur/practice/03-index/sql/data.sql').chmod(0o755)

        for change in (changed, added, removed, made_executable):
            with self.subTest(change.__name__):
                self.pack()
                change()
                self.fails(self.ARCHIVE, 'just pack')
                self.pack()
                self.passes()

    def test_packing_again_gives_the_same_archive(self):
        self.pack()
        first = (self.site / self.ARCHIVE).read_bytes()
        (self.site / 'sudut-dapur/practice/03-index/README.txt').touch()
        self.write('sudut-dapur/practice/03-index/.DS_Store', 'x')
        self.pack()
        self.assertEqual((self.site / self.ARCHIVE).read_bytes(), first)
        self.passes()

    def test_current_archive_from_another_python_is_kept(self):
        """Hasil kompresi berbeda antarversi Python, padahal isinya sama."""
        self.pack()
        path = self.site / self.ARCHIVE
        other = gzip.compress(gzip.decompress(path.read_bytes()), compresslevel=1)
        path.write_bytes(other)
        self.passes()
        self.pack()
        self.assertEqual(path.read_bytes(), other)

    def test_archive_without_folder(self):
        self.pack()
        shutil.rmtree(self.site / 'sudut-dapur/practice/03-index')
        self.fails(self.ARCHIVE, 'foldernya tidak ada')

    def test_broken_archive(self):
        self.pack()
        path = self.site / self.ARCHIVE
        for content in (b'bukan arsip', path.read_bytes()[:-40]):
            with self.subTest(content[:12]):
                path.write_bytes(content)
                self.fails(self.ARCHIVE, 'tidak bisa dibuka')

    def test_folder_name_unsafe_to_type(self):
        self.write('sudut-dapur/practice/latihan index/README.txt', 'x')
        self.pack()
        self.fails('sudut-dapur/practice/latihan index', 'NN-nama')

    def add_to_archive(self, name, content=b'x', **attributes):
        """Arsip buatan sendiri: satu isi tambahan di sebelah isi folder yang benar."""
        self.pack()
        with tarfile.open(self.site / self.ARCHIVE, 'w:gz') as archive:
            archive.add(self.site / 'sudut-dapur/practice/03-index', '03-index')
            member = tarfile.TarInfo(name)
            member.size = len(content)
            for key, value in attributes.items():
                setattr(member, key, value)
            archive.addfile(member, io.BytesIO(content))

    def test_archive_that_could_touch_other_files(self):
        for name in ('../catatan.txt', '/tmp/catatan.txt', 'catatan.txt', '03-index/../catatan.txt', '03-index-lain/catatan.txt'):
            with self.subTest(name):
                self.add_to_archive(name)
                self.fails(self.ARCHIVE, f'tidak aman: {name}')
        for link in (tarfile.SYMTYPE, tarfile.LNKTYPE):
            with self.subTest(link):
                self.add_to_archive('03-index/tautan', b'', type=link, linkname='../catatan.txt')
                self.fails(self.ARCHIVE, 'tidak aman: 03-index/tautan')

    def test_contacts_inside_archive(self):
        self.add_to_archive('03-index/pelanggan.sql', b"('hendra@contoh.id', '0812-3456-7890')")
        self.fails(self.ARCHIVE + '/03-index/pelanggan.sql', 'hendra@contoh.id')
        self.fails(self.ARCHIVE + '/03-index/pelanggan.sql', '0812-3456-7890')

    def write_download(self, command, note=NOTE):
        original = (TESTS_DIR / 'mini-site/sudut-dapur/lessons/03-index.html').read_text(encoding='utf-8')
        self.write('sudut-dapur/lessons/03-index.html', original.replace('Penjelasan.</p>', f'Unduh:</p><pre>{command}\nls</pre>{note}'))

    def test_download_command(self):
        self.pack()
        self.write_download(self.COMMAND)
        self.passes()

    def test_download_command_that_harms_the_reader(self):
        self.pack()
        for old, new in (('mkdir 03-index &amp;&amp; ', ''),                # menimpa folder yang sudah ada
                         ('mkdir 03-index', 'mkdir -p 03-index'),
                         ('mkdir 03-index', 'mkdir 03-indeks'),
                         (' &amp;&amp; cd 03-index', '\ncd 03-index'),     # masuk ke folder lama walau unduhan ditolak
                         ('curl -fsSL', 'curl'),
                         ('<span class="site-address">ALAMAT-SITUS</span>', 'ALAMAT-SITUS'),  # tidak pernah diisi
                         ('<span class="site-address">ALAMAT-SITUS</span>', 'http://localhost:8000')):
            with self.subTest(new):
                self.write_download(self.COMMAND.replace(old, new))
                self.fails('sudut-dapur/lessons/03-index.html', 'perintah unduh harus')

    def test_download_command_for_missing_practice(self):
        self.pack()
        self.write_download(self.COMMAND.replace('03-index', '04-hilang'))
        self.fails('sudut-dapur/lessons/03-index.html', 'practice/04-hilang.tar.gz')

    def test_download_command_without_explanation_when_script_is_off(self):
        self.pack()
        self.write_download(self.COMMAND, note='')
        self.fails('sudut-dapur/lessons/03-index.html', 'noscript')


class DataFiles(MiniSite):
    """File data SQLite yang diunduh Murid, dengan isi yang dijanjikan silabus mini: 3 pesanan, Rp145.000."""
    def test_matching_data_file(self):
        """Pelajaran 6 di silabus mini juga menjanjikan data, tetapi belum ditulis, jadi filenya boleh menyusul."""
        self.passes()

    def test_row_missing(self):
        self.write_data('DELETE FROM pesanan WHERE id = 3;')
        self.fails(self.DATA_FILE, 'tabel pesanan berisi 2 baris, seharusnya 3')

    def test_total_differs_from_story(self):
        self.write_data('UPDATE pesanan SET total = 53000 WHERE id = 3;')
        self.fails(self.DATA_FILE, 'SELECT SUM(total) FROM pesanan menghasilkan 163000, seharusnya 145000')

    def test_table_not_taught_yet_or_missing(self):
        self.write_data('CREATE TABLE laporan (id INTEGER);')
        self.fails(self.DATA_FILE, 'berisi tabel laporan, pesanan; seharusnya pesanan')
        self.write_data('DROP TABLE pesanan;')
        self.fails(self.DATA_FILE, 'berisi tabel tidak ada; seharusnya pesanan')

    def test_file_that_cannot_be_opened(self):
        path = self.site / self.DATA_FILE
        content = path.read_bytes()
        for broken in (b'bukan database', content[:-4096]):
            with self.subTest(broken[:12]):
                path.write_bytes(broken)
                self.fails(self.DATA_FILE, 'tidak bisa dibuka')

    def test_file_missing(self):
        (self.site / self.DATA_FILE).unlink()
        self.fails(self.DATA_FILE, 'belum ada')

    def test_file_published_before_its_lesson(self):
        """Pelajaran 6 belum ditulis, tetapi file datanya sudah terbit, jadi isinya tetap diperiksa."""
        path = self.site / 'sudut-dapur/data/06-grpc.sqlite'
        for values, check in (('(1)', self.passes), ('(1), (2)', lambda: self.fails('sudut-dapur/data/06-grpc.sqlite', 'tabel pesan berisi 2 baris, seharusnya 1'))):
            path.unlink(missing_ok=True)
            connection = sqlite3.connect(path)
            connection.executescript(f'CREATE TABLE pesan (id INTEGER); INSERT INTO pesan VALUES {values};')
            connection.close()
            check()

    def test_file_unknown_to_syllabus(self):
        self.write('sudut-dapur/data/99-lama.sqlite', '')
        self.fails('sudut-dapur/data/99-lama.sqlite', 'tidak ada di silabus')


class DataBuilder(unittest.TestCase):
    """Pembuat file data, dijalankan ke folder kosong."""
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def build(self, name, *arguments):
        code, output = run_command(self.folder / name, *arguments, tool='data.py')
        return code, output, {path.name: self.contents(path) for path in sorted((self.folder / name).glob('*/data/*'))}

    def contents(self, path):
        connection = sqlite3.connect(path)
        try:
            return list(connection.iterdump())
        finally:
            connection.close()

    def test_two_runs_match_each_other_and_the_published_files(self):
        code, output, first = self.build('satu')
        self.assertEqual(code, 0, output)
        self.assertTrue(first, 'tidak ada file yang dibuat')
        self.assertEqual(self.build('dua')[2], first)
        self.assertEqual({path.name: self.contents(path) for path in (ROOT / 'docs').glob('*/data/*')}, first,
                         'file yang terbit berbeda dari pembuatnya; jalankan just data')

    def test_wrong_total_is_not_written(self):
        syllabus = (ROOT / 'tools/syllabus.json').read_text(encoding='utf-8')
        self.assertIn('4140000', syllabus)
        changed = self.folder / 'silabus.json'
        changed.write_text(syllabus.replace('4140000', '4140001'), encoding='utf-8')
        code, output, files = self.build('situs', '--silabus', changed)
        self.assertEqual(code, 1, output)
        self.assertIn('menghasilkan 4140000, seharusnya 4140001', output)
        self.assertNotIn('03-tabel-dan-sql-dasar.sqlite', files)

    def test_stock_file_with_wrong_total_is_not_written(self):
        syllabus = (ROOT / 'tools/syllabus.json').read_text(encoding='utf-8')
        self.assertIn('856800000', syllabus)
        changed = self.folder / 'silabus.json'
        changed.write_text(syllabus.replace('856800000', '857000000'), encoding='utf-8')
        code, output, files = self.build('situs', '--silabus', changed)
        self.assertEqual(code, 1, output)
        self.assertIn('menghasilkan 856800000, seharusnya 857000000', output)
        self.assertNotIn('16-sql-untuk-mencocokkan-stok.sqlite', files)

    def test_crisis_file_with_wrong_total_is_not_written(self):
        syllabus = (ROOT / 'tools/syllabus.json').read_text(encoding='utf-8')
        self.assertIn('29155000', syllabus)
        changed = self.folder / 'silabus.json'
        changed.write_text(syllabus.replace('29155000', '29155001'), encoding='utf-8')
        code, output, files = self.build('situs', '--silabus', changed)
        self.assertEqual(code, 1, output)
        self.assertIn('menghasilkan 29155000, seharusnya 29155001', output)
        self.assertNotIn('22-menelusuri-selisih-dengan-sql.sqlite', files)


class StockFile(unittest.TestCase):
    """File Babak 2 yang terbit cocok dengan cerita dan dengan contoh di halaman pelajaran 14 dan 15."""
    def setUp(self):
        path = ROOT / 'docs/rak-keliling/data/16-sql-untuk-mencocokkan-stok.sqlite'
        self.assertTrue(path.exists(), 'file Babak 2 belum ada; jalankan just data')
        connection = sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True)
        self.addCleanup(connection.close)
        self.rows = lambda query: connection.execute(query).fetchall()

    def differences(self):
        """Ditemukan dikurangi tercatat per label, dihitung tanpa join supaya tidak meniru query di halaman."""
        found = {label: good + damaged + sample for label, good, damaged, sample in self.rows('SELECT * FROM hitung_fisik')}
        for label, accepted in self.rows('SELECT label_id, diterima_baik FROM kiriman_rinci'):
            found[label] -= accepted
        finished = {number for number, in self.rows("SELECT id FROM transaksi WHERE status = 'selesai'")}
        for label, payment in self.rows('SELECT label_id, transaksi_id FROM penjualan'):
            found[label] += payment in finished
        return {label: difference for label, difference in found.items() if difference}

    def test_lost_copies_and_swapped_labels(self):
        labels = {label: (title, origin) for label, title, origin in self.rows('SELECT id, judul_id, asal_stok FROM label')}
        by_title = {}
        for label, difference in self.differences().items():
            by_title.setdefault(labels[label][0], {})[labels[label][1]] = difference
        pairs = [found for found in by_title.values() if len(found) == 2]
        single = [difference for found in by_title.values() if len(found) == 1 for difference in found.values()]
        self.assertEqual([sorted(pair.values()) for pair in pairs], [[-1, 1]] * 4)
        self.assertEqual((len(single), sum(single), max(single)), (16, -27, -1))

    def test_records_already_shown_on_pages(self):
        self.assertEqual(self.rows("SELECT j.id, p.nama, j.nama, j.harga_label, l.id, l.asal_stok FROM label l JOIN judul j ON j.id = l.judul_id "
                                   "JOIN penerbit p ON p.id = j.penerbit_id WHERE l.id IN (1041, 1042, 1050) ORDER BY l.id"),
                         [(421, 'Lumbung Huruf', 'Statistik untuk Pemula', 85000, 1041, 'titipan'),
                          (421, 'Lumbung Huruf', 'Statistik untuk Pemula', 85000, 1042, 'internal'),
                          (428, 'Lumbung Huruf', 'Kopi di Lereng Merapi', 48500, 1050, 'titipan')])
        self.assertEqual(self.rows('SELECT * FROM kiriman_rinci WHERE label_id IN (1041, 1050, 1063, 1071, 1088) ORDER BY kiriman_id, label_id'),
                         [(12, 1041, 20, 20), (12, 1050, 15, 15), (12, 1063, 25, 21), (12, 1071, 20, 18), (12, 1088, 30, 28), (31, 1041, 10, 10)])
        self.assertEqual(self.rows('SELECT SUM(dikirim), SUM(diterima_baik) FROM kiriman_rinci WHERE kiriman_id = 12'), [(600, 592)])
        self.assertEqual(self.rows('SELECT SUM(diterima_baik) FROM kiriman_rinci WHERE label_id = 1042'), [(10,)])
        others = self.rows("SELECT id, nama FROM judul WHERE id NOT IN (421, 428)")
        self.assertEqual([name for _, name in others], [f'Judul {number:05}' for number, _ in others])

    def test_sales_follow_the_rules(self):
        """Diskon 20% tanpa pembulatan; hak penerbit hanya untuk titipan; batal di hari yang sama."""
        self.assertEqual(self.rows("""SELECT COUNT(*) FROM penjualan p JOIN label l ON l.id = p.label_id WHERE p.harga_label % 2500 <> 0
            OR p.harga_label NOT BETWEEN 30000 AND 200000 OR p.diskon * 5 <> p.harga_label
            OR (l.asal_stok = 'titipan') <> (p.diskon_disetujui IS NOT NULL) OR (l.asal_stok = 'titipan') <> (p.komisi_persen IS NOT NULL)"""), [(0,)])
        self.assertEqual(self.rows("""SELECT COUNT(*) FROM transaksi WHERE (status = 'batal') <> (waktu_batal IS NOT NULL)
            OR date(waktu_batal) <> date(waktu) OR waktu_batal <= waktu OR status NOT IN ('selesai', 'batal') OR cara_bayar NOT IN ('Tunai', 'QRIS')"""), [(0,)])
        self.assertEqual(self.rows('SELECT COUNT(DISTINCT date(waktu)), COUNT(DISTINCT kasir) FROM transaksi'), [(7, 10)])

    def test_learning_traps(self):
        """Label yang datang dua kali, label tanpa penjualan, dan penjualan yang dibatalkan."""
        self.assertEqual(self.rows('SELECT COUNT(*) FROM (SELECT label_id FROM kiriman_rinci GROUP BY label_id HAVING COUNT(*) = 2)'), [(150,)])
        self.assertGreater(self.rows('SELECT COUNT(*) FROM label WHERE id NOT IN (SELECT label_id FROM penjualan)')[0][0], 100)
        unsold = {label for label, in self.rows("SELECT id FROM label WHERE id NOT IN (SELECT label_id FROM penjualan)")}
        self.assertTrue(unsold & set(self.differences()), 'tanpa label selisih yang tidak terjual, lupa COALESCE tidak terlihat')


class CrisisFile(unittest.TestCase):
    """File Krisis yang terbit: pameran Jakarta 10-19 Juli 2105, dengan jejak keempat penyebabnya saja."""
    @classmethod
    def setUpClass(cls):
        path = ROOT / 'docs/rak-keliling/data/22-menelusuri-selisih-dengan-sql.sqlite'
        if not path.exists():
            raise AssertionError('file Krisis belum ada; jalankan just data')
        connection = sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True)
        cls.addClassCleanup(connection.close)
        cls.rows = staticmethod(lambda query: connection.execute(query).fetchall())
        cls.publishers = dict(cls.rows('SELECT id, nama FROM penerbit'))
        cls.lumbung = next(number for number, name in cls.publishers.items() if name == 'Lumbung Huruf')
        titles = {title: (publisher, price) for title, publisher, price in cls.rows('SELECT id, penerbit_id, harga_label FROM judul')}
        cls.labels = {label: (title, origin, *titles[title]) for label, title, origin in cls.rows('SELECT id, judul_id, asal_stok FROM label')}

    def findings(self):
        """{penyebab: {label: [buku, hak penerbit]}}, dihitung tanpa join supaya tidak meniru query di silabus."""
        causes = {cause: {} for cause in ('terlambat', 'hilang', 'diskon', 'kurang')}

        def add(cause, label, copies, money):
            total = causes[cause].setdefault(label, [0, 0])
            total[0] += copies
            total[1] += money

        missing = {label: -good - damaged - sample for label, good, damaged, sample in self.rows('SELECT * FROM hitung_fisik')}
        for label, sent, accepted in self.rows('SELECT label_id, dikirim, diterima_baik FROM kiriman_rinci'):
            missing[label] += accepted
            if sent != accepted:
                add('kurang', label, sent - accepted, 0)
        received = {number: moment for number, moment in self.rows("SELECT id, waktu_diterima FROM transaksi WHERE status = 'selesai'")}
        for payment, label, price, approved in self.rows('SELECT transaksi_id, label_id, harga_label, diskon_disetujui FROM penjualan'):
            if payment not in received:
                continue
            missing[label] -= 1
            if received[payment] > '2105-07-27':
                add('terlambat', label, 1, price * 56 // 100)
            if approved is not None and approved != price // 5:
                add('diskon', label, 1, (approved - price // 5) * 7 // 10)
        for label, copies in missing.items():
            if copies:
                add('hilang', label, copies, copies * self.labels[label][3] * 56 // 100)
        return causes

    def test_four_causes_add_up_to_the_story(self):
        lumbung, others, owned = {}, {}, {}
        money, told = set(), set()
        for cause, found in self.findings().items():
            groups = {'lumbung': [], 'others': [], 'owned': []}
            publishers = set()
            for label, (copies, rights) in found.items():
                _, origin, publisher, _ = self.labels[label]
                group = 'owned' if origin == 'internal' else 'lumbung' if publisher == self.lumbung else 'others'
                groups[group].append((copies, rights))
                if group == 'others':
                    publishers.add(publisher)
            lumbung[cause], others[cause], owned[cause] = (tuple(map(sum, zip(*groups[name]))) or (0, 0) for name in groups)
            others[cause] = (len(publishers), *others[cause])
            (told if cause == 'kurang' else money).update(publishers)
        self.assertEqual(lumbung, {'terlambat': (90, 4284000), 'hilang': (45, 2142000), 'diskon': (600, 3570000), 'kurang': (45, 0)})
        self.assertEqual(others, {'terlambat': (14, 160, 7616000), 'hilang': (18, 130, 6188000), 'diskon': (12, 900, 5355000), 'kurang': (11, 120, 0)})
        self.assertEqual((owned['terlambat'][0], owned['hilang'], owned['diskon'], owned['kurang']), (20, (0, 0), (0, 0), (0, 0)))
        self.assertEqual((len(money), len(told - money), 149 - len(money | told)), (31, 6, 112))

    def test_reports_say_what_was_known_when_they_were_made(self):
        """Baris laporan mengikuti LP-01: yang hilang dan terlambat hanya terlihat sebagai belum terjelaskan."""
        made = {number: (publisher, moment) for number, publisher, moment in self.rows('SELECT id, penerbit_id, waktu_dibuat FROM laporan')}
        known = {publisher: moment for publisher, moment in made.values()}
        expected = {label: [0, damaged, sample, good, -good - damaged - sample, damaged * self.labels[label][3] * 56 // 100]
                    for label, good, damaged, sample in self.rows('SELECT * FROM hitung_fisik') if self.labels[label][1] == 'titipan'}
        for label, accepted in self.rows('SELECT label_id, diterima_baik FROM kiriman_rinci'):
            if label in expected:
                expected[label][4] += accepted
        received = dict(self.rows("SELECT id, waktu_diterima FROM transaksi WHERE status = 'selesai'"))
        for payment, label, price, approved in self.rows('SELECT transaksi_id, label_id, harga_label, diskon_disetujui FROM penjualan'):
            if label in expected and payment in received and received[payment] < known[self.labels[label][2]]:
                expected[label][0] += 1
                expected[label][4] -= 1
                expected[label][5] += (price - approved) * 7 // 10
        lines = self.rows('SELECT laporan_id, label_id, terjual, rusak, contoh_baca, sisa, belum_terjelaskan, hak_penerbit FROM laporan_rinci')
        self.assertEqual({label: list(line) for _, label, *line in lines}, expected)
        self.assertTrue(all(made[report][0] == self.labels[label][2] for report, label, *_ in lines))
        mine = [line for _, label, *line in lines if self.labels[label][2] == self.lumbung]
        sold, damaged, samples, left, unexplained, rights = map(sum, zip(*mine))
        self.assertEqual((sold, damaged, samples + left, unexplained, rights), (13410, 0, 28410, 135, 634746000))

    def test_notes_of_bu_marlina(self):
        """Catatannya memakai jumlah di surat kiriman dan buku yang kembali, sehingga 180 lebih banyak dari laporan."""
        notes = {title: (sent, back) for title, sent, back in self.rows('SELECT judul_id, dikirim, kembali FROM catatan_penerbit')}
        mine = {label: title for label, (title, origin, publisher, _) in self.labels.items() if origin == 'titipan' and publisher == self.lumbung}
        sent, back = dict.fromkeys(mine.values(), 0), {}
        for label, copies in self.rows('SELECT label_id, dikirim FROM kiriman_rinci'):
            if label in mine:
                sent[mine[label]] += copies
        for label, good, damaged, sample in self.rows('SELECT * FROM hitung_fisik'):
            if label in mine:
                back[mine[label]] = good + damaged + sample
        self.assertEqual(notes, {title: (sent[title], back[title]) for title in sent})
        prices = {title: price for title, _, _, price in self.labels.values()}
        self.assertEqual(sum(sent for sent, _ in notes.values()), 42000)
        self.assertEqual(sum(sent - back for sent, back in notes.values()), 13410 + 180)
        self.assertEqual(sum((sent - back) * prices[title] * 56 // 100 for title, (sent, back) in notes.items()), 646884000)

    def test_offline_sales_arrive_after_the_reports(self):
        """Tiga laptop menjual 4 jam terakhir tanpa internet, dan baru dinyalakan pada hari ke-9 sesudah tutup."""
        late = self.rows("SELECT id / 100000, kasir, COUNT(*), MIN(waktu), MAX(waktu), MIN(waktu_diterima), MAX(waktu_diterima), SUM(status <> 'selesai') "
                         "FROM transaksi WHERE waktu_diterima >= '2105-07-20' GROUP BY kasir")
        self.assertEqual([(kasir, count, cancelled) for _, kasir, count, *_, cancelled in late],
                         [(f'K{laptop:02}', 36, 0) for laptop, *_ in late])
        self.assertEqual(len(late), 3)
        for laptop, _, _, first, last, received, received_last, _ in late:
            self.assertTrue('2105-07-19 17:00:00' <= first < last < '2105-07-19 21:00:00', (first, last))
            self.assertTrue('2105-07-28 08:00:00' <= received < received_last < '2105-07-28 12:00:00', (received, received_last))
            self.assertEqual(self.rows(f"SELECT COUNT(*) FROM transaksi WHERE id / 100000 = {laptop} AND waktu >= '2105-07-19 17:00:00'"), [(36,)])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM transaksi WHERE waktu_diterima < waktu OR (waktu_diterima < '2105-07-20' "
                                   "AND julianday(waktu_diterima) - julianday(waktu) > 2 / 1440.0)"), [(0,)])

    def test_cash_was_complete_from_the_start(self):
        """Tutup kas memuat uang penjualan offline, dan hanya ketiga laptop itu yang diberi catatan."""
        counted = {}
        payments = {number: (cashier, moment[:10], method == 'QRIS') for number, cashier, moment, method
                    in self.rows("SELECT id, kasir, waktu, cara_bayar FROM transaksi WHERE status = 'selesai'")}
        for payment, price, discount in self.rows('SELECT transaksi_id, harga_label, diskon FROM penjualan'):
            if payment in payments:
                cashier, day, qris = payments[payment]
                counted.setdefault((cashier, day), [0, 0])[qris] += price - discount
        self.assertEqual({(cashier, day): [cash, qris] for cashier, day, cash, qris in self.rows('SELECT kasir, tanggal, tunai, qris FROM tutup_kas')}, counted)
        late = self.rows("SELECT DISTINCT kasir, date(waktu) FROM transaksi WHERE waktu_diterima >= '2105-07-20' ORDER BY kasir")
        self.assertEqual(self.rows("SELECT kasir, tanggal FROM tutup_kas WHERE catatan LIKE 'Menunggu data 3 perangkat%' ORDER BY kasir"), late)
        self.assertEqual(self.rows('SELECT COUNT(catatan) FROM tutup_kas'), [(3,)])

    def test_report_calendar_follows_st01(self):
        """Laporan hari ke-7; sanggahan sampai 9 Agustus; dibayar paling lambat 7 hari; hanya Lumbung Huruf menyanggah."""
        self.assertEqual(self.rows("SELECT DISTINCT versi, date(waktu_dibuat), tanggal_diterima FROM laporan"), [(1, '2105-07-26', '2105-07-26')])
        self.assertEqual(self.rows("SELECT penerbit_id FROM laporan WHERE status NOT IN ('disetujui', 'dibayar')"), [(self.lumbung,)])
        self.assertEqual(self.rows("""SELECT COUNT(*) FROM laporan WHERE (status = 'disanggah') <> (tanggal_disetujui IS NULL) OR (status = 'dibayar') <> (tanggal_dibayar IS NOT NULL)
            OR tanggal_disetujui NOT BETWEEN '2105-07-27' AND '2105-08-10' OR julianday(tanggal_dibayar) - julianday(tanggal_disetujui) NOT BETWEEN 0 AND 7
            OR strftime('%w', tanggal_dibayar) IN ('0', '6')"""), [(0,)])
        steps = {}
        for report, moment, before, after, actor in self.rows('SELECT laporan_id, waktu, dari, ke, oleh FROM laporan_riwayat ORDER BY laporan_id, waktu'):
            steps.setdefault(report, []).append((moment, before, after, actor))
        for report, publisher, status, made, received, agreed, paid in self.rows(
                'SELECT id, penerbit_id, status, waktu_dibuat, tanggal_diterima, tanggal_disetujui, tanggal_dibayar FROM laporan'):
            name, history = self.publishers[publisher], steps[report]
            answer = 'disanggah' if status == 'disanggah' else 'disetujui'
            path = [(None, 'draf'), ('draf', 'terkirim'), ('terkirim', answer), ('disetujui', 'dibayar')][:4 if status == 'dibayar' else 3]
            self.assertEqual([step[1:3] for step in history], path)
            self.assertEqual(history[0][0], made)
            self.assertEqual([step[0][:10] for step in history[1:]], [received, agreed or history[2][0][:10], paid][:len(path) - 1])
            self.assertEqual([step[3] for step in history], ['Yusuf', 'Yusuf', 'Sistem' if agreed == '2105-08-10' else name, 'Yusuf'][:len(path)])

    def test_sales_follow_the_rules(self):
        """Potongan 20%, atau 30% di dua hari terakhir; nilai awal diskon_disetujui selalu sama dengan diskon."""
        self.assertEqual(self.rows("""SELECT COUNT(*) FROM penjualan p JOIN label l ON l.id = p.label_id JOIN judul j ON j.id = l.judul_id
            WHERE p.harga_label <> j.harga_label OR p.harga_label % 2500 <> 0 OR p.harga_label NOT BETWEEN 30000 AND 200000 OR (p.harga_label - p.diskon) % 500 <> 0
            OR p.diskon * 10 NOT IN (p.harga_label * 2, p.harga_label * 3) OR p.diskon_disetujui IS NOT CASE asal_stok WHEN 'titipan' THEN p.diskon END
            OR p.komisi_persen IS NOT CASE asal_stok WHEN 'titipan' THEN 30 END"""), [(0,)])
        extra = self.rows("""SELECT p.label_id, date(MIN(waktu)) FROM penjualan p JOIN transaksi t ON t.id = p.transaksi_id WHERE p.diskon * 5 > p.harga_label GROUP BY p.label_id""")
        self.assertEqual({day for _, day in extra} - {'2105-07-18', '2105-07-19'}, set())
        labels = ', '.join(str(label) for label, _ in extra)
        self.assertEqual(self.rows(f"""SELECT COUNT(*) FROM penjualan p JOIN transaksi t ON t.id = p.transaksi_id
            WHERE p.label_id IN ({labels}) AND p.diskon * 5 = p.harga_label AND waktu >= '2105-07-18'"""), [(0,)])
        self.assertEqual(self.rows('SELECT COUNT(DISTINCT penerbit_id), MIN(persen), MAX(persen), MIN(mulai), MAX(sampai) FROM persetujuan_diskon'),
                         [(150, 20, 20, '2105-07-10', '2105-07-19')])
        self.assertEqual(self.rows("""SELECT COUNT(*) FROM transaksi WHERE (status = 'batal') <> (waktu_batal IS NOT NULL) OR date(waktu_batal) <> date(waktu)
            OR waktu_batal <= waktu OR status NOT IN ('selesai', 'batal') OR cara_bayar NOT IN ('Tunai', 'QRIS') OR time(waktu) NOT BETWEEN '10:00:00' AND '20:59:59'
            OR kasir <> printf('K%02d', id / 100000) OR id % 100000 = 0"""), [(0,)])
        self.assertEqual(self.rows('SELECT COUNT(DISTINCT date(waktu)), COUNT(DISTINCT kasir) FROM transaksi'), [(10, 50)])


class SharedAssets(MiniSite):
    def test_styles_copied_into_page(self):
        self.replace('sudut-dapur/lessons/03-index.html', '</head>', '<style>p{color:red}</style></head>')
        self.fails('sudut-dapur/lessons/03-index.html', '<style>')

    def test_script_copied_into_page(self):
        self.replace('sudut-dapur/lessons/03-index.html', '</body>', '<script>alert(1)</script></body>')
        self.fails('sudut-dapur/lessons/03-index.html', '<script>')

    def test_shared_stylesheet_not_loaded(self):
        self.replace('sudut-dapur/lessons/03-index.html', '<link rel="stylesheet" href="../../assets/site.css">', '')
        self.fails('sudut-dapur/lessons/03-index.html', 'assets/site.css')

    def test_shared_script_not_loaded(self):
        self.replace('sudut-dapur/sheets/01-perintah-linux.html', '<script src="../../assets/site.js"></script>', '')
        self.fails('sudut-dapur/sheets/01-perintah-linux.html', 'assets/site.js')

    def test_third_party_asset(self):
        self.replace('sudut-dapur/lessons/03-index.html', '</head>', '<link rel="stylesheet" href="https://fonts.example.com/x.css"></head>')
        self.fails('sudut-dapur/lessons/03-index.html', 'pihak lain: https://fonts.example.com/x.css')

    def test_third_party_asset_in_srcset(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'Penjelasan.',
                   '<img src="../../assets/site.css" srcset="../../assets/site.css 1x, https://cdn.example.com/x.png 2x" alt="">')
        self.fails('sudut-dapur/lessons/03-index.html', 'pihak lain: https://cdn.example.com/x.png')

    def test_third_party_asset_in_stylesheet(self):
        path = self.site / 'assets/site.css'
        path.write_text('@import url(//fonts.example.com/x.css);' + path.read_text(encoding='utf-8'), encoding='utf-8')
        self.fails('assets/site.css', 'pihak lain: //fonts.example.com/x.css')

    def test_page_without_link_to_lesson_list(self):
        path = self.site / 'sudut-dapur/lessons/03-index.html'
        path.write_text(path.read_text(encoding='utf-8').replace('href="../index.html"', 'href="01-terminal.html"'), encoding='utf-8')
        self.fails('sudut-dapur/lessons/03-index.html', 'daftar pelajaran')

    def test_theme_button_and_contents_missing(self):
        self.replace('sudut-dapur/lessons/03-index.html', 'id="tema"', 'id="warna"')
        self.replace('sudut-dapur/lessons/03-index.html', '<ol id="toc"></ol>', '')
        self.fails('sudut-dapur/lessons/03-index.html', 'id="tema"')
        self.fails('sudut-dapur/lessons/03-index.html', 'id="toc"')


class InstallableApp(MiniSite):
    def test_lesson_list_without_manifest(self):
        self.replace('index.html', '<link rel="manifest" href="manifest.webmanifest">\n', '')
        self.fails('index.html', 'manifest.webmanifest')

    def test_lesson_list_without_iphone_icon(self):
        self.replace('index.html', '<link rel="apple-touch-icon" href="assets/icon-180.png">\n', '')
        self.fails('index.html', 'apple-touch-icon')

    def test_missing_manifest(self):
        (self.site / 'manifest.webmanifest').unlink()
        self.fails('manifest.webmanifest', 'tidak ada')

    def test_unreadable_manifest(self):
        self.replace('manifest.webmanifest', '{', '{,')
        self.fails('manifest.webmanifest', 'bukan JSON')

    def test_manifest_without_name(self):
        self.replace('manifest.webmanifest', '"name": "Geek Docs"', '"name": ""')
        self.fails('manifest.webmanifest', 'name')

    def test_missing_start_page(self):
        self.replace('manifest.webmanifest', '"start_url": "index.html"', '"start_url": "beranda.html"')
        self.fails('manifest.webmanifest', 'beranda.html')

    def test_absolute_start_page_breaks_in_subfolder(self):
        self.replace('manifest.webmanifest', '"start_url": "index.html"', '"start_url": "/index.html"')
        self.fails('manifest.webmanifest', '/index.html')

    def test_shortcut_to_missing_row(self):
        self.replace('manifest.webmanifest', 'index.html#l1', 'index.html#l99')
        self.fails('manifest.webmanifest', 'index.html#l99')

    def test_missing_icon(self):
        (self.site / 'assets/icon-512.png').unlink()
        self.fails('manifest.webmanifest', 'assets/icon-512.png')

    def test_icon_with_wrong_size(self):
        shutil.copy(self.site / 'assets/icon-192.png', self.site / 'assets/icon-512.png')
        self.fails('manifest.webmanifest', '192x192')

    def test_manifest_without_required_icon_size(self):
        content = (self.site / 'manifest.webmanifest').read_text(encoding='utf-8')
        self.write('manifest.webmanifest', content.replace('icon-192.png', 'icon-180.png').replace('192x192', '180x180'))
        self.fails('manifest.webmanifest', '192x192')

    def test_missing_service_worker(self):
        (self.site / 'sw.js').unlink()
        self.fails('sw.js', 'tidak ada')


if __name__ == '__main__':
    unittest.main()
