# Keamanan

Dokumen ini menjelaskan model ancaman, kontrol keamanan yang diterapkan, risiko
yang masih diterima, dan checklist sebelum deploy publik.

> **Ringkasan penting:** aplikasi ini adalah prototipe testnet. Aplikasi **belum
> memiliki login pengguna**. Jika private key Admin/BPOM/Produsen/Distributor
> dimuat ke aplikasi publik, siapa pun yang membuka aplikasi dapat bertindak
> sebagai role tersebut. Untuk demo publik, gunakan **Mode Demo** atau **mode
> baca-saja tanpa private key**.

---

## 1. Versi yang Didukung

| Versi | Status |
|-------|--------|
| 2.0.x | Didukung (testnet/demo) |
| 1.x | Tidak didukung |

---

## 2. Melaporkan Kerentanan

Jangan membuka issue publik untuk kerentanan yang dapat dieksploitasi. Hubungi
pemilik repository secara privat melalui GitHub, sertakan:

- deskripsi kerentanan dan dampaknya;
- langkah reproduksi;
- versi/commit yang terdampak;
- saran perbaikan (jika ada).

Karena ini proyek akademik, tidak ada SLA formal. Perbaikan akan dilakukan
secepatnya setelah laporan diverifikasi.

---

## 3. Model Ancaman

### 3.1 Aset yang dilindungi

- Integritas keputusan BPOM (tidak dapat dipalsukan).
- Otoritas role (Admin, BPOM, Produsen, Distributor).
- Private key akun testnet.
- Kepercayaan pengguna terhadap data sertifikat.

### 3.2 Aktor ancaman

| Aktor | Kemampuan | Dampak |
|-------|-----------|--------|
| Pengunjung anonim | Membuka aplikasi, melihat data | Dapat memakai akun yang key-nya dimuat |
| Pemegang key role | Mengirim transaksi sah | Sesuai desain; key bocor = penyalahgunaan |
| Pengguna jahat on-chain | Memanggil kontrak langsung | Dibatasi access control |
| Penyedia RPC | Melihat transaksi, memilih mempool | Tidak melihat private key |
| Penyerang supply chain | Mengubah dependency | Dapat mencuri key / merusak aplikasi |

### 3.3 Asumsi

- Smart contract di-deploy di jaringan uji (Sepolia/Hardhat), bukan mainnet.
- Private key testnet tidak dipakai ulang di akun lain.
- Streamlit Secrets tidak dapat diakses publik.
- Pengguna memahami bahwa data on-chain bersifat publik.

---

## 4. Risiko Kritis Deployment Publik

Streamlit Community Cloud tidak menyediakan autentikasi per pengguna. Sidebar
aplikasi menampilkan **semua akun yang key-nya dimuat**. Artinya:

- Jika `ADMIN_PRIVATE_KEY`, `BPOM_PRIVATE_KEY`, `PRODUSEN_PRIVATE_KEY`, dan
  `DISTRIBUTOR_PRIVATE_KEY` diisi, setiap pengunjung dapat memilih akun tersebut
  dan mengirim transaksi.
- Ini bukan bug kontrak; ini konsekuensi aplikasi tanpa lapisan login.

### Mitigasi yang direkomendasikan

| Skenario | Konfigurasi |
|----------|-------------|
| Demo publik | `BLOCKCHAIN_MODE = "demo"` — tidak ada key nyata |
| Demo Sepolia baca-saja | `BLOCKCHAIN_MODE = "rpc"` + `CONTRACT_ADDRESS`, **tanpa private key** |
| Demo interaktif terbatas | Gunakan akun testnet khusus dengan saldo kecil; sadari siapa pun dapat memakainya |
| Produksi | Tambahkan autentikasi + otorisasi, gunakan backend penandatanganan terpisah (HSM/KMS/multisig) |

**Jangan pernah** memakai private key mainnet atau key yang juga dipakai untuk
aset berharga.

---

## 5. Kontrol Keamanan Smart Contract

### 5.1 Kontrol akses

| Fungsi | Modifier |
|--------|----------|
| `setBPOM` | `onlyAdmin` |
| `setProdusen` | `onlyAdmin` |
| `setDistributor` | `onlyAdmin` |
| `tambahProduk` | `onlyProdusen` |
| `verifikasiBPOM` | `onlyBPOM` |
| `terimaDistributor` | `onlyDistributor` |

