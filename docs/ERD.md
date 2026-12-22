# ERD

```mermaid
erDiagram
    ALAT ||--o{ PEMINJAMAN : "is borrowed in"
    ALAT {
        int id PK
        text nama
        text kategori
        int stok_total
        int stok_tersedia
        text deskripsi
    }
    PEMINJAMAN {
        int id PK
        text nim
        text nama
        text ruang_lab
        text tanggal
        int jam_ke
        int alat_id FK
        int jumlah
        text keperluan
        text status
        text token UK
        text created_at
    }
    JADWAL {
        int id PK
        text matkul
        text ruang
        text hari
        int jam
    }
```

`JADWAL` has no foreign key. A loan conflicts with a class when `ruang` equals
`ruang_lab`, `jam` equals `jam_ke`, and `hari` matches the weekday of `tanggal`.
`hari` values: Senin, Selasa, Rabu, Kamis, Jumat, Sabtu, Minggu.

## Constraints
- All columns NOT NULL; `deskripsi` defaults to ''.
- `CHECK (stok_total >= 0 AND stok_tersedia BETWEEN 0 AND stok_total)`
- `CHECK (jumlah >= 1)`, `CHECK (jam_ke BETWEEN 1 AND 8)`
- `status` in (menunggu, disetujui, ditolak, dikembalikan), default menunggu.
- `alat_id REFERENCES alat(id) ON DELETE RESTRICT`; run `PRAGMA foreign_keys = ON`
  on every connection.

## Atomic reservation
In one transaction:
`UPDATE alat SET stok_tersedia = stok_tersedia - ? WHERE id = ? AND stok_tersedia >= ?`.
If no row changes, raise InsufficientStockError and do not insert the loan.

## Seed (only when tables are empty)
5-6 tools and 3 schedule rows.
