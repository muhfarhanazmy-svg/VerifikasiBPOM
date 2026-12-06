# Laporan Audit Proyek Verifikasi BPOM

- **Tanggal audit:** 1 Desember 2026
- **Pembaruan terakhir:** 6 Desember 2026 (versi 2.1.0)
- **Versi yang diaudit:** 2.1.0
- **Ruang lingkup:** smart contract `contracts/Verifikasi.sol`, aplikasi Streamlit
  (`app.py`, `chain.py`, `ui.py`), skrip deployment, konfigurasi, dependensi, dan
  kesiapan deploy ke Streamlit Community Cloud.
- **Metode:** tinjauan manual kode, analisis statis Slither 0.11.6, pengujian unit
  Hardhat, pengujian aplikasi Streamlit (`AppTest`), dan uji end-to-end Mode Demo.

---

## 1. Ringkasan Eksekutif

Proyek berada pada kondisi **siap deploy sebagai prototipe/testnet**, dengan catatan
keamanan penting: aplikasi belum memiliki autentikasi pengguna dan private key role
dimuat ke dalam proses aplikasi. Untuk demo publik, gunakan **Mode Demo** atau mode
**baca-saja**; jangan memuat private key Admin/BPOM ke aplikasi publik.

Perbaikan utama pada versi 2.0.0:

1. Aplikasi tidak lagi bergantung pada `localhost:8545`; tersedia mode `demo`,
   `local`, dan `rpc`.
2. Artefak ABI + bytecode dibundel di `build/SertifikasiProduk.json` sehingga
   Streamlit Community Cloud tidak membutuhkan Node.js.
3. Validasi tanggal, panjang input, dan lokasi dipindahkan ke on-chain.
4. `assert` tautologis dihapus; `admin` dijadikan `immutable`.
5. UI distributor dan riwayat on-chain ditambahkan.
6. 38 test Hardhat dan 8 test Streamlit ditambahkan dan lulus.
7. Analisis Slither akhir: **0 high, 0 medium, 0 low, 1 informational**.

### Pembaruan 2.1.0

- Role dan seluruh alur distributor **dihapus**: `distributor`,
  `setDistributor`, `terimaDistributor`, `StatusDistribusi`, `statusDistribusi`,
  event `DistribusiDiperbarui`, serta halaman **Distribusi**.
- Alur berakhir di verifikasi BPOM dan penerbitan NFT.
- Ditambahkan `versiKontrak` dan pemeriksaan versi di `chain.py` untuk mencegah
  aplikasi memakai kontrak lama setelah deploy ulang.
- Test menjadi 33 Hardhat + 7 Streamlit.
- Temuan audit nomor 5, 6, 8, dan 11 di bawah ini bersifat historis karena
  komponen distributor sudah dihapus.

---

## 2. Temuan Baseline dan Status Perbaikan

| # | Temuan | Tingkat | Status | Perbaikan |
|---|--------|---------|--------|-----------|
| 1 | Direktori `.venv` ter-track Git (±14.000 file, repo ±132 MB) | Tinggi | ✅ Selesai | `git rm -r --cached .venv`, `.gitignore` diperbarui |
| 2 | `app.py` hardcoded `http://127.0.0.1:8545` dan akun Hardhat unlocked | Tinggi | ✅ Selesai | Adapter `chain.py` dengan mode `demo`/`local`/`rpc`/`auto` |
| 3 | Tidak ada `requirements.txt` | Tinggi | ✅ Selesai | `requirements.txt` + `requirements-dev.txt` dengan versi teruji |
| 4 | Path ABI salah (`SertifikasiProduk.sol`, bukan `Verifikasi.sol`) dan `artifacts/` di-gitignore | Tinggi | ✅ Selesai | `npm run build` mengekspor ke `build/SertifikasiProduk.json` yang di-commit |
| 5 | UI memakai 4 label status distribusi, kontrak hanya punya 3 enum | Sedang | ✅ Selesai | `ui.STATUS_DISTRIBUSI` disamakan dengan enum kontrak |
| 6 | `assert` tautologis di `terimaDistributor` | Rendah | ✅ Selesai | Dihapus; diganti validasi lokasi dan urutan status |
| 7 | `npm test` masih memakai test boilerplate `Lock` | Sedang | ✅ Selesai | `test/Verifikasi.js` dengan 33 test |
| 8 | Role distributor ada di kontrak, tetapi tidak ada UI | Sedang | ✅ Selesai | Halaman **Distribusi** + pengelolaan role distributor |
| 9 | Validasi tanggal hanya di UI (format bebas, urutan tidak dicek on-chain) | Sedang | ✅ Selesai | Parser `YYYY-MM-DD` + validasi hari/bulan/kabisat + `kadaluarsa > produksi` |
| 10 | Panjang input tidak dibatasi on-chain | Rendah | ✅ Selesai | Batas 50/100/50/100 karakter untuk batch, nama, nomor BPOM, lokasi |
| 11 | Lokasi verifikasi/distribusi boleh kosong | Rendah | ✅ Selesai | `require` lokasi tidak kosong dan maksimal 100 karakter |
| 12 | `admin` dapat diubah? / state variable bukan immutable | Info | ✅ Selesai | `address public immutable admin` |
| 13 | Event address tidak ter-index | Info | ✅ Selesai | `akun`, `produsen`, `pemilik`, `aktor` diberi `indexed` |
| 14 | `reentrancy-events` pada alur mint | Info | ✅ Selesai | State diperbarui sebelum `_safeMint`; `nonReentrant` dipertahankan |
| 15 | `hardhat.config.js` memakai `modelChecker` dan `allowUnlimitedContractSize` | Rendah | ✅ Selesai | Konfigurasi dibersihkan; optimizer 200 runs |
| 16 | Workflow Slither memakai `checkout@v3` dan tidak menyiapkan Node/npm | Sedang | ✅ Selesai | Workflow diperbarui: Node 20, `npm ci`, compile, action v0.4.2 |
| 17 | Belum ada halaman dokumentasi/riwayat di aplikasi | Rendah | ✅ Selesai | Halaman **Tentang Proyek**, riwayat produk on-chain, dan folder `docs/` |
| 18 | Tidak ada penanganan error transaksi yang ramah | Rendah | ✅ Selesai | `ChainError`, parsing revert reason, notifikasi UI |

