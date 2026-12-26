// Perilaku bersama semua halaman: mode warna, daftar isi, kuis, dan ikon salin.
// Dimuat di <head> tanpa defer, agar pilihan warna terpasang sebelum halaman digambar.
(() => {
  const akar = document.documentElement;
  try {
    const tema = localStorage.getItem('tema');
    if (tema) akar.dataset.tema = tema;
  } catch {}

  const $ = id => document.getElementById(id);
  const buat = (tag, kelas, teks) => {
    const e = document.createElement(tag);
    if (kelas) e.className = kelas;
    if (teks !== undefined) e.textContent = teks;
    return e;
  };
  const svg = (ukuran, isi) =>
    `<svg viewBox="0 0 24 24" width="${ukuran}" height="${ukuran}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${isi}</svg>`;

  function pasangTema() {
    const tombol = $('tema');
    if (!tombol) return;
    const sistem = matchMedia('(prefers-color-scheme:dark)');
    const gelap = () => akar.dataset.tema ? akar.dataset.tema === 'gelap' : sistem.matches;
    const bulan = svg(20, '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>');
    const matahari = svg(20, '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/>');
    const tulis = () => {
      const nama = gelap() ? 'Ganti ke mode terang' : 'Ganti ke mode gelap';
      tombol.title = nama;
      tombol.setAttribute('aria-label', nama);
      tombol.innerHTML = gelap() ? matahari : bulan;
    };
    tombol.onclick = () => {
      const g = !gelap();
      // Pilihan yang sama dengan perangkat tidak disimpan, jadi halaman kembali mengikuti perangkat.
      if (g === sistem.matches) delete akar.dataset.tema;
      else akar.dataset.tema = g ? 'gelap' : 'terang';
      try {
        if (akar.dataset.tema) localStorage.setItem('tema', akar.dataset.tema);
        else localStorage.removeItem('tema');
      } catch {}
      tulis();
    };
    sistem.addEventListener('change', tulis);
    tulis();
  }

  // Soal ditulis sebagai JSON di bagian Kuis: [pertanyaan, [pilihan, ...], indeks jawaban benar, penjelasan].
  function pasangKuis() {
    const data = document.querySelector('#kuis script[type="application/json"]');
    if (!data) return;
    const tempat = buat('div');
    JSON.parse(data.textContent).forEach(([tanya, pilihan, benar, penjelasan], no) => {
      const soal = buat('div', 'q');
      const kabar = buat('div', 'fb');
      kabar.setAttribute('aria-live', 'polite');
      const tombol = pilihan.map(teks => buat('button', 'opt', teks));
      tombol.forEach((b, i) => {
        b.type = 'button';
        b.onclick = () => {
          const ok = i === benar;
          b.classList.add(ok ? 'ok' : 'no');
          (ok ? tombol : [b]).forEach(z => { z.disabled = true; });
          kabar.textContent = ok ? 'Benar. ' + penjelasan : 'Belum tepat. Coba lagi.';
        };
      });
      soal.append(buat('b', '', `${no + 1}. ${tanya}`), ...tombol, kabar);
      tempat.append(soal);
    });
    data.after(tempat);
  }

  // Daftar isi dibentuk dari h2 tiap section dan h3 di dalamnya, sampai tanda titik dua.
  function pasangDaftarIsi() {
    const toc = $('toc');
    if (!toc) return;
    const tautan = (id, teks, kelas) => {
      const a = buat('a', kelas, teks);
      a.href = '#' + id;
      return a;
    };
    document.querySelectorAll('section').forEach(bagian => {
      const li = buat('li');
      li.append(tautan(bagian.id, bagian.querySelector('h2').textContent));
      bagian.querySelectorAll('h3').forEach(h => li.append(tautan(h.id, h.textContent.split(':')[0], 'sub')));
      toc.append(li);
    });

    const lebar = matchMedia('(min-width:861px)');
    const daftar = $('daftar');
    const semua = [...toc.querySelectorAll('a')];
    const buka = () => { $('isi').open = lebar.matches; };
    const tandai = () => {
      if (!lebar.matches || !semua.length) return;
      let kini = semua[0];
      semua.forEach(a => {
        if ($(a.hash.slice(1)).getBoundingClientRect().top < innerHeight * .35) kini = a;
      });
      if (innerHeight + scrollY >= akar.scrollHeight - 2) kini = semua[semua.length - 1];
      if (kini.classList.contains('now')) return;
      semua.forEach(a => {
        a.classList.toggle('now', a === kini);
        if (a === kini) a.setAttribute('aria-current', 'location');
        else a.removeAttribute('aria-current');
      });
      const butir = kini.getBoundingClientRect(), panel = daftar.getBoundingClientRect();
      if (butir.top < panel.top + 40 || butir.bottom > panel.bottom - 40) daftar.scrollTop += butir.top - panel.top - panel.height / 2;
    };
    lebar.addEventListener('change', buka);
    buka();
    addEventListener('scroll', tandai, { passive: true });
    lebar.addEventListener('change', tandai);
    tandai();
  }

  // Ikon salin muncul untuk <code> di kolom pertama tabel .perintah, tidak untuk <kbd> dan <samp>.
  function pasangSalin() {
    const salin = svg(16, '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/>');
    const ya = svg(16, '<path d="M5 13l4 4L19 7"/>');
    const gagal = svg(16, '<path d="M6 6l12 12M18 6 6 18"/>');
    document.querySelectorAll('.perintah td:first-child').forEach(td => {
      const kode = td.querySelector('code');
      if (!kode) return;
      const sel = buat('div', 'sel'), teks = buat('span', 'teks'), ikon = buat('button');
      ikon.type = 'button';
      const tampil = (kelas, gambar, nama) => {
        ikon.className = kelas;
        ikon.innerHTML = gambar;
        ikon.title = nama;
        ikon.setAttribute('aria-label', nama);
      };
      const awal = () => tampil('ikon', salin, 'Salin perintah');
      let jeda;
      ikon.onclick = async () => {
        try {
          await navigator.clipboard.writeText(kode.textContent);
          tampil('ikon ya', ya, 'Tersalin');
        } catch {
          tampil('ikon gagal', gagal, 'Gagal menyalin');
        }
        clearTimeout(jeda);
        jeda = setTimeout(awal, 1500);
      };
      awal();
      teks.append(...td.childNodes);
      sel.append(teks, ikon);
      td.append(sel);
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    pasangTema();
    pasangKuis();
    pasangDaftarIsi();
    pasangSalin();
  });
})();
