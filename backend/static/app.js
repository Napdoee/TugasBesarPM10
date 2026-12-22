/* Client-side behaviour for the lab equipment loan app.
   One file, no framework, no build step. Every page loads this script with
   `defer`; each init function acts only when its page markers exist. */

/* ---------------------------------------------------------------- helpers */

function setHidden(el, hidden) {
  if (el) {
    el.hidden = hidden;
  }
}

function waktuLokal(stamp) {
  // Format an ISO timestamp as HH:MM:SS; fall back to now when unparsable.
  const d = stamp ? new Date(stamp) : new Date();
  if (Number.isNaN(d.getTime())) {
    return new Date().toLocaleTimeString('id-ID');
  }
  return d.toLocaleTimeString('id-ID');
}

function teks(node, nilai) {
  node.textContent = String(nilai);
}

/* ---------------------------------------------------------------- catalog */

function isiBaris(tr, alat) {
  // Fill one cloned prototype row from an API record.
  const total = Number(alat.stok_total) || 0;
  const tersedia = Number(alat.stok_tersedia) || 0;
  const persen = total > 0 ? (100 * tersedia) / total : 0;

  const cari = (nama) => tr.querySelector(`[data-field="${nama}"]`);

  const nama = cari("nama");
  if (nama) teks(nama, alat.nama ?? "");

  const kategori = cari("kategori");
  if (kategori) teks(kategori, alat.kategori ?? "");

  const deskripsi = cari("deskripsi");
  if (deskripsi) teks(deskripsi, alat.deskripsi ?? "");

  const avail = cari("tersedia");
  if (avail) teks(avail, tersedia);

  const totalEl = cari("total");
  if (totalEl) teks(totalEl, total);

  const meter = cari("meter-isi");
  if (meter) {
    meter.style.width = `${persen}%`;
    // The prototype row ships with the "empty" meter class; keep the colour
    // in step with the real stock level.
    const wadah = meter.parentElement;
    if (wadah) {
      wadah.classList.remove("meter--menipis", "meter--habis");
      if (tersedia === 0) {
        wadah.classList.add("meter--habis");
      } else if (tersedia * 5 <= total) {
        wadah.classList.add("meter--menipis");
      }
    }
  }

  const tautan = cari("tautan");
  if (tautan) tautan.setAttribute("href", `/alat/${alat.id}`);
}

function initCatalog() {
  const tbody = document.getElementById("katalog-tbody");
  if (!tbody) {
    return;
  }

  const tpl = document.getElementById("katalog-tpl");
  const memuat = document.getElementById("katalog-memuat");
  const galat = document.getElementById("katalog-galat");
  const kosong = document.getElementById("katalog-kosong");
  if (!tpl) {
    return;
  }

  // The SSR page already ships its rows and hides the loading paragraph, so
  // there is nothing to fetch there; refetching would duplicate every row.
  const sudahDirender = tbody.children.length > 0 || (memuat && memuat.hidden);
  if (sudahDirender) {
    return;
  }

  setHidden(memuat, false);
  setHidden(kosong, true);
  setHidden(galat, true);

  const turun = (data) => {
    const frag = document.createDocumentFragment();
    data.forEach((alat) => {
      const tr = tpl.content.firstElementChild.cloneNode(true);
      isiBaris(tr, alat);
      frag.appendChild(tr);
    });
    tbody.appendChild(frag);
  };

  fetch("/api/alat")
    .then((respons) => {
      if (!respons.ok) {
        throw new Error(`HTTP ${respons.status}`);
      }
      return respons.json();
    })
    .then((data) => {
      const daftar = Array.isArray(data) ? data : [];
      setHidden(memuat, true);
      if (daftar.length === 0) {
        setHidden(kosong, false);
        setHidden(galat, true);
        return;
      }
      setHidden(galat, true);
      setHidden(kosong, true);
      turun(daftar);
    })
    .catch(() => {
      setHidden(memuat, true);
      setHidden(kosong, true);
      setHidden(galat, false);
      if (galat) {
        teks(galat, "Gagal memuat data katalog. Periksa koneksi ke server.");
      }
    });
}

/* ------------------------------------------------------------- monitoring */

