# Verifikasi BPOM — Sertifikasi Produk Berbasis Blockchain

Aplikasi verifikasi dan pelacakan sertifikasi produk BPOM menggunakan smart contract
ERC-721 di blockchain, dengan antarmuka Streamlit dan adapter Web3.py.

Produk yang lolos verifikasi BPOM menerima **sertifikat NFT** on-chain. Setiap perubahan
status tercatat permanen dalam riwayat produk, mulai dari pendaftaran oleh produsen
hingga keputusan verifikasi BPOM dan penerbitan sertifikat NFT.

> **Status proyek:** prototipe akademik / testnet. Jangan gunakan private key mainnet
> atau data produksi. Baca [docs/SECURITY.md](docs/SECURITY.md) sebelum deploy publik.

---

## Fitur

- **Sertifikat NFT (ERC-721)** — setiap batch yang disetujui BPOM menerima token unik
  yang dapat diverifikasi siapa pun.
- **Kontrol akses berbasis role** — Admin, BPOM, dan Produsen. Tidak ada role
  distributor; alur berhenti di verifikasi BPOM dan penerbitan NFT.
- **Riwayat on-chain** — pendaftaran dan verifikasi/penolakan tersimpan permanen
  beserta aktor, lokasi, dan waktu.
- **Validasi on-chain** — format tanggal `YYYY-MM-DD`, urutan tanggal, panjang input,
  dan lokasi wajib diisi divalidasi di smart contract, bukan hanya di UI.
- **Tiga mode koneksi** — Mode Demo tanpa node, Hardhat lokal, atau RPC publik
  (Sepolia) dengan private key dari Streamlit Secrets.
- **Siap Streamlit Community Cloud** — ABI + bytecode dibundel di
  `build/SertifikasiProduk.json`, tanpa perlu Node.js di server.
- **40 pengujian otomatis** — 33 test Hardhat dan 7 test aplikasi Streamlit.

---

## Mode Operasi

| Mode | Kebutuhan | Data | Cocok untuk |
|------|-----------|------|-------------|
| `demo` | Python + paket di `requirements.txt` | EVM in-memory; hilang saat restart | Demo publik, uji coba cepat |
| `local` | `npx hardhat node` + deploy lokal | Node Hardhat; hilang saat node dimatikan | Pengembangan |
| `rpc` | RPC publik/testnet + private key | Blockchain testnet (mis. Sepolia) | Demo permanen / tugas akhir |
| `auto` | — | Coba `local`, lalu fallback ke `demo` | Default lokal |