Admin bersifat `immutable`: tidak ada fungsi untuk mengganti admin. Ini
menghilangkan risiko pengambilalihan admin, tetapi juga berarti kehilangan key
admin = kehilangan kemampuan mengelola role.

### 5.2 Reentrancy

- Semua fungsi yang mengubah state memakai `nonReentrant`.
- `_mintSertifikat` memakai `_safeMint`, yang dapat memanggil callback pada
  penerima kontrak.
- State (`statusBPOM`, `statusDistribusi`) diperbarui **sebelum** `_safeMint`.
- Tidak ada transfer ETH keluar; permukaan reentrancy terbatas pada callback ERC-721.

### 5.3 Validasi input on-chain

- Batch ID: 1–50 byte, unik.
- Nama produk: 1–100 byte.
- Nomor BPOM: 1–50 byte, wajib saat menyetujui.
- Lokasi: 1–100 byte, wajib pada verifikasi dan distribusi.
- Tanggal: format `YYYY-MM-DD`, tanggal kalender valid, tahun ≥ 1970,
  `kadaluarsa > produksi`.
- Alamat nol ditolak untuk role.
- Admin tidak dapat dijadikan BPOM/Produsen/Distributor.

### 5.4 Integritas status

- Verifikasi hanya dapat dilakukan sekali per batch.
- Distribusi hanya dapat dilakukan setelah verifikasi dan hanya sekali.
- Riwayat bersifat append-only; tidak ada fungsi hapus/ubah.
- Event mencatat aktor dan timestamp blok.

### 5.5 Keterbatasan kontrak

- Tidak ada `pause`; jika ditemukan bug, kontrak tidak dapat dihentikan.
- Tidak ada upgrade proxy; perbaikan memerlukan deploy alamat baru.
- Tidak ada multisig bawaan.
- NFT dapat ditransfer (bukan soulbound).
- String disimpan on-chain; biaya gas lebih tinggi.

---

## 6. Kontrol Keamanan Aplikasi

### 6.1 Secret management

- Private key dibaca dari Streamlit Secrets terlebih dahulu, lalu environment
  variable, lalu `.env` lokal.
- `.env`, `.env.*` (kecuali `.env.example`), dan `.streamlit/secrets.toml`
  di-gitignore.
- Private key tidak pernah dicetak ke log atau ditampilkan di UI.
- Penandatanganan dilakukan lokal; hanya transaksi bertanda tangan yang dikirim
  ke RPC.

### 6.2 Pencegahan XSS

`ui.py` meng-escape seluruh nilai dinamis dengan `html.escape` sebelum dirender
sebagai HTML. Data dari blockchain (nama produk, nomor BPOM, lokasi, peristiwa)
diperlakukan sebagai teks tidak tepercaya.

### 6.3 Penanganan error

- `ChainError` membungkus error agar detail internal tidak bocor berlebihan.
- Pesan revert dipotong maksimal 300 karakter.
- Jika koneksi/konfigurasi gagal, aplikasi berhenti dengan petunjuk, bukan
  menampilkan stack trace ke pengguna.

### 6.4 Validasi artefak

`chain.muat_artefak()` memeriksa keberadaan fungsi wajib di ABI. Jika artefak
lama/tidak cocok, aplikasi menolak berjalan. Ini mencegah transaksi dibangun
dengan ABI yang salah.

### 6.5 Konkurensi transaksi

Lock proses (`threading.Lock`) dan nonce `pending` mengurangi risiko benturan
nonce antar sesi Streamlit. Ini bukan jaminan penuh untuk banyak instance;
produksi memerlukan antrean transaksi terpusat.

---

## 7. Hasil Audit dan Pengujian

| Pemeriksaan | Hasil |
|-------------|-------|
| Slither (`--exclude-dependencies`) | 0 high, 0 medium, 0 low, 1 informational |
| Test Hardhat | 38 lulus |
| Test Streamlit | 8 lulus |
| Ukuran deployed bytecode | 15.755 byte (batas 24.576) |
| Reentrancy guard | Ada pada semua fungsi state-changing |
| Access control | Ada pada semua fungsi sensitif |
| Input validation | Ada untuk field utama |

