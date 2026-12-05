"""Adaptor blockchain untuk aplikasi Verifikasi BPOM.

Mendukung tiga mode:

1. ``demo``  : EVM in-memory (PyEVM/eth-tester), otomatis di-deploy dan di-seed.
2. ``local`` : node Hardhat lokal dengan akun unlocked.
3. ``rpc``   : RPC publik (mis. Sepolia) dengan private key dari Secrets.

Mode ``auto`` mencoba Hardhat lokal lebih dulu, lalu jatuh ke mode demo.
"""

from __future__ import annotations

import json
import os
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import streamlit as st
from dotenv import load_dotenv
from web3 import Web3

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=False)

ZERO = "0x0000000000000000000000000000000000000000"
DEFAULT_RPC = "http://127.0.0.1:8545"
BUILD_FILE = BASE_DIR / "build" / "SertifikasiProduk.json"
ARTIFACT_FILE = (
    BASE_DIR
    / "artifacts"
    / "contracts"
    / "Verifikasi.sol"
    / "SertifikasiProduk.json"
)

FUNGSI_WAJIB = {
    "admin",
    "bpom",
    "produsen",
    "distributor",
    "semuaBatchId",
    "lihatProduk",
    "lihatJumlahRiwayat",
    "lihatRiwayat",
    "tokenBatch",
    "tambahProduk",
    "verifikasiBPOM",
    "terimaDistributor",
    "setBPOM",
    "setProdusen",
    "setDistributor",
}

# Satu lock agar transaksi dari beberapa sesi Streamlit tidak berebut nonce.
_TX_LOCK = threading.Lock()

ALAMAT_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


class ChainError(RuntimeError):
    """Error yang aman ditampilkan ke pengguna."""


@dataclass(frozen=True)
class Artefak:
    abi: list[dict[str, Any]]
    bytecode: str
    contract_name: str = "SertifikasiProduk"
    compiler: str = "unknown"


@dataclass
class Akun:
    alamat: str
    label: str
    private_key: str | None = None
    unlocked: bool = False


@dataclass
class Konteks:
    w3: Web3
    kontrak: Any
    mode: str
    akun: list[Akun] = field(default_factory=list)
    jaringan: str = ""
    peringatan: str | None = None
    artefak: Artefak | None = None

    @property
    def alamat_kontrak(self) -> str:
        return str(self.kontrak.address)

    @property
    def baca_saja(self) -> bool:
        return not self.akun

    @property
    def label_mode(self) -> str:
        return {
            "demo": "Demo",
            "local": "Hardhat Lokal",
            "rpc": "RPC Publik",
        }.get(self.mode, self.mode.title())


# =====================================================================
# KONFIGURASI
# =====================================================================


def _rahasia(nama: str, default: str | None = None) -> str | None:
    """Baca dari Streamlit Secrets, lalu environment variable."""

    try:
        if nama in st.secrets:
            nilai = st.secrets[nama]
            if nilai not in (None, ""):
                return str(nilai)
    except Exception:  # secrets.toml tidak ada / bukan dijalankan Streamlit
        pass

    nilai = os.environ.get(nama)
    if nilai not in (None, ""):
        return nilai
    return default


def _ke_int(nama: str) -> int | None:
    nilai = _rahasia(nama)
    if nilai in (None, ""):
        return None
    try:
        return int(str(nilai), 10)
    except ValueError as exc:
        raise ChainError(f"{nama} harus berupa angka.") from exc


def _ke_bool(nama: str, default: bool = True) -> bool:
    nilai = _rahasia(nama)
    if nilai in (None, ""):
        return default
    return str(nilai).strip().lower() not in {"0", "false", "no", "off"}


# =====================================================================
# ARTEFAK
# =====================================================================


