"""Pengujian modul backend.core.analyzer."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from backend.core.analyzer import (
    _beri_wilayah_layanan,
    _potensi_selisih_tagihan,
    _tabel_lookup_master,
    _tren_harian,
    hitung_kpi,
)
from backend.core.cleaner import clean_dataframe
from backend.core.ingester import ingest_files
from backend.core.validator import validasi_entitas

FIXTURE_KPI_MINI = Path(__file__).parent / "fixtures" / "kpi_mini.csv"
SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_data"
URUTAN_FILE: tuple[str, ...] = (
    "pelanggan_area.xlsx",
    "pelanggan_tambahan.xlsx",
    "log_gangguan_noc.csv",
    "rekap_billing.xlsx",
)
URUTAN_ENTITAS: tuple[str, ...] = ("pelanggan", "gangguan", "billing")


def _master_mini() -> pd.DataFrame:
    """Membuat Master enam pelanggan fixture dengan wilayah dan layanan lengkap."""
    return pd.DataFrame([
        {
            "id_pelanggan": f"NX-{2000 + nomor}",
            "nama_pelanggan": f"Pelanggan {nomor}",
            "status_pelanggan": "Aktif",
            "wilayah": "Semarang",
            "layanan": "Broadband",
            "biaya_langganan": 350000.0,
            "kode_aturan": "",
        }
        for nomor in range(1, 7)
    ])


def test_kpi_mini_fixture() -> None:
    """Memastikan fixture Lampiran A menghasilkan MTTR 4,0 jam dan SLA 60%."""
    mentah = pd.read_csv(FIXTURE_KPI_MINI, dtype=object)
    bersih = clean_dataframe(mentah)
    gangguan_valid = validasi_entitas(bersih, "gangguan")["valid"]

    assert len(gangguan_valid) == 6

    hasil = hitung_kpi(gangguan_valid, df_master=_master_mini())

    assert hasil == {
        "N_total": 6,
        "N_closed": 5,
        "N_open": 1,
        "persen_selesai": 83.33,
        "mttr_jam": 4.0,
        "sla_persen": 60.0,
        "status_sla": "Memenuhi SLA",
        "distribusi_penyebab": {
            "FO Cut": 33.33,
            "Konfigurasi Router/IP": 16.67,
            "Lainnya": 16.67,
            "Perangkat ONT": 33.33,
        },
        "per_wilayah": {
            "Semarang": {
                "N_total": 6,
                "N_closed": 5,
                "N_open": 1,
                "mttr_jam": 4.0,
                "sla_persen": 60.0,
            }
        },
        "per_layanan": {
            "Broadband": {
                "N_total": 6,
                "N_closed": 5,
                "N_open": 1,
                "mttr_jam": 4.0,
                "sla_persen": 60.0,
            }
        },
        "tren_harian": {"2026-11-02": 6},
        "potensi_selisih_tagihan": {
            "jumlah_pelanggan": 0,
            "estimasi_rupiah": 0.0,
            "tanpa_estimasi": 0,
        },
    }


def test_kpi_tanpa_tiket_closed() -> None:
    """Memastikan N_closed = 0 menghasilkan MTTR, SLA, dan status null."""
    df = pd.DataFrame([
        {
            "id_tiket": "T1",
            "status_tiket": "Open",
            "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
            "waktu_selesai": None,
            "kategori_penyebab": "FO Cut",
        },
        {
            "id_tiket": "T2",
            "status_tiket": "In Progress",
            "waktu_lapor": pd.Timestamp("2026-11-02 09:00"),
            "waktu_selesai": pd.Timestamp("2026-11-02 10:00"),
            "kategori_penyebab": "Lainnya",
        },
    ])

    hasil = hitung_kpi(df)

    assert hasil == {
        "N_total": 2,
        "N_closed": 0,
        "N_open": 2,
        "persen_selesai": 0.0,
        "mttr_jam": None,
        "sla_persen": None,
        "status_sla": None,
        "distribusi_penyebab": {"FO Cut": 50.0, "Lainnya": 50.0},
        "per_wilayah": {
            "Tidak Diketahui": {
                "N_total": 2,
                "N_closed": 0,
                "N_open": 2,
                "mttr_jam": None,
                "sla_persen": None,
            }
        },
        "per_layanan": {
            "Tidak Diketahui": {
                "N_total": 2,
                "N_closed": 0,
                "N_open": 2,
                "mttr_jam": None,
                "sla_persen": None,
            }
        },
        "tren_harian": {"2026-11-02": 2},
        "potensi_selisih_tagihan": {
            "jumlah_pelanggan": 0,
            "estimasi_rupiah": 0.0,
            "tanpa_estimasi": 0,
        },
    }


def test_kpi_dataframe_kosong() -> None:
    """Memastikan KPI pada DataFrame kosong aman dan tidak dibagi nol."""
    hasil = hitung_kpi(pd.DataFrame())

    assert hasil == {
        "N_total": 0,
        "N_closed": 0,
        "N_open": 0,
        "persen_selesai": 0.0,
        "mttr_jam": None,
        "sla_persen": None,
        "status_sla": None,
        "distribusi_penyebab": {},
        "per_wilayah": {},
        "per_layanan": {},
        "tren_harian": {},
        "potensi_selisih_tagihan": {
            "jumlah_pelanggan": 0,
            "estimasi_rupiah": 0.0,
            "tanpa_estimasi": 0,
        },
    }


def _master_untuk_lookup() -> pd.DataFrame:
    """Membuat Master dengan baris karantina, data kurang, dan ID duplikat."""
    return pd.DataFrame([
        {
            "id_pelanggan": "NX-1",
            "wilayah": "Semarang",
            "layanan": "Broadband",
            "kode_aturan": "VAL-05",
        },
        {
            "id_pelanggan": " nx-2 ",
            "wilayah": "Demak",
            "layanan": "Dedicated Corporate",
            "kode_aturan": "",
        },
        {
            "id_pelanggan": "NX-3",
            "wilayah": None,
            "layanan": "Broadband",
            "kode_aturan": "VAL-01",
        },
        {
            "id_pelanggan": "NX-4",
            "wilayah": "Kudus",
            "layanan": None,
            "kode_aturan": "VAL-01",
        },
        {
            "id_pelanggan": "NX-5",
            "wilayah": "Salatiga",
            "layanan": "Broadband",
            "kode_aturan": "VAL-02",
        },
        {
            "id_pelanggan": "NX-5",
            "wilayah": "Salatiga",
            "layanan": "Broadband",
            "kode_aturan": "VAL-02",
        },
    ])


def test_lookup_master_menyertakan_karantina_dan_membuang_duplikat() -> None:
    """Memastikan lookup memakai baris karantina yang lengkap dan menolak ID ambigu."""
    lookup = _tabel_lookup_master(_master_untuk_lookup())

    assert set(lookup.index) == {"NX-1", "NX-2"}
    assert lookup.loc["NX-1", "wilayah"] == "Semarang"
    assert lookup.loc["NX-1", "layanan"] == "Broadband"
    assert lookup.loc["NX-2", "wilayah"] == "Demak"
    assert lookup.loc["NX-2", "layanan"] == "Dedicated Corporate"


def test_pemetaan_wilayah_layanan_tiket() -> None:
    """Memastikan tiket tak ditemukan atau ber-ID duplikat masuk 'Tidak Diketahui'."""
    lookup = _tabel_lookup_master(_master_untuk_lookup())
    tiket = pd.DataFrame([{"id_pelanggan": nilai} for nilai in (
        "NX-1", " nx-2 ", "NX-9", None, "NX-5"
    )])

    hasil = _beri_wilayah_layanan(tiket, lookup)

    assert list(hasil["_wilayah_tiket"]) == [
        "Semarang",
        "Demak",
        "Tidak Diketahui",
        "Tidak Diketahui",
        "Tidak Diketahui",
    ]
    assert list(hasil["_layanan_tiket"]) == [
        "Broadband",
        "Dedicated Corporate",
        "Tidak Diketahui",
        "Tidak Diketahui",
        "Tidak Diketahui",
    ]


def test_lookup_master_kosong() -> None:
    """Memastikan tanpa Master seluruh tiket masuk 'Tidak Diketahui'."""
    lookup = _tabel_lookup_master(None)
    tiket = pd.DataFrame([{"id_pelanggan": "NX-1"}])

    hasil = _beri_wilayah_layanan(tiket, lookup)

    assert lookup.empty
    assert hasil.loc[0, "_wilayah_tiket"] == "Tidak Diketahui"
    assert hasil.loc[0, "_layanan_tiket"] == "Tidak Diketahui"


def _data_agregasi() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Membuat tiga tiket dengan durasi 1, 1, dan 7 jam dalam satu wilayah."""
    master = pd.DataFrame([
        {"id_pelanggan": "NX-1", "wilayah": "Semarang", "layanan": "Broadband"},
        {"id_pelanggan": "NX-2", "wilayah": "Semarang", "layanan": "Broadband"},
        {
            "id_pelanggan": "NX-3",
            "wilayah": "Semarang",
            "layanan": "Dedicated Corporate",
        },
    ])
    tiket = pd.DataFrame([
        {
            "id_tiket": "T1",
            "id_pelanggan": "NX-1",
            "status_tiket": "Closed",
            "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
            "waktu_selesai": pd.Timestamp("2026-11-02 09:00"),
            "kategori_penyebab": "FO Cut",
        },
        {
            "id_tiket": "T2",
            "id_pelanggan": "NX-2",
            "status_tiket": "Closed",
            "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
            "waktu_selesai": pd.Timestamp("2026-11-02 09:00"),
            "kategori_penyebab": "FO Cut",
        },
        {
            "id_tiket": "T3",
            "id_pelanggan": "NX-3",
            "status_tiket": "Closed",
            "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
            "waktu_selesai": pd.Timestamp("2026-11-02 15:00"),
            "kategori_penyebab": "Lainnya",
        },
    ])
    return master, tiket


