"""Aplikasi Streamlit: Verifikasi Produk BPOM berbasis blockchain."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import streamlit as st
from web3 import Web3

import chain
import ui
from chain import Akun, ChainError, Konteks

VERSION = "2.1.0"
REPO_URL = "https://github.com/muhfarhanazmy-svg/VerifikasiBPOM"
ZERO = "0x0000000000000000000000000000000000000000"


# Cache untuk pembacaan data tampilan agar perpindahan halaman tidak
# mengulang permintaan RPC yang sama. Smart contract tetap memvalidasi setiap
# transaksi; cache ini hanya membantu menentukan menu/tampilan yang terlihat.
@st.cache_data(ttl=15, show_spinner=False)
def _role_tampilan(_kontrak: Any, alamat_kontrak: str, jaringan: str, alamat: str) -> list[str]:
    metadata = _metadata_kontrak(_kontrak, alamat_kontrak, jaringan)
    roles: list[str] = []
    if _sama_alamat(alamat, metadata["admin"]):
        roles.append("Admin")
    if _sama_alamat(alamat, metadata["bpom"]):
        roles.append("BPOM")
    if _produsen_aktif(_kontrak, alamat_kontrak, jaringan, alamat):
        roles.append("Produsen")
    return roles


@st.cache_data(ttl=20, show_spinner=False)
def _saldo_eth(_w3: Any, jaringan: str, alamat: str) -> float:
    checksum = Web3.to_checksum_address(alamat)
    return float(_w3.from_wei(_w3.eth.get_balance(checksum), "ether"))


@st.cache_data(ttl=20, show_spinner=False)
def _produk_tampilan(_kontrak: Any, alamat_kontrak: str, jaringan: str) -> list[dict[str, Any]]:
    return chain.ambil_semua_produk(_kontrak)


@st.cache_data(ttl=15, show_spinner=False)
def _metadata_kontrak(_kontrak: Any, alamat_kontrak: str, jaringan: str) -> dict[str, str]:
    """Cache pembacaan metadata kontrak yang dipakai beberapa halaman."""
    return {
        "nama": str(_kontrak.functions.name().call()),
        "versi": str(_kontrak.functions.versiKontrak().call()),
        "admin": str(_kontrak.functions.admin().call()),
        "bpom": str(_kontrak.functions.bpom().call()),
    }


@st.cache_data(ttl=15, show_spinner=False)
def _produsen_aktif(_kontrak: Any, alamat_kontrak: str, jaringan: str, alamat: str) -> bool:
    return bool(_kontrak.functions.produsen(alamat).call())


@st.cache_data(ttl=10, show_spinner=False)
def _blok_terakhir(_w3: Any, jaringan: str) -> int:
    return int(_w3.eth.block_number)


@st.cache_data(ttl=20, show_spinner=False)
def _batch_ids(_kontrak: Any, alamat_kontrak: str, jaringan: str) -> list[str]:
    return list(_kontrak.functions.semuaBatchId().call())


@st.cache_data(ttl=20, show_spinner=False)
def _detail_nft(_kontrak: Any, alamat_kontrak: str, jaringan: str, batch: str) -> tuple[int, str | None]:
    token_id = int(_kontrak.functions.tokenBatch(batch).call())
    if token_id <= 0:
        return 0, None
    pemilik = str(_kontrak.functions.ownerOf(token_id).call())
    return token_id, pemilik


@st.cache_data(ttl=20, show_spinner=False)
def _riwayat_tampilan(_kontrak: Any, alamat_kontrak: str, jaringan: str, batch: str) -> list[dict[str, Any]]:
    return chain.ambil_riwayat(_kontrak, batch)


def _bersihkan_cache_tampilan() -> None:
    _role_tampilan.clear()
    _saldo_eth.clear()
    _produk_tampilan.clear()
    _metadata_kontrak.clear()
    _produsen_aktif.clear()
    _blok_terakhir.clear()
    _batch_ids.clear()
    _detail_nft.clear()
    _riwayat_tampilan.clear()


# =====================================================================
# BANTUAN
# =====================================================================


def _hex_hash(tx_hash: Any) -> str:
    if hasattr(tx_hash, "hex"):
        teks = tx_hash.hex()
    else:
        teks = str(tx_hash)
    return teks if teks.startswith("0x") else "0x" + teks


def _waktu_utc(timestamp: int) -> str:
    return datetime.fromtimestamp(
        timestamp, tz=timezone.utc
    ).strftime("%d/%m/%Y %H:%M UTC")


def _sama_alamat(a: str, b: str) -> bool:
    return a.lower() == b.lower()


def kirim_transaksi(
    konteks: Konteks,
    fungsi: Any,
    akun: Akun | None,
    pesan_sukses: str,
) -> None:
    """Kirim transaksi, simpan hasil, lalu rerun agar data segar."""

    try:
        with st.spinner("Transaksi pending, menunggu konfirmasi blok..."):
            tx_hash, receipt = chain.eksekusi_transaksi(
                konteks, fungsi, akun
            )
    except ChainError as err:
        ui.notif("err", f"Transaksi gagal: {err}")
        return
    except Exception as err:  # noqa: BLE001
        ui.notif("err", f"Transaksi gagal: {chain.pesan_error(err)}")
        return

    st.session_state["hasil_tx"] = {
        "pesan": pesan_sukses,
        "hash": _hex_hash(tx_hash),
        "blok": receipt.blockNumber,
        "gas": receipt.gasUsed,
    }
    _bersihkan_cache_tampilan()
    st.rerun()


def butuh_role(konteks: Konteks, akun: Akun | None, role: str) -> bool:
    if akun is None:
        ui.notif(
            "err",
            "Tidak ada akun penandatangan. Isi private key di Secrets atau "
            "jalankan node Hardhat lokal.",
        )
        return False
    # Cache ini hanya mengatur tampilan UI. Smart contract tetap menjadi
    # otoritas terakhir dan akan menolak transaksi yang tidak berwenang.
    roles = _role_tampilan(
        konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan, akun.alamat
    )
    if role not in roles:
        ui.akses_ditolak(role)
        return False
    return True


def tampil_detail(konteks: Konteks, p: dict[str, Any]) -> None:
    """Kartu detail produk + riwayat on-chain."""

    kontrak = konteks.kontrak
    token_id, pemilik_nft = _detail_nft(
        kontrak, konteks.alamat_kontrak, konteks.jaringan, p["batch"]
    )

    if token_id > 0:
        nft = [
            ("Sertifikat NFT", ui.badge("Diterbitkan", "ok")),
            ("Token ID", f"#{token_id}"),
            ("Pemilik NFT", ui.mono(pemilik_nft or "-")),
        ]
    else:
        nft = [("Sertifikat NFT", ui.badge("Belum diterbitkan", "muted"))]

    ui.kartu(
        f"Detail Produk: {p['batch']}",
        [
            ("Batch ID", ui.mono(p["batch"])),
            ("Nama Produk", p["nama"]),
            ("Nomor BPOM", p["nomor_bpom"] or "-"),
            ("Produsen", ui.mono(p["produsen"])),
            ("Tanggal Produksi", p["produksi"]),
            ("Tanggal Kedaluwarsa", p["kadaluarsa"]),
            ("Status BPOM", ui.badge_status(p["status"])),
        ]
        + nft,
    )

    riwayat = _riwayat_tampilan(
        kontrak, konteks.alamat_kontrak, konteks.jaringan, p["batch"]
    )
    if not riwayat:
        ui.notif("info", "Belum ada riwayat untuk batch ini.")
        return

    st.markdown("#### Riwayat Produk")
    ui.tabel(
        ["Waktu (UTC)", "Aktor", "Peristiwa", "Lokasi"],
        [
            [
                _waktu_utc(r["timestamp"]),
                ui.mono(ui.alamat_pendek(r["aktor"])),
                r["peristiwa"],
                r["lokasi"],
            ]
            for r in riwayat
        ],
    )


# =====================================================================
# HALAMAN
# =====================================================================


def halaman_dashboard(konteks: Konteks, akun: Akun | None) -> None:
    ui.judul(
        "Dashboard",
        "Ringkasan sertifikasi produk, seluruh data dibaca dari smart contract",
    )

    if konteks.peringatan:
        ui.notif(
            "warn" if konteks.mode == "demo" else "info",
            konteks.peringatan,
        )

    data = _produk_tampilan(konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan)
    kolom = st.columns(4)
    ui.kartu_angka(kolom[0], "Total Produk", len(data))
    ui.kartu_angka(
        kolom[1],
        "Terverifikasi",
        sum(d["status"] == 1 for d in data),
        "var(--ok)",
    )
    ui.kartu_angka(
        kolom[2],
        "Ditolak",
        sum(d["status"] == 2 for d in data),
        "var(--err)",
    )
    ui.kartu_angka(
        kolom[3],
        "Belum Diverifikasi",
        sum(d["status"] == 0 for d in data),
        "var(--warn)",
    )

    kiri, kanan = st.columns(2)
    with kiri:
        ui.kartu(
            "Koneksi Blockchain",
            [
                ("Status", ui.badge("Terhubung", "ok")),
                ("Mode", ui.badge(konteks.label_mode, "info")),
                ("Jaringan", konteks.jaringan),
                ("Blok Terakhir", _blok_terakhir(konteks.w3, konteks.jaringan)),
            ],
        )
    with kanan:
        metadata = _metadata_kontrak(
            konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan
        )
        bpom = metadata["bpom"]
        ui.kartu(
            "Smart Contract",
            [
                ("Nama", metadata["nama"]),
                ("Versi", metadata["versi"]),
                ("Alamat", ui.mono(konteks.alamat_kontrak)),
                ("Admin", ui.mono(metadata["admin"])),
                (
                    "BPOM",
                    ui.mono(bpom) if bpom != ZERO else "Belum diatur",
                ),
            ],
        )

    if data:
        st.markdown("#### Produk Terbaru")
        ui.tabel(
            ["Batch ID", "Nama Produk", "Status BPOM"],
            [
                [
                    ui.mono(d["batch"]),
                    d["nama"],
                    ui.badge_status(d["status"]),
                ]
                for d in data[-5:][::-1]
            ],
        )


def halaman_daftar(konteks: Konteks, akun: Akun | None) -> None:
    ui.judul("Daftar Produk", "Produk yang tercatat di blockchain")

    data = _produk_tampilan(konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan)
    if not data:
        ui.notif("info", "Belum ada produk terdaftar.")
        return

    kiri, kanan = st.columns([2, 1])
    cari = kiri.text_input(
        "Cari produk",
        placeholder="Ketik Batch ID atau nama produk",
    ).strip().lower()
    filter_status = kanan.selectbox(
        "Filter status BPOM",
        ["Semua"] + [label for label, _ in ui.STATUS_BPOM],
    )

    hasil = [
        d
        for d in data
        if cari in d["batch"].lower() or cari in d["nama"].lower()
    ]
    if filter_status != "Semua":
        indeks = [label for label, _ in ui.STATUS_BPOM].index(filter_status)
        hasil = [d for d in hasil if d["status"] == indeks]

    if not hasil:
        ui.notif("warn", "Produk tidak ditemukan.")
        return

    ui.tabel(
        [
            "Batch ID",
            "Nama Produk",
            "Nomor BPOM",
            "Tgl Produksi",
            "Tgl Kedaluwarsa",
            "Status BPOM",
        ],
        [
            [
                ui.mono(d["batch"]),
                d["nama"],
                d["nomor_bpom"] or "-",
                d["produksi"],
                d["kadaluarsa"],
                ui.badge_status(d["status"]),
            ]
            for d in hasil
        ],
    )
    st.caption(f"Menampilkan {len(hasil)} dari {len(data)} produk")

    pilih = st.selectbox(
        "Pilih produk untuk melihat detail",
        [d["batch"] for d in hasil],
        key="daftar_pilih",
    )
    tampil_detail(konteks, next(d for d in hasil if d["batch"] == pilih))


def halaman_tambah(konteks: Konteks, akun: Akun | None) -> None:
    ui.judul(
        "Tambah Produk",
        "Pendaftaran batch produk baru oleh Produsen",
    )
    if not butuh_role(konteks, akun, "Produsen"):
        return

    with st.form("form_tambah"):
        batch = st.text_input(
            "Batch ID",
            placeholder="Contoh: BATCH-001",
            max_chars=50,
        )
        nama = st.text_input(
            "Nama Produk",
            placeholder="Contoh: Sirup Batuk Herbal",
            max_chars=100,
        )
        k1, k2 = st.columns(2)
        produksi = k1.date_input("Tanggal Produksi", value=date.today())
        kadaluarsa = k2.date_input(
            "Tanggal Kedaluwarsa", value=date.today() + timedelta(days=365)
        )
        kirim = st.form_submit_button("Daftarkan Produk", type="primary")

    if not kirim:
        return

    batch_bersih, nama_bersih = batch.strip(), nama.strip()
    if not batch_bersih or not nama_bersih:
        ui.notif("err", "Batch ID dan nama produk wajib diisi.")
    elif len(batch_bersih) > 50 or len(nama_bersih) > 100:
        ui.notif(
            "err",
            "Batch ID maksimal 50 karakter dan nama produk maksimal 100 karakter.",
        )
    elif kadaluarsa <= produksi:
        ui.notif("err", "Tanggal kedaluwarsa harus setelah tanggal produksi.")
    elif batch_bersih in _batch_ids(
        konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan
    ):
        ui.notif("err", f"Batch ID '{batch_bersih}' sudah terdaftar.")
    else:
        kirim_transaksi(
            konteks,
            konteks.kontrak.functions.tambahProduk(
                batch_bersih,
                nama_bersih,
                produksi.isoformat(),
                kadaluarsa.isoformat(),
            ),
            akun,
            f"Produk '{nama_bersih}' (batch {batch_bersih}) berhasil didaftarkan.",
        )


def halaman_verifikasi(konteks: Konteks, akun: Akun | None) -> None:
    ui.judul(
        "Verifikasi BPOM",
        "Setujui atau tolak produk yang menunggu verifikasi",
    )
    if not butuh_role(konteks, akun, "BPOM"):
        return

    data = _produk_tampilan(konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan)
    menunggu = [d for d in data if d["status"] == 0]
    if not menunggu:
        ui.notif("info", "Tidak ada produk yang menunggu verifikasi.")
        return

    pilih = st.selectbox(
        "Pilih Batch ID",
        [d["batch"] for d in menunggu],
        key="verifikasi_pilih",
    )
    tampil_detail(konteks, next(d for d in menunggu if d["batch"] == pilih))

    st.markdown("#### Keputusan Verifikasi")
    with st.form("form_verifikasi"):
        nomor = st.text_input(
            "Nomor BPOM",
            placeholder="Contoh: MD 123456789012 (wajib jika disetujui)",
            max_chars=50,
        ).strip()
        lokasi = st.text_input(
            "Lokasi Verifikasi",
            placeholder="Contoh: Jakarta",
            max_chars=100,
        ).strip()
        k1, k2, _ = st.columns([1, 1, 3])
        setuju = k1.form_submit_button("Setujui", type="primary")
        tolak = k2.form_submit_button("Tolak")

    if not (setuju or tolak):
        return
    if not lokasi:
        ui.notif("err", "Lokasi verifikasi wajib diisi.")
    elif setuju and not nomor:
        ui.notif(
            "err", "Nomor BPOM wajib diisi untuk menyetujui produk."
        )
    elif setuju:
        kirim_transaksi(
            konteks,
            konteks.kontrak.functions.verifikasiBPOM(
                pilih, True, nomor, lokasi
            ),
            akun,
            f"Batch {pilih} disetujui. Sertifikat NFT telah diterbitkan "
            "untuk produsen.",
        )
    else:
        kirim_transaksi(
            konteks,
            konteks.kontrak.functions.verifikasiBPOM(
                pilih, False, "", lokasi
            ),
            akun,
            f"Batch {pilih} ditolak. Status produk: Ditolak.",
        )


def halaman_detail(konteks: Konteks, akun: Akun | None) -> None:
    ui.judul(
        "Detail Produk",
        "Informasi lengkap produk berdasarkan Batch ID",
    )
    data = _produk_tampilan(konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan)
    if not data:
        ui.notif("info", "Belum ada produk terdaftar.")
        return

    pilih = st.selectbox(
        "Batch ID",
        [d["batch"] for d in data],
        key="detail_pilih",
    )
    if st.button("Muat Ulang Data", key="detail_muat_ulang"):
        _bersihkan_cache_tampilan()
        st.rerun()
    tampil_detail(konteks, next(d for d in data if d["batch"] == pilih))


def _form_role(
    konteks: Konteks,
    akun: Akun | None,
    jenis: str,
    judul_form: str,
    placeholder: str,
) -> None:
    with st.form(f"form_role_{jenis.lower()}"):
        alamat = st.text_input(judul_form, placeholder=placeholder).strip()
        if jenis == "Produsen":
            aksi = st.radio(
                "Aksi", ["Aktifkan", "Nonaktifkan"], horizontal=True
            )
        else:
            aksi = "Aktifkan"
        kirim = st.form_submit_button("Simpan", type="primary")

    if not kirim:
        return
    if not Web3.is_address(alamat):
        ui.notif("err", "Format alamat wallet tidak valid.")
        return

    alamat = Web3.to_checksum_address(alamat)
    metadata = _metadata_kontrak(
        konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan
    )
    admin = metadata["admin"]
    if _sama_alamat(alamat, admin):
        ui.notif("err", f"Akun Admin tidak boleh dijadikan {jenis}.")
        return
    if _sama_alamat(alamat, ZERO):
        ui.notif("err", "Alamat nol tidak valid.")
        return

    if jenis == "BPOM":
        kirim_transaksi(
            konteks,
            konteks.kontrak.functions.setBPOM(alamat),
            akun,
            f"Akun BPOM diatur ke {alamat}.",
        )
    else:
        aktif = aksi == "Aktifkan"
        fungsi = konteks.kontrak.functions.setProdusen(alamat, aktif)
        kirim_transaksi(
            konteks,
            fungsi,
            akun,
            f"Role {jenis} untuk {alamat} berhasil "
            f"{'diaktifkan' if aktif else 'dinonaktifkan'}.",
        )


def halaman_pengaturan(konteks: Konteks, akun: Akun | None) -> None:
    ui.judul("Pengaturan Akun", "Manajemen role oleh Admin")
    if not butuh_role(konteks, akun, "Admin"):
        return

    metadata = _metadata_kontrak(
        konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan
    )
    admin = metadata["admin"]
    bpom = metadata["bpom"]
    ui.kartu(
        "Role Saat Ini",
        [
            ("Admin", ui.mono(admin)),
            (
                "BPOM Terdaftar",
                ui.mono(bpom) if bpom != ZERO else "Belum diatur",
            ),
            ("Produsen", "Diatur per akun (lihat tab Kelola Produsen)"),
        ],
    )

    tab_bpom, tab_produsen, tab_cek = st.tabs(
        ["Atur BPOM", "Kelola Produsen", "Cek Role"]
    )

    with tab_bpom:
        _form_role(
            konteks,
            akun,
            "BPOM",
            "Alamat akun BPOM",
            "0x...",
        )

    with tab_produsen:
        _form_role(
            konteks,
            akun,
            "Produsen",
            "Alamat akun Produsen",
            "0x...",
        )

    with tab_cek:
        with st.form("form_cek_role"):
            cek = st.text_input(
                "Alamat yang ingin dicek",
                placeholder="0x...",
                key="cek_alamat",
            ).strip()
            periksa_role = st.form_submit_button("Periksa Role", type="primary")

        if periksa_role:
            if not Web3.is_address(cek):
                ui.notif("err", "Format alamat wallet tidak valid.")
            else:
                cek = Web3.to_checksum_address(cek)
                roles = _role_tampilan(
                    konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan, cek
                )
                ui.kartu(
                    "Status Role",
                    [
                        ("Alamat", ui.mono(cek)),
                        ("Role", ", ".join(roles) if roles else "Pengguna biasa"),
                        ("Aktif", ui.badge("Ya", "ok") if roles else ui.badge("Tidak", "muted")),
                    ],
                )

    with st.expander("Daftar akun yang dapat dipakai", expanded=True):
        if not konteks.akun:
            ui.notif("info", "Belum ada akun yang dikonfigurasi di Secrets.")
        else:
            for i, a in enumerate(konteks.akun, start=1):
                roles = _role_tampilan(konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan, a.alamat)
                role_text = ", ".join(roles) if roles else "Pengguna"

                kolom_nomor, kolom_alamat, kolom_role = st.columns(
                    [0.06, 0.68, 0.26]
                )

                with kolom_nomor:
                    st.write(f"**{i}**")

                with kolom_alamat:
                    st.caption(f"User {i} · Alamat wallet")
                    # st.code menampilkan alamat utuh dan menyediakan tombol copy.
                    st.code(a.alamat, language=None)

                with kolom_role:
                    st.caption("Role")
                    st.write(role_text)

                if i < len(konteks.akun):
                    st.divider()


def halaman_tentang(konteks: Konteks, akun: Akun | None) -> None:
    ui.judul(
        "Tentang Proyek",
        "Dokumentasi singkat, mode operasi, dan hasil audit",
    )

    kiri, kanan = st.columns(2)
    with kiri:
        ui.kartu(
            "Informasi Aplikasi",
            [
                ("Versi", VERSION),
                ("Mode aktif", ui.badge(konteks.label_mode, "info")),
                ("Jaringan", konteks.jaringan),
                ("Kompiler", konteks.artefak.compiler if konteks.artefak else "-"),
            ],
        )
    with kanan:
        ui.kartu(
            "Smart Contract",
            [
                ("Nama", "SertifikasiProduk"),
                ("Versi Kontrak", _metadata_kontrak(
                    konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan
                )["versi"]),
                ("Alamat", ui.mono(konteks.alamat_kontrak)),
                ("Standar", "ERC-721 (sertifikat)"),
                ("Jaringan", konteks.jaringan),
            ],
        )

    st.markdown(
        """
