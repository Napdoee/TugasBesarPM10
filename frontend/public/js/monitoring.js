(() => {
  'use strict';

  const root = document.getElementById('monitoring-root');
  const elOnline = document.getElementById('m-online');
  const elKoneksi = document.getElementById('m-koneksi');
  const elPesan = document.getElementById('m-pesan');
  const elTerakhir = document.getElementById('m-terakhir');
  const elAntrean = document.getElementById('m-antrean');
  const elAntreanJumlah = document.getElementById('m-antrean-jumlah');
  const elRiwayat = document.getElementById('m-riwayat');
  if (!root || !elOnline || !elKoneksi) {
    return;
  }

  const wsUrl = root.dataset.wsUrl || '';
  let socket = null;
  const JEDA = [1000, 2000, 4000, 10000];
  let percobaan = 0;
  let pengirimPing = null;
  let berhenti = false;

  function waktuLokal(stamp) {
    const d = stamp ? new Date(stamp) : new Date();
    if (Number.isNaN(d.getTime())) {
      return new Date().toLocaleTimeString('id-ID');
    }
    return d.toLocaleTimeString('id-ID');
  }

  function setState(state, label) {
    elKoneksi.setAttribute('data-state', state);
    elKoneksi.textContent = label;
    if (state === 'daring') {
      elKoneksi.className = 'badge badge-disetujui';
    } else if (state === 'putus') {
      elKoneksi.className = 'badge badge-ditolak';
    } else {
      elKoneksi.className = 'badge badge-menunggu';
    }
  }

  function tambahRiwayat(deskripsi, stamp) {
    if (!elRiwayat) return;
    const placeholder = elRiwayat.querySelector('li.kosong');
    if (placeholder) placeholder.remove();
    const li = document.createElement('li');
    li.className = 'flex items-baseline gap-2 py-1.5';
    const waktu = document.createElement('span');
    waktu.className = 'shrink-0 font-mono text-[11px] text-muted';
    waktu.textContent = waktuLokal(stamp);
    const isi = document.createElement('span');
    isi.className = 'text-ink-900';
    isi.textContent = deskripsi;
    li.appendChild(waktu);
    li.appendChild(isi);
    elRiwayat.appendChild(li);
    while (elRiwayat.children.length > 40) {
      elRiwayat.removeChild(elRiwayat.firstElementChild);
    }
  }

  function gambarAntrean(antrean) {
    if (!elAntrean) return;
    const daftar = Array.isArray(antrean) ? antrean : [];
    if (elAntreanJumlah) elAntreanJumlah.textContent = String(daftar.length);
    elAntrean.textContent = '';
    if (daftar.length === 0) {
      const li = document.createElement('li');
      li.className = 'kosong py-2 text-muted';
      li.textContent = 'Tidak ada peminjaman yang menunggu.';
      elAntrean.appendChild(li);
      return;
    }
    daftar.forEach((pinjam) => {
      const li = document.createElement('li');
      li.className =
        'flex flex-wrap items-baseline justify-between gap-2 py-2';
      const tautan = document.createElement('a');
      tautan.setAttribute('href', `/peminjaman#peminjaman-${pinjam.id}`);
      tautan.className =
        'font-semibold text-ink-950 hover:text-accent hover:underline';
      tautan.textContent = `#${pinjam.id} · ${pinjam.nama}`;
      const meta = document.createElement('span');
      meta.className = 'text-xs text-muted';
      meta.textContent = `${pinjam.ruang_lab} · jam ${pinjam.jam_ke} · ${pinjam.jumlah} unit`;
      li.appendChild(tautan);
      li.appendChild(meta);
      elAntrean.appendChild(li);
    });
  }

  function deskripsiPesan(pesan) {
    switch (pesan.type) {
      case 'welcome':
        return 'Server menyambungkan sesi monitoring.';
      case 'online':
        return `Klien daring: ${pesan.online}.`;
      case 'tick':
        return `Antrean diperbarui: ${
          pesan.antrean ? pesan.antrean.length : 0
        } peminjaman menunggu.`;
      case 'pong':
        return 'Server membalas ping.';
      default:
        return `Pesan baru: ${pesan.type}.`;
    }
  }

  function tanganPesan(event) {
    let pesan = null;
    try {
      pesan = JSON.parse(event.data);
    } catch {
      return;
    }
    if (!pesan || !pesan.type) return;
    if (typeof pesan.online === 'number' && elOnline) {
      elOnline.textContent = String(pesan.online);
    }
    if (elPesan) {
      elPesan.textContent = deskripsiPesan(pesan);
    }
    if (elTerakhir) {
      elTerakhir.textContent = waktuLokal(pesan.timestamp);
    }
    tambahRiwayat(deskripsiPesan(pesan), pesan.timestamp);
    if (pesan.type === 'tick') {
      gambarAntrean(pesan.antrean);
    }
  }

  function mulaiPing() {
    if (pengirimPing) return;
    pengirimPing = setInterval(() => {
      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(
          JSON.stringify({ type: 'ping', timestamp: new Date().toISOString() })
        );
      }
    }, 15000);
  }

  function stopPing() {
    if (pengirimPing) {
      clearInterval(pengirimPing);
      pengirimPing = null;
    }
  }

  function sambung() {
    if (berhenti) return;
    socket = new WebSocket(wsUrl);

    socket.addEventListener('open', () => {
      percobaan = 0;
      setState('daring', 'Terhubung');
      mulaiPing();
    });

    socket.addEventListener('message', tanganPesan);

    socket.addEventListener('error', () => {
      setState('putus', 'Terputus');
    });

    socket.addEventListener('close', (event) => {
      stopPing();
      if (event.code === 4401) {
        berhenti = true;
        setState('putus', 'Sesi berakhir');
        if (elPesan) elPesan.textContent = 'Sesi tidak valid, mengarahkan ke login...';
        window.location.href = '/login';
        return;
      }
      if (event.code === 4403) {
        berhenti = true;
        setState('putus', 'Akses ditolak');
        if (elPesan) elPesan.textContent = 'Monitoring hanya untuk admin.';
        return;
      }
      setState('putus', 'Terputus');
      const jeda = JEDA[Math.min(percobaan, JEDA.length - 1)];
      percobaan += 1;
      setTimeout(sambung, jeda);
    });
  }

  setState('menunggu', 'Menyambung');
  sambung();
})();