function initMonitoring() {
  const elOnline = document.getElementById("m-online");
  const elKoneksi = document.getElementById("m-koneksi");
  const elPesan = document.getElementById("m-pesan");
  const elAntrean = document.getElementById("m-antrean");
  const elRiwayat = document.getElementById("m-riwayat");
  if (!elOnline || !elKoneksi) {
    return;
  }

  let socket = null;
  // Backoff schedule: 1 s, 2 s, 4 s, then 10 s for every later attempt.
  const JEDA = [1000, 2000, 4000, 10000];
  let percobaan = 0;
  let pengirimPing = null;

  const setState = (state, label) => {
    elKoneksi.setAttribute("data-state", state);
    elKoneksi.textContent = label;
  };

  const tambahRiwayat = (deskripsi, stamp) => {
    if (!elRiwayat) {
      return;
    }
    // Drop the placeholder entry that ships with the empty list.
    const placeholder = elRiwayat.querySelector("li.kosong");
    if (placeholder) {
      placeholder.remove();
    }
    const li = document.createElement("li");
    const waktu = document.createElement("span");
    waktu.className = "riwayat__waktu";
    waktu.textContent = waktuLokal(stamp);
    const isi = document.createElement("span");
    isi.className = "riwayat__teks";
    isi.textContent = deskripsi;
    li.appendChild(waktu);
    li.appendChild(isi);
    elRiwayat.appendChild(li);
  };

  const gambarAntrean = (antrean) => {
    if (!elAntrean) {
      return;
    }
    elAntrean.textContent = "";
    if (!Array.isArray(antrean) || antrean.length === 0) {
      const li = document.createElement("li");
      li.className = "kosong";
      li.textContent = "Tidak ada peminjaman yang menunggu.";
      elAntrean.appendChild(li);
      return;
    }
    antrean.forEach((pinjam) => {
      const li = document.createElement("li");
      const tautan = document.createElement("a");
      tautan.setAttribute("href", `/peminjaman#peminjaman-${pinjam.id}`);
      tautan.textContent = `#${pinjam.id} · ${pinjam.nama}`;
      const meta = document.createElement("span");
      meta.className = "daftar-kecil__meta";
      meta.textContent = `${pinjam.ruang_lab} · jam ${pinjam.jam_ke} · ${pinjam.jumlah} unit`;
      li.appendChild(tautan);
      li.appendChild(meta);
      elAntrean.appendChild(li);
    });
  };

  const deskripsiPesan = (pesan) => {
    switch (pesan.type) {
      case "welcome":
        return "Server menyambungkan sesi monitoring.";
      case "online":
        return `Klien daring: ${pesan.online}.`;
      case "tick":
        return `Antrean diperbarui: ${pesan.antrean ? pesan.antrean.length : 0} peminjaman menunggu.`;
      case "pong":
        return "Server membalas ping.";
      default:
        return `Pesan baru: ${pesan.type}.`;
    }
  };

  const tanganPesan = (event) => {
    let pesan = null;
    try {
      pesan = JSON.parse(event.data);
    } catch (err) {
      return;
    }
    if (!pesan || !pesan.type) {
      return;
    }
    if (typeof pesan.online === "number") {
      teks(elOnline, pesan.online);
    }
    if (elPesan) {
      teks(elPesan, deskripsiPesan(pesan));
    }
    tambahRiwayat(deskripsiPesan(pesan), pesan.timestamp);
    if (pesan.type === "tick") {
      gambarAntrean(pesan.antrean);
    }
  };

  const mulaiPing = () => {
    if (pengirimPing) {
      return;
    }
    pengirimPing = setInterval(() => {
      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ type: "ping", timestamp: new Date().toISOString() }));
      }
    }, 15000);
  };

  const stopPing = () => {
    if (pengirimPing) {
      clearInterval(pengirimPing);
      pengirimPing = null;
    }
  };

  const sambung = () => {
    const skema = window.location.protocol === "https:" ? "wss:" : "ws:";
    socket = new WebSocket(`${skema}//${window.location.host}/ws`);

    socket.addEventListener("open", () => {
      percobaan = 0;
      setState("daring", "Terhubung");
      mulaiPing();
    });

    socket.addEventListener("message", tanganPesan);

    socket.addEventListener("error", () => {
      setState("putus", "Terputus");
    });

    socket.addEventListener("close", () => {
      stopPing();
      setState("putus", "Terputus");
      const jeda = JEDA[Math.min(percobaan, JEDA.length - 1)];
      percobaan += 1;
      setTimeout(sambung, jeda);
    });
  };

  setState("menunggu", "Menyambung");
  sambung();
}

/* ---------------------------------------------------------- konfirmasi */

function initKonfirmasi() {
  const formulir = document.querySelectorAll("form[data-konfirmasi]");
  formulir.forEach((form) => {
    form.addEventListener("submit", (event) => {
      const pesan = form.getAttribute("data-konfirmasi");
      if (!window.confirm(pesan)) {
        event.preventDefault();
      }
    });
  });
}

/* ------------------------------------------------------------ bootstrap */

document.addEventListener("DOMContentLoaded", () => {
  initCatalog();
  initMonitoring();
  initKonfirmasi();
});
