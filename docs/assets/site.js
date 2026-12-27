// Perilaku bersama semua halaman: mode warna, waktu baca, daftar isi, kuis, ikon salin, daftar periksa, alamat unduhan, simpanan offline, dan pencarian.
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

    const wideScreen = matchMedia('(min-width:861px)');
    const updateOpen = () => { $('isi').open = wideScreen.matches; };
    wideScreen.addEventListener('change', updateOpen);
    updateOpen();
    setupContentsHighlight(toc, wideScreen);
  }

  // Di laptop, daftar isi menandai bagian yang sedang dibaca dan ikut bergeser.
  function setupContentsHighlight(toc, wideScreen) {
    const panel = $('daftar');
    const links = [...toc.querySelectorAll('a')];
    const highlightCurrent = () => {
      if (!wideScreen.matches || !links.length) return;
      let current = links[0];
      links.forEach(a => {
        if ($(a.hash.slice(1)).getBoundingClientRect().top < innerHeight * .35) current = a;
      });
      if (innerHeight + scrollY >= root.scrollHeight - 2) current = links[links.length - 1];
      if (current.classList.contains('now')) return;
      links.forEach(a => {
        a.classList.toggle('now', a === current);
        if (a === current) a.setAttribute('aria-current', 'location');
        else a.removeAttribute('aria-current');
      });
      const currentBox = current.getBoundingClientRect(), panelBox = panel.getBoundingClientRect();
      if (currentBox.top < panelBox.top + 40 || currentBox.bottom > panelBox.bottom - 40) panel.scrollTop += currentBox.top - panelBox.top - panelBox.height / 2;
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

  // Daftar pelajaran menautkan pelajaran yang terakhir dibuka. Hanya satu alamat yang diingat, di perangkat Murid.
  function setupLastLesson() {
    const path = (location.origin + location.pathname).slice(siteAddress.length + 1);
    if (path.startsWith('lessons/')) {
      try { localStorage.setItem('pelajaran-terakhir', path); } catch {}
      return;
    }
    const list = document.querySelector('main ol');
    if (!list) return;
    const box = createElement('p', 'last-lesson');
    const update = () => {
      let lastPath;
      try { lastPath = localStorage.getItem('pelajaran-terakhir'); } catch {}
      const listed = [...document.querySelectorAll('main li > a')].find(a => a.getAttribute('href') === lastPath);
      if (!listed) return;
      const a = createElement('a', '', `Lanjutkan: ${listed.parentElement.id.slice(1)}. ${listed.textContent}`);
      a.href = lastPath;
      box.replaceChildren(a);
      document.querySelector('main h2').before(box);
    };
    update();
    // Tombol kembali bisa menampilkan halaman lama tanpa memuatnya ulang.
    addEventListener('pageshow', event => { if (event.persisted) update(); });
  }

  // Pencarian membaca halaman yang tersimpan, jadi tetap jalan tanpa internet. Isinya baru dibaca saat pertama dibuka.
  function setupSearch() {
    const themeButton = $('tema');
    if (!themeButton || !window.HTMLDialogElement) return;
    const openButton = createElement('button', 'search-button');
    openButton.type = 'button';
    openButton.title = 'Cari (tekan /)';
    openButton.setAttribute('aria-label', 'Cari');
    openButton.innerHTML = svg(20, '<circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/>');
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
  }

  async function readPage(address) {
    const saved = window.caches && await caches.match(address).catch(() => undefined);
    const response = saved || await fetch(address);
    if (!response.ok) throw new Error(address);
    return new DOMParser().parseFromString(await response.text(), 'text/html');
  }

  async function readAllPages() {
    const list = await readPage(siteAddress + '/index.html');
    const found = [];
    let missing = 0;
    await Promise.all([...list.querySelectorAll('main li > a')].map(async (a, order) => {
      const row = a.parentElement, address = `${siteAddress}/${a.getAttribute('href')}`;
      const label = row.id.startsWith('l') ? 'Lembar Ringkasan' : 'Pelajaran';
      const page = `${label} ${row.id.slice(1)}. ${a.textContent}`;
      const description = row.querySelector('div')?.textContent || '';
      try {
        const sections = splitIntoSections(await readPage(address));
        found.push({ order, page, title: a.textContent, text: description, address, isPage: true });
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

  setupOffline();
  document.addEventListener('DOMContentLoaded', () => {
    setupTheme();
    setupSearch();
    setupReadingTime();
    setupQuiz();
    setupContents();
    setupCommandCopy();
    setupCodeCopy();
    setupChecklists();
    setupSiteAddress();
    setupLastLesson();
  });
})();
