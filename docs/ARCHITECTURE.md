# Arsitektur Sistem

Dokumen ini menjelaskan komponen, alur data, model data on-chain, dan keputusan
desain pada aplikasi Verifikasi BPOM versi 2.0.0.

---

## 1. Gambaran Umum

```mermaid
flowchart TB
    subgraph Klien
        U[Browser pengguna]
    end

    subgraph "Streamlit Community Cloud / lokal"
        A[app.py<br/>UI + navigasi + form]
        UI[ui.py<br/>tema, badge, kartu, tabel]
        C[chain.py<br/>adapter blockchain]
        B[(build/SertifikasiProduk.json<br/>ABI + bytecode)]
    end

    subgraph "Jaringan blockchain"
        D[PyEVM in-memory<br/>Mode Demo]
        L[Hardhat node<br/>Mode Lokal]
        R[Sepolia / RPC publik<br/>Mode RPC]
        K[Contract SertifikasiProduk<br/>ERC-721 + riwayat]
    end

    U -->|HTTPS| A
    A --> UI
    A --> C
    C --> B
    C -->|demo| D
    C -->|local| L
    C -->|rpc + signed tx| R
    D --> K
    L --> K
    R --> K
```

Aplikasi adalah **thin client**: seluruh aturan bisnis dan data utama berada di
smart contract. Streamlit hanya menampilkan data, memvalidasi input untuk UX, dan
mengirim transaksi. Validasi penting tetap dilakukan on-chain.

---

## 2. Komponen

### 2.1 `app.py` — lapisan presentasi

- Menyiapkan `st.set_page_config`, sidebar, pemilihan akun, tema, dan navigasi.
- Berisi delapan halaman: Dashboard, Daftar Produk, Tambah Produk, Verifikasi BPOM,
  Distribusi, Detail Produk, Pengaturan Akun, Tentang Proyek.
- Memeriksa role akun aktif sebelum menampilkan form transaksi.
- Menyimpan hasil transaksi terakhir di `st.session_state["hasil_tx"]`, lalu
  melakukan `st.rerun()` agar data terbaca segar dari chain.
- Menampilkan error transaksi yang sudah diparse menjadi pesan singkat.

### 2.2 `chain.py` — adapter blockchain

Tanggung jawab:

- Membaca konfigurasi dari Streamlit Secrets / environment / `.env`.
- Memuat dan memvalidasi artefak ABI + bytecode.
- Membuat koneksi Web3 untuk mode `demo`, `local`, dan `rpc`.
- Men-deploy kontrak dan mengisi data contoh pada Mode Demo.
- Menandatangani transaksi (private key untuk RPC, akun unlocked untuk lokal).
- Menyediakan helper baca: daftar produk, detail, riwayat, role.
- Mengubah error teknis menjadi pesan yang aman ditampilkan.

Koneksi dibungkus `@st.cache_resource` agar tidak dibuat ulang pada setiap rerun.
Transaksi dilindungi `threading.Lock` untuk mengurangi benturan nonce antar sesi.

### 2.3 `ui.py` — komponen tampilan

- CSS tema terang/gelap berbasis CSS variables.
- Helper `badge`, `kartu`, `kartu_angka`, `tabel`, `notif`, `judul`, `mono`, `kv`.
- Seluruh nilai dinamis di-escape dengan `html.escape` sebelum dirender sebagai
  HTML (`unsafe_allow_html=True`), mencegah XSS dari data on-chain.
- Peta status:
  - BPOM: `BELUM_DIVERIFIKASI`, `TERVERIFIKASI`, `DITOLAK`.
  - Distribusi: `BELUM_DIMULAI`, `MENUNGGU_DISTRIBUTOR`, `SELESAI`.

### 2.4 `contracts/Verifikasi.sol` — sumber kebenaran

Contract `SertifikasiProduk` mewarisi OpenZeppelin `ERC721` dan `ReentrancyGuard`.
Berisi role, data produk, riwayat, aturan transisi status, dan penerbitan NFT.

### 2.5 Skrip build & deployment

| File | Fungsi |
|------|--------|
| `scripts/deploy.js` | Deploy kontrak, tulis `deployments/chain-<id>.json` (dan `deployment.json` untuk lokal) |
| `scripts/seed.js` | Isi role + 3 produk contoh di jaringan lokal |
| `scripts/export-artifact.js` | Salin ABI/bytecode/compiler ke `build/SertifikasiProduk.json` |

---

## 3. Model Data On-Chain

### 3.1 Struct `Produk`

```solidity
struct Produk {
    string namaProduk;
    string nomorBPOM;
    string tanggalProduksi;     // YYYY-MM-DD
    string tanggalKadaluarsa;   // YYYY-MM-DD
    address alamatProdusen;
    StatusBPOM statusBPOM;
    StatusDistribusi statusDistribusi;
    bool terdaftar;
}
```

### 3.2 Struct `Riwayat`

```solidity
struct Riwayat {
    address aktor;
    string peristiwa;
    string lokasi;
    uint256 timestamp;
}
```

### 3.3 Storage