def test_agregasi_mttr_gabungan_bukan_rata_rata_mttr() -> None:
    """Memastikan MTTR wilayah memakai total durasi / total tiket, bukan rata-rata sub-grup."""
    master, tiket = _data_agregasi()

    hasil = hitung_kpi(tiket, df_master=master)

    assert hasil["per_layanan"]["Broadband"]["mttr_jam"] == 1.0
    assert hasil["per_layanan"]["Dedicated Corporate"]["mttr_jam"] == 7.0
    assert hasil["per_wilayah"]["Semarang"]["mttr_jam"] == 3.0
    assert hasil["per_wilayah"]["Semarang"]["sla_persen"] == 66.67
    assert hasil["per_wilayah"]["Semarang"]["N_total"] == 3
    assert hasil["mttr_jam"] == 3.0


def test_filter_wilayah_dan_layanan() -> None:
    """Memastikan filter diterapkan sebelum KPI utama dan agregasi dihitung."""
    master, tiket = _data_agregasi()

    hasil = hitung_kpi(tiket, df_master=master, layanan="Dedicated Corporate")

    assert hasil["N_total"] == 1
    assert hasil["mttr_jam"] == 7.0
    assert list(hasil["per_layanan"]) == ["Dedicated Corporate"]
    assert hasil["per_wilayah"]["Semarang"]["N_total"] == 1

    kosong = hitung_kpi(tiket, df_master=master, wilayah="Tidak Diketahui")

    assert kosong["N_total"] == 0
    assert kosong["per_wilayah"] == {}
    assert kosong["per_layanan"] == {}


