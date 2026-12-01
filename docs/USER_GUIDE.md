# Panduan Pengguna

Panduan ini menjelaskan cara memakai aplikasi Verifikasi BPOM sesuai role.
Aplikasi dapat berjalan dalam Mode Demo (tanpa wallet/blockchain nyata), Hardhat
lokal, atau RPC testnet.

---

## 1. Peran dan Hak Akses

| Role | Hak akses | Halaman |
|------|-----------|---------|
| **Admin** | Mengatur akun BPOM, mengaktifkan/menonaktifkan produsen & distributor | Pengaturan Akun |
| **BPOM** | Menyetujui atau menolak batch | Verifikasi BPOM |
| **Produsen** | Mendaftarkan batch produk | Tambah Produk |
| **Distributor** | Mengonfirmasi penerimaan batch terverifikasi | Distribusi |
| **Publik** | Melihat dashboard, daftar produk, detail, riwayat | Dashboard, Daftar Produk, Detail Produk |
| **Semua role** | Melihat data dan riwayat | Dashboard, Daftar Produk, Detail Produk |

Satu akun dapat memiliki lebih dari satu role jika Admin mengaturnya demikian
(kecuali Admin yang tidak boleh dijadikan BPOM/Produsen/Distributor).

---

## 2. Status Produk

### 2.1 Status BPOM

| Status | Arti |
|--------|------|
| **Belum Diverifikasi** | Batch baru didaftarkan, menunggu keputusan BPOM |
| **Terverifikasi** | Batch disetujui; nomor BPOM tercatat; NFT diterbitkan |
| **Ditolak** | Batch ditolak; tidak ada NFT |

### 2.2 Status Distribusi

| Status | Arti |
|--------|------|
| **Belum Dimulai** | Batch belum disetujui BPOM |
| **Menunggu Distributor** | Batch terverifikasi, menunggu konfirmasi distributor |
| **Selesai** | Distributor sudah menerima batch |

---

## 3. Memulai Aplikasi

### 3.1 Mode Demo

Mode Demo langsung menyediakan empat akun contoh:

| Akun | Role |
|------|------|
| #0 `Admin (demo)` | Admin |
| #1 `BPOM (demo)` | BPOM |
| #2 `Produsen (demo)` | Produsen |
| #3 `Distributor (demo)` | Distributor |

Data contoh yang tersedia:

| Batch | Produk | Status BPOM | Distribusi |
|-------|--------|-------------|------------|
| `DEMO-001` | Paracetamol 500 mg | Terverifikasi | Selesai |
| `DEMO-002` | Sirup Batuk Herbal | Belum Diverifikasi | Belum Dimulai |
| `DEMO-003` | Vitamin C 1000 mg | Ditolak | Belum Dimulai |

Gunakan dropdown **Akun aktif** di sidebar untuk berpindah role. Tombol
**Reset Data Demo** mengembalikan data ke kondisi awal.

> Data Mode Demo bersifat global dan hilang saat aplikasi restart.

### 3.2 Hardhat Lokal / Sepolia

- **Lokal:** akun #0–#9 dari `npx hardhat node` muncul di dropdown.
- **Sepolia:** akun yang muncul adalah akun yang private key-nya diisi di Secrets.
  Jika tidak ada key, aplikasi hanya bisa membaca data (baca-saja).

---

## 4. Alur Kerja per Role

### 4.1 Admin — Menyiapkan Role

Lakukan sekali setelah kontrak di-deploy.

1. Pilih akun **Admin** di sidebar.
2. Buka **Pengaturan Akun**.
3. Tab **Atur BPOM**: masukkan alamat wallet BPOM → **Simpan**.
4. Tab **Kelola Produsen**: masukkan alamat produsen → pilih **Aktifkan** →
   **Simpan**.
5. Tab **Kelola Distributor**: masukkan alamat distributor → pilih **Aktifkan** →
   **Simpan**.
6. Tab **Cek Role**: masukkan alamat untuk memastikan role sudah benar.

Catatan:

- Admin tidak dapat dijadikan BPOM/Produsen/Distributor.
- Alamat nol (`0x000...`) ditolak.
- Menonaktifkan produsen/distributor tidak menghapus data lama; akun tersebut
  tidak bisa lagi mengirim transaksi baru.

### 4.2 Produsen — Mendaftarkan Produk

1. Pilih akun **Produsen**.
2. Buka **Tambah Produk**.
3. Isi:
   - **Batch ID** (wajib, maks. 50 karakter, unik).
   - **Nama Produk** (wajib, maks. 100 karakter).
   - **Tanggal Produksi** dan **Tanggal Kedaluwarsa**.
4. Klik **Daftarkan Produk**.
5. Konfirmasi transaksi dan tunggu hingga muncul notifikasi berhasil.

Aturan:

- Tanggal harus format `YYYY-MM-DD` dan merupakan tanggal kalender yang valid.
- Tanggal kedaluwarsa harus **setelah** tanggal produksi.
- Batch ID tidak boleh duplikat.
- Hanya akun produsen aktif yang dapat mendaftar.

Setelah terdaftar, status BPOM = **Belum Diverifikasi** dan distribusi =
**Belum Dimulai**.

### 4.3 BPOM — Memverifikasi Produk