| Nama | Tipe | Keterangan |
|------|------|------------|
| `admin` | `address immutable` | Deployer; tidak dapat diubah |
| `bpom` | `address` | Satu akun BPOM aktif |
| `produsen` | `mapping(address => bool)` | Daftar produsen aktif |
| `distributor` | `mapping(address => bool)` | Daftar distributor aktif |
| `daftarProduk` | `mapping(string => Produk)` | Data per batch (private) |
| `riwayatProduk` | `mapping(string => Riwayat[])` | Riwayat per batch (private) |
| `daftarBatchId` | `string[]` | Daftar semua batch (private) |
| `tokenBatch` | `mapping(string => uint256)` | Batch → token ID |
| `batchToken` | `mapping(uint256 => string)` | Token ID → batch |
| `nextTokenId` | `uint256` | Mulai dari 1 |

### 3.4 Event

| Event | Data |
|-------|------|
| `RoleDiatur` | role, akun (indexed), aktif |
| `BPOMDiatur` | akun (indexed) |
| `ProdukDidaftarkan` | batchId (indexed), nama, produsen (indexed) |
| `StatusBPOMDiubah` | batchId (indexed), status |
| `SertifikatDiterbitkan` | batchId (indexed), tokenId (indexed), pemilik (indexed) |
| `DistribusiDiperbarui` | batchId (indexed), status, aktor (indexed) |
| `RiwayatDicatat` | batchId (indexed), aktor (indexed), peristiwa, lokasi, timestamp |

Event memungkinkan audit off-chain dan integrasi block explorer tanpa membaca
seluruh storage.

---

## 4. State Machine

Status BPOM dan status distribusi adalah dua dimensi terpisah.

```mermaid
stateDiagram-v2
    state "Status BPOM" as BPOM {
        [*] --> BELUM_DIVERIFIKASI: tambahProduk()
        BELUM_DIVERIFIKASI --> TERVERIFIKASI: verifikasiBPOM(true)
        BELUM_DIVERIFIKASI --> DITOLAK: verifikasiBPOM(false)
    }

    state "Status Distribusi" as DIST {
        [*] --> BELUM_DIMULAI
        BELUM_DIMULAI --> MENUNGGU_DISTRIBUTOR: verifikasiBPOM(true)
        MENUNGGU_DISTRIBUTOR --> SELESAI: terimaDistributor()
    }
```

### 4.1 Aturan transisi

1. `tambahProduk`
   - Hanya produsen aktif.
   - Batch belum pernah terdaftar.
   - Batch 1–50 karakter, nama 1–100 karakter.
   - Tanggal valid dan `kadaluarsa > produksi`.
   - Status awal: `BELUM_DIVERIFIKASI`, `BELUM_DIMULAI`.
   - Mencatat riwayat “Batch didaftarkan oleh produsen” di lokasi “Pabrik”.

2. `verifikasiBPOM(batchId, diterima, nomorBPOM, lokasi)`
   - Hanya akun BPOM.
   - Batch terdaftar dan belum pernah diputuskan.
   - Lokasi wajib 1–100 karakter.
   - Jika diterima: nomor BPOM wajib 1–50 karakter, status menjadi
     `TERVERIFIKASI`, distribusi menjadi `MENUNGGU_DISTRIBUTOR`, NFT di-mint ke
     produsen.
   - Jika ditolak: status menjadi `DITOLAK`, tidak ada NFT.
   - Riwayat dicatat sebelum mint.

3. `terimaDistributor(batchId, lokasi)`
   - Hanya distributor aktif.
   - Batch terverifikasi dan berstatus `MENUNGGU_DISTRIBUTOR`.
   - Lokasi wajib 1–100 karakter.
   - Status distribusi menjadi `SELESAI`, riwayat dicatat.

4. Keputusan bersifat final; tidak ada pembatalan atau verifikasi ulang.

---

## 5. Alur Data

### 5.1 Baca data

```mermaid
sequenceDiagram
    participant U as Pengguna
    participant A as app.py
    participant C as chain.py
    participant K as Contract
    U->>A: Buka halaman
    A->>C: sambung() (cached)
    C->>K: semuaBatchId()
    loop setiap batch
        C->>K: lihatProduk(batch)
    end
    C-->>A: list produk
    A-->>U: tabel, kartu, badge
```

Untuk detail produk, aplikasi juga memanggil `tokenBatch`, `ownerOf`, dan
`lihatRiwayat`. Jumlah batch pada demo kecil, sehingga pola N+1 ini masih wajar.
Untuk skala besar, pertimbangkan indexer/event off-chain.

### 5.2 Tulis data (Mode RPC)

```mermaid
sequenceDiagram
    participant U as Pengguna
    participant A as app.py
    participant C as chain.py
    participant R as RPC Sepolia
    participant K as Contract
    U->>A: Submit form
    A->>C: eksekusi_transaksi(fungsi, akun)
    C->>C: build tx, nonce pending, gas, EIP-1559
    C->>C: sign_transaction(private_key)
    C->>R: send_raw_transaction
    R->>K: transaksi
    K-->>R: receipt
    R-->>C: receipt
    C-->>A: (tx_hash, receipt)
    A->>A: simpan hasil_tx, rerun
```