def muat_artefak() -> Artefak:
    """Muat ABI + bytecode dari build/ (di-commit) atau artifacts/ (lokal)."""

    for path in (BUILD_FILE, ARTIFACT_FILE):
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ChainError(f"Gagal membaca artefak {path.name}: {exc}") from exc

        abi = data.get("abi")
        bytecode = data.get("bytecode") or "0x"
        if not isinstance(abi, list) or not abi:
            raise ChainError(f"ABI tidak valid pada {path.name}.")

        nama_fungsi = {
            item.get("name")
            for item in abi
            if isinstance(item, dict) and item.get("type") == "function"
        }
        hilang = FUNGSI_WAJIB - nama_fungsi
        if hilang:
            raise ChainError(
                "ABI tidak cocok dengan kontrak terbaru. Fungsi hilang: "
                + ", ".join(sorted(hilang))
                + ". Jalankan `npm run build`."
            )

        return Artefak(
            abi=abi,
            bytecode=bytecode if isinstance(bytecode, str) else "0x",
            contract_name=str(data.get("contractName") or "SertifikasiProduk"),
            compiler=str(data.get("compiler") or "unknown"),
        )

    raise ChainError(
        "Artefak kontrak tidak ditemukan. Jalankan `npm run build` untuk "
        "membuat build/SertifikasiProduk.json."
    )


# =====================================================================
# PEMBACAAN ALAMAT DEPLOYMENT
# =====================================================================


def _baca_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _cari_alamat(node: Any, kunci: str = "") -> str | None:
    """Cari alamat kontrak di JSON deployment dengan format apa pun."""

    if isinstance(node, dict):
        for key, value in node.items():
            hasil = _cari_alamat(value, str(key))
            if hasil:
                if "sertifikasi" in str(key).lower():
                    return hasil
        for key, value in node.items():
            hasil = _cari_alamat(value, str(key))
            if hasil:
                return hasil
    elif isinstance(node, list):
        for value in node:
            hasil = _cari_alamat(value, kunci)
            if hasil:
                return hasil
    elif isinstance(node, str) and ALAMAT_RE.match(node):
        return node
    return None


def _alamat_dari_file(path: Path, chain_id: int) -> str | None:
    data = _baca_json(path)
    if data is None:
        return None

    if isinstance(data, dict):
        chain_file = data.get("chainId")
        if chain_file is not None:
            try:
                if int(chain_file) != chain_id:
                    return None
            except (TypeError, ValueError):
                pass

    return _cari_alamat(data)


def cari_alamat_deployment(chain_id: int) -> str | None:
    dari_env = _rahasia("CONTRACT_ADDRESS")
    if dari_env:
        return dari_env.strip()

    kandidat = [
        BASE_DIR / "deployments" / f"chain-{chain_id}.json",
        BASE_DIR / "deployment.json",
        BASE_DIR / "deployments" / "localhost.json",
        BASE_DIR / "deployments" / "hardhat.json",
        BASE_DIR / "deployed-address.json",
        BASE_DIR
        / "ignition"
        / "deployments"
        / f"chain-{chain_id}"
        / "deployed_addresses.json",
    ]

    for path in kandidat:
        if not path.exists():
            continue
        # deployment.json biasanya berisi alamat localhost; hanya dipakai
        # jika chainId-nya cocok (dicek di _alamat_dari_file).
        alamat = _alamat_dari_file(path, chain_id)
        if alamat:
            return alamat
    return None


# =====================================================================
# KONEKSI
# =====================================================================


def _buat_web3(rpc_url: str, timeout: int) -> Web3:
    w3 = Web3(
        Web3.HTTPProvider(
            rpc_url,
            request_kwargs={"timeout": timeout},
        )
    )
    if not w3.is_connected():
        raise ChainError(f"Tidak bisa terhubung ke RPC: {rpc_url}")
    return w3


def _cek_chain_id(w3: Web3) -> int:
    chain_id = int(w3.eth.chain_id)
    diharapkan = _ke_int("CHAIN_ID")
    if diharapkan is not None and chain_id != diharapkan:
        raise ChainError(
            f"Chain ID tidak sesuai: node={chain_id}, CHAIN_ID={diharapkan}."
        )
    return chain_id


