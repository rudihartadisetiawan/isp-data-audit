"""Pengujian ekspor Data_Perlu_Revisi.xlsx."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

from backend.core.exporter import (
    _sanitasi_sel,
    ekspor_data_perlu_revisi,
    ekspor_laporan_operasional,
    ekspor_template,
)


@pytest.mark.parametrize(
    ("nilai", "harapan"),
    [
        ("=SUM(1+1)", "'=SUM(1+1)"),
        ("+1", "'+1"),
        ("-1", "'-1"),
        ("@admin", "'@admin"),
        ("\t=1", "'\t=1"),
        ("\r=1", "'\r=1"),
        (123, 123),
        ("Rp 350.000", "Rp 350.000"),
        (None, None),
    ],
)
def test_sanitasi_sel(nilai: object, harapan: object) -> None:
    """Memastikan hanya teks berawalan berbahaya yang diberi apostrof."""
    assert _sanitasi_sel(nilai) == harapan


def _karantina_contoh() -> dict[str, pd.DataFrame]:
    return {
        "pelanggan": pd.DataFrame([
            {
                "sumber_file": "pelanggan_area.xlsx",
                "sumber_sheet": "Pelanggan",
                "nomor_baris_asal": 2,
                "id_pelanggan": "NX-1",
                "nama_pelanggan": "=SUM(1+1)",
                "status_pelanggan": "Aktif",
                "wilayah": "Semarang",
                "layanan": "Broadband",
                "biaya_langganan": 350000.0,
                "tanggal_aktivasi": pd.NaT,
                "kode_aturan": "VAL-01; VAL-05",
                "alasan_error": "Data wajib tidak lengkap (kolom tanggal_aktivasi kosong)",
                "saran_perbaikan": "Lengkapi kolom yang kosong pada file sumber",
            },
            {
                "sumber_file": "pelanggan_area.xlsx",
                "sumber_sheet": "Pelanggan",
                "nomor_baris_asal": 3,
                "id_pelanggan": "NX-2",
                "nama_pelanggan": "Rp 350.000",
                "status_pelanggan": "Aktif",
                "wilayah": "Semarang",
                "layanan": "Broadband",
                "biaya_langganan": 2500000.0,
                "tanggal_aktivasi": pd.NaT,
                "kode_aturan": "VAL-01",
                "alasan_error": "Data wajib tidak lengkap (kolom tanggal_aktivasi kosong)",
                "saran_perbaikan": "Lengkapi kolom yang kosong pada file sumber",
            },
        ]),
        "gangguan": pd.DataFrame([
            {
                "sumber_file": "log_gangguan_noc.csv",
                "sumber_sheet": "",
                "nomor_baris_asal": 5,
                "id_tiket": "T-1",
                "id_pelanggan": "NX-1",
                "waktu_lapor": pd.Timestamp("2026-04-03 08:00"),
                "waktu_selesai": pd.NaT,
                "status_tiket": "Selesai",
                "kategori_penyebab": "FO Cut",
                "kode_aturan": "VAL-04",
                "alasan_error": 'nilai "Selesai" tidak dikenali di kolom status_tiket',
                "saran_perbaikan": "Ubah tanggal ke DD/MM/YYYY, cek nominal, atau samakan nilai",
            }
        ]),
    }


def _data_mentah_contoh() -> dict[str, pd.DataFrame]:
    return {
        "pelanggan": pd.DataFrame([
            {
                "sumber_file": "pelanggan_area.xlsx",
                "sumber_sheet": "Pelanggan",
                "nomor_baris_asal": 2,
                "id_pelanggan": "nx-1",
                "nama_pelanggan": "=SUM(1+1)",
                "status_pelanggan": "aktif",
                "wilayah": "semarang",
                "layanan": "Broadband",
                "biaya_langganan": "Rp 350.000",
                "tanggal_aktivasi": "03/04/2026",
            },
            {
                "sumber_file": "pelanggan_area.xlsx",
                "sumber_sheet": "Pelanggan",
                "nomor_baris_asal": 3,
                "id_pelanggan": "NX-2",
                "nama_pelanggan": "Rp 350.000",
                "status_pelanggan": "Aktif",
                "wilayah": "Semarang",
                "layanan": "Broadband",
                "biaya_langganan": 2500000,
                "tanggal_aktivasi": "03/04/2026",
            },
        ]),
        "gangguan": pd.DataFrame([
            {
                "sumber_file": "log_gangguan_noc.csv",
                "sumber_sheet": "",
                "nomor_baris_asal": 5,
                "id_tiket": "t-1",
                "id_pelanggan": "nx-1",
                "waktu_lapor": "03/04/2026 08:00",
                "waktu_selesai": None,
                "status_tiket": "Selesai",
                "kategori_penyebab": "FO Cut",
            }
        ]),
    }


def test_ekspor_karantina_nilai_asli_dan_ringkasan(tmp_path: Path) -> None:
    """Memastikan berkas memuat nilai asli, ringkasan, sanitasi, dan sorotan warna."""
    tujuan = ekspor_data_perlu_revisi(
        _karantina_contoh(),
        tmp_path / "Data_Perlu_Revisi.xlsx",
        _data_mentah_contoh(),
    )

    assert tujuan.exists()
    buku = load_workbook(tujuan)
    assert buku.sheetnames == ["Ringkasan", "Pelanggan", "Gangguan"]

    ringkasan = buku["Ringkasan"]
    assert [sel.value for sel in ringkasan[1]] == [
        "Entitas",
        "Jumlah Baris Karantina",
    ]
    assert [
        (ringkasan.cell(baris, 1).value, ringkasan.cell(baris, 2).value)
        for baris in range(2, 5)
    ] == [("Pelanggan", 2), ("Gangguan", 1), ("Billing", 0)]
    assert [sel.value for sel in ringkasan[7]] == [
        "Aturan",
        "Jumlah Baris Terdampak",
    ]
    assert {
        (ringkasan.cell(baris, 1).value, ringkasan.cell(baris, 2).value)
        for baris in range(8, 11)
    } == {("VAL-01", 2), ("VAL-04", 1), ("VAL-05", 1)}

    pelanggan = pd.read_excel(
        tujuan, sheet_name="Pelanggan", dtype=object, engine="openpyxl"
    )
    assert list(pelanggan.columns)[:3] == [
        "sumber_file",
        "sumber_sheet",
        "nomor_baris_asal",
    ]
    assert list(pelanggan.columns)[-3:] == [
        "kode_aturan",
        "alasan_error",
        "saran_perbaikan",
    ]

    baris_pertama = pelanggan.loc[pelanggan["nomor_baris_asal"].eq(2)].iloc[0]
    assert baris_pertama["id_pelanggan"] == "nx-1"
    assert baris_pertama["nama_pelanggan"] == "'=SUM(1+1)"
    assert baris_pertama["biaya_langganan"] == "Rp 350.000"
    assert baris_pertama["tanggal_aktivasi"] == "03/04/2026"

    baris_kedua = pelanggan.loc[pelanggan["nomor_baris_asal"].eq(3)].iloc[0]
    assert baris_kedua["biaya_langganan"] == 2500000

    gangguan = pd.read_excel(
        tujuan, sheet_name="Gangguan", dtype=object, engine="openpyxl"
    )
    assert gangguan.loc[0, "id_tiket"] == "t-1"
    assert gangguan.loc[0, "waktu_lapor"] == "03/04/2026 08:00"

    sheet = buku["Pelanggan"]
    header = [sel.value for sel in sheet[1]]
    for nama_kolom in ("alasan_error", "saran_perbaikan"):
        sel = sheet.cell(row=2, column=header.index(nama_kolom) + 1)
        assert sel.fill.patternType == "solid"
        assert sel.fill.fgColor.rgb.endswith("FCE4D6")


def test_ekspor_karantina_tanpa_data_mentah(tmp_path: Path) -> None:
    """Memastikan exporter tetap bekerja bila salinan nilai asli tidak diberikan."""
    tujuan = ekspor_data_perlu_revisi(
        _karantina_contoh(), tmp_path / "Data_Perlu_Revisi.xlsx"
    )

    pelanggan = pd.read_excel(
        tujuan, sheet_name="Pelanggan", dtype=object, engine="openpyxl"
    )

    assert pelanggan.loc[0, "biaya_langganan"] == 350000.0


def _kpi_contoh() -> dict[str, object]:
    return {
        "N_total": 6,
        "N_closed": 5,
        "N_open": 1,
        "persen_selesai": 83.33,
        "mttr_jam": 4.0,
        "sla_persen": 60.0,
        "status_sla": None,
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
            "jumlah_pelanggan": 12,
            "estimasi_rupiah": 12800000.0,
            "tanpa_estimasi": 0,
        },
    }


def _data_valid_contoh() -> dict[str, pd.DataFrame]:
    return {
        "pelanggan": pd.DataFrame([
            {
                "sumber_file": "pelanggan_area.xlsx",
                "sumber_sheet": "Pelanggan",
                "nomor_baris_asal": 9,
                "id_pelanggan": "NX-9",
                "nama_pelanggan": "=SUM(1+1)",
                "status_pelanggan": "Aktif",
                "wilayah": "Semarang",
                "layanan": "Broadband",
                "biaya_langganan": 350000.0,
                "tanggal_aktivasi": pd.Timestamp("2026-04-03"),
            }
        ]),
        "gangguan": pd.DataFrame([
            {
                "sumber_file": "log_gangguan_noc.csv",
                "sumber_sheet": "",
                "nomor_baris_asal": 6,
                "id_tiket": "T-9",
                "id_pelanggan": "NX-9",
                "waktu_lapor": pd.Timestamp("2026-11-02 08:00"),
                "waktu_selesai": pd.Timestamp("2026-11-02 12:00"),
                "status_tiket": "Closed",
                "kategori_penyebab": "FO Cut",
            }
        ]),
        "billing": pd.DataFrame([
            {
                "sumber_file": "rekap_billing.xlsx",
                "sumber_sheet": "Billing",
                "nomor_baris_asal": 9,
                "id_pelanggan": "NX-9",
                "periode_tagihan": pd.Timestamp("2026-10-01"),
                "nominal_tagihan": 350000.0,
            }
        ]),
    }


def _semua_baris(ws: object, nilai: object) -> list[tuple[object, ...]]:
    return [baris for baris in ws.iter_rows(values_only=True) if baris[0] == nilai]


def _baris_berdasarkan(ws: object, nilai: object) -> tuple[object, ...]:
    baris = _semua_baris(ws, nilai)
    assert baris, f"Baris dengan nilai {nilai!r} tidak ditemukan"
    return baris[0]


def test_ekspor_laporan_operasional_lima_sheet(tmp_path: Path) -> None:
    """Memastikan laporan memuat KPI terfilter, data valid penuh, dan log audit."""
    karantina = _karantina_contoh()
    pelanggan_karantina = karantina["pelanggan"]
    pelanggan_karantina.loc[pelanggan_karantina.index[0], "alasan_error"] = "=SUM(1+1)"

    tujuan = ekspor_laporan_operasional(
        _kpi_contoh(),
        _data_valid_contoh(),
        karantina,
        tmp_path / "Laporan_Operasional_Nexa.xlsx",
        {"wilayah": "Semarang", "layanan": "Broadband"},
    )

    assert tujuan.exists()
    buku = load_workbook(tujuan)
    assert buku.sheetnames == [
        "Ringkasan KPI",
        "Valid_Pelanggan",
        "Valid_Gangguan",
        "Valid_Billing",
        "Log Audit & Karantina",
    ]

    ringkasan = buku["Ringkasan KPI"]
    assert ringkasan["A1"].value == "Filter"
    assert ringkasan["B1"].value == "Nilai"
    assert ringkasan["A2"].value == "Filter"
    assert ringkasan["B2"].value == "wilayah: Semarang; layanan: Broadband"
    assert _baris_berdasarkan(ringkasan, "MTTR (jam)")[1] == 4.0
    assert _baris_berdasarkan(ringkasan, "Status SLA")[1] == "—"
    assert _baris_berdasarkan(ringkasan, "Estimasi selisih (Rp)")[1] == 12800000.0
    assert _baris_berdasarkan(ringkasan, "Semarang") == (
        "Semarang",
        6,
        5,
        1,
        4.0,
        60.0,
    )
    assert _baris_berdasarkan(ringkasan, "Broadband") == (
        "Broadband",
        6,
        5,
        1,
        4.0,
        60.0,
    )
    assert _baris_berdasarkan(ringkasan, "2026-11-02")[:2] == ("2026-11-02", 6)

    valid_pelanggan = pd.read_excel(
        tujuan, sheet_name="Valid_Pelanggan", dtype=object, engine="openpyxl"
    )
    assert list(valid_pelanggan.columns) == [
        "sumber_file",
        "sumber_sheet",
        "nomor_baris_asal",
        "id_pelanggan",
        "nama_pelanggan",
        "status_pelanggan",
        "wilayah",
        "layanan",
        "biaya_langganan",
        "tanggal_aktivasi",
    ]
    assert valid_pelanggan.loc[0, "id_pelanggan"] == "NX-9"
    assert valid_pelanggan.loc[0, "nama_pelanggan"] == "'=SUM(1+1)"

    valid_billing = pd.read_excel(
        tujuan, sheet_name="Valid_Billing", dtype=object, engine="openpyxl"
    )
    assert len(valid_billing) == 1

    log = buku["Log Audit & Karantina"]
    assert _baris_berdasarkan(log, "Pelanggan")[:4] == ("Pelanggan", 3, 1, 2)
    assert _baris_berdasarkan(log, "Gangguan")[:4] == ("Gangguan", 2, 1, 1)
    assert _baris_berdasarkan(log, "Billing")[:4] == ("Billing", 1, 1, 0)
    assert _baris_berdasarkan(log, "VAL-01")[:2] == ("VAL-01", 2)
    assert _baris_berdasarkan(log, "VAL-04")[:2] == ("VAL-04", 1)
    assert _baris_berdasarkan(log, "VAL-05")[:2] == ("VAL-05", 1)

    baris_ringkas = [
        baris
        for baris in _semua_baris(log, "Pelanggan")
        if baris[4] == "'=SUM(1+1)"
    ][0]
    assert baris_ringkas[2] == 2


def test_ekspor_laporan_operasional_tanpa_filter(tmp_path: Path) -> None:
    """Memastikan KPI tanpa filter menuliskan keterangan 'Tanpa filter'."""
    tujuan = ekspor_laporan_operasional(
        _kpi_contoh(),
        _data_valid_contoh(),
        _karantina_contoh(),
        tmp_path / "Laporan_Operasional_Nexa.xlsx",
    )

    ringkasan = load_workbook(tujuan)["Ringkasan KPI"]

    assert ringkasan["B2"].value == "Tanpa filter"


def test_ekspor_template_tiga_sheet(tmp_path: Path) -> None:
    """Memastikan template berisi tiga sheet, contoh baris, dan tanggal berformat teks."""
    tujuan = ekspor_template(tmp_path / "Template_Operasional_Nexa.xlsx")

    assert tujuan.exists()
    buku = load_workbook(tujuan)
    assert buku.sheetnames == ["Pelanggan", "Gangguan", "Billing"]

    header_pelanggan = [sel.value for sel in buku["Pelanggan"][1]]
    assert header_pelanggan == [
        "id_pelanggan",
        "nama_pelanggan",
        "status_pelanggan",
        "wilayah",
        "layanan",
        "biaya_langganan",
        "tanggal_aktivasi",
    ]
    assert [sel.value for sel in buku["Gangguan"][1]] == [
        "id_tiket",
        "id_pelanggan",
        "waktu_lapor",
        "waktu_selesai",
        "status_tiket",
        "kategori_penyebab",
    ]
    assert [sel.value for sel in buku["Billing"][1]] == [
        "id_pelanggan",
        "periode_tagihan",
        "nominal_tagihan",
    ]

    pelanggan = pd.read_excel(
        tujuan, sheet_name="Pelanggan", dtype=object, engine="openpyxl"
    )
    gangguan = pd.read_excel(
        tujuan, sheet_name="Gangguan", dtype=object, engine="openpyxl"
    )
    billing = pd.read_excel(
        tujuan, sheet_name="Billing", dtype=object, engine="openpyxl"
    )
    assert len(pelanggan) == 1
    assert len(gangguan) == 1
    assert len(billing) == 1
    assert pelanggan.loc[0, "tanggal_aktivasi"] == "03/04/2026"
    assert gangguan.loc[0, "waktu_lapor"] == "03/04/2026 08:00"
    assert gangguan.loc[0, "waktu_selesai"] == "03/04/2026 12:00"
    assert billing.loc[0, "periode_tagihan"] == "04/2026"

    for nama_sheet, nama_kolom in (
        ("Pelanggan", "tanggal_aktivasi"),
        ("Gangguan", "waktu_lapor"),
        ("Gangguan", "waktu_selesai"),
        ("Billing", "periode_tagihan"),
    ):
        ws = buku[nama_sheet]
        header = [sel.value for sel in ws[1]]
        sel = ws.cell(row=2, column=header.index(nama_kolom) + 1)
        assert sel.number_format == "@"