1. Pilih akun **BPOM**.
2. Buka **Verifikasi BPOM**.
3. Pilih batch yang berstatus **Belum Diverifikasi**.
4. Periksa detail dan riwayat produk.
5. Isi:
   - **Nomor BPOM** — wajib jika menyetujui, maks. 50 karakter.
   - **Lokasi Verifikasi** — wajib, maks. 100 karakter.
6. Klik **Setujui** atau **Tolak**.

Jika disetujui:

- Status BPOM menjadi **Terverifikasi**.
- Status distribusi menjadi **Menunggu Distributor**.
- NFT sertifikat diterbitkan ke alamat produsen.
- Token ID dan pemilik NFT tampil di Detail Produk.

Jika ditolak:

- Status BPOM menjadi **Ditolak**.
- Tidak ada NFT.
- Batch tidak dapat diverifikasi ulang.

### 4.4 Distributor — Menerima Batch

1. Pilih akun **Distributor**.
2. Buka **Distribusi**.
3. Pilih batch berstatus **Menunggu Distributor**.
4. Isi **Lokasi Penerimaan** (wajib, maks. 100 karakter).
5. Klik **Terima Batch**.

Setelah berhasil, status distribusi menjadi **Selesai** dan riwayat mencatat
aktor, lokasi, serta waktu penerimaan.

### 4.5 Publik — Melihat dan Memverifikasi Data

1. Buka **Dashboard** untuk ringkasan jumlah produk dan status.
2. Buka **Daftar Produk** untuk mencari berdasarkan Batch ID/nama dan memfilter
   status BPOM.
3. Buka **Detail Produk** untuk melihat:
   - data lengkap produk;
   - status BPOM dan distribusi;
   - token ID NFT dan pemiliknya;
   - seluruh riwayat on-chain.

Data dapat diverifikasi lebih lanjut di block explorer (mis. Sepolia Etherscan)
menggunakan alamat kontrak dan/atau token ID NFT.

---

## 5. Cara Membaca Detail Produk

Contoh tampilan detail:

| Field | Contoh |
|-------|--------|
| Batch ID | `DEMO-001` |
| Nama Produk | Paracetamol 500 mg |
| Nomor BPOM | `MD 123456789012` |
| Produsen | `0x...` |
| Tanggal Produksi | `2026-01-10` |
| Tanggal Kedaluwarsa | `2028-01-10` |
| Status BPOM | Terverifikasi |
| Status Distribusi | Selesai |
| Sertifikat NFT | Diterbitkan |
| Token ID | `#1` |
| Pemilik NFT | `0x...` |

Riwayat menampilkan waktu UTC, aktor, peristiwa, dan lokasi. Riwayat bersifat
append-only; tidak ada fungsi untuk menghapus atau mengubahnya.

---

## 6. Pertanyaan Umum

**Apakah data hilang saat aplikasi ditutup?**
- Mode Demo: ya, data hilang saat proses Streamlit berhenti/restart.
- Mode Lokal: ya, data hilang saat node Hardhat dimatikan.
- Mode Sepolia/RPC: tidak, data tersimpan di blockchain testnet.

**Mengapa tombol/form tidak muncul?**
- Akun aktif tidak memiliki role yang dibutuhkan. Ganti akun di sidebar.
- Mode baca-saja (tidak ada private key) tidak dapat mengirim transaksi.

**Mengapa transaksi gagal?**
- Saldo testnet habis (isi faucet).
- Batch sudah terdaftar / sudah diputuskan / belum terverifikasi.
- Tanggal tidak valid atau lokasi kosong.
- Alamat kontrak/RPC salah jaringan.

**Apakah NFT bisa dipindahkan?**
Ya. Sertifikat memakai ERC-721 standar dan dapat ditransfer. Ini bukan
*soulbound token*. Jika sertifikat harus terikat permanen ke produsen, diperlukan
perubahan kontrak.

**Siapa yang bisa mengubah data produk?**
Tidak ada yang bisa mengubah data lama. Perubahan hanya berupa penambahan status
dan riwayat baru melalui fungsi kontrak yang berwenang.

**Apakah nomor BPOM divalidasi ke database BPOM?**
Tidak. Nomor BPOM hanya divalidasi keberadaan dan panjangnya. Integrasi dengan
API BPOM berada di luar lingkup proyek ini.

**Bagaimana cara mengganti akun BPOM?**
Admin memanggil `setBPOM` dengan alamat baru. BPOM lama otomatis kehilangan akses.

**Bagaimana cara menonaktifkan produsen/distributor?**
Admin membuka Pengaturan Akun → tab terkait → pilih **Nonaktifkan** → Simpan.

---

## 7. Tips Demo Presentasi

1. Mulai di **Dashboard** dan tunjukkan Mode Demo di sidebar.
2. Login sebagai **Produsen** dan daftarkan batch baru.
3. Ganti ke **BPOM**, setujui batch tersebut, tunjukkan NFT yang terbit.
4. Ganti ke **Distributor**, terima batch, tunjukkan status **Selesai**.
5. Buka **Detail Produk** dan tunjukkan riwayat lengkap.
6. Buka **Tentang Proyek** untuk menampilkan ringkasan audit dan dokumentasi.

Selalu sampaikan bahwa ini adalah prototipe testnet dan data demo bersifat
sementara.