Temuan informational Slither adalah perbedaan versi pragma pada dependency
OpenZeppelin. Detail: [audit/slither-final.txt](audit/slither-final.txt).

Baseline scan sebelumnya memiliki 55 hasil, mayoritas dari OpenZeppelin. Temuan
proyek yang relevan sudah diperbaiki; lihat [AUDIT.md](AUDIT.md).

---

## 8. Risiko yang Diterima

| Risiko | Tingkat | Catatan |
|--------|---------|---------|
| Tanpa autentikasi aplikasi | **Tinggi** untuk key nyata | Gunakan demo/baca-saja; tambahkan login sebelum produksi |
| Admin key hilang | Tinggi | Admin immutable; simpan key dengan aman |
| BPOM single key | Sedang | Pertimbangkan multisig |
| NFT dapat dipindahkan | Rendah | Desain saat ini; bukan soulbound |
| Data on-chain publik | Sedang | Jangan simpan data pribadi |
| Kontrak tidak upgradeable | Sedang | Uji menyeluruh sebelum deploy |
| Mode Demo global | Rendah | Data sementara, bukan rahasia |
| Dependency beta (`eth-tester`) | Rendah | Dipin pada versi teruji; pantau pembaruan |
| Repo history berisi `.venv` | Rendah | Clone lebih besar; opsional purge |

---

## 9. Checklist Sebelum Deploy Publik

- [ ] Gunakan Mode Demo, atau mode RPC **tanpa** private key.
- [ ] Jika memuat private key: pahami bahwa semua pengunjung dapat memakainya.
- [ ] Hanya gunakan akun testnet khusus; saldo minimal.
- [ ] Tidak ada private key di repository, commit, issue, atau screenshot.
- [ ] `CONTRACT_ADDRESS` dan `CHAIN_ID` sesuai jaringan.
- [ ] Kontrak sudah diuji di testnet.
- [ ] `npm test` dan `pytest` lulus.
- [ ] Slither tidak menemukan high/medium.
- [ ] Secrets Streamlit hanya berisi nilai yang memang boleh dipublikasikan.
- [ ] Dokumentasi menyatakan proyek adalah prototipe testnet.

---

## 10. Kesiapan Produksi (Gate)

Jangan anggap aplikasi ini siap produksi sampai hal berikut selesai:

1. Autentikasi dan otorisasi pengguna di lapisan aplikasi.
2. Penandatanganan transaksi di backend aman (KMS/HSM), bukan key di proses UI.
3. Multisig untuk admin/BPOM.
4. Audit pihak ketiga dan pengujian penetrasi.
5. Mekanisme pause/upgrade atau prosedur migrasi yang teruji.
6. Monitoring, alerting, dan rate limiting.
7. Kebijakan retensi dan privasi data.
8. Prosedur rotasi dan pemulihan key.
9. CI keamanan (Slither, dependency scanning, secret scanning).
10. Uji beban dan uji kegagalan RPC.

---

## 11. Respons Insiden

Jika private key testnet diduga bocor:

1. Nonaktifkan akun terkait dari kontrak (Admin memanggil `setProdusen`/
   `setDistributor` dengan `false`, atau `setBPOM` ke alamat baru).
2. Hapus key dari Streamlit Secrets dan redeploy/restart.
3. Periksa transaksi mencurigakan di block explorer.
4. Ganti key dan perbarui role.
5. Dokumentasikan insiden dan penyebabnya.

Jika key admin bocor:

- Tidak ada fungsi untuk mengganti admin. Satu-satunya solusi adalah deploy
  kontrak baru dan migrasi data. Karena itu, key admin harus disimpan sangat aman.

---

## 12. Privasi Data

Semua data yang ditulis ke blockchain bersifat **publik dan permanen**:

- nama produk;
- nomor BPOM;
- tanggal produksi/kadaluarsa;
- alamat wallet;
- lokasi;
- riwayat dan timestamp.

Jangan memasukkan data pribadi (nama orang, NIK, alamat rumah, nomor telepon,
koordinat presisi) ke field yang tersedia. Untuk kebutuhan tersebut, simpan
hash/referensi off-chain dan hanya catat hash-nya on-chain.
