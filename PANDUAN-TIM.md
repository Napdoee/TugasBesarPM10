# Panduan Tim

## Urutan kerja
1. Orang A membuat repo, menyalin semua file paket ini ke root, commit ke `main`.
2. Orang A membuka AI agent, jawab "A", lalu minta: "jalankan Phase 0". Push ke `main`.
3. Orang B clone/pull `main`. Sejak titik ini keduanya bisa bekerja bersamaan.
4. Masing-masing membuka AI agent, jawab A atau B, lalu minta: "kerjakan bagianku".
5. Gabungkan PR: **backend dulu**, lalu frontend.
6. Jalankan bagian "Integration check" di `docs/TESTING.md`, lalu beri tag `v1.0.0`.

## Kalau AI tidak bertanya A atau B
Claude Code membaca `CLAUDE.md`; banyak agent lain membaca `AGENTS.md`.
Kalau agent-mu tidak membacanya otomatis (atau kamu memakai chat biasa),
ketik: "Baca AGENTS.md dan ikuti dari STEP 0."

## Kalau perlu mengubah kontrak
Beri tahu temanmu, ubah `docs/CONTRACT.md` di PR kecil tersendiri, gabungkan,
lalu keduanya pull `main`.

## Harus dicek ke dosen / lembar tugas
- [ ] Daftar **10 topik praktikum** (belum ada di dokumen mana pun).
- [ ] Maksud "tabel Lighthouse before/after" (sementara: sebelum dan sesudah header Cache-Control).
- [ ] Apakah tambahan berikut diterima: status peminjaman (setujui/tolak/kembali)
      dan field `tanggal`.
- [ ] Apakah evaluator AI tiruan (mock) cukup, atau wajib model AI sungguhan.
