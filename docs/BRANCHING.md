# Branching Strategy

## Branch permanen

- `main`: kode stabil dan rilis. Hanya menerima pull request dari `develop` atau hotfix yang telah diuji.
- `develop`: cabang integrasi semua fitur yang sedang dikerjakan.

## Feature branches

Buat branch fitur dari `develop`, dengan pola `feature/<module>`:

- `feature/dashboard`
- `feature/attendance`
- `feature/master-data`
- `feature/purchasing`
- `feature/inventory`
- `feature/production`
- `feature/quality-control`
- `feature/sales`
- `feature/finance`
- `feature/maintenance`
- `feature/reports`
- `feature/settings-backup`

## Alur kerja

1. Buat feature branch dari `develop`.
2. Kerjakan satu modul / satu tujuan per branch.
3. Jalankan pemeriksaan sintaks dan pengujian relevan.
4. Buka pull request `feature/*` -> `develop`.
5. Uji integrasi di `develop`.
6. Setelah siap rilis, buka pull request `develop` -> `main`.
7. Beri tag versi untuk rilis yang telah diverifikasi.

## Aturan keselamatan data

- Jangan commit database operasional (`*.db`, `*.db-wal`, `*.db-shm`) atau data pelanggan asli.
- Perubahan skema harus memiliki migrasi yang mempertahankan database lama.
- Backup database sebelum uji migrasi atau rilis.
- Perubahan stok, pembelian, produksi, QC, dan penjualan harus transaksional dan dapat diaudit.
- Jangan mengubah atau menghapus riwayat transaksi secara diam-diam; gunakan koreksi dengan jejak audit.

## Konvensi commit

Gunakan Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