def _buat_kontrak(w3: Web3, artefak: Artefak, alamat: str) -> Any:
    try:
        alamat_checksum = Web3.to_checksum_address(alamat)
    except ValueError as exc:
        raise ChainError(f"Alamat kontrak tidak valid: {alamat}") from exc

    kode = w3.eth.get_code(alamat_checksum)
    if len(kode) == 0:
        raise ChainError(
            f"Tidak ada kontrak di alamat {alamat_checksum} pada jaringan ini. "
            "Deploy ulang atau periksa CONTRACT_ADDRESS."
        )

    return w3.eth.contract(address=alamat_checksum, abi=artefak.abi)


def _akun_lokal(w3: Web3) -> list[Akun]:
    akun = []
    for i, alamat in enumerate(w3.eth.accounts):
        akun.append(
            Akun(
                alamat=Web3.to_checksum_address(alamat),
                label=f"Akun #{i}",
                unlocked=True,
            )
        )
    return akun


def _normalisasi_key(private_key: str) -> str:
    key = private_key.strip()
    if not key.startswith("0x"):
        key = "0x" + key
    return key

def _akun_rpc(w3: Web3) -> list[Akun]:
    sumber = [
        ("ADMIN_PRIVATE_KEY", "Admin"),
        ("BPOM_PRIVATE_KEY", "BPOM"),
        ("PRODUSEN_PRIVATE_KEY", "Produsen"),
        ("DISTRIBUTOR_PRIVATE_KEY", "Distributor"),
    ]

    # Kompatibilitas dengan konfigurasi Hardhat sebelumnya.
    if not _rahasia("ADMIN_PRIVATE_KEY"):
        sumber.insert(0, ("SEPOLIA_PRIVATE_KEY", "Admin"))

    akun: list[Akun] = []
    terlihat: set[str] = set()

    for nama_env, label in sumber:
        key = _rahasia(nama_env)

        if not key:
            continue

        key = _normalisasi_key(key)

        try:
            alamat = w3.eth.account.from_key(key).address
        except Exception as exc:
            raise ChainError(
                f"{nama_env} bukan private key yang valid."
            ) from exc

        alamat = Web3.to_checksum_address(alamat)

        if alamat.lower() in terlihat:
            continue

        terlihat.add(alamat.lower())

        akun.append(
            Akun(
                alamat=alamat,
                label=label,
                private_key=key,
                unlocked=False,
            )
        )

    return akun


def _siapkan(
    w3: Web3,
    mode: str,
    jaringan: str,
    peringatan: str | None = None,
) -> Konteks:
    artefak = muat_artefak()
    chain_id = _cek_chain_id(w3)
    alamat = cari_alamat_deployment(chain_id)

    if not alamat:
        raise ChainError(
            "Alamat kontrak tidak ditemukan. Isi CONTRACT_ADDRESS di Secrets "
            "atau jalankan deployment terlebih dahulu."
        )

    kontrak = _buat_kontrak(w3, artefak, alamat)

    if mode == "local":
        akun = _akun_lokal(w3)
        if not akun:
            raise ChainError(
                "Node lokal tidak memiliki akun unlocked. Jalankan "
                "`npx hardhat node`."
            )
    else:
        akun = _akun_rpc(w3)
        if not akun:
            peringatan = (
                (peringatan + " " if peringatan else "")
                + "Tidak ada private key di Secrets; aplikasi berjalan "
                "mode baca-saja."
            )

    return Konteks(
        w3=w3,
        kontrak=kontrak,
        mode=mode,
        akun=akun,
        jaringan=jaringan,
        peringatan=peringatan,
        artefak=artefak,
    )


def sambung_rpc(peringatan: str | None = None) -> Konteks:
    rpc_url = _rahasia("RPC_URL")
    if not rpc_url:
        raise ChainError("RPC_URL belum diisi di Secrets.")

    w3 = _buat_web3(rpc_url, timeout=30)
    chain_id = _cek_chain_id(w3)
    return _siapkan(
        w3,
        mode="rpc",
        jaringan=f"RPC · Chain ID {chain_id}",
        peringatan=peringatan,
    )


