"""Komponen tampilan dan tema untuk aplikasi Streamlit."""

from __future__ import annotations

import html

import streamlit as st

STATUS_BPOM = [
    ("Belum Diverifikasi", "warn"),
    ("Terverifikasi", "ok"),
    ("Ditolak", "err"),
]

STATUS_DISTRIBUSI = [
    "Belum Dimulai",
    "Menunggu Distributor",
    "Selesai",
]

CSS = """
.stApp{background:var(--bg);color:var(--teks)}
.block-container{padding-top:2.2rem;max-width:1200px}
#MainMenu,footer{visibility:hidden}
[data-testid="stHeader"]{background:transparent}
[data-testid="stHeader"] button{color:var(--teks)}
[data-testid="stSidebar"]{background:var(--panel);border-right:1px solid var(--garis)}

.stApp p,.stApp label,.stApp li,.stApp h1,.stApp h2,.stApp h3,.stApp h4,
.stApp [data-testid="stMarkdownContainer"],.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-baseweb="tab"] p{color:var(--teks)}
.stApp [data-testid="stCaptionContainer"] p{color:var(--redup)}

/* input */
.stApp input,.stApp textarea{color:var(--teks)!important;-webkit-text-fill-color:var(--teks)}
.stApp ::placeholder{color:var(--redup)!important;-webkit-text-fill-color:var(--redup)!important}
.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],
.stApp [data-baseweb="textarea"],.stApp [data-baseweb="select"] > div,
.stApp [data-baseweb="select"] > div > div,.stApp [data-baseweb="select"] input,
.stApp input[type="text"],.stApp input[type="number"],.stApp input:not([type]),
.stApp textarea{background-color:var(--input)!important}
.stApp [data-baseweb="input"],.stApp [data-baseweb="textarea"],
.stApp [data-baseweb="select"] > div{border-color:var(--garis)!important}
.stApp [data-baseweb="select"] *{color:var(--teks)}
[data-baseweb="popover"] ul,[data-baseweb="popover"] li,[data-baseweb="menu"],
[data-baseweb="calendar"]{background:var(--kartu)!important;color:var(--teks)!important}
[data-baseweb="popover"] li:hover{background:var(--garis)!important}
[data-baseweb="calendar"] *{color:var(--teks)}

/* tombol */
.stApp button[data-testid^="stBaseButton-primary"]{
  background:var(--aksen);border:none;color:var(--aksen-teks);font-weight:600}
.stApp button[data-testid^="stBaseButton-primary"] p{color:var(--aksen-teks)}
.stApp button[data-testid^="stBaseButton-secondary"]{
  background:var(--kartu);border:1px solid var(--garis);color:var(--teks)}
.stApp button[data-testid^="stBaseButton-secondary"] p{color:var(--teks)}

/* form, tab, expander */
[data-testid="stForm"],[data-testid="stExpander"]{
  background:var(--kartu);border:1px solid var(--garis);border-radius:12px}
[data-baseweb="tab-highlight"]{background:var(--aksen)!important}
[data-baseweb="tab-border"]{background:var(--garis)!important}

/* komponen kustom */
.brand{font-size:1.2rem;font-weight:700;color:var(--aksen)}
.brand-sub{color:var(--redup);font-size:.8rem;margin-bottom:1rem}
.judul{font-size:1.7rem;font-weight:700;margin:0}
.sub{color:var(--redup);margin:.15rem 0 1.3rem}
.kartu{background:var(--kartu);border:1px solid var(--garis);border-radius:12px;
  padding:1rem 1.2rem;margin-bottom:.9rem}
.kartu-judul{font-weight:600;margin-bottom:.7rem}
.angka-label{color:var(--redup);font-size:.78rem;text-transform:uppercase;letter-spacing:.05em}
.angka-nilai{font-size:2.1rem;font-weight:700;line-height:1.2;margin-top:.2rem}
.kv{display:grid;grid-template-columns:minmax(130px,30%) 1fr;gap:.55rem 1rem;font-size:.92rem}
.kv-k{color:var(--redup)}
.kv-v{word-break:break-all}
.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.85rem}
.badge{display:inline-block;padding:.12rem .65rem;border-radius:999px;font-size:.78rem;font-weight:600;
  white-space:nowrap}
.badge.ok{color:var(--ok);background:color-mix(in srgb,var(--ok) 15%,transparent)}
.badge.err{color:var(--err);background:color-mix(in srgb,var(--err) 15%,transparent)}
.badge.warn{color:var(--warn);background:color-mix(in srgb,var(--warn) 15%,transparent)}
.badge.info{color:var(--aksen);background:color-mix(in srgb,var(--aksen) 15%,transparent)}
.badge.muted{color:var(--redup);background:color-mix(in srgb,var(--redup) 15%,transparent)}
.notif{border-radius:10px;padding:.75rem 1rem;margin-bottom:.9rem;font-size:.93rem;
  border:1px solid var(--garis);border-left-width:4px}
.notif.ok{border-left-color:var(--ok)}
.notif.err{border-left-color:var(--err)}
.notif.warn{border-left-color:var(--warn)}
.notif.info{border-left-color:var(--aksen)}
.tbl-wrap{overflow-x:auto;border:1px solid var(--garis);border-radius:12px;
  background:var(--kartu);margin-bottom:.6rem}
table.tbl{width:100%;border-collapse:collapse;font-size:.92rem}
table.tbl th{text-align:left;padding:.7rem 1rem;color:var(--redup);font-size:.74rem;
  text-transform:uppercase;letter-spacing:.05em;border-bottom:1px solid var(--garis)}
table.tbl td{padding:.7rem 1rem;border-bottom:1px solid var(--garis)}
table.tbl tr:last-child td{border-bottom:none}
"""


