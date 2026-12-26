"""Uji pemeriksa situs lewat perintahnya sendiri, terhadap salinan situs mini yang sengaja dirusak."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parent.parent


def run_command(*arguments):
    result = subprocess.run([sys.executable, str(ROOT / 'alat/periksa.py'), *map(str, arguments)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


class RealSite(unittest.TestCase):
    def test_published_site_passes(self):
        code, output = run_command()
        self.assertEqual(code, 0, output)


class MiniSite(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.site = Path(temporary.name) / 'situs'
        shutil.copytree(TESTS_DIR / 'situs-mini', self.site)
        shutil.copytree(ROOT / 'docs/aset', self.site / 'aset')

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
        return run_command(self.site, '--silabus', TESTS_DIR / 'silabus-mini.json')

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
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '99-hilang.html')
        self.fails('pelajaran/03-index.html', '99-hilang.html')

    def test_link_to_unwritten_lesson(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '02-git.html')
        self.fails('pelajaran/03-index.html', '02-git.html')

    def test_links_are_case_sensitive(self):
        self.replace('pelajaran/03-index.html', 'href="01-terminal.html"', 'href="01-Terminal.html"')
        self.fails('pelajaran/03-index.html', '01-Terminal.html')

    def test_missing_anchor(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '01-terminal.html#k-hilang')
        self.fails('pelajaran/03-index.html', '#k-hilang')

    def test_empty_link(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '#')
        self.fails('pelajaran/03-index.html', 'tautan kosong')

    def test_non_relative_link(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '/index.html')
        self.fails('pelajaran/03-index.html', 'tidak relatif')

    def test_link_outside_site_folder(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '../../README.md')
        self.fails('pelajaran/03-index.html', 'keluar dari folder situs')

    def test_missing_download(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '../praktik/index.zip')
        self.fails('pelajaran/03-index.html', 'praktik/index.zip')

    def test_missing_image_in_srcset_and_poster(self):
        for element in ('<img src="../aset/situs.css" srcset="../aset/situs.css, ../aset/hilang.png 2x" alt="">',
                       '<video poster="../aset/hilang.png"></video>'):
            with self.subTest(element):
                self.write('pelajaran/03-index.html', (TESTS_DIR / 'situs-mini/pelajaran/03-index.html').read_text(encoding='utf-8')
                           .replace('Penjelasan.', element))
                self.fails('pelajaran/03-index.html', 'berkas yang tidak ada: ../aset/hilang.png')

    def test_missing_image_in_stylesheet(self):
        self.write('aset/tambahan.css', '/* url(contoh.png) */ p { background: url("situs.css"), url(data:image/png;base64,AA==) }')
        self.passes()
        self.write('aset/tambahan.css', 'p { background: url( "gambar/hilang.png" ) }')
        self.fails('aset/tambahan.css', 'berkas yang tidak ada: gambar/hilang.png')

    def test_link_to_authors_computer(self):
        original = (TESTS_DIR / 'situs-mini/pelajaran/03-index.html').read_text(encoding='utf-8')
        for url in ('http://localhost:8000/index.html', 'https://LOCALHOST/', 'http://127.0.0.1:8000/aset/situs.css', 'localhost:8000'):
            for element in (f'<a href="{url}">x</a>', f'<img src="{url}" alt="">'):
                with self.subTest(element):
                    self.write('pelajaran/03-index.html', original.replace('Penjelasan.', element))
                    self.fails('pelajaran/03-index.html', f'hanya ada di komputer sendiri: {url}')

    def test_localhost_address_in_stylesheet(self):
        self.write('aset/tambahan.css', 'p { background: url(http://localhost:8000/x.png) }')
        self.fails('aset/tambahan.css', 'hanya ada di komputer sendiri: http://localhost:8000/x.png')

    def test_localhost_address_may_be_discussed(self):
        self.replace('pelajaran/03-index.html', 'Penjelasan.',
                   'Buka <code>http://localhost:3000</code>. <a href="https://localhost.example.com/">x</a> <pre>curl http://127.0.0.1:3000/</pre>')
        self.replace('pelajaran/03-index.html', 'Benar begitu.', 'Buka http://localhost:3000.')
        self.passes()


class LessonList(MiniSite):
    def test_lesson_row_marked_unwritten_but_page_exists(self):
        self.replace('index.html', '<a href="pelajaran/03-index.html">Index</a>',
                   'Index <span class="unwritten">belum ditulis</span>')
        self.fails('index.html', '"belum ditulis" padahal pelajaran/03-index.html sudah ada')

    def test_sheet_row_marked_unwritten_but_page_exists(self):
        self.replace('index.html', '<a href="lembar/01-perintah-linux.html">Perintah Linux</a>',
                   'Perintah Linux <span class="unwritten">belum ditulis</span>')
        self.fails('index.html', '"belum ditulis" padahal lembar/01-perintah-linux.html sudah ada')

    def test_reference_to_lesson_row_but_page_exists(self):
        self.replace('pelajaran/03-index.html', 'href="01-terminal.html"', 'href="../index.html#p1"')
        self.fails('pelajaran/03-index.html', 'arahkan ke pelajaran/01-terminal.html')

    def test_reference_to_sheet_row_but_page_exists(self):
        self.replace('pelajaran/01-terminal.html', '../lembar/01-perintah-linux.html', '../index.html#l1')
        self.fails('pelajaran/01-terminal.html', 'arahkan ke lembar/01-perintah-linux.html')

    def test_unwritten_mark_missing(self):
        self.replace('index.html', 'Git <span class="unwritten">belum ditulis</span>', 'Git')
        self.fails('index.html', 'p2: tanda "belum ditulis" hilang')

    def test_title_differs_from_syllabus(self):
        self.replace('index.html', '>Terminal</a>', '>Terminal Linux</a>')
        self.fails('index.html', 'p1: judul')

    def test_case_differs_from_syllabus(self):
        self.replace('index.html', 'Katalog melambat', 'Katalog cepat')
        self.fails('index.html', 'p3: keterangan')

    def test_lesson_missing_from_list(self):
        self.replace('index.html', '<li id="p2">Git <span class="unwritten">belum ditulis</span></li>', '')
        self.fails('index.html', 'Pelajaran Dasar: urutan')

    def test_all_rows_of_a_group_missing(self):
        for group in ('Babak 1: Toko kecil', 'Lembar Ringkasan'):
            with self.subTest(group):
                content = (TESTS_DIR / 'situs-mini/index.html').read_text(encoding='utf-8')
                start = content.index('<li id=', content.index(f'<h2>{group}</h2>'))
                self.write('index.html', content[:start] + content[content.index('</ol>', start):])
                self.fails('index.html', f'{group}: urutan')

    def test_lesson_in_wrong_group(self):
        self.replace('index.html', '<h2>Cerita Tambahan</h2>', '<h2>Babak 2: Toko ramai</h2>')
        self.fails('index.html', 'kelompok')

    def test_wrong_displayed_number(self):
        self.replace('index.html', '<ol start="3">', '<ol start="4">')
        self.fails('index.html', 'Babak 1: Toko kecil: nomor')


class SyllabusRules(MiniSite):
    def test_file_name_not_in_syllabus(self):
        self.write('pelajaran/02-belajar-git.html', '<p>x</p>')
        self.fails('pelajaran/02-belajar-git.html', 'tidak ada di silabus')

    def test_number_and_act(self):
        self.replace('pelajaran/03-index.html', 'Babak 1: Toko kecil · Pelajaran 3', 'Babak 2: Toko ramai · Pelajaran 3')
        self.fails('pelajaran/03-index.html', 'Babak 1: Toko kecil · Pelajaran 3 · Peran Utama: Developer')

    def test_main_role(self):
        self.replace('pelajaran/03-index.html', 'Peran Utama: Developer', 'Peran Utama: DevOps')
        self.fails('pelajaran/03-index.html', 'Peran Utama: Developer')

    def test_page_heading(self):
        self.replace('pelajaran/03-index.html', '<h1>Index:', '<h1>Cache:')
        self.fails('pelajaran/03-index.html', 'h1')

    def test_tab_title(self):
        self.replace('pelajaran/03-index.html', '<title>3. Index', '<title>4. Index')
        self.fails('pelajaran/03-index.html', 'title')

    def test_missing_prerequisite(self):
        self.replace('pelajaran/03-index.html', ', <a href="../index.html#p2">2. Git</a></p>', '</p>')
        self.fails('pelajaran/03-index.html', 'Prasyarat')

    def test_extra_prerequisite(self):
        self.replace('pelajaran/04-postmortem.html', '>3. Index</a></p>',
                   '>3. Index</a>, <a href="01-terminal.html">1. Terminal</a></p>')
        self.fails('pelajaran/04-postmortem.html', 'Prasyarat')

    def test_prerequisite_name_does_not_match_its_link(self):
        self.replace('pelajaran/03-index.html', '>1. Terminal</a>', '>1. Docker</a>')
        self.fails('pelajaran/03-index.html', 'Prasyarat')

    def test_previous_lesson(self):
        self.replace('pelajaran/04-postmortem.html', '<a href="03-index.html"><span>Sebelumnya</span>3. Index</a>',
                   '<a href="01-terminal.html"><span>Sebelumnya</span>1. Terminal</a>')
        self.fails('pelajaran/04-postmortem.html', 'Sebelumnya')

    def test_next_lesson(self):
        self.replace('pelajaran/03-index.html', '<a href="04-postmortem.html"><span>Berikutnya</span>4. Postmortem</a>', '')
        self.fails('pelajaran/03-index.html', 'Berikutnya')

    def test_source_lesson_of_sheet(self):
        self.replace('lembar/01-perintah-linux.html', '../pelajaran/01-terminal.html">1. Terminal',
                   '../pelajaran/03-index.html">3. Index')
        self.fails('lembar/01-perintah-linux.html', 'pelajaran asal')

    def test_source_lesson_does_not_link_to_its_sheet(self):
        self.replace('pelajaran/01-terminal.html', '../lembar/01-perintah-linux.html', 'https://example.com/')
        self.fails('pelajaran/01-terminal.html', 'belum menautkan lembar/01-perintah-linux.html')


class ExtraStories(MiniSite):
    def test_main_story_lesson_links_to_extra_story(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', '05-graphql.html')
        self.fails('pelajaran/03-index.html', 'Cerita Tambahan')

    def test_last_main_story_lesson_links_to_extra_story_row(self):
        self.replace('pelajaran/04-postmortem.html', 'https://developer.mozilla.org/', '../index.html#p6')
        self.fails('pelajaran/04-postmortem.html', 'Cerita Tambahan')

    def test_main_story_sheet_links_to_extra_story_sheet(self):
        self.replace('lembar/01-perintah-linux.html', '<td>Lihat pilihan', '<td><a href="../index.html#l2">Batas query</a> Lihat pilihan')
        self.fails('lembar/01-perintah-linux.html', 'Cerita Tambahan')


class Sections(MiniSite):
    def test_required_sections_of_case_lesson(self):
        self.replace('pelajaran/03-index.html', '<section id="pilihan"><h2>Pilihan yang tersedia</h2>',
                   '<section id="lain"><h2>Lain-lain</h2>')
        self.fails('pelajaran/03-index.html', 'bagian "Pilihan yang tersedia"')

    def test_required_sections_of_foundation_lesson(self):
        self.replace('pelajaran/01-terminal.html', '<h2>Coba sendiri</h2>', '<h2>Coba yang termurah dulu</h2>')
        self.fails('pelajaran/01-terminal.html', 'bagian "Coba sendiri"')

    def test_required_sections_of_extra_story(self):
        self.replace('pelajaran/05-graphql.html', '<h2>Kasus</h2>', '<h2>Tujuan</h2>')
        self.fails('pelajaran/05-graphql.html', 'bagian "Kasus"')

    def test_section_order(self):
        self.replace('pelajaran/03-index.html', '<section id="kasus"><h2>Kasus</h2>', '<section id="kasus"><h2>Konsep</h2>')
        self.replace('pelajaran/03-index.html', '<section id="konsep"><h2>Konsep</h2>', '<section id="konsep"><h2>Kasus</h2>')
        self.fails('pelajaran/03-index.html', 'bagian')

    def test_empty_section(self):
        self.replace('pelajaran/03-index.html', '<p>Penjelasan.</p>', '')
        self.fails('pelajaran/03-index.html', 'bagian "Konsep" kosong')

    def test_extra_section_is_allowed(self):
        self.replace('pelajaran/03-index.html', '<section id="kuis">',
                   '<section id="praktik"><h2>Praktik</h2><p>Jalankan.</p></section><section id="kuis">')
        self.passes()

    def test_foundation_lesson_has_no_case(self):
        self.replace('pelajaran/01-terminal.html', '<section id="konsep">',
                   '<section id="kasus"><h2>Kasus</h2><p>x</p></section><section id="konsep">')
        self.fails('pelajaran/01-terminal.html', 'Pelajaran Dasar tidak punya bagian "Kasus"')

    def test_sheet_has_no_quiz(self):
        self.replace('lembar/01-perintah-linux.html', '<h2>Mengelola file</h2>', '<h2>Kuis</h2>')
        self.fails('lembar/01-perintah-linux.html', 'tidak punya bagian "Kuis"')

    def test_sheet_without_sections(self):
        path = self.site / 'lembar/01-perintah-linux.html'
        content = path.read_text(encoding='utf-8')
        path.write_text(content[:content.index('<section')] + content[content.rindex('</section>') + 10:], encoding='utf-8')
        self.fails('lembar/01-perintah-linux.html', 'tidak punya bagian')

    def test_subsection_without_id_is_unreachable_from_contents(self):
        self.replace('pelajaran/01-terminal.html', '<h3 id="k-folder">', '<h3>')
        self.fails('pelajaran/01-terminal.html', 'Folder: tempat file')

    def test_duplicate_id(self):
        self.replace('pelajaran/01-terminal.html', '<h3 id="k-tag">', '<h3 id="k-folder">')
        self.fails('pelajaran/01-terminal.html', 'id kembar: k-folder')

    def test_unclosed_tag(self):
        self.replace('pelajaran/03-index.html', 'Penjelasan.</p>', 'Penjelasan.')
        self.fails('pelajaran/03-index.html', '<p> tidak ditutup')


class Quiz(MiniSite):
    def test_prerequisite_without_review_question(self):
        self.replace('pelajaran/03-index.html', 'Ulangan pelajaran 2:', 'Ulangan pelajaran 1:')
        self.fails('pelajaran/03-index.html', 'Ulangan pelajaran 2:')

    def test_review_question_without_text(self):
        path = self.site / 'pelajaran/03-index.html'
        content = re.sub(r'(Ulangan pelajaran 2:)[^"]*', r'\1 ', path.read_text(encoding='utf-8'))
        path.write_text(content, encoding='utf-8')
        self.fails('pelajaran/03-index.html', 'belum ada soal "Ulangan pelajaran 2:')

    def test_quiz_is_not_json(self):
        self.replace('pelajaran/03-index.html', '"Benar begitu."],', '"Benar begitu.",')
        self.fails('pelajaran/03-index.html', 'kuis bukan JSON')

    def test_correct_answer_outside_options(self):
        self.replace('pelajaran/03-index.html', '["Ya","Tidak"],0', '["Ya","Tidak"],2')
        self.fails('pelajaran/03-index.html', 'soal 1')

    def test_question_without_explanation(self):
        self.replace('pelajaran/03-index.html', '"Benar begitu."', '""')
        self.fails('pelajaran/03-index.html', 'soal 1')

    def test_quiz_without_questions(self):
        self.replace('pelajaran/01-terminal.html', '<script type="application/json">', '<script type="application/json">[]</script><script type="text/plain">')
        self.fails('pelajaran/01-terminal.html', 'kuis tidak punya soal')


class Contacts(MiniSite):
    def test_email_outside_example_com(self):
        self.replace('pelajaran/03-index.html', 'Penjelasan.', 'Kirim ke wulan@sudutdapur.id.')
        self.fails('pelajaran/03-index.html', 'wulan@sudutdapur.id')

    def test_domain_that_only_resembles_example_com(self):
        self.replace('pelajaran/03-index.html', 'Penjelasan.', 'Kirim ke wulan@example.com.id')
        self.fails('pelajaran/03-index.html', 'wulan@example.com.id')

    def test_git_user_does_not_exempt_ordinary_email(self):
        self.replace('pelajaran/03-index.html', 'Penjelasan.', 'Kirim ke git@gmail.com')
        self.fails('pelajaran/03-index.html', 'git@gmail.com')

    def test_phone_number_that_may_be_real(self):
        for number in ('0812-3456-7890', '081234567890', '+62 812 3456 7890', '6281234567890', '(024) 555-1234', '0000-0000-12',
                      '0812–3456–7890', '+62 812–3456–7890', '(024) 555–1234', '0000–0000–12'):
            with self.subTest(number):
                self.write('pelajaran/03-index.html', (TESTS_DIR / 'situs-mini/pelajaran/03-index.html').read_text(encoding='utf-8')
                           .replace('Penjelasan.', f'Hubungi {number}.'))
                self.fails('pelajaran/03-index.html', number)

    def test_phone_number_in_link(self):
        self.replace('pelajaran/03-index.html', 'https://developer.mozilla.org/', 'https://wa.me/6281234567890')
        self.fails('pelajaran/03-index.html', 'nomor HP')

    def test_contacts_in_quiz_and_downloads(self):
        self.replace('pelajaran/03-index.html', 'Benar begitu.', 'Tanya tika@contoh.id')
        self.write('praktik/index/data.sql', "INSERT INTO customers VALUES ('hendra@contoh.id');")
        self.fails('pelajaran/03-index.html', 'tika@contoh.id')
        self.fails('praktik/index/data.sql', 'hendra@contoh.id')

    def test_contact_lookalikes_are_allowed(self):
        self.replace('pelajaran/03-index.html', 'Penjelasan.',
                   'tika@example.com 0000-0000-0003 budi@203.0.113.10 git@github.com:contoh/toko.git ssh://git@gitlab.com/contoh/toko.git '
                   'import x from "@types/node"; redis@8.0.1 2030-12-01 08:12:33 Rp85.000 0.81234567891 500.000')
        self.passes()


class SharedAssets(MiniSite):
    def test_styles_copied_into_page(self):
        self.replace('pelajaran/03-index.html', '</head>', '<style>p{color:red}</style></head>')
        self.fails('pelajaran/03-index.html', '<style>')

    def test_script_copied_into_page(self):
        self.replace('pelajaran/03-index.html', '</body>', '<script>alert(1)</script></body>')
        self.fails('pelajaran/03-index.html', '<script>')

    def test_shared_stylesheet_not_loaded(self):
        self.replace('pelajaran/03-index.html', '<link rel="stylesheet" href="../aset/situs.css">', '')
        self.fails('pelajaran/03-index.html', 'aset/situs.css')

    def test_shared_script_not_loaded(self):
        self.replace('lembar/01-perintah-linux.html', '<script src="../aset/situs.js"></script>', '')
        self.fails('lembar/01-perintah-linux.html', 'aset/situs.js')

    def test_third_party_asset(self):
        self.replace('pelajaran/03-index.html', '</head>', '<link rel="stylesheet" href="https://fonts.example.com/x.css"></head>')
        self.fails('pelajaran/03-index.html', 'pihak lain: https://fonts.example.com/x.css')

    def test_third_party_asset_in_srcset(self):
        self.replace('pelajaran/03-index.html', 'Penjelasan.',
                   '<img src="../aset/situs.css" srcset="../aset/situs.css 1x, https://cdn.example.com/x.png 2x" alt="">')
        self.fails('pelajaran/03-index.html', 'pihak lain: https://cdn.example.com/x.png')

    def test_third_party_asset_in_stylesheet(self):
        path = self.site / 'aset/situs.css'
        path.write_text('@import url(//fonts.example.com/x.css);' + path.read_text(encoding='utf-8'), encoding='utf-8')
        self.fails('aset/situs.css', 'pihak lain: //fonts.example.com/x.css')

    def test_page_without_link_to_lesson_list(self):
        path = self.site / 'pelajaran/03-index.html'
        path.write_text(path.read_text(encoding='utf-8').replace('href="../index.html"', 'href="01-terminal.html"'), encoding='utf-8')
        self.fails('pelajaran/03-index.html', 'daftar pelajaran')

    def test_theme_button_and_contents_missing(self):
        self.replace('pelajaran/03-index.html', 'id="tema"', 'id="warna"')
        self.replace('pelajaran/03-index.html', '<ol id="toc"></ol>', '')
        self.fails('pelajaran/03-index.html', 'id="tema"')
        self.fails('pelajaran/03-index.html', 'id="toc"')


if __name__ == '__main__':
    unittest.main()
