# Silika Plant Manager

Aplikasi desktop Windows untuk pencatatan operasional pabrik grading/pengayakan pasir silika. Versi fondasi menggunakan Python Tkinter dan SQLite lokal, untuk satu komputer.

## Status

- Versi fondasi: `1.0.0` (MVP operasional).
- Platform: Windows 10/11.
- Database: SQLite lokal, disimpan di `%LOCALAPPDATA%\\SilikaPlantManager\\silika_plant.db`.
- Mode penggunaan: satu komputer / satu pengguna pada satu waktu.

## Fitur versi fondasi

- Dashboard ringkasan produksi, stok, penjualan, piutang, dan pengeluaran.
- Data karyawan, pengaturan shift, absensi harian manual, status hadir/izin/sakit/cuti/alpa, perhitungan keterlambatan dan jam kerja, serta ekspor rekap CSV.
- Master data supplier, pelanggan, dan produk/grade.
- Pembelian bahan baku dan penambahan stok raw material.
- Produksi per batch, konsumsi bahan baku, hasil per grade, yield, dan biaya langsung.
- Quality Control dengan status Pending, Passed, Rework, dan Rejected.
- Stok bahan baku dan produk jadi berdasarkan status QC.
- Penjualan produk berstatus Passed, invoice satu produk per transaksi, pembayaran awal, penerimaan pembayaran piutang lanjutan, dan pemantauan sisa piutang.
- Pengeluaran operasional umum.
- Log maintenance mesin/aset.
- Preview dan ekspor laporan CSV.
- Backup dan restore database.

Status implementasi setiap modul dan batasannya dijelaskan pada [docs/FEATURE_STATUS.md](docs/FEATURE_STATUS.md).

## Struktur proyek

```text
managementpabrik/
├── app.py                 # Aplikasi desktop Tkinter
├── database.py            # Skema dan operasi SQLite
├── run_windows.bat        # Menjalankan aplikasi dari source
├── build_windows.bat      # Membuat installer Windows
├── installer.iss          # Konfigurasi installer Inno Setup 6
├── requirements.txt       # Dependensi pengembangan/build
├── README.md
└── docs/
    └── BRANCHING.md       # Aturan branch dan alur kontribusi
```

## Menjalankan dari source

1. Instal Python 3.10 atau lebih baru dari https://www.python.org/downloads/windows/.
2. Saat instalasi, aktifkan **Add Python to PATH**.
3. Clone repository dan masuk ke folder proyek.
4. Jalankan `run_windows.bat`, atau jalankan `python app.py`.

Tidak ada paket Python eksternal yang wajib untuk menjalankan aplikasi dari source. PyInstaller hanya diperlukan untuk membuat EXE.

## Menjalankan pengujian

Jalankan dari folder proyek:

```bash
python -m compileall -q app.py database.py tests
python -m unittest discover -s tests -v
```

GitHub Actions juga menjalankan pemeriksaan sintaks dan unit test saat ada push atau pull request ke `develop` dan `main`.

## Membuat installer Windows (distribusi pengguna)

Aplikasi untuk pengguna akhir didistribusikan **hanya sebagai installer Windows** bernama `SilikaPlantManager-Setup.exe`. Tidak ada paket portable yang perlu dijalankan dari folder hasil ekstrak.

### Membuat installer di komputer Windows

Persyaratan build:
- Windows 10/11 64-bit.
- Python 3.10 atau lebih baru versi 64-bit, dengan komponen Tkinter.
- Inno Setup 6.

Langkah:
1. Masuk ke folder repository dan pindah ke branch `develop` yang terbaru:
   ```bat
   git switch develop
   git pull origin develop
   ```
2. Instal Python 3.10+ 64-bit dan aktifkan opsi **Add Python to PATH**.
3. Instal Inno Setup 6 dari https://jrsoftware.org/isinfo.php.
4. Jalankan `build_windows.bat` dengan klik dua kali atau melalui Command Prompt di folder repository.
   - Script mendeteksi `py -3` atau `python`; Python Launcher `py` tidak wajib jika perintah `python` tersedia.
   - Script membuat virtual environment `.venv-build`, memasang PyInstaller, menjalankan pemeriksaan sintaks dan unit test, lalu membangun installer.
