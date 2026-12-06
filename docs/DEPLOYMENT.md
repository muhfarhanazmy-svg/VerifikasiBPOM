# Panduan Deployment

Dokumen ini menjelaskan cara menjalankan aplikasi secara lokal dan cara
men-deploy-nya ke **Streamlit Community Cloud**, baik dalam Mode Demo maupun
terhubung ke testnet Sepolia.

---

## 1. Pilihan Deployment

| Skenario | Mode | Blockchain | Private key | Cocok untuk |
|----------|------|------------|-------------|-------------|
| Demo publik gratis | `demo` | EVM in-memory | Tidak perlu | Tugas, presentasi, portofolio |
| Demo permanen | `rpc` | Sepolia | Opsional | Data bertahan antar restart |
| Pengembangan | `local` | Hardhat node | Tidak perlu (akun unlocked) | Coding & debugging |
| Produksi | `rpc` | Mainnet/testnet | Wajib, aman | **Belum disarankan** — baca SECURITY.md |

---

## 2. Persiapan Repository

Pastikan hal berikut sudah ada di branch `main`:

- `app.py` sebagai entry point.
- `requirements.txt`.
- `build/SertifikasiProduk.json` (hasil `npm run build`, **wajib di-commit**).
- `.streamlit/config.toml`.
- Tidak ada `.env`, `.streamlit/secrets.toml`, atau private key di repository.

```bash
git status
git add .
git commit -m "chore: siap deploy Streamlit Cloud"
git push origin main
```

Streamlit Community Cloud akan meng-clone repository GitHub. Repo harus dapat
diakses (public, atau private dengan otorisasi GitHub yang sesuai).

---

## 3. Deploy ke Streamlit Community Cloud — Mode Demo (Disarankan)

Mode Demo tidak membutuhkan node, RPC, atau private key. Aplikasi men-deploy
kontrak ke EVM in-memory saat pertama kali dijalankan dan mengisi data contoh.

### Langkah 1 — Buka Streamlit Community Cloud

1. Buka <https://share.streamlit.io>.
2. Login dengan akun GitHub.
3. Klik **Create app** (atau **New app**).

### Langkah 2 — Isi konfigurasi app

| Field | Nilai |
|-------|-------|
| Repository | `muhfarhanazmy-svg/VerifikasiBPOM` |
| Branch | `main` |
| Main file path | `app.py` |
| App URL (opsional) | mis. `verifikasi-bpom` |

### Langkah 3 — Advanced settings

Klik **Advanced settings...** sebelum deploy.

**Python version:** pilih **3.12**. Jika build gagal karena dependensi beta,
coba **3.11**.

**Secrets:** tempel konfigurasi berikut.

```toml
BLOCKCHAIN_MODE = "demo"
DEMO_SEED = "true"
```

### Langkah 4 — Deploy

Klik **Deploy!**. Build pertama biasanya memakan waktu **5–10 menit** karena
meng-install `py-evm`, `eth-tester`, dan dependensi Web3.

Setelah selesai, aplikasi dapat diakses di URL `https://<nama-app>.streamlit.app`.

### Perilaku Mode Demo

- Data disimpan di memori proses Streamlit.
- Semua pengunjung berbagi state yang sama.
- Data hilang saat aplikasi restart, redeploy, atau sleep lalu bangun kembali.
- Tombol **Reset Data Demo** di sidebar mengembalikan data ke kondisi awal.
- Tidak ada biaya gas dan tidak ada private key.

---

## 4. Deploy ke Streamlit Cloud — Sepolia (Data Persisten)

Gunakan langkah ini jika ingin data bertahan dan dapat diverifikasi di block
explorer. **Gunakan akun testnet khusus.**

### 4.1 Deploy kontrak ke Sepolia

1. Salin `.env.example` menjadi `.env`.
2. Isi:

   ```dotenv
   SEPOLIA_RPC_URL=https://ethereum-sepolia-rpc.publicnode.com
   SEPOLIA_PRIVATE_KEY=0x...   # private key akun testnet
   ETHERSCAN_API_KEY=...       # opsional untuk verifikasi
   ```