Detail konfigurasi ada di [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

---

## Mulai Cepat — Mode Demo (tanpa node blockchain)

Prasyarat: **Python 3.11 atau 3.12**.

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501`. Aplikasi otomatis memakai Mode Demo jika tidak ada node
Hardhat. Data contoh (3 produk) langsung tersedia.

Mode Demo memakai EVM in-memory PyEVM. Data bersifat **global untuk semua pengunjung**
dan **hilang setiap aplikasi restart**.

---

## Mulai Cepat — Hardhat Lokal

Prasyarat: Node.js 20+ dan Python 3.11/3.12.

```bash
# 1. Instal dependensi
npm install
pip install -r requirements.txt

# 2. Compile kontrak + ekspor artifact untuk aplikasi
npm run build

# 3. Terminal 1 — jalankan node Hardhat
npm run node

# 4. Terminal 2 — deploy + isi data contoh
npm run deploy:local
npm run seed:local

# 5. Jalankan aplikasi
streamlit run app.py
```

Aplikasi membaca alamat kontrak dari `deployment.json`. Akun Hardhat yang tersedia:

| Akun | Role default |
|------|--------------|
| #0 | Admin (deployer) |
| #1 | BPOM |
| #2 | Produsen |

Pilih akun aktif melalui dropdown **Akun aktif** di sidebar.

---

## Deploy ke Streamlit Community Cloud

Ringkasan:

1. Push repo ke GitHub (branch `main`, entrypoint `app.py`).
2. Buka <https://share.streamlit.io> → **Create app** → pilih repo.
3. Set **Main file path** ke `app.py`.
4. Di **Advanced settings**, pilih Python 3.12 dan tempel Secrets Mode Demo:

   ```toml
   BLOCKCHAIN_MODE = "demo"
   DEMO_SEED = "true"
   ```

5. Klik **Deploy**.

Panduan lengkap, termasuk deploy Sepolia dan troubleshooting build, ada di
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

> **Peringatan keamanan:** aplikasi ini belum memiliki autentikasi pengguna. Jika
> private key Admin/BPOM/Produsen dimasukkan ke Secrets pada aplikasi publik, siapa
> pun yang membuka aplikasi dapat bertindak sebagai role tersebut. Untuk demo publik
> gunakan Mode Demo atau mode baca-saja. Lihat [docs/SECURITY.md](docs/SECURITY.md).

---

## Arsitektur Singkat

```mermaid
flowchart LR
    U[Pengguna] --> S[Streamlit app.py]
    S --> UI[ui.py — komponen & tema]
    S --> C[chain.py — adapter blockchain]
    C -->|demo| E[PyEVM / eth-tester in-memory]
    C -->|local| H[Hardhat node]
    C -->|rpc| R[Sepolia / RPC publik]
    E --> K[Smart contract SertifikasiProduk]
    H --> K
    R --> K
    K --> N[(NFT ERC-721 + riwayat)]
```

Penjelasan lengkap: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Struktur Proyek

```text
.
├── app.py                      # Entry point Streamlit (UI + navigasi)
├── chain.py                    # Adapter Web3: demo/local/rpc, transaksi, baca data
├── ui.py                       # Tema, badge, kartu, tabel, notifikasi
├── contracts/
│   └── Verifikasi.sol          # Contract SertifikasiProduk (ERC-721)
├── scripts/
│   ├── deploy.js               # Deploy + simpan deployment.json
│   ├── seed.js                 # Data contoh untuk jaringan lokal
│   └── export-artifact.js      # ABI + bytecode → build/SertifikasiProduk.json
├── test/
│   └── Verifikasi.js           # 33 test Hardhat
├── tests/
│   └── test_app.py             # 7 test Streamlit (Mode Demo)
├── build/
│   └── SertifikasiProduk.json  # Artefak siap pakai (di-commit)
├── docs/                       # Dokumentasi lengkap
├── requirements.txt            # Dependensi runtime
├── requirements-dev.txt        # Dependensi pengujian
├── hardhat.config.js
└── package.json
```

---

## Pengujian

```bash
# Smart contract (33 test)
npm test

# Aplikasi Streamlit dalam Mode Demo (7 test)
pytest tests -q
```

Hasil terakhir:

```text
33 passing (Hardhat)
7 passed (Streamlit)
```

Analisis keamanan Slither terakhir: **0 high, 0 medium, 0 low**, 1 informational
(perbedaan pragma dependensi OpenZeppelin). Lihat
[docs/audit/slither-final.txt](docs/audit/slither-final.txt) dan
[docs/AUDIT.md](docs/AUDIT.md).

---

## Dokumentasi

| Dokumen | Isi |
|---------|-----|
| [docs/AUDIT.md](docs/AUDIT.md) | Audit menyeluruh, temuan, perbaikan, sisa risiko |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Deploy Streamlit Cloud, Sepolia, lokal, troubleshooting |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Arsitektur, alur data, state machine, keputusan desain |
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | Panduan pengguna per role dan halaman |
| [docs/SECURITY.md](docs/SECURITY.md) | Model ancaman, manajemen secret, checklist produksi |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Riwayat perubahan versi 2.1.0 |

---

## Keamanan Singkat

- Hanya gunakan **private key testnet** khusus. Jangan pernah memakai key mainnet.
- Simpan private key di **Streamlit Secrets** atau `.env`, jangan di kode/commit.
- Aplikasi publik tanpa login = siapa pun bisa memakai akun yang key-nya dimuat.
- Kontrak tidak dapat di-upgrade dan admin bersifat immutable. Uji dulu di testnet.
- Jangan menyimpan data pribadi di blockchain; semua data on-chain bersifat publik.

---

## Lisensi

MIT — lihat [LICENSE](LICENSE).