def test_tren_harian_memakai_tanggal_lapor() -> None:
    """Memastikan tren memakai waktu_lapor, diurutkan, dan mengabaikan tanggal tak terbaca."""
    df = pd.DataFrame([
        {"waktu_lapor": pd.Timestamp("2026-11-03 23:00")},
        {"waktu_lapor": pd.Timestamp("2026-11-02 08:00")},
        {"waktu_lapor": pd.Timestamp("2026-11-02 12:00")},
        {"waktu_lapor": pd.NaT},
    ])

    hasil = _tren_harian(df)

    assert hasil == {"2026-11-02": 2, "2026-11-03": 1}
    assert list(hasil) == ["2026-11-02", "2026-11-03"]


def test_potensi_selisih_tagihan_campuran() -> None:
    """Memastikan baris VAL-05 multi-error dihitung dan biaya buruk masuk tanpa_estimasi."""
    master = pd.DataFrame([
        {"kode_aturan": "VAL-05", "biaya_langganan": 350000.0},
        {"kode_aturan": "VAL-01; VAL-05", "biaya_langganan": 2500000.0},
        {
            "kode_aturan": "VAL-05",
            "biaya_langganan": None,
            "_gagal_parse_biaya_langganan": False,
        },
        {
            "kode_aturan": "VAL-05",
            "biaya_langganan": float("nan"),
            "_gagal_parse_biaya_langganan": True,
        },
        {"kode_aturan": "VAL-05", "biaya_langganan": 0.0},
        {"kode_aturan": "VAL-01", "biaya_langganan": 999999.0},
    ])

    hasil = _potensi_selisih_tagihan(master)

    assert hasil == {
        "jumlah_pelanggan": 5,
        "estimasi_rupiah": 2850000.0,
        "tanpa_estimasi": 3,
    }


def test_potensi_selisih_tagihan_sesuai_sampel() -> None:
    """Memastikan delapan biaya 350 ribu dan empat biaya 2,5 juta menjadi 12,8 juta."""
    master = pd.DataFrame(
        [{"kode_aturan": "VAL-05", "biaya_langganan": 350000.0} for _ in range(8)]
        + [{"kode_aturan": "VAL-05", "biaya_langganan": 2500000.0} for _ in range(4)]
    )

    hasil = _potensi_selisih_tagihan(master)

    assert hasil == {
        "jumlah_pelanggan": 12,
        "estimasi_rupiah": 12800000.0,
        "tanpa_estimasi": 0,
    }


def test_kpi_sample_data_sama_dengan_expected() -> None:
    """Memastikan KPI akhir empat file sampel persis sama dengan kunci jawaban."""
    expected = json.loads((SAMPLE_DIR / "_expected.json").read_text(encoding="utf-8"))
    hasil_ingest = ingest_files([SAMPLE_DIR / nama for nama in URUTAN_FILE])
    bersih = {
        entitas: clean_dataframe(df)
        for entitas, df in hasil_ingest["datasets"].items()
    }
    validasi = {
        entitas: validasi_entitas(
            bersih[entitas],
            entitas,
            df_billing=bersih["billing"],
            periode_target=expected["periode_target"],
        )
        for entitas in URUTAN_ENTITAS
    }
    master_semua = pd.concat(
        [validasi["pelanggan"]["valid"], validasi["pelanggan"]["karantina"]],
        ignore_index=True,
    )

    hasil = hitung_kpi(
        validasi["gangguan"]["valid"],
        df_master=master_semua,
    )

    assert {kunci: hasil[kunci] for kunci in expected["kpi"]} == expected["kpi"]
    assert hasil["potensi_selisih_tagihan"] == expected["potensi_selisih_tagihan"]