class Html(str):
    """Penanda bahwa teks sudah berupa HTML aman (tidak di-escape lagi)."""


def e(teks: object) -> str:
    return html.escape(str(teks))


def badge(teks: object, jenis: str = "muted") -> Html:
    return Html(f'<span class="badge {jenis}">{e(teks)}</span>')


def mono(teks: object) -> Html:
    return Html(f'<span class="mono">{e(teks)}</span>')


def kv(baris: list[tuple[object, object]]) -> str:
    isi = "".join(
        f'<div class="kv-k">{e(k)}</div>'
        f'<div class="kv-v">{v if isinstance(v, Html) else e(v)}</div>'
        for k, v in baris
    )
    return f'<div class="kv">{isi}</div>'


def kartu(judul_kartu: object, baris: list[tuple[object, object]]) -> None:
    st.markdown(
        f'<div class="kartu"><div class="kartu-judul">{e(judul_kartu)}</div>'
        f"{kv(baris)}</div>",
        unsafe_allow_html=True,
    )


def kartu_angka(kolom: st.delta_generator.DeltaGenerator, label: object, nilai: object, warna: str = "var(--aksen)") -> None:
    kolom.markdown(
        f'<div class="kartu" style="border-left:4px solid {warna}">'
        f'<div class="angka-label">{e(label)}</div>'
        f'<div class="angka-nilai">{e(nilai)}</div></div>',
        unsafe_allow_html=True,
    )


def notif(jenis: str, teks: object) -> None:
    st.markdown(
        f'<div class="notif {jenis}">{e(teks)}</div>',
        unsafe_allow_html=True,
    )


def tabel(header: list[object], baris: list[list[object]]) -> None:
    kepala = "".join(f"<th>{e(h)}</th>" for h in header)
    isi = "".join(
        "<tr>"
        + "".join(
            f"<td>{v if isinstance(v, Html) else e(v)}</td>" for v in b
        )
        + "</tr>"
        for b in baris
    )
    st.markdown(
        f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{kepala}</tr>'
        f"</thead><tbody>{isi}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def judul(teks: object, sub: object = "") -> None:
    """Judul halaman + tampilkan hasil transaksi terakhir (jika ada)."""

    st.markdown(
        f'<div class="judul">{e(teks)}</div><div class="sub">{e(sub)}</div>',
        unsafe_allow_html=True,
    )
    hasil = st.session_state.pop("hasil_tx", None)
    if hasil:
        notif("ok", hasil["pesan"])
        kartu(
            "Detail Transaksi",
            [
                ("Status", badge("Berhasil", "ok")),
                ("Transaction Hash", mono(hasil["hash"])),
                ("Nomor Blok", hasil["blok"]),
                ("Gas Terpakai", hasil["gas"]),
            ],
        )


def badge_status(kode: int) -> Html:
    if 0 <= kode < len(STATUS_BPOM):
        teks, jenis = STATUS_BPOM[kode]
        return badge(teks, jenis)
    return badge(f"Tidak dikenal ({kode})", "muted")


def badge_distribusi(kode: int) -> Html:
    if 0 <= kode < len(STATUS_DISTRIBUSI):
        return badge(STATUS_DISTRIBUSI[kode], "info" if kode else "muted")
    return badge(f"Tidak dikenal ({kode})", "muted")


def alamat_pendek(alamat: str, awal: int = 6, akhir: int = 4) -> str:
    if len(alamat) <= awal + akhir + 3:
        return alamat
    return f"{alamat[:awal]}...{alamat[-akhir:]}"


def akses_ditolak(role_dibutuhkan: str) -> None:
    notif(
        "err",
        f"Akses ditolak. Halaman ini hanya dapat digunakan oleh akun "
        f"{role_dibutuhkan}.",
    )


def pasang_tema(gelap: bool) -> None:
    """Suntikkan CSS sesuai mode terang / gelap."""

    if gelap:
        warna = dict(
            bg="#0B1220",
            panel="#0F1A2E",
            kartu="#16213A",
            garis="#27344F",
            teks="#E6EDF7",
            redup="#93A1B8",
            aksen="#2DD4BF",
            aksen_teks="#04201C",
            input="#0F172A",
            ok="#4ADE80",
            err="#F87171",
            warn="#FBBF24",
        )
    else:
        warna = dict(
            bg="#F4F7F9",
            panel="#FFFFFF",
            kartu="#FFFFFF",
            garis="#DDE5EA",
            teks="#14212B",
            redup="#5B6B78",
            aksen="#0F766E",
            aksen_teks="#FFFFFF",
            input="#FFFFFF",
            ok="#15803D",
            err="#B91C1C",
            warn="#B45309",
        )

    variabel = ";".join(
        f"--{k.replace('_', '-')}:{v}" for k, v in warna.items()
    )
    st.markdown(
        f"<style>:root{{{variabel}}}{CSS}</style>",
        unsafe_allow_html=True,
    )
