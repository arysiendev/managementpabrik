# Status Fitur — branch \`develop\`

Pemeriksaan dan pembaruan: 2 Desember 2026.

Dokumen ini membedakan fitur yang sudah memiliki alur kode dari fitur yang belum tersedia. Keberadaan menu tidak otomatis berarti seluruh proses operasional sudah lengkap.

## Sudah tersedia pada versi pengembangan

| Modul | Implementasi saat ini | Batasan penting |
|---|---|---|
| Dashboard | Ringkasan produksi, stok, penjualan, piutang, pengeluaran, jumlah hadir hari ini, dan aktivitas transaksi terakhir | Belum ada grafik, filter periode, atau analisis tren |
| Karyawan & absensi | Data karyawan, status aktif/nonaktif, shift, catatan hadir/izin/sakit/cuti/alpa, hitung keterlambatan dan durasi kerja, rekap CSV | Input masih manual oleh admin/operator; belum ada PIN, fingerprint, jadwal kalender, atau absensi mandiri |
| Master data | Tambah supplier, pelanggan, dan produk/grade | Belum tersedia edit data dan pengarsipan dari seluruh form master |
| Pembelian | Catat penerimaan bahan baku, harga, angkut, dan penambahan stok | Belum tersedia koreksi/pembatalan transaksi |
| Produksi | Batch produksi, konsumsi bahan baku, hasil per grade, yield, dan biaya langsung | Belum ada alur rework produksi yang terpisah |
| Quality Control | Catat hasil mesh, kadar air, SiO2, Fe2O3, dan keputusan Passed/Rework/Rejected | Belum ada validasi otomatis terhadap spesifikasi mutu per grade |
| Persediaan | Saldo bahan baku dan produk jadi menurut status QC serta nilai persediaan | Belum ada stok opname, penyesuaian stok, transfer gudang, atau kartu stok terfilter |
| Penjualan | Invoice satu produk per transaksi, penjualan hanya dari stok Passed, pembayaran awal dan pembayaran piutang lanjutan | Belum ada multi-item invoice, cetak invoice/surat jalan, retur, atau pengiriman |
| Pengeluaran | Catat biaya operasional umum | Belum ada anggaran, approval, atau rekonsiliasi kas/bank |
| Maintenance | Catat perawatan aset, biaya, dan tanggal jadwal berikutnya | Tanggal berikutnya belum menghasilkan pengingat otomatis |
| Laporan | Preview dan ekspor CSV pembelian, produksi, penjualan, dan pengeluaran | Belum ada filter tanggal dan laporan QC, persediaan, absensi, serta keuangan yang lengkap |
| Backup/restore | Backup SQLite dan pemulihan database; tabel baru dibuat otomatis saat inisialisasi | Belum ada backup terjadwal otomatis atau backup terenkripsi |

## Belum tersedia

- Login, akun pengguna, hak akses, dan jejak audit per pengguna.
- Pemakaian beberapa komputer atau beberapa pengguna secara bersamaan.
- Absensi mandiri dengan PIN, fingerprint, face recognition, atau impor mesin absensi.
- Kalender hari kerja, hari libur, rotasi shift, lembur, persetujuan izin/cuti, dan aturan payroll.
- Integrasi timbangan truk, barcode/QR, mesin produksi, dan alat laboratorium.
- Akuntansi lengkap, jurnal, neraca, laba-rugi, pajak, dan rekonsiliasi bank.
- Sinkronisasi cloud atau aplikasi mobile.

## Catatan penggunaan

- Database disimpan lokal pada komputer Windows. Lakukan backup sebelum uji coba dan sebelum memperbarui aplikasi.
- Absensi yang belum dicatat tidak otomatis dianggap Alpa. Operator harus mencatat status Alpa secara manual sampai kalender dan aturan hari kerja dikembangkan.
- Perhitungan keterlambatan memakai jam masuk shift dan toleransi menit yang disimpan pada shift karyawan.
- Hasil produksi selalu masuk status QC \`Pending\`; produk baru dapat dijual setelah QC mengubah status menjadi \`Passed\`.
- Sistem masih MVP operasional. Cocok untuk uji alur dan pencatatan awal, tetapi belum boleh dianggap sebagai sistem ERP/akuntansi atau payroll resmi tanpa validasi prosedur pabrik.