---

## 3. Perbaikan Smart Contract

### 3.1 Validasi tanggal on-chain

Sebelumnya tanggal hanya diperiksa di UI. Kontrak sekarang memvalidasi:

- panjang tepat 10 karakter;
- pemisah `-` pada posisi 4 dan 7;
- semua digit angka;
- tahun ≥ 1970, bulan 1–12, hari sesuai kalender (termasuk tahun kabisat);
- `tanggalKadaluarsa > tanggalProduksi`.

Implementasi: `_parseTanggal`, `_angka`, `_hariDalamBulan`, `_kabisat`.

### 3.2 Pembatasan input

| Field | Batas |
|-------|-------|
| `batchId` | 1–50 byte |
| `namaProduk` | 1–100 byte |
| `nomorBPOM` | 1–50 byte (wajib jika disetujui) |
| `lokasi` | 1–100 byte (wajib) |

Batas ini mencegah penyalahgunaan storage/gas dan menjaga kualitas data.

### 3.3 Kontrol akses dan reentrancy

- `onlyAdmin` pada pengaturan role.
- `onlyProdusen` pada pendaftaran produk.
- `onlyBPOM` pada keputusan verifikasi.
- `nonReentrant` pada semua fungsi yang mengubah state dan/atau memanggil
  `_safeMint`.
- Efek state (`statusBPOM`) diperbarui sebelum interaksi eksternal (`_safeMint`),
  mengikuti pola checks-effects-interactions.

### 3.4 `safeMint` dipertahankan

`_safeMint` tetap dipakai agar penerima kontrak dapat menangani NFT dengan benar.
Risiko reentrancy dikendalikan oleh `nonReentrant` dan urutan efek-efek. Jika
sertifikat ingin dijadikan *soulbound* (tidak dapat dipindahkan), itu adalah
perubahan desain terpisah dan belum diterapkan.

### 3.5 Ukuran kontrak

| Metrik | Nilai |
|--------|-------|
| Creation bytecode | 14.419 byte |
| Deployed bytecode | 13.839 byte |
| Batas EIP-170 | 24.576 byte |
| Sisa ruang | ±10.737 byte |

Kontrak masih berada di bawah batas ukuran dan dapat dikompilasi dengan optimizer
200 runs.

---

## 4. Perbaikan Aplikasi

### 4.1 Mode koneksi

`chain.py` mendukung:

- **demo** — PyEVM/eth-tester in-memory; auto-deploy + seed; tanpa Node/RPC.
- **local** — Hardhat node, akun unlocked.
- **rpc** — RPC publik + private key dari Streamlit Secrets, dengan penandatanganan
  lokal dan manajemen nonce/gas.
- **auto** — coba RPC publik jika dikonfigurasi, lalu Hardhat lokal, lalu demo.

### 4.2 Keamanan tampilan

`ui.py` meng-escape seluruh nilai dinamis sebelum dimasukkan ke HTML
(`html.escape`), sehingga data pengguna seperti nama produk tidak dapat menyuntikkan
HTML/JavaScript ke halaman.

### 4.3 Artefak build

`scripts/export-artifact.js` menyalin ABI, bytecode, dan versi compiler dari
`artifacts/` ke `build/SertifikasiProduk.json`. File ini di-commit agar aplikasi
dapat berjalan tanpa Hardhat. `chain.muat_artefak()` juga memvalidasi bahwa ABI
memiliki fungsi-fungsi wajib, sehingga ABI lama tidak akan dipakai secara diam-diam.

