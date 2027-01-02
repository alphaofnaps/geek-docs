// Perilaku bersama semua halaman: mode warna, waktu baca, daftar isi, kuis, ikon salin, daftar periksa, alamat unduhan, simpanan offline, daftar kursus, pencarian, pembacaan suara, navigasi laptop, bar navigasi HP, dan baca cepat.
// Dimuat di <head> tanpa defer, agar pilihan warna terpasang sebelum halaman digambar.
(() => {
  const root = document.documentElement;
  const siteAddress = new URL('..', document.currentScript.src).href.slice(0, -1);
  try {
    const savedTheme = localStorage.getItem('tema');
    if (savedTheme) root.dataset.tema = savedTheme;
  } catch {}

  const $ = id => document.getElementById(id);
  const createElement = (tag, className, text) => {
    const e = document.createElement(tag);
    if (className) e.className = className;
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const svg = (size, shapes) =>
    `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${shapes}</svg>`;

  function setupTheme() {
    const button = $('tema');
    if (!button) return;
    const systemDark = matchMedia('(prefers-color-scheme:dark)');
    const isDark = () => root.dataset.tema ? root.dataset.tema === 'gelap' : systemDark.matches;
    const moon = svg(20, '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>');
    const sun = svg(20, '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/>');
    const updateButton = () => {
      const name = isDark() ? 'Ganti ke mode terang' : 'Ganti ke mode gelap';
      button.title = name;
      button.setAttribute('aria-label', name);
      button.innerHTML = isDark() ? sun : moon;
    };
    button.onclick = () => {
      const nextDark = !isDark();
      // Pilihan yang sama dengan perangkat tidak disimpan, jadi halaman kembali mengikuti perangkat.
      if (nextDark === systemDark.matches) delete root.dataset.tema;
      else root.dataset.tema = nextDark ? 'gelap' : 'terang';
      try {
        if (root.dataset.tema) localStorage.setItem('tema', root.dataset.tema);
        else localStorage.removeItem('tema');
      } catch {}
      updateButton();
    };
    systemDark.addEventListener('change', updateButton);
    updateButton();
  }

  // Perkiraan dengan 200 kata per menit, dibulatkan ke 5 menit. Latihan dan kuis butuh waktu tambahan.
  function setupReadingTime() {
    const info = document.querySelector('body:not(.sheet) article > header > .meta');
    if (!info) return;
    const text = [...document.querySelectorAll('section:not(#kuis)')].map(section => section.textContent).join(' ');
    const minutes = Math.max(5, Math.round(text.split(/\s+/).length / 200 / 5) * 5);
    info.append(` · Waktu baca sekitar ${minutes} menit, di luar latihan dan kuis`);
  }

  // Soal ditulis sebagai JSON di bagian Kuis: [pertanyaan, [pilihan, ...], indeks jawaban benar, penjelasan].
  function setupQuiz() {
    const data = document.querySelector('#kuis script[type="application/json"]');
    if (!data) return;
    const container = createElement('div');
    data.after(container);
    showQuestions(container, JSON.parse(data.textContent).map((question, index) => ({ question, number: index + 1 })));
  }

  // Skor dihitung dari jawaban pertama tiap soal, dan hilang saat halaman ditutup.
  function showQuestions(container, items) {
    const result = createElement('div', 'quiz-result'), score = createElement('p');
    const wrong = [];
    let answered = 0, finished = 0;
    score.setAttribute('role', 'status');
    result.append(score);
    const updateScore = () => {
      const correct = `${answered - wrong.length} benar pada jawaban pertama`;
      if (finished < items.length) {
        score.textContent = `Terjawab ${answered} dari ${items.length} soal, ${correct}.`;
        return;
      }
      score.textContent = `Selesai: ${correct} dari ${items.length} soal.`;
      if (!wrong.length) return;
      const retryButton = createElement('button', '', `Ulangi yang salah (${wrong.length})`);
      retryButton.type = 'button';
      retryButton.onclick = () => {
        showQuestions(container, items.filter(item => wrong.includes(item)));
        container.querySelector('button').focus();
      };
      result.append(retryButton);
    };
    container.replaceChildren();
    items.forEach(item => {
      const [question, options, correctIndex, explanation] = item.question;
      let isFirstAnswer = true;
      const questionBox = createElement('div', 'q');
      const feedback = createElement('div', 'fb');
      feedback.setAttribute('aria-live', 'polite');
      const buttons = options.map(text => createElement('button', 'opt', text));
      buttons.forEach((option, optionIndex) => {
        option.type = 'button';
        option.onclick = () => {
          const isCorrect = optionIndex === correctIndex;
          option.classList.add(isCorrect ? 'ok' : 'no');
          (isCorrect ? buttons : [option]).forEach(other => { other.disabled = true; });
          feedback.textContent = isCorrect ? 'Benar. ' + explanation : 'Belum tepat. Coba lagi.';
          if (isFirstAnswer) {
            isFirstAnswer = false;
            answered += 1;
            if (!isCorrect) wrong.push(item);
          }
          if (isCorrect) finished += 1;
          updateScore();
        };
      });
      questionBox.append(createElement('b', '', `${item.number}. ${question}`), ...buttons, feedback);
      container.append(questionBox);
    });
    container.append(result);
  }

  // Daftar isi dibentuk dari h2 tiap section dan h3 di dalamnya, sampai tanda titik dua.
  function setupContents() {
    const toc = $('toc');
    if (!toc) return;
    const createLink = (id, text, className) => {
      const a = createElement('a', className, text);
      a.href = '#' + id;
      return a;
    };
    document.querySelectorAll('section').forEach(section => {
      const li = createElement('li');
      li.append(createLink(section.id, section.querySelector('h2').textContent));
      section.querySelectorAll('h3').forEach(heading => li.append(createLink(heading.id, heading.textContent.split(':')[0], 'sub')));
      toc.append(li);
    });

    const wideScreen = matchMedia('(min-width:861px) and (min-height:501px)');
    const updateOpen = () => { $('isi').open = wideScreen.matches; };
    wideScreen.addEventListener('change', updateOpen);
    updateOpen();
    setupContentsHighlight(toc, wideScreen);
  }

  // Tautan daftar isi yang menunjuk bagian yang sedang dibaca.
  function findCurrentLink(links) {
    if (innerHeight + scrollY >= root.scrollHeight - 2) return links[links.length - 1];
    return links.filter(a => $(a.hash.slice(1)).getBoundingClientRect().top < innerHeight * .35).pop() || links[0];
  }

  // Di laptop, daftar isi menandai bagian yang sedang dibaca dan ikut bergeser.
  function setupContentsHighlight(toc, wideScreen) {
    const panel = $('daftar');
    const links = [...toc.querySelectorAll('a')];
    const highlightCurrent = () => {
      if (!wideScreen.matches || !links.length) return;
      const current = findCurrentLink(links);
      if (current.classList.contains('now')) return;
      links.forEach(a => {
        a.classList.toggle('now', a === current);
        if (a === current) a.setAttribute('aria-current', 'location');
        else a.removeAttribute('aria-current');
      });
      const currentBox = current.getBoundingClientRect(), panelBox = panel.getBoundingClientRect();
      const headHeight = panel.querySelector('.side-nav')?.offsetHeight || 40;
      if (currentBox.top < panelBox.top + headHeight || currentBox.bottom > panelBox.bottom - 40) panel.scrollTop += currentBox.top - panelBox.top - panelBox.height / 2;
    };
    addEventListener('scroll', highlightCurrent, { passive: true });
    wideScreen.addEventListener('change', highlightCurrent);
    highlightCurrent();
  }

  function createCopyButton(source, name) {
    const copyIcon = svg(16, '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/>');
    const copiedIcon = svg(16, '<path d="M5 13l4 4L19 7"/>');
    const failedIcon = svg(16, '<path d="M6 6l12 12M18 6 6 18"/>');
    const copyButton = createElement('button');
    copyButton.type = 'button';
    const show = (className, icon, label) => {
      copyButton.className = className;
      copyButton.innerHTML = icon;
      copyButton.title = label;
      copyButton.setAttribute('aria-label', label);
    };
    const showDefault = () => show('copy-button', copyIcon, name);
    let resetTimer;
    copyButton.onclick = async () => {
      try {
        await navigator.clipboard.writeText(source.textContent);
        show('copy-button copied', copiedIcon, 'Tersalin');
      } catch {
        show('copy-button failed', failedIcon, 'Gagal menyalin');
      }
      clearTimeout(resetTimer);
      resetTimer = setTimeout(showDefault, 1500);
    };
    showDefault();
    return copyButton;
  }

  // Ikon salin muncul untuk <code> di kolom pertama tabel .commands, tidak untuk <kbd> dan <samp>.
  function setupCommandCopy() {
    document.querySelectorAll('.commands td:first-child').forEach(cell => {
      const code = cell.querySelector('code');
      if (!code) return;
      const wrapper = createElement('div', 'command-cell'), text = createElement('span', 'command-text');
      text.append(...cell.childNodes);
      wrapper.append(text, createCopyButton(code, 'Salin perintah'));
      cell.append(wrapper);
    });
  }

  // Blok dengan baris "$ " mencampur perintah dan hasilnya, jadi tidak diberi ikon salin.
  function setupCodeCopy() {
    document.querySelectorAll('body:not(.sheet) .content pre').forEach(pre => {
      if (/^\$ /m.test(pre.textContent)) return;
      const wrapper = createElement('div', 'code-block');
      pre.replaceWith(wrapper);
      wrapper.append(pre, createCopyButton(pre, 'Salin kode'));
    });
  }

  // Centang tidak disimpan, jadi pemakaian berikutnya mulai bersih.
  function setupChecklists() {
    document.querySelectorAll('.checklist > li').forEach(li => {
      const box = createElement('input');
      box.type = 'checkbox';
      box.autocomplete = 'off';
      box.setAttribute('aria-label', li.textContent.trim());
      li.prepend(box);
      li.addEventListener('click', event => {
        if (event.target.closest('a,button,input,pre') || !getSelection().isCollapsed) return;
        box.checked = !box.checked;
      });
    });
  }

  // Perintah unduh memuat alamat situs yang sedang dibuka, jadi berlaku di localhost dan di subfolder GitHub Pages.
  function setupSiteAddress() {
    document.querySelectorAll('.site-address').forEach(e => { e.textContent = siteAddress; });
  }

  // Halaman disimpan oleh sw.js agar bisa dibaca tanpa internet.
  function setupOffline() {
    if (!('serviceWorker' in navigator)) return;
    addEventListener('load', async () => {
      try {
        await navigator.serviceWorker.register(siteAddress + '/sw.js');
        const registration = await navigator.serviceWorker.ready;
        registration.active.postMessage('sync');
        // Hanya di aplikasi terpasang, karena sebagian browser menampilkan permintaan izin.
        if (matchMedia('(display-mode:standalone)').matches) await navigator.storage.persist();
      } catch {}
    });
  }

  // Pelajaran yang terakhir dibuka: satu alamat per kursus dan satu untuk semua, di perangkat Murid.
  function readLastLesson(course) {
    try {
      // Catatan dari sebelum ada beberapa kursus, saat semua pelajaran milik Sudut Dapur.
      const oldPath = localStorage.getItem('pelajaran-terakhir');
      if (oldPath?.startsWith('lessons/')) {
        localStorage.setItem('pelajaran-terakhir', `sudut-dapur/${oldPath}`);
        localStorage.setItem('pelajaran-terakhir/sudut-dapur', `sudut-dapur/${oldPath}`);
      }
      return localStorage.getItem(course ? `pelajaran-terakhir/${course}` : 'pelajaran-terakhir') || '';
    } catch {
      return '';
    }
  }

  // Daftar pelajaran menautkan pelajaran yang terakhir dibuka di kursusnya.
  function setupLastLesson() {
    const path = (location.origin + location.pathname).slice(siteAddress.length + 1), course = path.split('/')[0];
    // Pelajaran yang tidak tampil di daftar tidak menggantikan catatan ini.
    if (document.body.matches('.unlisted')) return;
    if (path.startsWith(`${course}/lessons/`)) {
      // Catatan lama dipindahkan dulu, supaya tidak tertimpa.
      readLastLesson();
      try {
        localStorage.setItem('pelajaran-terakhir', path);
        localStorage.setItem(`pelajaran-terakhir/${course}`, path);
      } catch {}
      return;
    }
    if (!document.querySelector('main > ol')) return;
    const box = createElement('p', 'last-lesson');
    const update = () => {
      const lastPath = readLastLesson(course);
      const listed = [...document.querySelectorAll('main li > a')].find(a => `${course}/${a.getAttribute('href')}` === lastPath);
      if (!listed) return;
      const a = createElement('a', '', `Lanjutkan: ${listed.parentElement.id.slice(1)}. ${listed.textContent}`);
      a.href = listed.href;
      box.replaceChildren(a);
      document.querySelector('main h2').before(box);
    };
    update();
    // Tombol kembali bisa menampilkan halaman lama tanpa memuatnya ulang.
    addEventListener('pageshow', event => { if (event.persisted) update(); });
  }

  // Di daftar kursus, kursus yang terakhir dibaca tampil paling atas, dan setiap kursus menunjukkan progresnya.
  // Tanpa JavaScript, atau jika daftar pelajarannya gagal dibaca, daftar kursus tampil apa adanya.
  function setupCourseList() {
    const main = document.querySelector('main'), list = main?.querySelector('.courses');
    if (!list) return;
    const original = [...main.children].slice(1).map(element => element.cloneNode(true));
    const update = async () => {
      const courses = await Promise.all([...original.find(e => e.matches('.courses')).children].map(readCourse)).catch(() => undefined);
      if (!courses?.length) return;
      const lastPath = readLastLesson();
      const current = courses.find(course => course.last && course.last.path === lastPath) || courses[0];
      const others = courses.filter(course => course !== current);
      const elements = [createCurrentCourse(current)];
      if (others.length) {
        const otherList = createElement('ul', 'courses');
        otherList.append(...others.map(course => {
          const row = course.row.cloneNode(true);
          row.append(createCourseProgress(course));
          return row;
        }));
        elements.push(createElement('h2', '', 'Kursus lain'), otherList);
      }
      while (main.children.length > 1) main.lastElementChild.remove();
      main.append(...elements);
    };
    update();
    addEventListener('pageshow', event => { if (event.persisted) update(); });
  }

  async function readCourse(row) {
    const listAddress = `${siteAddress}/${row.querySelector('a').getAttribute('href')}`;
    const page = await readPage(listAddress), lastPath = readLastLesson(row.id);
    const lessons = [...page.querySelectorAll('main li[id^=p]')].map(li => {
      const a = li.querySelector('a');
      return { number: Number(li.id.slice(1)), title: a?.textContent, path: a && `${row.id}/${a.getAttribute('href')}` };
    });
    return { row, listAddress, lessons, last: lessons.find(lesson => lesson.path && lesson.path === lastPath) };
  }

  // Progres adalah letak pelajaran terakhir di dalam jalur, karena situs tidak mencatat pelajaran mana yang selesai.
  function createCourseProgress({ lessons, last }) {
    const box = createElement('div', 'course-progress'), bar = createElement('progress');
    const text = last ? `Pelajaran ${last.number} dari ${lessons.length}` : 'Belum dimulai';
    bar.max = lessons.length;
    bar.value = last ? last.number : 0;
    bar.setAttribute('aria-label', 'Progres');
    box.append(bar, createElement('span', 'meta', text));
    return box;
  }

  function createCurrentCourse(course) {
    const { row, lessons, last, listAddress } = course, written = lessons.filter(lesson => lesson.path);
    const section = createElement('section', 'current-course'), content = createElement('div'), links = createElement('p', 'course-links');
    section.id = row.id;
    const link = (className, text, address) => {
      const a = createElement('a', className, text);
      a.href = address;
      return a;
    };
    const lessonLink = ({ number, title, path }) => link('', `${number}. ${title}`, `${siteAddress}/${path}`);
    const start = last || written[0], next = written.filter(lesson => lesson.number > (last ? last.number : 0)).slice(0, 3);
    content.append(createElement('p', 'course-label', last ? 'Terakhir dibaca' : 'Mulai dari sini'),
      createElement('h1', '', last ? `${last.number}. ${last.title}` : 'Cerita pertamamu'));
    if (!last) content.append(row.querySelector('p').cloneNode(true));
    content.append(createCourseProgress(course));
    if (start) links.append(link('main-action', last ? 'Lanjutkan membaca' : `Mulai pelajaran ${start.number}`, `${siteAddress}/${start.path}`));
    links.append(link('', `Lihat ${lessons.length} pelajaran`, listAddress));
    content.append(links);
    if (next.length) {
      const nextList = createElement('ul', 'next-lessons');
      nextList.append(...next.map(lesson => {
        const li = createElement('li');
        li.append(lessonLink(lesson));
        return li;
      }));
      content.append(createElement('p', 'meta', last ? 'Sesudah ini' : 'Pelajaran pertama'), nextList);
    }
    section.append(row.querySelector('.cover').cloneNode(true), content);
    return section;
  }

  // Pencarian membaca halaman yang tersimpan, jadi tetap jalan tanpa internet. Isinya baru dibaca saat pertama dibuka.
  function setupSearch() {
    const themeButton = $('tema');
    if (!themeButton || !window.HTMLDialogElement) return;
    const openButton = createElement('button', 'search-button');
    openButton.type = 'button';
    openButton.title = 'Cari (tekan /)';
    openButton.setAttribute('aria-label', 'Cari');
    openButton.innerHTML = svg(20, searchShape);
    themeButton.before(openButton);

    const dialog = createElement('dialog', 'search'), bar = createElement('div', 'search-bar');
    const input = createElement('input'), closeButton = createElement('button', '', 'Tutup');
    const status = createElement('p', 'meta'), results = createElement('ol');
    dialog.setAttribute('aria-label', 'Cari di semua pelajaran');
    input.type = 'search';
    input.placeholder = 'Cari di semua pelajaran';
    input.setAttribute('aria-label', 'Kata yang dicari');
    input.autocomplete = 'off';
    closeButton.type = 'button';
    status.setAttribute('role', 'status');
    bar.append(input, closeButton);
    dialog.append(bar, status, results);
    document.body.append(dialog);

    let entries, typingTimer;
    const update = () => {
      if (!entries) return;
      const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
      const isReady = words.join('').length >= 2;
      const found = isReady ? findEntries(entries, words) : [];
      results.replaceChildren(...found.slice(0, 30).map(entry => createResult(entry, words)));
      status.textContent = !isReady ? 'Ketik minimal dua huruf.'
        : !found.length ? 'Tidak ada yang cocok. Coba kata lain atau lebih sedikit kata.'
        : found.length > 30 ? `30 teratas dari ${found.length} hasil. Tambah kata untuk mempersempit.`
        : `${found.length} hasil.`;
    };
    const open = async () => {
      if (dialog.open) return;
      dialog.showModal();
      input.select();
      if (entries) return;
      status.textContent = 'Menyiapkan pencarian...';
      try {
        const { found, missing } = await readAllPages();
        // Jika ada yang gagal dibaca, coba lagi saat pencarian dibuka berikutnya.
        entries = found;
        update();
        if (missing) {
          status.textContent += ` ${missing} halaman belum tersimpan dan tidak ikut dicari.`;
          dialog.addEventListener('close', () => { entries = undefined; }, { once: true });
        }
      } catch {
        status.textContent = 'Pencarian belum bisa dipakai. Sambungkan internet, lalu buka lagi.';
      }
    };
    openButton.onclick = open;
    closeButton.onclick = () => dialog.close();
    input.oninput = () => {
      clearTimeout(typingTimer);
      typingTimer = setTimeout(update, 150);
    };
    dialog.onclick = event => { if (event.target === dialog || event.target.closest('a')) dialog.close(); };
    addEventListener('keydown', event => {
      if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey || event.target.closest?.('input,textarea')) return;
      event.preventDefault();
      open();
    });
    return open;
  }

  async function readPage(address) {
    const saved = window.caches && await caches.match(address).catch(() => undefined);
    const response = saved || await fetch(address);
    if (!response.ok) throw new Error(address);
    return new DOMParser().parseFromString(await response.text(), 'text/html');
  }

  async function readAllPages() {
    const courseList = await readPage(siteAddress + '/index.html');
    const pages = await Promise.all([...courseList.querySelectorAll('.courses a')].map(async course => {
      const listAddress = `${siteAddress}/${course.getAttribute('href')}`, list = await readPage(listAddress);
      // Pelajaran yang tidak tampil di daftar ditautkan di <head>.
      return [...list.querySelectorAll('main li > a'), ...list.querySelectorAll('link[rel=help]')]
        .map(a => ({ a, courseTitle: course.textContent, address: new URL(a.getAttribute('href'), listAddress).href }));
    }));
    const found = [];
    let missing = 0;
    await Promise.all(pages.flat().map(async ({ a, courseTitle, address }, order) => {
      const row = a.closest('li');
      const pageTitle = row ? a.textContent : a.title;
      const label = !row ? 'Cerita Tambahan:' : `${row.id.startsWith('l') ? 'Lembar Ringkasan' : 'Pelajaran'} ${row.id.slice(1)}.`;
      const page = `${courseTitle} · ${label} ${pageTitle}`;
      const description = row?.querySelector('div')?.textContent || '';
      try {
        const sections = splitIntoSections(await readPage(address));
        found.push({ order, page, title: pageTitle, text: description, address, isPage: true });
        sections.forEach(({ id, title, text }) => found.push({ order, page, title, text, address: `${address}#${id}` }));
      } catch {
        missing += 1;
      }
    }));
    // Urutan daftar pelajaran dipakai jika dua hasil sama kuat.
    found.sort((a, b) => a.order - b.order);
    found.forEach(entry => {
      entry.lowerTitle = entry.title.toLowerCase();
      entry.lowerText = entry.text.toLowerCase();
    });
    return { found, missing };
  }

  // Satu butir per h2 dan h3. Kuis tidak ikut, agar jawabannya tidak terlihat di hasil.
  function splitIntoSections(page) {
    const sections = [];
    page.querySelectorAll('section:not(#kuis)').forEach(section => {
      let current;
      const start = (id, heading) => {
        current = { id, title: heading.textContent.trim(), text: '' };
        sections.push(current);
      };
      const walker = page.createTreeWalker(section, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        if (node.nodeType === Node.TEXT_NODE) {
          if (current && !node.parentElement.closest('h2,h3,script')) current.text += node.data;
        } else if (node.matches('h2')) start(section.id, node);
        else if (node.matches('h3[id]')) start(node.id, node);
        else if (current && !node.matches('a,b,i,em,strong,code,kbd,samp')) current.text += ' ';
      }
    });
    sections.forEach(section => { section.text = section.text.replace(/\s+/g, ' ').trim(); });
    return sections;
  }

  // Awal kata harus cocok: "trans" menemukan "transaction", tetapi "action" tidak.
  const wordStart = (words, flags) =>
    new RegExp(`(^|[^\\p{L}\\p{N}])(${words.map(word => word.replace(/[\\^$.*+?()[\]{}|/]/g, '\\$&')).join('|')})`, flags);

  // Semua kata harus ada. Judul halaman paling atas, lalu judul bagian, lalu isi yang paling sering menyebutnya.
  function findEntries(entries, words) {
    const patterns = words.map(word => wordStart([word], 'gu'));
    const count = (text, pattern) => (text.match(pattern) || []).length;
    return entries.map(entry => {
      if (!words.every(word => entry.lowerTitle.includes(word) || entry.lowerText.includes(word))) return { score: 0 };
      const inTitle = patterns.map(pattern => count(entry.lowerTitle, pattern));
      const inText = patterns.map(pattern => count(entry.lowerText, pattern));
      if (!words.every((_, i) => inTitle[i] || inText[i])) return { score: 0 };
      const isTitleMatch = inTitle.every(Boolean);
      return { entry, score: (isTitleMatch ? entry.isPage ? 20000 : 10000 : 0) + Math.min(...inText.map((n, i) => n + inTitle[i])) };
    }).filter(({ score }) => score).sort((a, b) => b.score - a.score).map(({ entry }) => entry);
  }

  function createResult(entry, words) {
    const pattern = wordStart(words, 'giu');
    const highlight = (element, text) => {
      let end = 0;
      for (const match of text.matchAll(pattern)) {
        const start = match.index + match[1].length;
        element.append(text.slice(end, start), createElement('mark', '', match[2]));
        end = start + match[2].length;
      }
      element.append(text.slice(end));
      return element;
    };
    const li = createElement('li'), a = createElement('a');
    a.href = entry.address;
    a.append(highlight(createElement('b'), entry.title), createElement('span', 'meta', entry.page));
    // Cuplikan dimulai di awal kata, sedikit sebelum kata yang cocok.
    const from = entry.text.lastIndexOf(' ', Math.max(0, entry.text.search(pattern) - 40)) + 1, to = from + 160;
    const snippet = (from ? '…' : '') + entry.text.slice(from, to) + (to < entry.text.length ? '…' : '');
    if (entry.text) a.append(highlight(createElement('span'), snippet));
    li.append(a);
    return li;
  }

  // Suara berasal dari perangkat Murid, jadi pelajaran bisa didengar tanpa internet jika suara Indonesia sudah terpasang.
  function setupSpeech() {
    const content = document.querySelector('body:not(.sheet) article > .content');
    if (!content || !('speechSynthesis' in window)) return;
    const items = [...content.querySelectorAll('h2,h3,h4,p,li,tr,pre,.quote,svg[role="img"]')]
      .filter(element => !element.closest('#kuis,#sumber,details'))
      .map(element => ({ element, sentences: splitIntoSentences(speechTextOf(element)) }))
      .filter(item => item.sentences.length);
    if (!items.length) return;

    const player = createSpeechPlayer(items);
    items.forEach(({ element }, index) => {
      if (!element.matches('h2,h3')) return;
      const button = createIconButton('listen-button', 'Dengarkan mulai dari sini', '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>');
      button.onclick = event => player.start(index, event);
      element.append(' ', button);
    });
    return player.close;
  }

  function createIconButton(className, label, shapes) {
    const button = createElement('button', className);
    button.type = 'button';
    button.title = label;
    button.setAttribute('aria-label', label);
    button.innerHTML = svg(18, shapes);
    return button;
  }

  // Kode hanya diumumkan. Baris tabel dibaca dengan nama kolomnya.
  function speechTextOf(element) {
    if (element.matches('pre')) return 'Lihat contoh kode di layar.';
    if (element.matches('svg')) return `Gambar: ${element.getAttribute('aria-label')}`;
    if (element.matches('tr')) return speechTextOfRow(element);
    const copy = element.cloneNode(true);
    copy.querySelectorAll('pre,button').forEach(e => e.remove());
    // Nama Tokoh tampil di baris atau kolom sendiri, jadi perlu jeda sebelum ucapannya.
    if (element.matches('.quote,.talk > li')) copy.querySelector('b')?.append('. ');
    return copy.textContent;
  }

  function speechTextOfRow(row) {
    const cells = [...row.cells];
    if (cells.every(cell => cell.matches('th'))) return '';
    const headings = [...row.closest('table').rows[0].cells];
    let column = 0;
    return cells.map(cell => {
      const heading = cell.colSpan === 1 && headings[column]?.matches('th') ? headings[column].textContent.trim() : '';
      column += cell.colSpan;
      const text = cell.textContent.trim();
      if (!text) return '';
      return `${heading ? heading + ': ' : ''}${text}${/[.!?]$/.test(text) ? '' : '.'}`;
    }).join(' ');
  }

  // Per kalimat, karena jeda bawaan browser di Android tidak andal: lanjut berarti mengulang kalimat terakhir.
  const splitIntoSentences = text =>
    text.replace(/\s+/g, ' ').trim().match(/\S.*?(?:[.!?]["”')]*(?= |$)|$)/g) || [];

  // Menjaga layar HP tetap menyala. Browser boleh menolak, dan melepasnya sendiri saat halaman ditinggalkan.
  function createScreenLock() {
    let wanted = false, lock;
    return async on => {
      wanted = on;
      if (!on) {
        lock?.release().catch(() => {});
        lock = undefined;
        return;
      }
      if (lock && !lock.released) return;
      try {
        const newLock = await navigator.wakeLock.request('screen');
        if (wanted && (!lock || lock.released)) lock = newLock;
        else newLock.release();
      } catch {}
    };
  }

  function createSpeechPlayer(items) {
    const speeds = [0.75, 1, 1.25, 1.5, 2];
    let speed = 1.25;
    try {
      const savedSpeed = Number(localStorage.getItem('kecepatan-suara'));
      if (speeds.includes(savedSpeed)) speed = savedSpeed;
    } catch {}

    const pauseIcon = '<path d="M8 5v14M16 5v14"/>', playIcon = '<path d="M7 4v16l13-8z"/>';
    const bar = createElement('div', 'speech-bar');
    const controls = createElement('div', 'speech-controls');
    const notice = createElement('p');
    const backButton = createIconButton('', 'Mundur satu paragraf', '<path d="M18 5v14L8 12zM6 5v14"/>');
    const playButton = createIconButton('', 'Jeda', pauseIcon);
    const nextButton = createIconButton('', 'Maju satu paragraf', '<path d="M6 5v14l10-7zM18 5v14"/>');
    const closeButton = createIconButton('', 'Tutup', '<path d="M6 6l12 12M18 6 6 18"/>');
    const speedSelect = createElement('select');
    speedSelect.setAttribute('aria-label', 'Kecepatan suara');
    speeds.forEach(value => {
      const option = createElement('option', '', `${String(value).replace('.', ',')}×`);
      option.value = value;
      option.selected = value === speed;
      speedSelect.append(option);
    });
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Pembacaan pelajaran');
    bar.hidden = true;
    notice.setAttribute('role', 'status');
    controls.append(backButton, playButton, nextButton, speedSelect, closeButton);
    bar.append(notice, controls);
    document.body.append(bar);

    let index = 0, sentence = 0, playing = false, following = true;
    let turn = 0;  // Bertambah setiap kali suara dihentikan, agar kabar dari kalimat lama diabaikan.
    let utterance, timer, startButton;
    const keepScreenOn = createScreenLock();

    // Sebagian Android memakai kode bahasa lama "in" atau garis bawah, misalnya in_ID.
    const findVoice = () => {
      const voices = speechSynthesis.getVoices().filter(voice => /^(id|in)([-_]|$)/i.test(voice.lang));
      return voices.find(voice => voice.localService) || voices[0];
    };

    // Daftar suara bisa baru terisi sesaat setelah halaman dibuka.
    const waitForVoice = async () => {
      for (let i = 0; i < 20 && !findVoice(); i++) await new Promise(resolve => { setTimeout(resolve, 100); });
      return findVoice();
    };

    const setPlaying = value => {
      playing = value;
      const name = playing ? 'Jeda' : 'Lanjutkan';
      playButton.title = `${name} (Spasi)`;
      playButton.setAttribute('aria-label', name);
      playButton.innerHTML = svg(18, playing ? pauseIcon : playIcon);
      keepScreenOn(playing);
    };

    const silence = () => {
      turn += 1;
      clearTimeout(timer);
      speechSynthesis.cancel();
    };

    const pause = () => {
      silence();
      setPlaying(false);
    };

    const showNotice = problem => {
      pause();
      notice.textContent = `${problem} Di Android, buka Setelan, cari "text-to-speech", lalu pasang data suara Bahasa Indonesia. Setelah itu, tutup dan buka lagi browsermu.`;
    };

    const showPosition = () => {
      const { element } = items[index];
      document.querySelector('.speaking')?.classList.remove('speaking');
      element.classList.add('speaking');
      if (!following) return;
      const box = element.getBoundingClientRect(), navHeight = document.querySelector('.reading-nav:not(.tucked)')?.offsetHeight || 0;
      const bottom = innerHeight - bar.offsetHeight - navHeight;
      if (box.top >= 40 && box.bottom <= bottom - 20) return;
      const top = scrollY + box.top - Math.max(40, (bottom - box.height) / 3);
      scrollTo({ top, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
    };

    const close = () => {
      const hadFocus = bar.contains(document.activeElement);
      pause();
      bar.hidden = true;
      root.classList.remove('has-speech-bar');
      document.querySelector('.speaking')?.classList.remove('speaking');
      if (hadFocus) startButton.focus({ preventScroll: true });
    };

    const speak = async () => {
      silence();
      const currentTurn = turn;
      notice.textContent = '';
      setPlaying(true);
      const voice = findVoice() || await waitForVoice();
      if (currentTurn !== turn) return;
      if (!voice) {
        showNotice('Suara Bahasa Indonesia belum ada di perangkat ini.');
        return;
      }
      utterance = new SpeechSynthesisUtterance(items[index].sentences[sentence]);
      utterance.voice = voice;
      utterance.lang = voice.lang;
      utterance.rate = speed;
      utterance.onend = () => {
        if (currentTurn !== turn) return;
        sentence += 1;
        if (sentence === items[index].sentences.length) {
          if (index === items.length - 1) {
            close();
            return;
          }
          index += 1;
          sentence = 0;
          showPosition();
        }
        speak();
      };
      utterance.onerror = event => {
        if (currentTurn !== turn) return;
        if (/^(interrupted|canceled)$/.test(event.error)) pause();
        else showNotice('Suara gagal diputar.');
      };
      // Sebagian browser menelan ucapan yang dikirim tepat setelah cancel().
      timer = setTimeout(() => speechSynthesis.speak(utterance), 50);
    };

    const move = step => {
      const target = index + step;
      if (target >= items.length) {
        close();
        return;
      }
      index = Math.max(0, target);
      sentence = 0;
      following = true;
      showPosition();
      if (playing) speak();
    };

    backButton.onclick = () => move(-1);
    nextButton.onclick = () => move(1);
    closeButton.title = 'Tutup (Esc)';
    closeButton.onclick = close;
    const toggle = () => {
      if (playing) {
        pause();
        return;
      }
      following = true;
      showPosition();
      speak();
    };
    playButton.onclick = toggle;
    setupPlayerKeys(bar, toggle, close);
    speedSelect.onchange = () => {
      speed = Number(speedSelect.value);
      try { localStorage.setItem('kecepatan-suara', speed); } catch {}
      following = true;
      showPosition();
      if (playing) speak();
    };

    // Halaman berhenti mengikuti suara begitu Murid menggulir atau melompat sendiri.
    const stopFollowing = () => { following = false; };
    addEventListener('wheel', stopFollowing, { passive: true });
    addEventListener('touchmove', stopFollowing, { passive: true });
    addEventListener('hashchange', stopFollowing);
    addEventListener('keydown', event => {
      if (!event.target.closest?.('select') && /^(Arrow(Up|Down)|Page(Up|Down)|Home|End)$/.test(event.key)) stopFollowing();
    });
    document.addEventListener('visibilitychange', () => { if (document.hidden && playing) pause(); });
    // Tanpa ini, sebagian browser tetap bersuara setelah pindah halaman.
    addEventListener('pagehide', () => { if (playing) pause(); });
    speechSynthesis.getVoices();

    return {
      close: () => { if (!bar.hidden) close(); },
      start(itemIndex, event) {
        index = itemIndex;
        sentence = 0;
        startButton = event.currentTarget;
        following = true;
        bar.hidden = false;
        root.classList.add('has-speech-bar');
        releaseStartButton(event, playButton);
        showPosition();
        speak();
      },
    };
  }

  // Pelajaran terakhir menautkan daftar pelajaran, yang sudah punya tautan sendiri.
  const findNextLesson = () => document.querySelector('.pager a:last-child:not([href*="index.html"])');

  const searchShape = '<circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/>';
  const homeShape = '<path d="M3 11l9-8 9 8M5 9.5V21h14V9.5M10 21v-6h4v6"/>';

  // Di laptop, daftar pelajaran, pencarian, dan pelajaran berikutnya menempel sebaris di atas daftar isi.
  function setupSideNav(openSearch) {
    const home = document.querySelector('#daftar > .home'), next = findNextLesson();
    if (!home) return;
    const nav = createElement('div', 'side-nav');
    home.before(nav);
    nav.append(home);
    // Dua tombol pertama hanya ikon, agar sisa kolom yang sempit cukup untuk judul pelajaran berikutnya.
    home.innerHTML = svg(18, homeShape);
    home.title = 'Daftar pelajaran';
    home.setAttribute('aria-label', 'Daftar pelajaran');
    if (openSearch) {
      const button = createElement('button');
      button.type = 'button';
      button.title = 'Cari (tekan /)';
      button.setAttribute('aria-label', 'Cari');
      button.setAttribute('aria-keyshortcuts', '/');
      button.innerHTML = svg(18, searchShape);
      button.onclick = openSearch;
      nav.append(button);
    }
    if (next) {
      const link = createElement('a', 'next-lesson'), title = next.lastChild.textContent.trim();
      link.href = next.href;
      link.title = `Berikutnya: ${title}`;
      link.setAttribute('aria-label', link.title);
      link.append(createElement('span', '', title.replace(/^\d+\. /, '')), ' →');
      nav.append(link);
    }
  }

  // Selama bar pemutar terbuka, Spasi menjeda atau melanjutkan, dan Esc menutupnya.
  function setupPlayerKeys(bar, toggle, close) {
    addEventListener('keydown', event => {
      if (bar.hidden || event.ctrlKey || event.metaKey || event.altKey || document.querySelector('dialog[open]')) return;
      if (event.key === 'Escape') close();
      if (event.key !== ' ' || event.target.closest?.('button,input,textarea,select,summary')) return;
      event.preventDefault();
      if (!event.repeat) toggle();
    });
    // Tombol yang diklik dengan mouse tidak menahan fokus, agar Spasi sesudahnya tidak menekannya lagi.
    bar.addEventListener('click', event => {
      if (event.detail && event.target.closest('button')) document.activeElement?.blur();
    });
  }

  // Sesudah pemutar dimulai, fokus pindah dari tombol di judul, agar Spasi menjeda dan bukan memulai ulang.
  function releaseStartButton(event, playButton) {
    if (event.detail) event.currentTarget.blur();
    else playButton.focus({ preventScroll: true });
  }

  // Di HP, bar bawah membuka daftar pelajaran, isi halaman, pencarian, dan pelajaran berikutnya dari tengah bacaan.
  function setupReadingNav(openSearch) {
    const article = document.querySelector('article'), toc = $('toc');
    if (!article || !toc || !openSearch) return;
    const nav = createElement('nav', 'reading-nav');
    nav.setAttribute('aria-label', 'Navigasi bacaan');
    const addItem = (tag, text, shapes) => {
      const item = createElement(tag);
      item.innerHTML = svg(22, shapes);
      item.append(createElement('span', '', text));
      nav.append(item);
      return item;
    };
    const addLink = (source, text, shapes) => { if (source) addItem('a', text, shapes).href = source.href; };
    const addButton = (text, shapes, action) => {
      const button = addItem('button', text, shapes);
      button.type = 'button';
      button.setAttribute('aria-haspopup', 'dialog');
      button.onclick = action;
    };
    const setTucked = tucked => nav.classList.toggle('tucked', tucked);

    addLink(document.querySelector('.topbar a'), 'Daftar', homeShape);
    addButton('Isi', '<path d="M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01"/>', createContentsPanel(toc, () => setTucked(true)));
    addButton('Cari', searchShape, openSearch);
    addLink(findNextLesson(), 'Berikutnya', '<path d="M5 12h14M13 6l6 6-6 6"/>');

    // Pemutar suara ikut masuk ke wadah ini, jadi bar navigasi selalu tepat di atasnya.
    const bars = createElement('div', 'bottom-bars'), speechBar = document.querySelector('.speech-bar');
    bars.append(nav);
    if (speechBar) bars.append(speechBar);
    document.body.append(bars);
    root.classList.add('has-reading-nav');

    setupNavVisibility(article, nav, setTucked);
  }

  // Bar sembunyi saat Murid menggulir ke bawah, dan berganti saat area bacaan diketuk.
  function setupNavVisibility(article, nav, setTucked) {
    // Guliran oleh pembacaan suara, lompatan tautan, atau browser tidak menyembunyikan bar.
    let scrolledByReader = false, hadSelection = false, highest = scrollY;
    const hasSelection = () => !getSelection().isCollapsed;
    addEventListener('pointerdown', () => {
      scrolledByReader = false;
      hadSelection = hasSelection();
    }, { passive: true });
    const markReader = () => { scrolledByReader = true; };
    addEventListener('touchmove', markReader, { passive: true });
    addEventListener('wheel', markReader, { passive: true });
    addEventListener('keydown', event => {
      scrolledByReader = /^(ArrowDown|PageDown|End| )$/.test(event.key) && !event.target.closest?.('.bottom-bars,button,input,select,summary');
    });
    addEventListener('scroll', () => {
      // Pantulan di ujung halaman iPhone tidak dihitung.
      const position = Math.max(0, Math.min(scrollY, root.scrollHeight - innerHeight));
      if (!scrolledByReader || position < highest) highest = position;
      else if (position - highest > 8) setTucked(true);
    }, { passive: true });

    // Dipasang di article karena iPhone tidak meneruskan ketukan pada teks biasa sampai ke document.
    article.addEventListener('click', event => {
      if (hadSelection || hasSelection() || event.target.closest('a,button,input,select,summary,pre,.checklist li')) return;
      highest = scrollY;
      setTucked(!nav.classList.contains('tucked'));
    });
    nav.addEventListener('focusin', event => { if (event.target.matches(':focus-visible')) setTucked(false); });
    addEventListener('pageshow', event => { if (event.persisted) setTucked(false); });
  }

  // Mengembalikan fungsi pembuka panel. onJump dipanggil setelah Murid memilih satu bagian.
  function createContentsPanel(toc, onJump) {
    const dialog = createElement('dialog', 'contents-panel'), bar = createElement('div', 'contents-bar');
    const closeButton = createElement('button', '', 'Tutup');
    const list = toc.cloneNode(true), links = [...list.querySelectorAll('a')];
    list.removeAttribute('id');
    links.forEach(a => {
      a.classList.remove('now');
      a.removeAttribute('aria-current');
    });
    dialog.setAttribute('aria-label', 'Isi halaman');
    // Fokus awal di panel, agar tombol Tutup tidak berbingkai saat dibuka lewat sentuhan.
    dialog.tabIndex = -1;
    dialog.autofocus = true;
    closeButton.type = 'button';
    bar.append(createElement('b', '', 'Isi halaman'), closeButton);
    dialog.append(bar, list);
    document.body.append(dialog);

    dialog.onclick = event => {
      const isJump = event.target.closest('a');
      if (event.target !== dialog && event.target !== closeButton && !isJump) return;
      dialog.close();
      // Browser mengembalikan fokus ke tombol Isi. Itu hanya berguna bagi pemakai keyboard, yang kliknya bernilai detail 0.
      if (isJump || event.detail) document.activeElement?.blur();
      if (isJump) onJump();
    };
    return () => {
      const current = findCurrentLink(links);
      links.forEach(a => {
        a.classList.toggle('now', a === current);
        if (a === current) a.setAttribute('aria-current', 'location');
        else a.removeAttribute('aria-current');
      });
      dialog.showModal();
      list.scrollTop += current.getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight / 2;
    };
  }

  // Penunjuk yang berjalan di bawah kata, pengganti jari. Di kode ia turun per baris, dan berhenti sebelum Kuis.
  function setupQuickReading(closeSpeech) {
    const sections = [...document.querySelectorAll('body:not(.sheet) article > .content > section:not(#kuis,#sumber)')];
    if (!sections.length) return;
    const start = createQuickReader(sections, closeSpeech);
    sections.flatMap(section => [...section.querySelectorAll('h2,h3')]).forEach(heading => {
      const button = createIconButton('quick-button', 'Baca cepat mulai dari sini', '<path d="M4 6h16M4 12h16"/><path d="M4 18h7" stroke-width="4"/>');
      button.onclick = event => start(heading, event);
      heading.append(' ', button);
    });
  }

  // Satu butir per baris teks di layar, termasuk di dalam sel tabel, atau per baris kode. Letaknya dihitung dari awal dokumen.
  function measureLines(sections) {
    const lines = [], codeBlocks = new Set();
    let line, wordCount = 0;
    const hasLetter = word => /[\p{L}\p{N}]/u.test(word);
    const addCode = block => {
      if (codeBlocks.has(block)) return;
      codeBlocks.add(block);
      const box = block.getBoundingClientRect(), style = getComputedStyle(block), height = parseFloat(style.lineHeight);
      const firstTop = box.top + scrollY + parseFloat(style.paddingTop);
      block.textContent.split('\n').forEach((text, i) => {
        if (!text.trim()) return;
        const top = firstTop + i * height, count = text.split(/\s+/).filter(hasLetter).length;
        lines.push({ block, left: box.left + scrollX - 9, top, bottom: top + height, first: wordCount, count });
        wordCount += count;
      });
      line = undefined;
    };
    const addWord = (block, word, box) => {
      const left = box.left + scrollX, right = box.right + scrollX, top = box.top + scrollY, bottom = box.bottom + scrollY;
      const middle = (top + bottom) / 2;
      if (line?.block !== block || left < line.right - 4 || middle < line.top || middle > line.bottom) {
        const frame = block.closest('.scroll');
        line = { block, words: [], left, right, top, bottom, first: wordCount, count: 0, frame, frameScroll: frame?.scrollLeft };
        lines.push(line);
      }
      line.words.push({ left, right });
      line.right = Math.max(line.right, right);
      line.bottom = Math.max(line.bottom, bottom);
      if (!word) return;
      line.count += 1;
      wordCount += 1;
    };
    sections.forEach(section => {
      const walker = document.createTreeWalker(section, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const text = walker.currentNode, parent = text.parentElement;
        if (!text.data.trim() || parent.closest('button,script,svg,details,noscript')) continue;
        if (parent.closest('pre')) {
          addCode(parent.closest('pre'));
          continue;
        }
        const block = parent.closest('td,th') || parent.closest('h2,h3,h4,p,li,.quote,section');
        for (const { 0: word, index } of text.data.matchAll(/\S+/g)) {
          const range = document.createRange();
          range.setStart(text, index);
          range.setEnd(text, index + word.length);
          // Kata yang terpotong di ujung baris punya dua kotak, tetapi dihitung sekali.
          [...range.getClientRects()].filter(box => box.width).forEach((box, i) => addWord(block, i === 0 && hasLetter(word), box));
        }
      }
    });
    return lines;
  }

  // Mengembalikan fungsi yang memulai penunjuk dari satu judul atau subjudul.
  function createQuickReader(sections, closeSpeech) {
    const speeds = [250, 350, 450], wordsPerStep = 3;
    const slowPace = 0.5, minCodeLineTime = 500;  // Kode dan tabel butuh waktu lebih lama daripada kalimat.
    const article = document.querySelector('article');
    const pointer = createElement('div', 'quick-pointer'), bar = createElement('div', 'quick-bar');
    const speedButton = createElement('button');
    const pauseIcon = '<path d="M8 5v14M16 5v14"/>', playIcon = '<path d="M7 4v16l13-8z"/>';
    const playButton = createIconButton('', 'Jeda', pauseIcon);
    const stopButton = createIconButton('', 'Berhenti', '<path d="M6 6l12 12M18 6 6 18"/>');
    speedButton.type = 'button';
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Baca cepat');
    pointer.hidden = bar.hidden = true;
    bar.append(speedButton, playButton, stopButton);
    document.body.append(pointer, bar);

    let speed = speeds[0], remaining = [], lines = [], index = 0, progress = 0;  // progress: 0 sampai 1 di baris ini
    let playing = false, lastTime = 0, frame, hadSelection = false;
    const keepScreenOn = createScreenLock();
    const durationOf = line => {
      const pace = line.block.matches('pre,td,th') ? slowPace : 1;
      return Math.max(Math.max(line.count, 0.5) * 60000 / (speed * pace), line.words ? 0 : minCodeLineTime);
    };

    const showSpeed = () => {
      speedButton.textContent = speed;
      speedButton.title = 'Ganti kecepatan';
      speedButton.setAttribute('aria-label', `Kecepatan ${speed} kata per menit. Ganti`);
    };

    const draw = () => {
      const line = lines[index];
      let { left, top } = line, width = 5, height = line.bottom - line.top;
      if (line.words) {
        const first = Math.floor(progress * line.words.length / wordsPerStep) * wordsPerStep;
        const group = line.words.slice(first, first + wordsPerStep);
        left = group[0].left;
        width = group[group.length - 1].right - left;
        if (line.frame) left -= line.frame.scrollLeft - line.frameScroll;
        top = line.bottom;
        height = 4;
      }
      pointer.style.width = `${width}px`;
      pointer.style.height = `${height}px`;
      pointer.style.transform = `translate(${left}px,${top}px)`;
    };

    // Halaman bergeser saat paragraf berikutnya tidak muat, bukan di setiap baris.
    const follow = isStart => {
      const line = lines[index], limit = innerHeight - 90;
      // Tabel yang lebih lebar dari layar digeser ke samping sampai selnya terlihat.
      if (line.frame) {
        const cell = line.block.getBoundingClientRect(), frame = line.frame.getBoundingClientRect();
        if (cell.left < frame.left || cell.right > frame.right) line.frame.scrollLeft += cell.left - frame.left;
      }
      const isNewBlock = line.block !== lines[index - 1]?.block;
      const top = line.top - scrollY, bottom = (isNewBlock ? line.block.getBoundingClientRect().bottom : line.bottom - scrollY);
      if (!isStart && top >= 16 && bottom <= limit) return;
      const margin = Math.min(innerHeight * 0.2, Math.max(16, limit - (line.bottom - line.top)));
      scrollTo({ top: line.top - margin, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'instant' : 'smooth' });
    };

    // Letak baris berubah saat layar diputar atau isi halaman dibuka, jadi posisi diingat sebagai kata ke berapa.
    const measure = () => {
      const current = lines[index], word = current ? current.first + Math.floor(progress * current.count) : 0;
      lines = measureLines(remaining);
      if (!current) return;
      index = Math.max(0, lines.findLastIndex(line => line.first <= word));
      progress = Math.min(0.99, (word - lines[index].first) / Math.max(lines[index].count, 1));
    };

    const setPlaying = value => {
      playing = value;
      const name = playing ? 'Jeda' : 'Lanjutkan';
      playButton.title = `${name} (Spasi)`;
      playButton.setAttribute('aria-label', name);
      playButton.innerHTML = svg(18, playing ? pauseIcon : playIcon);
      keepScreenOn(playing);
      cancelAnimationFrame(frame);
      if (!playing) return;
      follow(true);
      draw();
      lastTime = performance.now();
      frame = requestAnimationFrame(tick);
    };
    const pause = () => { if (playing) setPlaying(false); };

    const stop = () => {
      if (bar.hidden) return;
      const hadFocus = bar.contains(document.activeElement);
      const block = lines[index]?.block;
      const button = [...document.querySelectorAll('.quick-button')].findLast(item => !block || item.parentElement === block || item.compareDocumentPosition(block) & Node.DOCUMENT_POSITION_FOLLOWING);
      setPlaying(false);
      pointer.hidden = bar.hidden = true;
      root.classList.remove('has-quick-bar');
      if (hadFocus) button?.focus({ preventScroll: true });
    };

    function tick(now) {
      progress += Math.max(0, Math.min(now - lastTime, 100)) / durationOf(lines[index]);
      lastTime = now;
      while (progress >= 1) {
        const extraTime = (progress - 1) * durationOf(lines[index]);
        if (index === lines.length - 1) {
          stop();
          return;
        }
        index += 1;
        progress = extraTime / durationOf(lines[index]);
        follow();
      }
      draw();
      frame = requestAnimationFrame(tick);
    }

    speedButton.onclick = () => {
      speed = speeds[(speeds.indexOf(speed) + 1) % speeds.length];
      showSpeed();
    };
    const toggle = () => setPlaying(!playing);
    playButton.onclick = toggle;
    stopButton.title = 'Berhenti (Esc)';
    stopButton.onclick = stop;
    setupPlayerKeys(bar, toggle, stop);
    showSpeed();

    // Menggulir sendiri berarti Murid ingin melihat bagian lain, jadi penunjuk menunggu.
    addEventListener('wheel', pause, { passive: true });
    addEventListener('touchmove', pause, { passive: true });
    addEventListener('hashchange', pause);
    addEventListener('keydown', event => {
      if (!event.target.closest?.('select') && /^(Arrow(Up|Down)|Page(Up|Down)|Home|End)$/.test(event.key)) pause();
    });
    document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
    new ResizeObserver(() => {
      if (bar.hidden) return;
      measure();
      draw();
    }).observe(article);

    article.addEventListener('scroll', () => { if (!bar.hidden) draw(); }, { capture: true, passive: true });

    // Ketukan pada teks menjeda atau melanjutkan. Dipasang di article seperti bar navigasi, dan didahulukan darinya.
    const hasSelection = () => !getSelection().isCollapsed;
    addEventListener('pointerdown', () => { hadSelection = hasSelection(); }, { passive: true });
    article.addEventListener('click', event => {
      if (event.target.closest('.listen-button')) stop();
      if (bar.hidden || hadSelection || hasSelection() || event.target.closest('a,button,input,select,summary,pre,.checklist li')) return;
      event.stopPropagation();
      setPlaying(!playing);
    }, true);

    return (heading, event) => {
      closeSpeech?.();
      remaining = sections.slice(sections.indexOf(heading.closest('section')));
      lines = [];
      index = progress = 0;
      pointer.hidden = bar.hidden = false;
      root.classList.add('has-quick-bar');
      releaseStartButton(event, playButton);
      measure();
      index = Math.max(0, lines.findIndex(line => line.block === heading));
      setPlaying(true);
    };
  }

  setupOffline();
  document.addEventListener('DOMContentLoaded', () => {
    setupTheme();
    const openSearch = setupSearch();
    setupReadingTime();
    setupQuiz();
    setupSideNav(openSearch);
    setupContents();
    setupCommandCopy();
    setupCodeCopy();
    setupChecklists();
    setupSiteAddress();
    setupLastLesson();
    setupCourseList();
    const closeSpeech = setupSpeech();
    setupReadingNav(openSearch);
    setupQuickReading(closeSpeech);
  });
})();
