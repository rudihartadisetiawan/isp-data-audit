"""Pengujian modul backend.core.validator."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from backend.core.cleaner import clean_dataframe
from backend.core.config import KODE_ATURAN_URUTAN
from backend.core.ingester import ingest_files
from backend.core.validator import KOLOM_HASIL_VALIDASI, validasi_entitas

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_data"
URUTAN_FILE: tuple[str, ...] = (
    "pelanggan_area.xlsx",
    "pelanggan_tambahan.xlsx",
    "log_gangguan_noc.csv",
    "rekap_billing.xlsx",
)
URUTAN_ENTITAS: tuple[str, ...] = ("pelanggan", "gangguan", "billing")


def test_validasi_entitas_tanpa_aturan_semua_baris_valid() -> None:
    """Memastikan kerangka validator mengembalikan seluruh baris sebagai valid."""
    df = pd.DataFrame([
        {
            "id_pelanggan": "NX-1001",
            "nama_pelanggan": "Budi",
            "status_pelanggan": "Aktif",
            "wilayah": "Semarang",
            "layanan": "Broadband",
            "biaya_langganan": 350000.0,
        },
        {
            "id_pelanggan": "NX-1002",
            "nama_pelanggan": "Sari",
            "status_pelanggan": "Aktif",
            "wilayah": "Demak",
            "layanan": "Broadband",
            "biaya_langganan": 350000.0,
        },
    ])

    hasil = validasi_entitas(df, "pelanggan")

    assert list(hasil) == ["valid", "karantina"]
    assert len(hasil["valid"]) == 2
    assert hasil["karantina"].empty
    for kolom in KOLOM_HASIL_VALIDASI:
        assert kolom in hasil["valid"].columns
        assert kolom in hasil["karantina"].columns
        assert hasil["valid"][kolom].eq("").all()


def test_validasi_entitas_tidak_mengubah_input() -> None:
    """Memastikan DataFrame masukan tidak dimodifikasi di tempat."""
    df = pd.DataFrame([{"id_tiket": "TKT-1", "status_tiket": "Open"}])
    asli = df.copy()

    validasi_entitas(df, "gangguan")

    pd.testing.assert_frame_equal(df, asli)


def test_validasi_entitas_menolak_entitas_tidak_dikenali() -> None:
    """Memastikan nama entitas di luar skema ditolak."""
    with pytest.raises(ValueError, match="Entitas tidak dikenali"):
        validasi_entitas(pd.DataFrame(), "tiket")


def test_val01_kolom_wajib_kosong() -> None:
    """Memastikan kolom wajib kosong masuk karantina dengan pesan yang tepat."""
    df = pd.DataFrame([
        {
            "id_pelanggan": "NX-1001",
            "nama_pelanggan": "Budi",
            "status_pelanggan": "Aktif",
            "wilayah": None,
            "layanan": "Broadband",
            "biaya_langganan": 350000.0,
        },
        {
            "id_pelanggan": "NX-1002",
            "nama_pelanggan": "Sari",
            "status_pelanggan": "Aktif",
            "wilayah": "Semarang",
            "layanan": "Broadband",
            "biaya_langganan": 350000.0,
        },
    ])

    hasil = validasi_entitas(df, "pelanggan")

    assert len(hasil["valid"]) == 1
    baris = hasil["karantina"].iloc[0]
    assert baris["kode_aturan"] == "VAL-01"
    assert baris["alasan_error"] == "Data wajib tidak lengkap (kolom wilayah kosong)"
    assert baris["saran_perbaikan"] == "Lengkapi kolom yang kosong pada file sumber"


def test_val01_beberapa_kolom_kosong_satu_pesan() -> None:
    """Memastikan dua kolom wajib kosong menghasilkan satu pesan VAL-01."""
    df = pd.DataFrame([{
        "id_pelanggan": None,
        "nama_pelanggan": "   ",
        "status_pelanggan": "Aktif",
        "wilayah": "Semarang",
        "layanan": "Broadband",
        "biaya_langganan": 350000.0,
    }])

    karantina = validasi_entitas(df, "pelanggan")["karantina"]

    assert karantina.iloc[0]["kode_aturan"] == "VAL-01"
    assert karantina.iloc[0]["alasan_error"] == (
        "Data wajib tidak lengkap (kolom id_pelanggan, nama_pelanggan kosong)"
    )


def test_val01_tidak_menangkap_nilai_gagal_parse() -> None:
    """Memastikan sel gagal dibaca tidak kena VAL-01, melainkan VAL-04."""
    df = pd.DataFrame([
        {
            "id_pelanggan": "NX-1001",
            "nama_pelanggan": "A",
            "status_pelanggan": "Aktif",
            "wilayah": "Semarang",
            "layanan": "Broadband",
            "biaya_langganan": float("nan"),
            "_gagal_parse_biaya_langganan": True,
        },
        {
            "id_pelanggan": "NX-1002",
            "nama_pelanggan": "B",
            "status_pelanggan": "Aktif",
            "wilayah": "Semarang",
            "layanan": "Broadband",
            "biaya_langganan": float("nan"),
            "_gagal_parse_biaya_langganan": False,
        },
    ])

    hasil = validasi_entitas(df, "pelanggan")

    assert hasil["valid"].empty
    karantina = hasil["karantina"].set_index("id_pelanggan")
    assert karantina.loc["NX-1001", "kode_aturan"] == "VAL-04"
    assert karantina.loc["NX-1002", "kode_aturan"] == "VAL-01"


def test_val01_closed_tanpa_waktu_selesai_saja() -> None:
    """Memastikan tiket Closed tanpa waktu_selesai kena VAL-01, Open tidak."""
    df = pd.DataFrame([
        {
            "id_tiket": "TKT-1",
            "id_pelanggan": "NX-1001",
            "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
            "waktu_selesai": None,
            "status_tiket": "Closed",
        },
        {
            "id_tiket": "TKT-2",
            "id_pelanggan": "NX-1001",
            "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
            "waktu_selesai": None,
            "status_tiket": "Open",
        },
        {
            "id_tiket": "TKT-3",
            "id_pelanggan": "NX-1001",
            "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
            "waktu_selesai": pd.NaT,
            "status_tiket": "Closed",
            "_gagal_parse_waktu_selesai": True,
        },
    ])

    hasil = validasi_entitas(df, "gangguan")

    assert [v for v in hasil["valid"]["id_tiket"]] == ["TKT-2"]
    karantina = hasil["karantina"].set_index("id_tiket")
    assert list(karantina.index) == ["TKT-1", "TKT-3"]
    assert karantina.loc["TKT-1", "kode_aturan"] == "VAL-01"
    assert karantina.loc["TKT-1", "alasan_error"] == (
        "Data wajib tidak lengkap (kolom waktu_selesai kosong)"
    )
    assert karantina.loc["TKT-3", "kode_aturan"] == "VAL-04"


def _baris_pelanggan(id_pelanggan: str | None, sumber: str) -> dict[str, object]:
    """Membuat baris Master lengkap untuk uji duplikasi."""
    return {
        "id_pelanggan": id_pelanggan,
        "nama_pelanggan": "Pelanggan Uji",
        "status_pelanggan": "Aktif",
        "wilayah": "Semarang",
        "layanan": "Broadband",
        "biaya_langganan": 350000.0,
        "sumber_file": sumber,
    }


def test_val02_master_duplikat_lintas_file_dua_baris() -> None:
    """Memastikan kedua baris duplikat Master dari file berbeda dikarantina."""
    df = pd.DataFrame([
        _baris_pelanggan("NX-1010", "pelanggan_area.xlsx"),
        _baris_pelanggan("NX-1001", "pelanggan_area.xlsx"),
        _baris_pelanggan("NX-1010", "pelanggan_tambahan.xlsx"),
    ])

    hasil = validasi_entitas(df, "pelanggan")

    assert list(hasil["valid"]["id_pelanggan"]) == ["NX-1001"]
    assert list(hasil["karantina"]["id_pelanggan"]) == ["NX-1010", "NX-1010"]
    assert hasil["karantina"]["kode_aturan"].eq("VAL-02").all()
    assert hasil["karantina"].iloc[0]["alasan_error"] == (
        "ID/kunci tercatat ganda (termasuk lintas file)"
    )
    assert hasil["karantina"].iloc[0]["saran_perbaikan"] == (
        "Bandingkan baris kembar, lalu hapus yang salah di file asal"
    )


def test_val02_billing_periode_berbeda_bukan_duplikat() -> None:
    """Memastikan pasangan id+periode menjadi kunci, bukan id saja."""
    df = pd.DataFrame([
        {"id_pelanggan": "NX-1001", "periode_tagihan": "2026-09", "nominal_tagihan": 350000.0},
        {"id_pelanggan": "NX-1001", "periode_tagihan": "2026-10", "nominal_tagihan": 350000.0},
        {"id_pelanggan": "NX-1001", "periode_tagihan": "2026-10", "nominal_tagihan": 350000.0},
    ])

    hasil = validasi_entitas(df, "billing")

    assert list(hasil["valid"]["periode_tagihan"]) == ["2026-09"]
    assert list(hasil["karantina"]["periode_tagihan"]) == ["2026-10", "2026-10"]


def test_val02_log_id_tiket_duplikat_lintas_file() -> None:
    """Memastikan duplikat id_tiket dari dua file mengarantina kedua baris."""
    dasar = {
        "id_pelanggan": "NX-1001",
        "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
        "waktu_selesai": pd.Timestamp("2026-11-02 10:00"),
        "status_tiket": "Closed",
    }
    df = pd.DataFrame([
        {**dasar, "id_tiket": "TKT-1", "sumber_file": "noc_a.csv"},
        {**dasar, "id_tiket": "TKT-2", "sumber_file": "noc_a.csv"},
        {**dasar, "id_tiket": "TKT-1", "sumber_file": "noc_b.csv"},
    ])

    hasil = validasi_entitas(df, "gangguan")

    assert list(hasil["valid"]["id_tiket"]) == ["TKT-2"]
    assert list(hasil["karantina"]["id_tiket"]) == ["TKT-1", "TKT-1"]


def test_val02_kunci_kosong_tidak_dicek_duplikat() -> None:
    """Memastikan baris dengan kunci kosong hanya kena VAL-01, bukan VAL-02."""
    df = pd.DataFrame([
        _baris_pelanggan(None, "a.xlsx"),
        _baris_pelanggan(None, "b.xlsx"),
    ])

    karantina = validasi_entitas(df, "pelanggan")["karantina"]

    assert len(karantina) == 2
    assert karantina["kode_aturan"].eq("VAL-01").all()


def test_val02_kunci_gagal_parse_tidak_dicek_duplikat() -> None:
    """Memastikan periode gagal dibaca kena VAL-04, bukan dijadikan kunci duplikat VAL-02."""
    df = pd.DataFrame([
        {
            "id_pelanggan": "NX-1001",
            "periode_tagihan": None,
            "nominal_tagihan": 350000.0,
            "_gagal_parse_periode_tagihan": True,
        },
        {
            "id_pelanggan": "NX-1001",
            "periode_tagihan": None,
            "nominal_tagihan": 350000.0,
            "_gagal_parse_periode_tagihan": True,
        },
    ])

    hasil = validasi_entitas(df, "billing")

    assert hasil["valid"].empty
    assert len(hasil["karantina"]) == 2
    assert hasil["karantina"]["kode_aturan"].eq("VAL-04").all()


def _baris_gangguan(
    id_tiket: str,
    status: str = "Closed",
    lapor: pd.Timestamp | None = None,
    selesai: pd.Timestamp | None = None,
    id_pelanggan: str | None = "NX-1001",
    **tambahan: object,
) -> dict[str, object]:
    """Membuat baris Log lengkap untuk uji logika waktu."""
    return {
        "id_tiket": id_tiket,
        "id_pelanggan": id_pelanggan,
        "waktu_lapor": lapor if lapor is not None else pd.Timestamp("2026-11-02 08:00"),
        "waktu_selesai": selesai,
        "status_tiket": status,
        **tambahan,
    }


def test_val03_waktu_selesai_lebih_awal() -> None:
    """Memastikan tiket Closed dengan waktu terbalik masuk karantina VAL-03."""
    df = pd.DataFrame([
        _baris_gangguan(
            "TKT-1",
            lapor=pd.Timestamp("2026-11-02 12:00"),
            selesai=pd.Timestamp("2026-11-02 09:00"),
        ),
        _baris_gangguan(
            "TKT-2",
            lapor=pd.Timestamp("2026-11-02 12:00"),
            selesai=pd.Timestamp("2026-11-02 15:00"),
        ),
    ])

    hasil = validasi_entitas(df, "gangguan")

    assert list(hasil["valid"]["id_tiket"]) == ["TKT-2"]
    assert list(hasil["karantina"]["id_tiket"]) == ["TKT-1"]
    assert hasil["karantina"].iloc[0]["kode_aturan"] == "VAL-03"
    assert hasil["karantina"].iloc[0]["alasan_error"] == (
        "Waktu selesai lebih awal dari waktu lapor"
    )
    assert hasil["karantina"].iloc[0]["saran_perbaikan"] == (
        "Periksa kembali jam penyelesaian tiket di sistem NOC"
    )


def test_val03_tiket_melintasi_tengah_malam_valid() -> None:
    """Memastikan tiket 22:00→02:00 hari berikutnya tidak dianggap terbalik."""
    df = pd.DataFrame([
        _baris_gangguan(
            "TKT-3",
            lapor=pd.Timestamp("2026-11-02 22:00"),
            selesai=pd.Timestamp("2026-11-03 02:00"),
        )
    ])

    hasil = validasi_entitas(df, "gangguan")

    assert len(hasil["valid"]) == 1
    assert hasil["karantina"].empty


def test_val03_status_non_closed_tidak_diperiksa() -> None:
    """Memastikan tiket Open/In Progress dengan waktu terbalik tidak kena VAL-03."""
    lapor = pd.Timestamp("2026-11-02 12:00")
    selesai = pd.Timestamp("2026-11-02 09:00")
    df = pd.DataFrame([
        _baris_gangguan("TKT-4", status="Open", lapor=lapor, selesai=selesai),
        _baris_gangguan("TKT-5", status="In Progress", lapor=lapor, selesai=selesai),
        _baris_gangguan("TKT-6", status="Tertunda", lapor=lapor, selesai=selesai),
    ])

    hasil = validasi_entitas(df, "gangguan")

    assert [v for v in hasil["valid"]["id_tiket"]] == ["TKT-4", "TKT-5"]
    karantina = hasil["karantina"]
    assert list(karantina["id_tiket"]) == ["TKT-6"]
    assert karantina.iloc[0]["kode_aturan"] == "VAL-04"


def test_val03_waktu_gagal_parse_tidak_diperiksa() -> None:
    """Memastikan waktu gagal dibaca kena VAL-04, bukan VAL-03."""
    df = pd.DataFrame([
        _baris_gangguan(
            "TKT-7",
            lapor=pd.Timestamp("2026-11-02 12:00"),
            selesai=pd.NaT,
            _gagal_parse_waktu_selesai=True,
        ),
        _baris_gangguan(
            "TKT-8",
            lapor=pd.NaT,
            selesai=pd.Timestamp("2026-11-02 09:00"),
            _gagal_parse_waktu_lapor=True,
        ),
    ])

    hasil = validasi_entitas(df, "gangguan")

    assert hasil["valid"].empty
    assert len(hasil["karantina"]) == 2
    assert hasil["karantina"]["kode_aturan"].eq("VAL-04").all()


def test_multi_error_val01_val03_berurutan() -> None:
    """Memastikan dua pelanggaran digabung dengan '; ' menurut urutan VAL-01 lalu VAL-03."""
    df = pd.DataFrame([
        _baris_gangguan(
            "TKT-9",
            id_pelanggan=None,
            lapor=pd.Timestamp("2026-11-02 12:00"),
            selesai=pd.Timestamp("2026-11-02 09:00"),
        )
    ])

    karantina = validasi_entitas(df, "gangguan")["karantina"]

    assert karantina.iloc[0]["kode_aturan"] == "VAL-01; VAL-03"
    assert karantina.iloc[0]["alasan_error"] == (
        "Data wajib tidak lengkap (kolom id_pelanggan kosong); "
        "Waktu selesai lebih awal dari waktu lapor"
    )
    assert karantina.iloc[0]["saran_perbaikan"] == (
        "Lengkapi kolom yang kosong pada file sumber; "
        "Periksa kembali jam penyelesaian tiket di sistem NOC"
    )


def test_val04_gabungan_format_nominal_dan_nilai() -> None:
    """Memastikan VAL-04 merangkai tiga pesan dan urut setelah VAL-01."""
    baris = {**_baris_pelanggan("NX-1070", "pelanggan_area.xlsx")}
    baris.update({
        "wilayah": None,
        "biaya_langganan": 0.0,
        "tanggal_aktivasi": pd.NaT,
        "_gagal_parse_tanggal_aktivasi": True,
        "layanan": "VIP",
    })

    karantina = validasi_entitas(pd.DataFrame([baris]), "pelanggan")["karantina"]

    assert karantina.iloc[0]["kode_aturan"] == "VAL-01; VAL-04"
    assert karantina.iloc[0]["alasan_error"] == (
        "Data wajib tidak lengkap (kolom wilayah kosong); "
        "Format tanggal salah; nominal tidak wajar; "
        'nilai "VIP" tidak dikenali di kolom layanan'
    )
    assert karantina.iloc[0]["saran_perbaikan"] == (
        "Lengkapi kolom yang kosong pada file sumber; "
        "Ubah tanggal ke DD/MM/YYYY, cek nominal, atau samakan nilai dengan pilihan baku"
    )


def test_val04_nominal_teks_dan_nol() -> None:
    """Memastikan angka gagal-konversi dan nol kena VAL-04, sel kosong tidak."""
    df = pd.DataFrame([
        {
            "id_pelanggan": "NX-1170",
            "periode_tagihan": "2026-09",
            "nominal_tagihan": 0.0,
        },
        {
            "id_pelanggan": "NX-1171",
            "periode_tagihan": "2026-09",
            "nominal_tagihan": -350000.0,
        },
        {
            "id_pelanggan": "NX-1174",
            "periode_tagihan": "2026-09",
            "nominal_tagihan": float("nan"),
            "_gagal_parse_nominal_tagihan": True,
        },
        {
            "id_pelanggan": "NX-1160",
            "periode_tagihan": "2026-09",
            "nominal_tagihan": float("nan"),
            "_gagal_parse_nominal_tagihan": False,
        },
    ])

    hasil = validasi_entitas(df, "billing")

    assert hasil["valid"].empty
    karantina = hasil["karantina"].set_index("id_pelanggan")
    assert list(karantina.index) == ["NX-1170", "NX-1171", "NX-1174", "NX-1160"]
    assert karantina.loc[["NX-1170", "NX-1171", "NX-1174"], "kode_aturan"].eq("VAL-04").all()
    assert karantina.loc[["NX-1170", "NX-1171", "NX-1174"], "alasan_error"].eq(
        "nominal tidak wajar"
    ).all()
    assert karantina.loc["NX-1160", "kode_aturan"] == "VAL-01"


def test_val04_periode_gagal_parse() -> None:
    """Memastikan periode terisi yang gagal dibaca kena VAL-04, bukan VAL-01."""
    df = pd.DataFrame([
        {
            "id_pelanggan": "NX-1172",
            "periode_tagihan": None,
            "nominal_tagihan": 350000.0,
            "_gagal_parse_periode_tagihan": True,
        }
    ])

    karantina = validasi_entitas(df, "billing")["karantina"]

    assert karantina.iloc[0]["kode_aturan"] == "VAL-04"
    assert karantina.iloc[0]["alasan_error"] == "Format tanggal salah"


def test_val04_status_tiket_di_luar_kamus() -> None:
    """Memastikan status tiket tak dikenali disebut nilai aslinya di pesan VAL-04."""
    df = pd.DataFrame([
        _baris_gangguan(
            "TKT-10",
            status="Tertunda",
            lapor=pd.NaT,
            selesai=None,
            _gagal_parse_waktu_lapor=True,
        ),
        _baris_gangguan(
            "TKT-11",
            status="Open",
            selesai=pd.Timestamp("2026-11-02 09:00"),
        ),
    ])

    hasil = validasi_entitas(df, "gangguan")

    assert list(hasil["valid"]["id_tiket"]) == ["TKT-11"]
    karantina = hasil["karantina"]
    assert karantina.iloc[0]["kode_aturan"] == "VAL-04"
    assert karantina.iloc[0]["alasan_error"] == (
        'Format tanggal salah; nilai "Tertunda" tidak dikenali di kolom status_tiket'
    )


def _baris_billing(id_pelanggan: str, periode: str, nominal: float = 350000.0) -> dict[str, object]:
    """Membuat baris Billing bersih untuk uji rekonsiliasi VAL-05."""
    return {
        "id_pelanggan": id_pelanggan,
        "periode_tagihan": periode,
        "nominal_tagihan": nominal,
    }


def test_val05_default_periode_terbaru() -> None:
    """Memastikan periode target default adalah periode terbaru di data Billing."""
    master = pd.DataFrame([
        _baris_pelanggan("NX-1001", "a.xlsx"),
        _baris_pelanggan("NX-1002", "a.xlsx"),
        {**_baris_pelanggan("NX-1003", "a.xlsx"), "status_pelanggan": "Nonaktif"},
    ])
    billing = pd.DataFrame([
        _baris_billing("NX-1001", "2026-09"),
        _baris_billing("NX-1002", "2026-10"),
    ])

    hasil = validasi_entitas(master, "pelanggan", df_billing=billing)

    assert list(hasil["valid"]["id_pelanggan"]) == ["NX-1002", "NX-1003"]
    karantina = hasil["karantina"]
    assert list(karantina["id_pelanggan"]) == ["NX-1001"]
    assert karantina.iloc[0]["kode_aturan"] == "VAL-05"
    assert karantina.iloc[0]["alasan_error"] == (
        "Pelanggan aktif belum masuk daftar tagihan periode 2026-10"
    )
    assert karantina.iloc[0]["saran_perbaikan"] == (
        "Koordinasikan dengan tim Billing untuk penerbitan invoice"
    )


def test_val05_periode_target_dapat_dipilih() -> None:
    """Memastikan parameter periode_target menggantikan periode terbaru default."""
    master = pd.DataFrame([
        _baris_pelanggan("NX-1001", "a.xlsx"),
        _baris_pelanggan("NX-1002", "a.xlsx"),
    ])
    billing = pd.DataFrame([
        _baris_billing("NX-1001", "2026-09"),
        _baris_billing("NX-1002", "2026-10"),
    ])

    hasil = validasi_entitas(
        master, "pelanggan", df_billing=billing, periode_target="2026-09"
    )

    assert list(hasil["valid"]["id_pelanggan"]) == ["NX-1001"]
    assert list(hasil["karantina"]["id_pelanggan"]) == ["NX-1002"]
    assert hasil["karantina"].iloc[0]["alasan_error"].endswith("periode 2026-09")


def test_val05_kualitas_baris_billing_tidak_mempengaruhi() -> None:
    """Memastikan tagihan bermasalah tetap dihitung sebagai sudah ditagih."""
    master = pd.DataFrame([_baris_pelanggan("NX-1001", "a.xlsx")])
    billing = pd.DataFrame([
        {**_baris_billing("NX-1001", "2026-10", 0.0), "kode_aturan": "VAL-04"},
        {**_baris_billing("NX-1001", "2026-10", 0.0), "kode_aturan": "VAL-02"},
    ])

    hasil = validasi_entitas(master, "pelanggan", df_billing=billing)

    assert len(hasil["valid"]) == 1
    assert hasil["karantina"].empty


def test_val05_dilewati_bila_billing_kosong() -> None:
    """Memastikan tidak ada VAL-05 bila Billing tidak ada atau tidak punya periode terbaca."""
    master = pd.DataFrame([_baris_pelanggan("NX-1001", "a.xlsx")])
    billing_tak_terbaca = pd.DataFrame([
        {
            "id_pelanggan": "NX-1001",
            "periode_tagihan": None,
            "nominal_tagihan": 350000.0,
            "_gagal_parse_periode_tagihan": True,
        }
    ])

    tanpa_billing = validasi_entitas(master, "pelanggan", df_billing=None)
    tanpa_periode = validasi_entitas(master, "pelanggan", df_billing=billing_tak_terbaca)

    assert len(tanpa_billing["valid"]) == 1
    assert len(tanpa_periode["valid"]) == 1
    assert tanpa_billing["karantina"].empty
    assert tanpa_periode["karantina"].empty


def test_val05_master_kosong_tidak_error() -> None:
    """Memastikan VAL-05 dilewati bila tidak ada data Master."""
    master = pd.DataFrame(columns=list(_baris_pelanggan("NX-1001", "a.xlsx")))
    billing = pd.DataFrame([_baris_billing("NX-1001", "2026-10")])

    hasil = validasi_entitas(master, "pelanggan", df_billing=billing)

    assert hasil["valid"].empty
    assert hasil["karantina"].empty


def test_val05_pencocokan_id_setelah_dibersihkan() -> None:
    """Memastikan spasi dan huruf kecil pada ID tidak menghalangi pencocokan."""
    master = pd.DataFrame([_baris_pelanggan(" nx-1001 ", "a.xlsx")])
    billing = pd.DataFrame([_baris_billing("NX-1001", "2026-10")])

    hasil = validasi_entitas(master, "pelanggan", df_billing=billing)

    assert len(hasil["valid"]) == 1
    assert hasil["karantina"].empty


def test_multi_error_val01_val05_berurutan() -> None:
    """Memastikan VAL-05 digabung setelah VAL-01 bila keduanya terjadi."""
    baris = {**_baris_pelanggan("NX-1001", "a.xlsx"), "wilayah": None}
    master = pd.DataFrame([baris])
    billing = pd.DataFrame([_baris_billing("NX-1002", "2026-10")])

    karantina = validasi_entitas(master, "pelanggan", df_billing=billing)["karantina"]

    assert karantina.iloc[0]["kode_aturan"] == "VAL-01; VAL-05"
    assert karantina.iloc[0]["alasan_error"] == (
        "Data wajib tidak lengkap (kolom wilayah kosong); "
        "Pelanggan aktif belum masuk daftar tagihan periode 2026-10"
    )


def test_multi_error_master_urutan_val01_val02_val04_val05() -> None:
    """Memastikan empat aturan Master digabung berurutan dengan pemisah '; '."""
    baris_pertama = {
        **_baris_pelanggan("NX-1001", "pelanggan_area.xlsx"),
        "wilayah": None,
        "layanan": "VIP",
    }
    baris_kedua = _baris_pelanggan("NX-1001", "pelanggan_tambahan.xlsx")
    master = pd.DataFrame([baris_pertama, baris_kedua])
    billing = pd.DataFrame([_baris_billing("NX-1002", "2026-10")])

    karantina = validasi_entitas(master, "pelanggan", df_billing=billing)["karantina"]
    baris = karantina.iloc[0]

    assert baris["kode_aturan"] == "VAL-01; VAL-02; VAL-04; VAL-05"
    assert baris["alasan_error"] == (
        "Data wajib tidak lengkap (kolom wilayah kosong); "
        "ID/kunci tercatat ganda (termasuk lintas file); "
        'nilai "VIP" tidak dikenali di kolom layanan; '
        "Pelanggan aktif belum masuk daftar tagihan periode 2026-10"
    )
    assert baris["saran_perbaikan"] == (
        "Lengkapi kolom yang kosong pada file sumber; "
        "Bandingkan baris kembar, lalu hapus yang salah di file asal; "
        "Ubah tanggal ke DD/MM/YYYY, cek nominal, atau samakan nilai dengan pilihan baku; "
        "Koordinasikan dengan tim Billing untuk penerbitan invoice"
    )
    kode = baris["kode_aturan"].split("; ")
    assert len(kode) == len(set(kode))
    assert len(kode) == len(baris["alasan_error"].split("; "))
    assert len(kode) == len(baris["saran_perbaikan"].split("; "))


def test_multi_error_log_urutan_val01_val02_val03() -> None:
    """Memastikan tiga aturan Log digabung berurutan dengan pemisah '; '."""
    lapor = pd.Timestamp("2026-11-02 12:00")
    terbalik = pd.Timestamp("2026-11-02 09:00")
    normal = pd.Timestamp("2026-11-02 15:00")
    log = pd.DataFrame([
        _baris_gangguan(
            "TKT-20",
            id_pelanggan=None,
            lapor=lapor,
            selesai=terbalik,
            sumber_file="noc_a.csv",
        ),
        _baris_gangguan(
            "TKT-20",
            lapor=lapor,
            selesai=normal,
            sumber_file="noc_b.csv",
        ),
    ])

    karantina = validasi_entitas(log, "gangguan")["karantina"]
    baris_pertama = karantina["id_tiket"].eq("TKT-20") & karantina["sumber_file"].eq("noc_a.csv")
    baris = karantina.loc[baris_pertama].iloc[0]

    assert baris["kode_aturan"] == "VAL-01; VAL-02; VAL-03"
    assert baris["alasan_error"] == (
        "Data wajib tidak lengkap (kolom id_pelanggan kosong); "
        "ID/kunci tercatat ganda (termasuk lintas file); "
        "Waktu selesai lebih awal dari waktu lapor"
    )
    assert baris["saran_perbaikan"] == (
        "Lengkapi kolom yang kosong pada file sumber; "
        "Bandingkan baris kembar, lalu hapus yang salah di file asal; "
        "Periksa kembali jam penyelesaian tiket di sistem NOC"
    )


def test_validasi_sample_data_sama_dengan_expected() -> None:
    """Memastikan hasil validator pada 4 file sampel persis sama dengan PRD 9.3."""
    expected = json.loads((SAMPLE_DIR / "_expected.json").read_text(encoding="utf-8"))
    hasil_ingest = ingest_files([SAMPLE_DIR / nama for nama in URUTAN_FILE])
    bersih = {
        entitas: clean_dataframe(df)
        for entitas, df in hasil_ingest["datasets"].items()
    }
    hasil_validasi = {
        entitas: validasi_entitas(
            bersih[entitas],
            entitas,
            df_billing=bersih["billing"],
            periode_target=expected["periode_target"],
        )
        for entitas in URUTAN_ENTITAS
    }

    per_entitas: dict[str, dict[str, int]] = {}
    per_aturan: dict[str, int] = {kode: 0 for kode in KODE_ATURAN_URUTAN}
    daftar_karantina: list[dict[str, object]] = []
    for entitas in URUTAN_ENTITAS:
        karantina = hasil_validasi[entitas]["karantina"]
        per_entitas[entitas] = {
            "masuk": len(bersih[entitas]),
            "valid": len(hasil_validasi[entitas]["valid"]),
            "karantina": len(karantina),
        }
        for _, baris in karantina.iterrows():
            daftar_karantina.append({
                "entitas": entitas,
                "kode_aturan": baris["kode_aturan"],
                "nomor_baris_asal": int(baris["nomor_baris_asal"]),
                "sumber_file": baris["sumber_file"],
            })
            for kode in baris["kode_aturan"].split("; "):
                per_aturan[kode] += 1

    ringkasan = {
        "total_baris": sum(item["masuk"] for item in per_entitas.values()),
        "valid": sum(item["valid"] for item in per_entitas.values()),
        "karantina": len(daftar_karantina),
        "per_entitas": per_entitas,
        "per_aturan": per_aturan,
    }

    assert ringkasan == expected["ringkasan"]
    assert per_entitas["pelanggan"] == {"masuk": 320, "valid": 294, "karantina": 26}
    assert per_entitas["gangguan"] == {"masuk": 600, "valid": 574, "karantina": 26}
    assert per_entitas["billing"] == {"masuk": 584, "valid": 573, "karantina": 11}
    assert per_aturan == {
        "VAL-01": 18,
        "VAL-02": 16,
        "VAL-03": 8,
        "VAL-04": 12,
        "VAL-05": 12,
    }
    assert daftar_karantina == expected["daftar_karantina"]