Private key tidak pernah dikirim ke RPC; hanya transaksi yang sudah ditandatangani.

### 5.3 Tulis data (Mode Lokal/Demo)

- Mode lokal memakai akun unlocked Hardhat (`eth_accounts` + `transact`).
- Mode demo memakai akun PyEVM in-memory dan langsung menunggu receipt.
- Keduanya tidak membutuhkan private key di Secrets.

---

## 6. Mode Koneksi

`BLOCKCHAIN_MODE` menentukan strategi:

| Nilai | Perilaku |
|-------|----------|
| `demo` | Selalu PyEVM in-memory; deploy + seed |
| `local` | Hardhat node di `RPC_URL` (default `127.0.0.1:8545`) |
| `rpc` | RPC publik; alamat dari `CONTRACT_ADDRESS`; key opsional |
| `auto` | RPC publik jika `RPC_URL` non-lokal + `CONTRACT_ADDRESS` diisi; jika gagal → demo. Selain itu coba lokal → demo |

Prioritas konfigurasi: **Streamlit Secrets → environment variable → `.env` →
default**.

### 6.1 Mode Demo

- Backend: `PyEVMBackend` + `EthereumTesterProvider`.
- Chain ID default PyEVM: `131277322940537` (tidak dipakai untuk produksi).
- 10 akun test tersedia; 4 akun pertama diberi label Admin/BPOM/Produsen/Distributor.
- Kontrak di-deploy saat koneksi pertama, lalu `DEMO_SEED` mengisi data contoh.
- Seed dibuat idempoten dalam satu proses: hanya dijalankan sekali saat koneksi.
- Data hilang saat proses berhenti.

### 6.2 Mode RPC

- `RPC_URL` wajib; `CHAIN_ID` opsional untuk mencegah salah jaringan.
- `CONTRACT_ADDRESS` wajib; aplikasi memeriksa keberadaan bytecode.
- Private key opsional. Tanpa key, aplikasi baca-saja.
- Gas: estimasi × 1.2 + 1000, EIP-1559 jika `baseFeePerGas` tersedia, jika tidak
  memakai `gasPrice`.

---

## 7. Pipeline Artefak

```mermaid
flowchart LR
    S[contracts/Verifikasi.sol] --> HC[npx hardhat compile]
    HC --> AR[artifacts/.../SertifikasiProduk.json]
    AR --> EX[scripts/export-artifact.js]
    EX --> B[build/SertifikasiProduk.json]
    B --> G[(Git / Streamlit Cloud)]
    G --> APP[chain.muat_artefak]
    APP --> V{Validasi fungsi wajib}
    V -->|lengkap| OK[Siap deploy/transaksi]
    V -->|tidak| ERR[ChainError: jalankan npm run build]
```

`build/SertifikasiProduk.json` adalah satu-satunya artefak yang dibutuhkan runtime.
Folder `artifacts/` dan `cache/` tetap di-gitignore karena besar dan dapat
diregenerasi.

---

## 8. Penanganan Error

- `ChainError` membungkus error yang aman ditampilkan (koneksi, alamat, private key,
  revert reason).
- `pesan_error()` mengekstrak alasan revert dari pesan Web3.
- Transaksi yang revert menghasilkan `ChainError("Transaksi gagal ...")` dan UI
  menampilkan notifikasi merah.
- Jika koneksi gagal total, `app.py` menampilkan petunjuk konfigurasi dan
  menghentikan render dengan `st.stop()`.
- Jika ABI tidak cocok, aplikasi menolak berjalan dan meminta `npm run build`.

---

## 9. Keputusan Desain

| Keputusan | Alasan | Konsekuensi |
|-----------|--------|-------------|
| Multi-mode (`demo`/`local`/`rpc`) | Cloud tidak punya node lokal; demo harus mudah | Lebih banyak kode adapter |
| Artefak build di-commit | Streamlit Cloud tidak menjalankan Hardhat | Perlu disiplin `npm run build` setiap ubah kontrak |
| ERC-721 untuk sertifikat | Standar umum, dapat diverifikasi | NFT dapat dipindahkan (bukan soulbound) |
| `admin` immutable | Menghilangkan risiko admin diganti diam-diam | Tidak ada rotasi admin on-chain |
| Validasi tanggal on-chain | Jangan percaya klien | Gas sedikit lebih tinggi |
| String on-chain | Sederhana, mudah dibaca di explorer | Biaya gas lebih tinggi |
| Satu alamat BPOM | Model sederhana untuk tugas | Tidak ada multi-signature |
| `nonReentrant` + CEI | Pertahanan berlapis | Sedikit overhead gas |
| Tidak ada autentikasi app | Fokus pada smart contract | **Tidak aman untuk key produksi** |

---

## 10. Batasan

- Belum ada autentikasi pengguna di Streamlit.
- Belum ada mekanisme upgrade/pause.
- Belum ada indexer event; pembacaan produk dilakukan per batch.
- Belum ada dukungan multi-BPOM atau multi-signature.
- Mode Demo tidak persisten dan dibagi antar pengunjung.
- Belum diuji untuk mainnet atau beban produksi.
