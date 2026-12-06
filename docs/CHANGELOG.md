# Changelog

Semua perubahan penting pada proyek ini didokumentasikan di sini.
Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/) dan
[Semantic Versioning](https://semver.org/lang/id/).

---

## [2.1.0] — 2026-12-06

Rilis ini menghapus alur distributor sehingga sistem hanya mencakup Admin, BPOM,
dan Produsen.

### Added

- **`versiKontrak`** pada smart contract (`"2.1.0"`) dan pemeriksaan versi di
  `chain.py`. Aplikasi kini menolak `CONTRACT_ADDRESS` yang masih menunjuk
  kontrak lama.
- **Panduan deploy ulang** di `docs/DEPLOYMENT.md` bagian 6, termasuk update
  Streamlit Secrets dan catatan migrasi data.

### Changed

- Alur berakhir di verifikasi BPOM dan penerbitan NFT; tidak ada status
  distribusi.
- Dashboard dan Daftar Produk tidak lagi menampilkan kolom/ringkasan distribusi.
- Halaman Pengaturan Akun hanya mengelola BPOM dan Produsen.
- Mode Demo memakai tiga akun contoh: Admin, BPOM, Produsen.
- Versi aplikasi dan paket menjadi `2.1.0`.
- Test menjadi **33 Hardhat** dan **7 Streamlit**.

### Removed

- Mapping `distributor`, modifier `onlyDistributor`, dan fungsi
  `setDistributor`.
- Enum `StatusDistribusi`, field `statusDistribusi`, fungsi
  `terimaDistributor` dan `cekStatusDistribusi`.
- Event `DistribusiDiperbarui`.
- Halaman **Distribusi**, tab **Kelola Distributor**, dan badge status
  distribusi.
- `DISTRIBUTOR_PRIVATE_KEY` dari contoh Secrets.
- Test dan dokumentasi yang khusus membahas distributor.

### Security

- Aplikasi menolak kontrak versi lama agar deployment usang tidak dipakai
  diam-diam setelah redeploy.
- Kontrak baru tetap harus di-deploy karena kontrak lama tidak upgradeable.

---

## [2.0.0] — 2026-12-01

Rilis ini berfokus pada perbaikan hasil audit, keamanan kontrak, dan kesiapan
deploy ke Streamlit Community Cloud.

### Added

- **`chain.py`** — adapter blockchain dengan mode `demo`, `local`, `rpc`, dan
  `auto`.
- **`ui.py`** — tema terang/gelap, badge status, kartu, tabel, notifikasi, dan
  escaping HTML.
- **Mode Demo** berbasis PyEVM/eth-tester: deploy kontrak + seed otomatis tanpa
  node/RPC/private key.
- **Halaman Distribusi** untuk konfirmasi penerimaan batch oleh distributor.
- **Halaman Tentang Proyek** berisi ringkasan audit, dokumentasi, dan catatan mode.
- **Riwayat produk on-chain** di halaman detail (aktor, peristiwa, lokasi, waktu).
- **Pengelolaan role distributor** di halaman Pengaturan Akun.
- **Validasi tanggal on-chain** (`YYYY-MM-DD`, hari/bulan/kabisat,
  `kadaluarsa > produksi`).
- **Batas panjang input on-chain** untuk batch, nama produk, nomor BPOM, dan
  lokasi.
- **`build/SertifikasiProduk.json`** — artefak ABI + bytecode + versi compiler
  yang di-commit agar runtime tidak membutuhkan Hardhat.
- **`scripts/export-artifact.js`** — ekspor artefak dari Hardhat ke `build/`.
- **`scripts/seed.js`** — data contoh untuk jaringan lokal.
- **`test/Verifikasi.js`** — 38 test Hardhat.
- **`tests/test_app.py`** — 8 test Streamlit dengan `AppTest`.
- **`requirements.txt`** dan **`requirements-dev.txt`** dengan versi teruji.
- **`.env.example`** dan **`.streamlit/secrets.toml.example`**.
- **Dokumentasi lengkap** di `docs/`: audit, deployment, arsitektur, panduan
  pengguna, keamanan, dan changelog.
- **`LICENSE`** (MIT).

### Changed

- `app.py` dirombak total: navigasi 8 halaman, pemilihan akun, role checking,
  penanganan error transaksi, dan tampilan status yang konsisten.
- Status distribusi UI disamakan dengan enum kontrak (3 status: Belum Dimulai,
  Menunggu Distributor, Selesai).
- `hardhat.config.js` dibersihkan: konfigurasi `modelChecker` dan
  `allowUnlimitedContractSize` dihapus; ditambahkan network Sepolia, dukungan
  `.env`, dan optimizer 200 runs.
- `package.json` scripts menjadi `compile`, `test`, `node`, `deploy:local`,
  `deploy:sepolia`, `seed:local`, `export:abi`, dan `build`.
- `scripts/deploy.js` menyimpan metadata deployment (chain ID, deployer, hash,
  waktu) ke `deployments/chain-<id>.json`, dan khusus jaringan lokal juga ke
  `deployment.json`.
- Workflow Slither diperbarui: `actions/checkout@v4`, Node 20, `npm ci`,
  compile, dan `--exclude-dependencies`.
- `.gitignore` diperbarui untuk `.venv`, secrets, cache, coverage, dan editor.
- `.streamlit/config.toml` memakai tema baru dan `gatherUsageStats = false`.
- README ditulis ulang dengan panduan cepat, arsitektur, dokumentasi, dan
  peringatan keamanan.

### Fixed

- Aplikasi tidak lagi hardcoded ke `http://127.0.0.1:8545`.
- Path artefak ABI yang salah (`SertifikasiProduk.sol` vs `Verifikasi.sol`)
  diperbaiki melalui pipeline `npm run build`.
- `assert` tautologis di `terimaDistributor` dihapus.
- Lokasi verifikasi/distribusi tidak lagi boleh kosong.
- `admin` dijadikan `immutable` untuk menghilangkan risiko perubahan admin.
- Event address (`akun`, `produsen`, `pemilik`, `aktor`) di-index.
- `reentrancy-events` diatasi dengan urutan effects-before-interactions dan
  `nonReentrant`.
- Role distributor yang sebelumnya hanya ada di kontrak kini tersedia di UI.
- Error transaksi kini ditampilkan sebagai pesan yang dapat dibaca.
- `.venv` di-untrack dari Git (±14.000 file dihapus dari index).

### Removed

- Boilerplate Hardhat `Lock` (`contracts/Lock.sol`, `test/Lock.js`,
  `ignition/modules/Lock.js`).
- Konfigurasi Hardhat yang tidak diperlukan (`modelChecker`,
  `allowUnlimitedContractSize`).
- File hasil scan Slither lama yang sudah tidak relevan
  (`slither-report.json`, `slither-summary.txt`, dan file scan teks di root).
  Ringkasan temuan baseline tetap didokumentasikan di `docs/AUDIT.md`.

### Security

- Analisis Slither akhir: **0 high, 0 medium, 0 low, 1 informational**.
- 38 test Hardhat dan 8 test Streamlit lulus.
- Ditambahkan peringatan eksplisit bahwa aplikasi tanpa login tidak boleh memuat
  private key role pada deployment publik.
- Private key hanya dibaca dari Secrets/env dan ditandatangani secara lokal.
- Nilai dinamis di HTML di-escape untuk mencegah XSS.

---

## [1.0.0] — Baseline

Versi awal proyek:

- Contract `SertifikasiProduk` dengan ERC-721, role sederhana, dan riwayat.
- Aplikasi Streamlit yang hanya berjalan di Hardhat lokal.
- Deployment manual dan data contoh.
- Belum ada test otomatis, dokumentasi deployment, atau dukungan cloud.

---

## Catatan Rilis 2.1.0

- Kontrak pada alamat lama (2.0.0) masih memiliki role distributor dan tidak
  dapat di-upgrade. Deploy alamat baru dan perbarui `CONTRACT_ADDRESS`.
- Data produk di kontrak lama tidak berpindah otomatis; daftarkan ulang lalu
  verifikasi ulang bila diperlukan.
- Aplikasi akan menampilkan error `Versi kontrak tidak cocok` jika Secrets masih
  menunjuk alamat lama.

---

## Catatan Rilis 2.0.0

- Repositori sudah siap untuk Streamlit Community Cloud dalam Mode Demo.
- Untuk Sepolia, deploy kontrak terlebih dahulu dan isi Secrets sesuai
  `docs/DEPLOYMENT.md`.
- Riwayat Git masih menyimpan `.venv` dari versi baseline. Langkah purge opsional
  (destruktif) dijelaskan di `docs/DEPLOYMENT.md` bagian 9.