#### Ringkasan audit dan perbaikan

- Aplikasi sebelumnya hanya bisa berjalan di `localhost:8545` dengan akun
  Hardhat unlocked. Sekarang tersedia mode **Demo**, **Hardhat Lokal**, dan
  **RPC Publik**.
- ABI/bytecode sekarang dibundel di `build/SertifikasiProduk.json`, sehingga
  Streamlit Community Cloud tidak perlu menjalankan Node.js.
- Alur dipersingkat: produsen mendaftarkan batch, BPOM memverifikasi, lalu
  sertifikat NFT diterbitkan. Tidak ada role distributor.
- Validasi tanggal, panjang input, dan lokasi dipindahkan juga ke on-chain.
- Kontrak memiliki penanda `versiKontrak`; aplikasi menolak alamat kontrak
  lama agar deployment usang tidak dipakai diam-diam.
- Ditambahkan test Hardhat, test aplikasi Streamlit, dan dokumentasi deployment.
        """
    )

    st.markdown("#### Dokumentasi")
    st.markdown(
        f"""
- [README]({REPO_URL}/blob/main/README.md)
- [Panduan deployment Streamlit Cloud]({REPO_URL}/blob/main/docs/DEPLOYMENT.md)
- [Laporan audit]({REPO_URL}/blob/main/docs/AUDIT.md)
- [Arsitektur]({REPO_URL}/blob/main/docs/ARCHITECTURE.md)
- [Panduan pengguna]({REPO_URL}/blob/main/docs/USER_GUIDE.md)
- [Keamanan]({REPO_URL}/blob/main/docs/SECURITY.md)
        """
    )

    st.markdown("#### Catatan penting")
    if konteks.mode == "demo":
        ui.notif(
            "warn",
            "Mode Demo menggunakan EVM in-memory. Data bersifat sementara, "
            "global untuk semua pengunjung, dan akan hilang saat aplikasi "
            "restart. Jangan gunakan untuk data produksi.",
        )
    else:
        ui.notif(
            "info",
            "Gunakan hanya jaringan uji (Sepolia/Hardhat). Private key di "
            "Streamlit Secrets harus berupa key khusus testnet, bukan key "
            "mainnet.",
        )


HALAMAN = {
    "Dashboard": halaman_dashboard,
    "Daftar Produk": halaman_daftar,
    "Tambah Produk": halaman_tambah,
    "Verifikasi BPOM": halaman_verifikasi,
    "Detail Produk": halaman_detail,
    "Pengaturan Akun": halaman_pengaturan,
    "Tentang Proyek": halaman_tentang,
}


# =====================================================================
# PROGRAM UTAMA
# =====================================================================


def _label_akun(konteks: Konteks, a: Akun) -> str:
    roles = _role_tampilan(konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan, a.alamat)
    nomor = konteks.akun.index(a) + 1
    status = f" ({', '.join(roles)})" if roles else ""
    return f"Akun {nomor}{status} · {ui.alamat_pendek(a.alamat)}"


def main() -> None:
    st.set_page_config(
        page_title="Verifikasi BPOM",
        page_icon="✅",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    with st.sidebar:
        st.markdown(
            '<div class="brand">Verifikasi BPOM</div>'
            '<div class="brand-sub">Sertifikasi produk berbasis blockchain</div>',
            unsafe_allow_html=True,
        )
        menu = st.radio(
            "Menu", list(HALAMAN), label_visibility="collapsed"
        )
        gelap = st.toggle("Mode Gelap", value=False)

    ui.pasang_tema(gelap)

    try:
        konteks = chain.sambung()
    except Exception as err:  # noqa: BLE001
        ui.judul("Verifikasi BPOM")
        ui.notif("err", f"Koneksi blockchain gagal: {err}")
        st.markdown(
            """