def sambung_lokal(peringatan: str | None = None) -> Konteks:
    rpc_url = _rahasia("RPC_URL", DEFAULT_RPC)
    if not rpc_url:
        rpc_url = DEFAULT_RPC

    w3 = _buat_web3(rpc_url, timeout=5)
    chain_id = _cek_chain_id(w3)
    return _siapkan(
        w3,
        mode="local",
        jaringan=f"Hardhat Lokal · Chain ID {chain_id}",
        peringatan=peringatan,
    )


# =====================================================================
# MODE DEMO (EVM IN-MEMORY)
# =====================================================================


def _seed_demo(w3: Web3, kontrak: Any, akun: list[Akun]) -> None:
    """Isi role dan produk contoh. Aman jika ada langkah yang gagal."""

    admin, bpom, produsen, distributor = akun[:4]

    def kirim(fungsi: Any, pengirim: Akun) -> None:
        tx_hash = fungsi.transact({"from": pengirim.alamat})
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)
        if receipt.status != 1:
            raise ChainError("Seed demo gagal: transaksi revert.")

    kirim(kontrak.functions.setBPOM(bpom.alamat), admin)
    kirim(kontrak.functions.setProdusen(produsen.alamat, True), admin)
    kirim(kontrak.functions.setDistributor(distributor.alamat, True), admin)

    data = [
        {
            "batch": "DEMO-001",
            "nama": "Paracetamol 500 mg",
            "produksi": "2026-01-10",
            "kadaluarsa": "2028-01-10",
            "nomor": "MD 123456789012",
            "terima": True,
            "distribusi": True,
        },
        {
            "batch": "DEMO-002",
            "nama": "Sirup Batuk Herbal",
            "produksi": "2026-02-01",
            "kadaluarsa": "2027-02-01",
            "nomor": "",
            "terima": None,
            "distribusi": False,
        },
        {
            "batch": "DEMO-003",
            "nama": "Vitamin C 1000 mg",
            "produksi": "2025-12-01",
            "kadaluarsa": "2026-12-01",
            "nomor": "",
            "terima": False,
            "distribusi": False,
        },
    ]

    for item in data:
        kirim(
            kontrak.functions.tambahProduk(
                item["batch"],
                item["nama"],
                item["produksi"],
                item["kadaluarsa"],
            ),
            produsen,
        )

        if item["terima"] is True:
            kirim(
                kontrak.functions.verifikasiBPOM(
                    item["batch"], True, item["nomor"], "Jakarta"
                ),
                bpom,
            )
            if item["distribusi"]:
                kirim(
                    kontrak.functions.terimaDistributor(
                        item["batch"], "Gudang Jakarta"
                    ),
                    distributor,
                )
        elif item["terima"] is False:
            kirim(
                kontrak.functions.verifikasiBPOM(
                    item["batch"], False, "", "Jakarta"
                ),
                bpom,
            )


def sambung_demo(peringatan: str | None = None) -> Konteks:
    """Jalankan kontrak di EVM in-memory. Tidak butuh Node/RPC/private key."""

    try:
        from eth_tester import EthereumTester, PyEVMBackend
        from web3.providers.eth_tester import EthereumTesterProvider
    except ImportError as exc:  # pragma: no cover - hanya jika dependency hilang
        raise ChainError(
            "Mode Demo membutuhkan paket eth-tester dan py-evm. "
            "Jalankan `pip install -r requirements.txt`."
        ) from exc

    artefak = muat_artefak()
    if not artefak.bytecode or artefak.bytecode == "0x":
        raise ChainError(
            "Bytecode tidak tersedia di build/SertifikasiProduk.json. "
            "Jalankan `npm run build`."
        )

    backend = PyEVMBackend()
    tester = EthereumTester(backend)
    w3 = Web3(EthereumTesterProvider(tester))
    chain_id = int(w3.eth.chain_id)

    akun_mentah = list(w3.eth.accounts)
    if len(akun_mentah) < 4:
        raise ChainError("EVM demo tidak menyediakan cukup akun.")

    factory = w3.eth.contract(abi=artefak.abi, bytecode=artefak.bytecode)
    tx_hash = factory.constructor().transact({"from": akun_mentah[0]})
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    if receipt.status != 1 or not receipt.contractAddress:
        raise ChainError("Deployment kontrak ke EVM demo gagal.")

    kontrak = w3.eth.contract(
        address=receipt.contractAddress,
        abi=artefak.abi,
    )

    label = ["Admin (demo)", "BPOM (demo)", "Produsen (demo)", "Distributor (demo)"]
    akun = [
        Akun(
            alamat=Web3.to_checksum_address(alamat),
            label=label[i] if i < len(label) else f"Akun #{i}",
            unlocked=True,
        )
        for i, alamat in enumerate(akun_mentah)
    ]

    pesan = (
        peringatan
        or "Mode Demo aktif: data disimpan di memori dan hilang saat "
        "aplikasi restart."
    )

    if _ke_bool("DEMO_SEED", True):
        try:
            _seed_demo(w3, kontrak, akun)
        except Exception as exc:  # noqa: BLE001
            pesan += f" Seed data contoh gagal: {exc}"

    return Konteks(
        w3=w3,
        kontrak=kontrak,
        mode="demo",
        akun=akun,
        jaringan=f"Demo EVM in-memory · Chain ID {chain_id}",
        peringatan=pesan,
        artefak=artefak,
    )