### 4.4 Halaman aplikasi

Dashboard, Daftar Produk, Tambah Produk, Verifikasi BPOM, Detail Produk,
Pengaturan Akun, dan Tentang Proyek. Setiap halaman memeriksa role akun aktif dan
menampilkan pesan akses ditolak jika tidak berwenang.

---

## 5. Verifikasi dan Pengujian

### 5.1 Test smart contract

```text
npx hardhat test
33 passing
```

Mencakup deployment, manajemen role, pendaftaran produk, validasi tanggal/panjang
input, verifikasi/penolakan, mint NFT, riwayat, dan fungsi baca.

### 5.2 Test aplikasi

```text
pytest tests -q
7 passed
```

Mencakup dashboard Mode Demo, seluruh navigasi halaman, kontrol akses, penambahan
produk, verifikasi BPOM, pengaturan role, dan halaman dokumentasi.

### 5.3 Analisis statis Slither

Perintah:

```bash
slither . --exclude-dependencies
```

Hasil akhir 1 Desember 2026:

| Tingkat | Jumlah |
|---------|--------|
| High | 0 |
| Medium | 0 |
| Low | 0 |
| Informational | 1 |

Satu temuan informational adalah `pragma` — perbedaan versi pragma pada dependensi
OpenZeppelin, bukan pada kontrak proyek. Bukti lengkap:
[`docs/audit/slither-final.txt`](audit/slither-final.txt).

> Baseline scan sebelumnya menampilkan 55 hasil, mayoritas berasal dari dependency
> OpenZeppelin. Temuan yang relevan dengan proyek (assert tautologis, event address
> tidak ter-index, reentrancy-events, immutable state) sudah diperbaiki atau
> didokumentasikan.

### 5.4 Uji end-to-end Mode Demo

Deploy otomatis + seed + transaksi berhasil dijalankan di PyEVM: pendaftaran produk,
verifikasi BPOM, mint NFT, dan pembacaan riwayat.

---

## 6. Risiko yang Masih Ada (Accepted Risks)

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| Aplikasi publik tanpa login | Siapa pun dapat memakai akun yang private key-nya dimuat | Gunakan Mode Demo / mode baca-saja; jangan memuat key role di aplikasi publik |
| Admin immutable | Jika key admin hilang, role tidak dapat diubah | Simpan key admin dengan aman; untuk produksi gunakan multisig (perubahan kontrak) |
| BPOM single address | Satu key BPOM dapat memutuskan semua batch | Gunakan key khusus testnet; pertimbangkan multisig di masa depan |
| NFT dapat dipindahkan | Sertifikat bukan soulbound | Dokumentasikan; tambahkan mekanisme soulbound jika diperlukan |
| Data demo global | Semua pengunjung berbagi state demo | Reset otomatis saat restart; gunakan Mode RPC untuk demo persisten |
| String on-chain mahal | Biaya gas lebih tinggi | Batas panjang input; untuk produksi pertimbangkan pemisahan metadata |
| Kontrak tidak upgradeable | Bug tidak dapat ditambal di alamat yang sama | Uji menyeluruh; deploy ulang + migrasi data jika perlu |
| Data on-chain publik | Tidak ada privasi | Jangan simpan data pribadi/rahasia di blockchain |
| Repo history masih berisi `.venv` | Clone lebih besar | Opsional purge history (BFG/filter-repo) — lihat DEPLOYMENT.md |

---

## 7. Rekomendasi Sebelum Produksi

1. Tambahkan autentikasi dan otorisasi tingkat aplikasi (mis. login + pemetaan
   pengguna ke role) sebelum memuat private key role apa pun.
2. Gunakan multisig/hardware wallet untuk admin dan BPOM, bukan hot wallet.
3. Audit kontrak oleh pihak ketiga dan uji di testnet dengan data realistis.
4. Pertimbangkan mekanisme soulbound, pause, dan upgradeability sesuai kebutuhan.
5. Tambahkan monitoring transaksi, logging, dan rate limiting.
6. Terapkan CI yang menjalankan `npm test`, `pytest`, dan Slither pada setiap PR.
7. Dokumentasikan prosedur pemulihan key dan rotasi role.
8. Pisahkan data pribadi dari data on-chain; simpan hanya hash/identitas batch.

---

## 8. Kesimpulan

Versi 2.1.0 memperbaiki temuan kritis yang menghalangi deploy (hardcoded RPC,
dependensi tidak terdokumentasi, ABI tidak tersedia), memperkuat validasi
on-chain, dan menyederhanakan alur dengan menghapus distributor. Hasil pengujian
dan Slither menunjukkan tidak ada temuan high/medium/low pada kontrak proyek.

Proyek **layak dideploy sebagai demo/testnet**, dengan syarat Mode Demo atau
mode baca-saja digunakan untuk akses publik. Untuk penggunaan produksi, temuan pada
bagian 6 dan 7 harus diselesaikan terlebih dahulu.