5. Setelah berhasil, ambil installer di `release\SilikaPlantManager-Setup.exe`.

Jika Python tidak terdeteksi otomatis, tentukan lokasi executable Python sebelum menjalankan script:
```bat
set SPMP_PYTHON_EXE=C:\Python312\python.exe
build_windows.bat
```

Jika Inno Setup terpasang di lokasi khusus:
```bat
set ISCC_EXE=C:\Tools\Inno Setup 6\ISCC.exe
build_windows.bat
```

Script hanya membuat installer untuk distribusi. Folder `build\staging` adalah file kerja sementara dan bukan paket portable yang dibagikan.

### Membuat installer melalui GitHub Actions

Workflow **Build Windows Installer** menggunakan `build_windows.bat` yang sama dengan build lokal, sehingga proses yang diuji di GitHub sama dengan proses di komputer Windows. Workflow berjalan otomatis saat file aplikasi, tes, atau konfigurasi build berubah di branch `develop`, dan juga dapat dijalankan manual:
1. Buka tab **Actions** di repository.
2. Pilih workflow **Build Windows Installer**.
3. Klik **Run workflow** dan pilih branch `develop`.
4. Setelah workflow berhasil, unduh artifact `SilikaPlantManager-Setup`.
5. Ekstrak ZIP artifact, lalu jalankan `SilikaPlantManager-Setup.exe`.

Artifact berisi installer, bukan aplikasi portable.

### Instalasi dan penyimpanan data

- Installer memasang aplikasi ke `C:\\Program Files\\SilikaPlantManager` secara default.
- Shortcut Start Menu dibuat saat instalasi; shortcut Desktop juga tersedia sebagai opsi instalasi.
- Aplikasi dapat dihapus melalui **Windows Settings → Apps → Installed apps**.
- Database tetap disimpan di `%LOCALAPPDATA%\\SilikaPlantManager\\silika_plant.db`, di luar folder instalasi. Menghapus atau memperbarui aplikasi tidak menghapus database tersebut.
- `run_windows.bat` hanya untuk menjalankan source code saat pengembangan; bukan cara distribusi untuk pengguna akhir.

## Database dan backup

Database dibuat otomatis di `%LOCALAPPDATA%\\SilikaPlantManager\\silika_plant.db`, terpisah dari folder aplikasi agar pembaruan program tidak menghapus data. Lakukan backup secara berkala dan simpan salinannya di media lain.

## Catatan perhitungan versi 1.0

- Biaya bahan baku per ton pembelian = harga bahan baku per ton + ongkos angkut masuk per ton.
- Nilai persediaan menggunakan metode rata-rata bergerak sederhana berdasarkan transaksi persediaan.
- HPP batch = biaya bahan baku yang dikonsumsi + listrik + tenaga kerja langsung + biaya langsung lain.
- HPP per ton output = total biaya batch / total tonase output.
- Biaya batch dialokasikan rata per ton ke semua grade dalam batch.
- Yield = total output / bahan baku yang diproses x 100%.
- Produk Pending, Rework, dan Rejected tidak dapat dijual.
- Pembayaran penjualan dicatat terpisah agar piutang dapat dipantau.
- Biaya langsung produksi jangan dicatat ulang sebagai pengeluaran umum karena dapat menggandakan biaya.
- Pengeluaran umum belum otomatis dialokasikan ke HPP produk.

## Batasan yang diketahui

Versi ini adalah MVP operasional, bukan sistem akuntansi/ERP tersertifikasi. Belum mendukung multi-user, multi-komputer, approval berjenjang, multi-item invoice, cetak invoice/surat jalan, integrasi timbangan, sinkronisasi cloud, dan penguncian periode akuntansi. Verifikasi metode HPP, pajak, QC, K3, dan kebijakan persediaan sebelum dipakai untuk laporan resmi.

## Alur pengembangan

Gunakan `main` untuk kode stabil, `develop` untuk integrasi, dan branch `feature/*` untuk pengembangan per modul. Detailnya ada di [docs/BRANCHING.md](docs/BRANCHING.md).
