(() => {
  'use strict';

  document.addEventListener('click', async (event) => {
    const tombol = event.target.closest('[data-evaluasi]');
    if (!tombol) {
      return;
    }
    const id = tombol.getAttribute('data-evaluasi');
    const target = document.querySelector(`[data-evaluasi-hasil="${id}"]`);
    if (!target) {
      return;
    }
    const teksAwal = tombol.textContent;
    tombol.disabled = true;
    tombol.textContent = 'Menilai...';

    function pesanGalat(data, fallback) {
      if (data && typeof data.detail === 'string') {
        return data.detail;
      }
      return fallback;
    }

    function renderEvaluasi(data) {
      target.textContent = '';
      target.className = 'mt-3 rounded border border-line bg-paper p-3 text-sm';
      const box = document.createElement('div');
      const head = document.createElement('p');
      head.className = 'flex flex-wrap items-center gap-2 font-semibold';
      const grade = document.createElement('span');
      grade.className = 'rounded bg-accent px-1.5 py-0.5 font-mono text-xs text-white';
      grade.textContent = data.grade || '-';
      head.appendChild(document.createTextNode('Hasil Evaluasi AI'));
      head.appendChild(grade);
      box.appendChild(head);

      const score = document.createElement('p');
      score.className = 'mt-1 font-mono text-xs text-muted';
      const similarity =
        typeof data.similarity_score === 'number'
          ? data.similarity_score.toFixed(2)
          : '-';
      const isFallback = String(data.source || '').toLowerCase().includes('fallback');
      const modeBadge = document.createElement('span');
      modeBadge.className = isFallback
        ? 'badge badge-menunggu ml-1'
        : 'badge badge-disetujui ml-1';
      modeBadge.textContent = isFallback ? 'Fallback' : 'Evaluator';
      score.textContent = `Skor kemiripan: ${similarity} · Sumber: ${data.source || '-'}`;
      score.appendChild(modeBadge);
      box.appendChild(score);

      if (data.notes) {
        const notes = document.createElement('p');
        notes.className = 'mt-1 text-ink-900';
        notes.textContent = data.notes;
        box.appendChild(notes);
      }
      target.appendChild(box);
      target.hidden = false;
    }

    try {
      const response = await fetch(`/api/peminjaman/${id}/evaluate`, {
        method: 'POST',
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
      });
      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }
      if (response.status === 401) {
        window.location.href = '/login';
        return;
      }
      if (!response.ok) {
        target.hidden = false;
        target.className =
          'mt-3 rounded border border-red-300 bg-red-soft p-3 text-sm text-red-800';
        target.textContent = pesanGalat(data, 'Gagal mengevaluasi peminjaman.');
        tombol.disabled = false;
        tombol.textContent = teksAwal;
        return;
      }
      renderEvaluasi(data);
      tombol.disabled = false;
      tombol.textContent = 'Nilai Ulang';
    } catch {
      target.hidden = false;
      target.className =
        'mt-3 rounded border border-red-300 bg-red-soft p-3 text-sm text-red-800';
      target.textContent = 'Tidak dapat terhubung ke server.';
      tombol.disabled = false;
      tombol.textContent = teksAwal;
    }
  });
})();