3. Pastikan akun memiliki ETH Sepolia. Faucet yang umum dipakai:
   - <https://cloud.google.com/application/web3/faucet/ethereum/sepolia>
   - <https://sepoliafaucet.com>
4. Compile dan deploy:

   ```bash
   npm run build
   npm run deploy:sepolia
   ```

5. Catat alamat kontrak dari output dan `deployments/chain-11155111.json`.

Opsional, verifikasi source code:

```bash
npx hardhat verify --network sepolia <ALAMAT_KONTRAK>
```

### 4.2 Atur role setelah deploy

Deployer otomatis menjadi Admin. Gunakan halaman **Pengaturan Akun** atau
console Hardhat untuk mengatur BPOM dan Produsen.

Contoh via console:

```bash
npx hardhat console --network sepolia
```

```javascript
const k = await ethers.getContractAt("SertifikasiProduk", "<ALAMAT>");
await k.setBPOM("<ALAMAT_BPOM>");
await k.setProdusen("<ALAMAT_PRODUSEN>", true);
```

### 4.3 Secrets Streamlit Cloud

```toml
BLOCKCHAIN_MODE = "rpc"
RPC_URL = "https://ethereum-sepolia-rpc.publicnode.com"
CHAIN_ID = "11155111"
CONTRACT_ADDRESS = "0x..."

# Opsional. Tanpa private key, aplikasi berjalan baca-saja.
# HANYA gunakan private key akun testnet khusus.
# ADMIN_PRIVATE_KEY = "0x..."
# BPOM_PRIVATE_KEY = "0x..."
# PRODUSEN_PRIVATE_KEY = "0x..."
```

Catatan:

- `CHAIN_ID` mencegah aplikasi tidak sengaja terhubung ke jaringan lain.
- `CONTRACT_ADDRESS` harus alamat kontrak di jaringan yang sesuai.
- Nama variabel lain yang didukung: `SEPOLIA_PRIVATE_KEY` (alias admin,
  kompatibel dengan `hardhat.config.js`).
- Private key dibaca dari Streamlit Secrets lebih dulu, lalu environment variable.
- Penandatanganan dilakukan lokal oleh `web3.py`; private key tidak dikirim ke RPC.

> **Peringatan:** aplikasi belum memiliki login. Semua pengunjung dapat memilih
> akun mana pun yang key-nya dimuat, lalu mengirim transaksi sebagai role tersebut.
> Untuk aplikasi publik, gunakan Mode Demo, atau isi Secrets **tanpa** private key
> sehingga aplikasi hanya bisa membaca data. Baca [SECURITY.md](SECURITY.md).

---

## 5. Menjalankan Secara Lokal

### 5.1 Mode Demo (tanpa Node.js)

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS

pip install -r requirements.txt
streamlit run app.py
```

Jika tidak ada node di `127.0.0.1:8545`, aplikasi otomatis memakai Mode Demo
(mode `auto`).

### 5.2 Hardhat Lokal

Terminal 1:

```bash
npm install
npm run build
npm run node
```

Terminal 2:

```bash
npm run deploy:local
npm run seed:local
streamlit run app.py
```

Aplikasi membaca `deployment.json` (chain ID 31337). Pilih akun #0–#2 di sidebar.

### 5.3 Memaksa mode tertentu

Buat `.env` dari `.env.example`, lalu atur:

```dotenv
BLOCKCHAIN_MODE=local   # demo | local | rpc | auto
RPC_URL=http://127.0.0.1:8545
CHAIN_ID=31337
```

---

## 6. Alur Update dan Deploy Ulang Kontrak

Kontrak **tidak dapat di-upgrade**. Setiap perubahan `contracts/Verifikasi.sol`
(termasuk penghapusan role distributor) wajib diikuti **deploy alamat baru**.
Kontrak lama tetap ada di blockchain, tetapi aplikasi akan menolaknya karena
penanda `versiKontrak` tidak cocok.

### 6.1 Build dan uji

```bash
npm test                 # 33 test
npm run build            # compile + export build/SertifikasiProduk.json
git add build/SertifikasiProduk.json
git commit -m "feat(contract): hapus alur distributor"
git push
```

`build/SertifikasiProduk.json` **wajib ikut di-commit** karena Streamlit Cloud
tidak menjalankan Hardhat.

### 6.2 Deploy kontrak baru ke Sepolia

```bash
npm run deploy:sepolia
```

Alamat baru otomatis ditulis ke `deployments/chain-11155111.json`. Catat
`address` dari file tersebut. Kontrak baru dimulai tanpa data dan tanpa role
selain Admin (deployer). Untuk Streamlit Cloud, tetap isi `CONTRACT_ADDRESS` di
Secrets karena nilai Secrets diprioritaskan di atas file deployment.

### 6.3 Atur role di kontrak baru

Buka halaman **Pengaturan Akun** setelah aplikasi diarahkan ke alamat baru,
atau gunakan console:

```bash
npx hardhat console --network sepolia
```

```javascript
const k = await ethers.getContractAt("SertifikasiProduk", "<ALAMAT_BARU>");
await k.setBPOM("<ALAMAT_BPOM>");
await k.setProdusen("<ALAMAT_PRODUSEN>", true);
```

### 6.4 Perbarui Streamlit Community Cloud

1. Buka dashboard Streamlit → app → **Settings** → **Secrets**.
2. Ganti `CONTRACT_ADDRESS` dengan alamat kontrak baru.
3. Hapus baris `DISTRIBUTOR_PRIVATE_KEY` jika masih ada.
4. Simpan. Streamlit akan restart otomatis; jika tidak, klik
   **Manage app → Reboot app**.
5. Pastikan halaman **Tentang Proyek** menampilkan alamat baru.

Jika `CONTRACT_ADDRESS` masih menunjuk kontrak lama, aplikasi akan berhenti
dengan pesan:

```text
Versi kontrak tidak cocok: on-chain=2.0.0, aplikasi=2.1.0.
```

### 6.5 Data lama tidak ikut otomatis

Data produk dan riwayat tersimpan di kontrak lama dan **tidak dapat dipindahkan
otomatis**. Setelah pindah alamat:

- daftarkan ulang batch lewat akun Produsen, lalu verifikasi ulang lewat akun
  BPOM; atau
- gunakan data lama hanya sebagai arsip/bukti di block explorer.

Kontrak lama tetap dapat dibaca langsung di Etherscan, tetapi tidak lagi dipakai
aplikasi.

### 6.6 Deploy ulang lokal

```bash
npm run deploy:local
npm run seed:local
```

Lalu restart `streamlit run app.py` (atau klik **Reset Data Demo** jika memakai
Mode Demo) agar alamat baru di `deployment.json` terbaca.

### 6.7 Perubahan UI saja

Untuk perubahan `app.py`, `chain.py`, `ui.py`, atau dokumentasi tanpa mengubah
kontrak, cukup commit dan push; Streamlit Cloud akan redeploy otomatis.

---

## 7. Troubleshooting

| Gejala | Penyebab umum | Solusi |
|--------|---------------|--------|
| Build gagal saat install `safe-pysha3` | `eth-tester[py-evm]` menarik `pysha3` yang butuh kompilasi | Jangan ubah `requirements.txt`; `eth-hash[pycryptodome]` sudah disertakan |
| `No matching distribution found for eth-tester==0.14.0b1` | Index pip tidak mengizinkan pre-release | Pastikan install dari `requirements.txt` (pip mengizinkan pre-release karena versi dipin) |
| `ModuleNotFoundError: streamlit` | Dependensi tidak ter-install | Pastikan `requirements.txt` ada di root repo |
| `ModuleNotFoundError: dotenv` | `python-dotenv` hilang | `pip install -r requirements.txt` |
| `Artefak kontrak tidak ditemukan` | `build/` tidak di-commit | Jalankan `npm run build`, commit `build/SertifikasiProduk.json` |
| `ABI tidak cocok dengan kontrak terbaru` | ABI lama | `npm run build` lalu commit ulang |
| `Tidak bisa terhubung ke RPC` | RPC salah/down | Periksa `RPC_URL`, coba endpoint lain |
| `Tidak ada kontrak di alamat ...` | Alamat salah jaringan / kontrak belum deploy | Periksa `CONTRACT_ADDRESS` dan `CHAIN_ID` |
| `Versi kontrak tidak cocok` | `CONTRACT_ADDRESS` masih menunjuk kontrak lama | Deploy kontrak baru lalu perbarui `CONTRACT_ADDRESS` |
| `Kontrak ... tidak memiliki penanda versi` | Alamat kontrak versi 2.0.0 atau bukan kontrak proyek | Deploy ulang dengan `npm run deploy:sepolia` |
| `Chain ID tidak sesuai` | `CHAIN_ID` tidak cocok dengan RPC | Samakan dengan chain RPC (Sepolia = 11155111) |
| Transaksi `nonce too low` | Transaksi lain masih pending | Tunggu konfirmasi; aplikasi memakai nonce `pending` dan lock internal |
| `insufficient funds` | Saldo testnet habis | Isi faucet Sepolia |
| Aplikasi “tidur” | Streamlit Cloud menghentikan app idle | Buka URL untuk membangunkan; data demo akan ter-reset |
| Halaman error setelah update | Cache resource lama | Klik **Reset Data Demo** atau reboot app dari dashboard Streamlit |
| Build lambat | Kompilasi dependensi Python | Wajar pada build pertama; build berikutnya memakai cache |

Log build dan runtime dapat dilihat di dashboard Streamlit Cloud:
**app → Manage app → Logs**.

---

## 8. Checklist Setelah Deploy

- [ ] Aplikasi terbuka dan Dashboard menampilkan produk contoh (Mode Demo).
- [ ] Badge mode di sidebar sesuai (`Demo` / `Hardhat Lokal` / `RPC Publik`).
- [ ] Halaman Tentang menampilkan alamat kontrak dan versi compiler.
- [ ] Tambah Produk berhasil dengan akun Produsen.
- [ ] Verifikasi BPOM berhasil dan NFT diterbitkan.
- [ ] Riwayat produk muncul di Detail Produk.
- [ ] Versi kontrak on-chain sama dengan versi aplikasi (2.1.0).
- [ ] Tidak ada private key asli di repository/log.
- [ ] Secrets hanya berisi nilai yang memang ingin dipublikasikan.
- [ ] Untuk Sepolia: alamat kontrak terverifikasi di Etherscan (opsional).

---

## 9. Catatan Ukuran Repository

Repository awal menyertakan `.venv` (±14.000 file, ±132 MB) di Git. Pada versi
2.0.0, `.venv` sudah di-untrack dan `.gitignore` diperbarui, tetapi **history Git
lama masih menyimpannya**. Clone pertama di Streamlit Cloud bisa lebih lambat.

Untuk mengecilkan repo secara permanen (opsional, **destruktif**):

```bash
# Backup dulu!
git clone --mirror https://github.com/muhfarhanazmy-svg/VerifikasiBPOM.git backup.git
cd VerifikasiBPOM
git filter-repo --path .venv --invert-paths
git push origin --force --all
git push origin --force --tags
```

Alternatif: BFG Repo-Cleaner. Setelah force-push, collaborator harus clone ulang.
GitHub mungkin masih menyimpan object lama sampai garbage collection; untuk repo
publik, pertimbangkan membuat repository baru yang bersih jika ukuran menjadi
masalah.

---

## 10. Batasan Streamlit Community Cloud

- Aplikasi tidur setelah periode idle; data Mode Demo hilang saat bangun.
- Sumber daya CPU/RAM terbatas dan dibagi; Mode Demo melakukan deploy EVM saat
  cold start sehingga butuh beberapa detik.
- Tidak ada persistent disk. Jangan mengandalkan file lokal untuk menyimpan data.
- Secrets dikelola per aplikasi; perubahan Secrets memicu restart.
- Untuk kebutuhan produksi, gunakan hosting dengan autentikasi, monitoring, dan
  manajemen secret yang lebih ketat.