# =====================================================================
# ENTRYPOINT YANG DI-CACHE STREAMLIT
# =====================================================================


@st.cache_resource(show_spinner="Menyiapkan koneksi blockchain...")
def sambung() -> Konteks:
    mode = str(_rahasia("BLOCKCHAIN_MODE", "auto")).strip().lower()

    if mode in {"demo", "mock"}:
        return sambung_demo()

    if mode in {"rpc", "public", "sepolia"}:
        return sambung_rpc()

    if mode in {"local", "hardhat"}:
        return sambung_lokal()

    if mode != "auto":
        raise ChainError(
            "BLOCKCHAIN_MODE tidak dikenal. Gunakan: auto, demo, local, rpc."
        )

    # Mode auto: utamakan konfigurasi RPC publik jika alamat kontrak diisi.
    rpc_url = _rahasia("RPC_URL", "") or ""
    alamat = _rahasia("CONTRACT_ADDRESS", "") or ""
    rpc_publik = rpc_url and not any(
        host in rpc_url for host in ("127.0.0.1", "localhost", "0.0.0.0")
    )
    if rpc_publik and alamat:
        try:
            return sambung_rpc()
        except Exception as exc:  # noqa: BLE001
            return sambung_demo(
                f"RPC publik tidak dapat digunakan ({exc}). "
                "Aplikasi berjalan dalam Mode Demo."
            )

    try:
        return sambung_lokal()
    except Exception as exc:  # noqa: BLE001
        return sambung_demo(
            f"Hardhat lokal tidak tersedia ({exc}). "
            "Aplikasi berjalan dalam Mode Demo."
        )


# =====================================================================
# TRANSAKSI
# =====================================================================


def _kirim_transaksi_mentah(konteks: Konteks, fungsi: Any, akun: Akun) -> Any:
    if akun.private_key:
        w3 = konteks.w3
        estimasi = fungsi.estimate_gas({"from": akun.alamat})
        tx = fungsi.build_transaction(
            {
                "from": akun.alamat,
                "nonce": w3.eth.get_transaction_count(
                    akun.alamat, block_identifier="pending"
                ),
                "chainId": int(w3.eth.chain_id),
                "gas": int(estimasi * 1.2) + 1000,
            }
        )

        blok = w3.eth.get_block("latest")
        base_fee = blok.get("baseFeePerGas")
        if base_fee is not None:
            try:
                prioritas = int(w3.eth.max_priority_fee)
            except Exception:  # noqa: BLE001 - tidak semua RPC mendukung
                prioritas = w3.to_wei(1, "gwei")
            tx["maxPriorityFeePerGas"] = prioritas
            tx["maxFeePerGas"] = int(base_fee) * 2 + prioritas
        else:
            tx["gasPrice"] = int(w3.eth.gas_price)

        signed = w3.eth.account.sign_transaction(tx, private_key=akun.private_key)
        raw = getattr(signed, "raw_transaction", None)
        if raw is None:  # kompatibilitas web3.py lama
            raw = signed.rawTransaction
        return w3.eth.send_raw_transaction(raw)

    if not akun.unlocked:
        raise ChainError("Akun tidak memiliki private key dan tidak unlocked.")
    return fungsi.transact({"from": akun.alamat})


