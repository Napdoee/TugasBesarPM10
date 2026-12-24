(() => {
  'use strict';

  const grid = document.getElementById('katalog-grid');
  if (!grid) {
    return;
  }

  const loading = document.getElementById('csr-memuat');
  const errorBox = document.getElementById('csr-galat');
  const errorText = document.getElementById('csr-galat-teks');
  const emptyBox = document.getElementById('csr-kosong');
  const retryBtn = document.getElementById('csr-coba-lagi');
  const reloadBtn = document.getElementById('csr-muat-ulang');
  const searchInput = document.getElementById('csr-cari');
  const categorySelect = document.getElementById('csr-kategori');
  const countEl = document.getElementById('csr-jumlah');
  const toastEl = document.getElementById('csr-toast');
  const dialogPinjam = document.getElementById('dialog-pinjam');
  const dialogUmpan = document.getElementById('dialog-umpan');
  const formPinjam = document.getElementById('form-pinjam');
  const formUmpan = document.getElementById('form-umpan');
  const pinjamSubmit = document.getElementById('pinjam-submit');
  const umpanSubmit = document.getElementById('umpan-submit');
  const pinjamPesan = document.getElementById('pinjam-pesan');
  const umpanPesan = document.getElementById('umpan-pesan');
  const FALLBACK = '/images/placeholder.svg';

  let semuaAlat = [];
  let toastTimer = null;

  function esc(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function amanGambar(url) {
    const value = String(url || '').trim();
    if (
      value.startsWith('/') ||
      value.startsWith('http://') ||
      value.startsWith('https://')
    ) {
      return value;
    }
    return FALLBACK;
  }

  function hariIni() {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function pesanGalat(data, fallback) {
    if (!data) return fallback;
    if (typeof data.detail === 'string' && data.detail) return data.detail;
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      return data.detail
        .map((item) => item.msg || 'Data tidak valid')
        .join('; ');
    }
    return fallback;
  }

  function tampilkanToast(text) {
    if (!toastEl) return;
    toastEl.textContent = text;
    toastEl.classList.remove('hidden');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.add('hidden'), 7000);
  }

  function tampilkanPesan(el, text) {
    if (!el) return;
    el.textContent = text;
    el.classList.remove('hidden');
  }

  function sembunyikanPesan(el) {
    if (!el) return;
    el.textContent = '';
    el.classList.add('hidden');
  }

  function setSibuk(btn, busy, text) {
    if (!btn) return;
    if (busy) {
      btn.dataset.teks = btn.textContent;
      btn.disabled = true;
      btn.textContent = text;
    } else {
      btn.disabled = false;
      btn.textContent = btn.dataset.teks || text;
    }
  }

  function badgeStok(alat) {
    const total = Number(alat.stok_total) || 0;
    const tersedia = Number(alat.stok_tersedia) || 0;
    if (tersedia === 0) {
      return { label: 'Habis', cls: 'badge badge-ditolak' };
    }
    if (total > 0 && tersedia * 5 <= total) {
      return { label: 'Menipis', cls: 'badge badge-menunggu' };
    }
    return { label: 'Tersedia', cls: 'badge badge-disetujui' };
  }

  function kartuHtml(alat) {
    const id = Number(alat.id) || 0;
    const total = Number(alat.stok_total) || 0;
    const tersedia = Number(alat.stok_tersedia) || 0;
    const persen =
      total > 0
        ? Math.max(0, Math.min(100, Math.round((tersedia * 100) / total)))
        : 0;
    const stok = badgeStok(alat);
    const tone =
      tersedia === 0
        ? 'bg-red-600'
        : total > 0 && tersedia * 5 <= total
          ? 'bg-amber-600'
          : 'bg-accent';
    const gambar = amanGambar(alat.gambar_url);
    const bisaPinjam = tersedia > 0;
    return `
      <article class="group flex flex-col overflow-hidden rounded-xl border border-line bg-card shadow-xs transition hover:border-ink-300 hover:shadow-md">
        <div class="relative aspect-[16/10] overflow-hidden bg-accent-soft">
          <img src="${esc(gambar)}" alt="Gambar ${esc(alat.nama)}" class="h-full w-full object-cover transition duration-300 group-hover:scale-[1.03]" loading="lazy" data-fallback="1">
          <span class="absolute left-3 top-3 rounded-full bg-white/95 px-2.5 py-0.5 text-[11px] font-semibold text-ink-700 shadow-xs">${esc(alat.kategori)}</span>
          <span class="absolute right-3 top-3 ${stok.cls} shadow-xs">${stok.label}</span>
        </div>
        <div class="flex grow flex-col gap-2.5 p-4">
          <h2 class="text-base font-bold leading-snug text-ink-950">
            <a href="/alat/${id}" class="hover:text-accent hover:underline">${esc(alat.nama)}</a>
          </h2>
          <p class="line-clamp-2 text-xs leading-relaxed text-muted">${esc(alat.deskripsi || 'Tidak ada deskripsi.')}</p>
          <div class="mt-1">
            <div class="flex items-center justify-between text-xs">
              <span class="font-mono font-semibold text-ink-700">${tersedia} / ${total} tersedia</span>
              <span class="text-muted">${persen}%</span>
            </div>
            <div class="meter mt-1.5"><span class="meter-fill ${tone}" style="width: ${persen}%"></span></div>
          </div>
          <div class="mt-auto grid grid-cols-2 gap-2 pt-3">
            <button type="button" class="btn btn-primary btn-small col-span-2" data-aksi="pinjam" data-id="${id}" ${bisaPinjam ? '' : 'disabled'}>${bisaPinjam ? 'Pinjam Alat' : 'Stok Habis'}</button>
            <button type="button" class="btn btn-ghost btn-small" data-aksi="umpan" data-id="${id}">Umpan Balik</button>
            <a href="/alat/${id}" class="btn btn-ghost btn-small">Detail</a>
          </div>
        </div>
      </article>`;
  }

  function renderKartu() {
    const teks = (searchInput ? searchInput.value : '').trim().toLowerCase();
    const kategori = categorySelect ? categorySelect.value : '';
    const hasil = semuaAlat.filter((alat) => {
      if (kategori && alat.kategori !== kategori) return false;
      if (!teks) return true;
      const gabungan = `${alat.nama || ''} ${alat.kategori || ''} ${alat.deskripsi || ''}`.toLowerCase();
      return gabungan.includes(teks);
    });

    if (countEl) {
      countEl.textContent = `Menampilkan ${hasil.length} dari ${semuaAlat.length} alat`;
    }

    if (hasil.length === 0) {
      grid.classList.add('hidden');
      if (emptyBox) {
        emptyBox.textContent =
          semuaAlat.length === 0
            ? 'Belum ada alat di katalog.'
            : 'Tidak ada alat yang cocok dengan pencarian atau filter.';
        emptyBox.classList.remove('hidden');
      }
      return;
    }

    if (emptyBox) emptyBox.classList.add('hidden');
    grid.innerHTML = hasil.map(kartuHtml).join('');
    grid.classList.remove('hidden');
    grid.querySelectorAll('img[data-fallback]').forEach((img) => {
      img.addEventListener(
        'error',
        () => {
          img.src = FALLBACK;
          img.removeAttribute('data-fallback');
        },
        { once: true }
      );
    });
  }

  function isiKategori() {
    if (!categorySelect) return;
    const current = categorySelect.value;
    const kategori = Array.from(
      new Set(semuaAlat.map((alat) => alat.kategori).filter(Boolean))
    ).sort((a, b) => a.localeCompare(b, 'id'));
    categorySelect.innerHTML =
      '<option value="">Semua kategori</option>' +
      kategori
        .map((item) => `<option value="${esc(item)}">${esc(item)}</option>`)
        .join('');
    if (Array.from(categorySelect.options).some((opt) => opt.value === current)) {
      categorySelect.value = current;
    }
  }

  async function muatData() {
    if (loading) loading.classList.remove('hidden');
    if (errorBox) errorBox.classList.add('hidden');
    if (emptyBox) emptyBox.classList.add('hidden');
    grid.classList.add('hidden');
    try {
      const response = await fetch('/api/alat', {
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
      });
      if (response.status === 401) {
        window.location.href = '/login';
        return;
      }
      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }
      if (!response.ok) {
        throw new Error(
          pesanGalat(data, `Gagal memuat katalog (HTTP ${response.status}).`)
        );
      }
      semuaAlat = Array.isArray(data) ? data : [];
      isiKategori();
      if (loading) loading.classList.add('hidden');
      renderKartu();
    } catch (error) {
      if (loading) loading.classList.add('hidden');
      if (errorText) {
        errorText.textContent =
          error && error.message
            ? error.message
            : 'Gagal memuat katalog. Periksa koneksi ke server.';
      }
      if (errorBox) errorBox.classList.remove('hidden');
    }
  }

  function bukaPinjam(alat) {
    if (!formPinjam || !dialogPinjam) return;
    formPinjam.reset();
    document.getElementById('pinjam-alat-id').value = String(alat.id);
    document.getElementById('pinjam-alat-nama').textContent = `Pinjam: ${alat.nama}`;
    const tanggal = formPinjam.elements.namedItem('tanggal');
    if (tanggal) {
      tanggal.min = hariIni();
      if (!tanggal.value) tanggal.value = hariIni();
    }
    const jumlah = formPinjam.elements.namedItem('jumlah');
    if (jumlah) {
      jumlah.max = String(Math.max(1, Number(alat.stok_tersedia) || 1));
      jumlah.value = '1';
    }
    sembunyikanPesan(pinjamPesan);
    dialogPinjam.showModal();
  }

  function bukaUmpan(alat) {
    if (!formUmpan || !dialogUmpan) return;
    formUmpan.reset();
    document.getElementById('umpan-alat-id').value = String(alat.id);
    document.getElementById('umpan-alat-nama').textContent = `Laporkan: ${alat.nama}`;
    sembunyikanPesan(umpanPesan);
    dialogUmpan.showModal();
  }

  grid.addEventListener('click', (event) => {
    const tombol = event.target.closest('button[data-aksi]');
    if (!tombol || tombol.disabled) return;
    const id = Number(tombol.dataset.id);
    const alat = semuaAlat.find((item) => Number(item.id) === id);
    if (!alat) return;
    if (tombol.dataset.aksi === 'pinjam') bukaPinjam(alat);
    if (tombol.dataset.aksi === 'umpan') bukaUmpan(alat);
  });

  document.querySelectorAll('[data-tutup-dialog]').forEach((tombol) => {
    tombol.addEventListener('click', () => {
      const dialog = tombol.closest('dialog');
      if (dialog) dialog.close();
    });
  });

  [dialogPinjam, dialogUmpan].forEach((dialog) => {
    if (!dialog) return;
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) dialog.close();
    });
  });

  if (formPinjam) {
    formPinjam.addEventListener('submit', async (event) => {
      event.preventDefault();
      sembunyikanPesan(pinjamPesan);
      const data = new FormData(formPinjam);
      const payload = {
        nim: String(data.get('nim') || '').trim(),
        nama: String(data.get('nama') || '').trim(),
        ruang_lab: String(data.get('ruang_lab') || ''),
        tanggal: String(data.get('tanggal') || ''),
        jam_ke: Number(data.get('jam_ke')),
        alat_id: Number(data.get('alat_id')),
        jumlah: Number(data.get('jumlah')),
        keperluan: String(data.get('keperluan') || '').trim(),
      };
      setSibuk(pinjamSubmit, true, 'Mengajukan...');
      try {
        const response = await fetch('/api/peminjaman', {
          method: 'POST',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
          },
          credentials: 'same-origin',
          body: JSON.stringify(payload),
        });
        let result = null;
        try {
          result = await response.json();
        } catch {
          result = null;
        }
        if (response.status === 401) {
          window.location.href = '/login';
          return;
        }
        if (!response.ok) {
          tampilkanPesan(
            pinjamPesan,
            pesanGalat(result, 'Gagal mengajukan peminjaman.')
          );
          return;
        }
        dialogPinjam.close();
        tampilkanToast(
          `Peminjaman #${result.id} berhasil diajukan. Token: ${result.token}`
        );
        await muatData();
      } catch {
        tampilkanPesan(pinjamPesan, 'Tidak dapat terhubung ke server.');
      } finally {
        setSibuk(pinjamSubmit, false, 'Ajukan');
      }
    });
  }

  if (formUmpan) {
    formUmpan.addEventListener('submit', async (event) => {
      event.preventDefault();
      sembunyikanPesan(umpanPesan);
      const data = new FormData(formUmpan);
      const payload = {
        alat_id: Number(data.get('alat_id')),
        kondisi: String(data.get('kondisi') || ''),
        pesan: String(data.get('pesan') || '').trim(),
      };
      setSibuk(umpanSubmit, true, 'Mengirim...');
      try {
        const response = await fetch('/api/umpan-balik', {
          method: 'POST',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
          },
          credentials: 'same-origin',
          body: JSON.stringify(payload),
        });
        let result = null;
        try {
          result = await response.json();
        } catch {
          result = null;
        }
        if (response.status === 401) {
          window.location.href = '/login';
          return;
        }
        if (!response.ok) {
          tampilkanPesan(
            umpanPesan,
            pesanGalat(result, 'Gagal mengirim umpan balik.')
          );
          return;
        }
        dialogUmpan.close();
        tampilkanToast('Terima kasih, laporan kondisi barang sudah terkirim.');
      } catch {
        tampilkanPesan(umpanPesan, 'Tidak dapat terhubung ke server.');
      } finally {
        setSibuk(umpanSubmit, false, 'Kirim');
      }
    });
  }

  if (searchInput) searchInput.addEventListener('input', renderKartu);
  if (categorySelect) categorySelect.addEventListener('change', renderKartu);
  if (reloadBtn) reloadBtn.addEventListener('click', muatData);
  if (retryBtn) retryBtn.addEventListener('click', muatData);

  muatData();
})();