**Yang bisa dilakukan:**

1. Pastikan `build/SertifikasiProduk.json` ada (jalankan `npm run build`).
2. Untuk mode lokal: jalankan `npx hardhat node`, deploy, lalu
   `streamlit run app.py`.
3. Untuk mode RPC: isi `RPC_URL`, `CONTRACT_ADDRESS`, dan private key di
   Streamlit Secrets.
4. Untuk mencoba tanpa blockchain sama sekali, set `BLOCKCHAIN_MODE = "demo"`.

Lihat `docs/DEPLOYMENT.md` untuk langkah lengkap.
            """
        )
        st.stop()

    with st.sidebar:
        jenis_mode = {"demo": "warn", "local": "info", "rpc": "info"}.get(
            konteks.mode, "muted"
        )
        st.markdown(
            f"Mode: {ui.badge(konteks.label_mode, jenis_mode)}",
            unsafe_allow_html=True,
        )
        st.divider()

        if st.button("Segarkan data blockchain", use_container_width=True):
            _bersihkan_cache_tampilan()
            st.rerun()

        akun: Akun | None = None
        if konteks.akun:
            akun = st.selectbox(
                "Akun aktif",
                konteks.akun,
                format_func=lambda a: _label_akun(konteks, a),
                key="akun_aktif",
            )
        else:
            st.caption(
                "Mode baca-saja: tidak ada private key / akun unlocked."
            )

        if akun:
            roles = _role_tampilan(konteks.kontrak, konteks.alamat_kontrak, konteks.jaringan, akun.alamat)
            alamat_akun = Web3.to_checksum_address(akun.alamat)
            saldo = _saldo_eth(konteks.w3, konteks.jaringan, alamat_akun)
            ui.kartu(
                "Wallet",
                [
                    ("Alamat", ui.mono(ui.alamat_pendek(akun.alamat, 8, 6))),
                    ("Saldo", f"{saldo:,.4f} ETH"),
                    (
                        "Role",
                        ", ".join(roles) if roles else "Pengguna",
                    ),
                    ("Jaringan", ui.badge(konteks.label_mode, jenis_mode)),
                ],
            )

        if konteks.mode == "demo":
            st.caption(
                "Data demo bersifat global dan hilang saat aplikasi restart."
            )
            if st.button("Reset Data Demo", use_container_width=True):
                chain.sambung.clear()
                st.session_state.pop("hasil_tx", None)
                st.rerun()

        if konteks.mode == "rpc":
            st.caption(
                "Transaksi ditandatangani lokal dengan private key dari "
                "Streamlit Secrets."
            )
        elif konteks.mode == "local":
            st.caption(
                "Transaksi ditandatangani oleh akun Hardhat unlocked."
            )
        else:
            st.caption(
                "Transaksi dijalankan pada EVM in-memory (PyEVM)."
            )

    HALAMAN[menu](konteks, akun)


main()