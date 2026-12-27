// Perilaku bersama semua halaman: mode warna, daftar isi, kuis, ikon salin, alamat unduhan, dan simpanan offline.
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

  // Soal ditulis sebagai JSON di bagian Kuis: [pertanyaan, [pilihan, ...], indeks jawaban benar, penjelasan].
  function setupQuiz() {
    const data = document.querySelector('#kuis script[type="application/json"]');
    if (!data) return;
    const container = createElement('div');
    JSON.parse(data.textContent).forEach(([question, options, correctIndex, explanation], index) => {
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
        };
      });
      questionBox.append(createElement('b', '', `${index + 1}. ${question}`), ...buttons, feedback);
      container.append(questionBox);
    });
    data.after(container);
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

  // Ikon salin muncul untuk <code> di kolom pertama tabel .commands, tidak untuk <kbd> dan <samp>.
  function setupCopyButtons() {
    const copyIcon = svg(16, '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/>');
    const copiedIcon = svg(16, '<path d="M5 13l4 4L19 7"/>');
    const failedIcon = svg(16, '<path d="M6 6l12 12M18 6 6 18"/>');
    document.querySelectorAll('.commands td:first-child').forEach(cell => {
      const code = cell.querySelector('code');
      if (!code) return;
      const wrapper = createElement('div', 'command-cell'), text = createElement('span', 'command-text'), copyButton = createElement('button');
      copyButton.type = 'button';
      const show = (className, icon, name) => {
        copyButton.className = className;
        copyButton.innerHTML = icon;
        copyButton.title = name;
        copyButton.setAttribute('aria-label', name);
      };
      const showDefault = () => show('copy-button', copyIcon, 'Salin perintah');
      let resetTimer;
      copyButton.onclick = async () => {
        try {
          await navigator.clipboard.writeText(code.textContent);
          show('copy-button copied', copiedIcon, 'Tersalin');
        } catch {
          show('copy-button failed', failedIcon, 'Gagal menyalin');
        }
        clearTimeout(resetTimer);
        resetTimer = setTimeout(showDefault, 1500);
      };
      showDefault();
      text.append(...cell.childNodes);
      wrapper.append(text, copyButton);
      cell.append(wrapper);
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

  setupOffline();
  document.addEventListener('DOMContentLoaded', () => {
    setupTheme();
    setupQuiz();
    setupContents();
    setupCopyButtons();
    setupSiteAddress();
    setupLastLesson();
  });
})();