def eksekusi_transaksi(
    konteks: Konteks,
    fungsi: Any,
    akun: Akun | None,
) -> tuple[Any, Any]:
    """Kirim transaksi dan tunggu receipt. Melempar ChainError jika gagal."""

    if akun is None:
        raise ChainError("Tidak ada akun penandatangan yang dipilih.")

    try:
        with _TX_LOCK:
            tx_hash = _kirim_transaksi_mentah(konteks, fungsi, akun)
            receipt = konteks.w3.eth.wait_for_transaction_receipt(
                tx_hash, timeout=180
            )
    except Exception as exc:  # noqa: BLE001
        raise ChainError(pesan_error(exc)) from exc

    if receipt.status != 1:
        raise ChainError("Transaksi gagal (reverted oleh smart contract).")
    return tx_hash, receipt


def pesan_error(err: Exception | str) -> str:
    teks = str(err)
    cocok = re.search(
        r"reverted[^A-Za-z0-9]*(?:with reason string[^A-Za-z0-9]*)?"
        r"['\"]?([^'\"\)\],]+)",
        teks,
    )
    if cocok:
        return cocok.group(1).strip()[:300]
    return teks[:300]


# =====================================================================
# BANTUAN BACA KONTRAK
# =====================================================================


def _sama_alamat(a: str, b: str) -> bool:
    return a.lower() == b.lower()


def daftar_role(kontrak: Any, alamat: str) -> list[str]:
    roles: list[str] = []
    if _sama_alamat(alamat, kontrak.functions.admin().call()):
        roles.append("Admin")
    if _sama_alamat(alamat, kontrak.functions.bpom().call()):
        roles.append("BPOM")
    if kontrak.functions.produsen(alamat).call():
        roles.append("Produsen")
    if kontrak.functions.distributor(alamat).call():
        roles.append("Distributor")
    return roles


def punya_role(kontrak: Any, alamat: str, role: str) -> bool:
    if role == "Admin":
        return _sama_alamat(alamat, kontrak.functions.admin().call())
    if role == "BPOM":
        return _sama_alamat(alamat, kontrak.functions.bpom().call())
    if role == "Produsen":
        return bool(kontrak.functions.produsen(alamat).call())
    if role == "Distributor":
        return bool(kontrak.functions.distributor(alamat).call())
    return False


def ambil_semua_produk(kontrak: Any) -> list[dict[str, Any]]:
    hasil: list[dict[str, Any]] = []
    for batch in kontrak.functions.semuaBatchId().call():
        p = kontrak.functions.lihatProduk(batch).call()
        if isinstance(p, dict):
            p = [
                p["namaProduk"],
                p["nomorBPOM"],
                p["tanggalProduksi"],
                p["tanggalKadaluarsa"],
                p["alamatProdusen"],
                p["statusBPOM"],
                p["statusDistribusi"],
            ]
        else:
            p = list(p)

        hasil.append(
            {
                "batch": batch,
                "nama": p[0],
                "nomor_bpom": p[1],
                "produksi": p[2],
                "kadaluarsa": p[3],
                "produsen": p[4],
                "status": int(p[5]),
                "distribusi": int(p[6]),
            }
        )
    return hasil


def ambil_riwayat(kontrak: Any, batch: str) -> list[dict[str, Any]]:
    jumlah = int(kontrak.functions.lihatJumlahRiwayat(batch).call())
    hasil: list[dict[str, Any]] = []
    for i in range(jumlah):
        r = kontrak.functions.lihatRiwayat(batch, i).call()
        if isinstance(r, dict):
            r = [r["aktor"], r["peristiwa"], r["lokasi"], r["timestamp"]]
        else:
            r = list(r)
        hasil.append(
            {
                "aktor": r[0],
                "peristiwa": r[1],
                "lokasi": r[2],
                "timestamp": int(r[3]),
            }
        )
    return hasil
