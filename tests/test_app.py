"""Uji aplikasi Streamlit dalam Mode Demo (tanpa node blockchain)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import chain

TIMEOUT = 240
APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture()
def app() -> AppTest:
    """Buat instance AppTest baru dengan Mode Demo dan data seed."""

    chain.sambung.clear()
    at = AppTest.from_file(str(APP_PATH), default_timeout=TIMEOUT)
    at.secrets["BLOCKCHAIN_MODE"] = "demo"
    at.secrets["DEMO_SEED"] = "true"
    return at.run()


def pilih_akun(at: AppTest, indeks: int) -> None:
    select = at.sidebar.selectbox[0]
    select.set_value(select.options[indeks]).run()


def pindah_halaman(at: AppTest, nama: str) -> None:
    at.sidebar.radio[0].set_value(nama).run()


def teks_markdown(at: AppTest) -> str:
    return "\n".join(str(m.value) for m in at.markdown)


def test_dashboard_demo_tampil(app: AppTest) -> None:
    assert not app.exception
    konten = teks_markdown(app)
    assert "Dashboard" in konten
    assert "Total Produk" in konten
    assert "Koneksi Blockchain" in konten
    assert "Mode Demo aktif" in konten

    # Seed demo: 3 produk, 1 terverifikasi, 1 ditolak, 1 menunggu.
    assert "Terverifikasi" in konten
    assert "Ditolak" in konten


def test_semua_halaman_dapat_dibuka(app: AppTest) -> None:
    for nama in [
        "Dashboard",
        "Daftar Produk",
        "Tambah Produk",
        "Verifikasi BPOM",
        "Distribusi",
        "Detail Produk",
        "Pengaturan Akun",
        "Tentang Proyek",
    ]:
        pindah_halaman(app, nama)
        assert not app.exception, f"Halaman {nama} error: {app.exception}"
        assert nama in teks_markdown(app)


def test_halaman_berbasis_role_menolak_admin(app: AppTest) -> None:
    # Admin (akun #0) tidak boleh menambah produk / memverifikasi.
    pindah_halaman(app, "Tambah Produk")
    assert "Akses ditolak" in teks_markdown(app)

    pindah_halaman(app, "Verifikasi BPOM")
    assert "Akses ditolak" in teks_markdown(app)

    pindah_halaman(app, "Distribusi")
    assert "Akses ditolak" in teks_markdown(app)


def test_produsen_dapat_menambah_produk(app: AppTest) -> None:
    pilih_akun(app, 2)  # Produsen (demo)
    pindah_halaman(app, "Tambah Produk")

    app.text_input[0].set_value("UJI-001")
    app.text_input[1].set_value("Produk Uji Otomatis")
    app.date_input[0].set_value(date(2026, 3, 1))
    app.date_input[1].set_value(date(2027, 3, 1))
    app.button[0].click().run()

    assert not app.exception
    assert "berhasil didaftarkan" in teks_markdown(app)

    pindah_halaman(app, "Daftar Produk")
    assert "UJI-001" in teks_markdown(app)


def test_bpom_dapat_memverifikasi(app: AppTest) -> None:
    pilih_akun(app, 1)  # BPOM (demo)
    pindah_halaman(app, "Verifikasi BPOM")

    # DEMO-002 adalah satu-satunya batch yang belum diputuskan.
    app.text_input[0].set_value("MD 999999999999")
    app.text_input[1].set_value("Jakarta")
    tombol_setuju = next(b for b in app.button if b.label == "Setujui")
    tombol_setuju.click().run()

    assert not app.exception
    assert "disetujui" in teks_markdown(app)

    pindah_halaman(app, "Daftar Produk")
    assert "MD 999999999999" in teks_markdown(app)


def test_distributor_dapat_menerima_batch(app: AppTest) -> None:
    # Verifikasi dulu DEMO-002 sebagai BPOM, lalu serahkan ke distributor.
    pilih_akun(app, 1)  # BPOM (demo)
    pindah_halaman(app, "Verifikasi BPOM")
    app.text_input[0].set_value("MD 777777777777")
    app.text_input[1].set_value("Jakarta")
    next(b for b in app.button if b.label == "Setujui").click().run()

    pilih_akun(app, 3)  # Distributor (demo)
    pindah_halaman(app, "Distribusi")

    app.text_input[0].set_value("Gudang Bandung")
    app.button[0].click().run()

    assert not app.exception
    assert "diterima distributor" in teks_markdown(app)

    pindah_halaman(app, "Detail Produk")
    batch_select = next(s for s in app.selectbox if s.label == "Batch ID")
    batch_select.set_value("DEMO-002").run()
    assert "Gudang Bandung" in teks_markdown(app)


def test_admin_dapat_melihat_role(app: AppTest) -> None:
    pindah_halaman(app, "Pengaturan Akun")
    konten = teks_markdown(app)
    assert "Role Saat Ini" in konten
    assert "Admin" in konten
    assert "BPOM" in konten


def test_halaman_tentang_menampilkan_dokumentasi(app: AppTest) -> None:
    pindah_halaman(app, "Tentang Proyek")
    konten = teks_markdown(app)
    assert "Ringkasan audit" in konten
    assert "docs/DEPLOYMENT.md" in konten
