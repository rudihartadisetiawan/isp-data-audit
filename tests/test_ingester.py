"""Pengujian modul backend.core.ingester."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from backend.core.cleaner import clean_dataframe
from backend.core.ingester import (
    IngestError,
    baca_file_tabel,
    deteksi_entitas,
    ingest_files,
    normalisasi_nama_kolom,
)


def test_normalisasi_alias_dan_deteksi_entitas() -> None:
    """Memastikan alias kolom dipetakan dan kolom penciri menentukan entitas."""
    assert normalisasi_nama_kolom("ID Pelanggan") == "id_pelanggan"
    assert normalisasi_nama_kolom("id_cust") == "id_pelanggan"
    assert normalisasi_nama_kolom("Status") == "status"

    assert deteksi_entitas(["id_pelanggan", "status_pelanggan"]) == "pelanggan"
    assert deteksi_entitas(["id_tiket", "waktu_lapor"]) == "gangguan"
    assert deteksi_entitas(["id_pelanggan", "nominal_tagihan"]) == "billing"
    assert deteksi_entitas(["id_pelanggan", "nama"]) is None
    assert deteksi_entitas(["status_pelanggan", "id_tiket"]) is None


def test_baca_file_kosong_dan_sheet_kosong(tmp_path: Path) -> None:
    """Memastikan file kosong ditolak dan sheet kosong di Excel dilewati."""
    csv_kosong = tmp_path / "kosong.csv"
    csv_kosong.write_text("", encoding="utf-8")
    with pytest.raises(IngestError):
        baca_file_tabel(csv_kosong)

    xlsx_path = tmp_path / "multi_sheet.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        pd.DataFrame().to_excel(writer, sheet_name="Kosong", index=False)
        pd.DataFrame([
            {"id_pelanggan": "NX-1", "periode_tagihan": "10/2026", "nominal_tagihan": 350000},
            {"id_pelanggan": None, "periode_tagihan": None, "nominal_tagihan": None},
            {"id_pelanggan": "NX-2", "periode_tagihan": "10/2026", "nominal_tagihan": 350000},
        ]).to_excel(writer, sheet_name="Billing", index=False)

    hasil = baca_file_tabel(xlsx_path)
    assert len(hasil) == 1
    assert hasil[0]["sheet"] == "Billing"
    assert hasil[0]["entitas"] == "billing"
    assert hasil[0]["jumlah_baris"] == 2
    assert list(hasil[0]["df"]["nomor_baris_asal"]) == [2, 4]


def test_ingest_gabung_entitas_dan_kolom_wajib_hilang(tmp_path: Path) -> None:
    """Memastikan tabel entitas sama digabung dan kolom wajib hilang terlapor."""
    f1 = tmp_path / "p1.xlsx"
    f2 = tmp_path / "p2.xlsx"
    pd.DataFrame([{
        "id_pelanggan": "NX-1", "nama_pelanggan": "Andi", "status_pelanggan": "Aktif",
        "wilayah": "Semarang", "layanan": "Broadband", "biaya_langganan": 350000,
    }]).to_excel(f1, index=False, engine="openpyxl")
    pd.DataFrame([{
        "ID Pelanggan": "NX-2", "Nama": "Budi", "Status_Cust": "Aktif",
        "Area": "Demak", "Jenis Layanan": "Broadband",
    }]).to_excel(f2, index=False, engine="openpyxl")

    hasil = ingest_files([f1, f2])
    assert len(hasil["datasets"]["pelanggan"]) == 2
    assert len(hasil["raw_datasets"]["pelanggan"]) == 2
    assert len(hasil["kolom_wajib_hilang"]) == 1
    assert hasil["kolom_wajib_hilang"][0]["kolom_hilang"] == ["biaya_langganan"]


def test_ingest_dan_clean_sample_data() -> None:
    """Memastikan 4 file sample_data/ terbaca utuh dan baris kotor tapi benar rapi setelah cleaner."""
    sample_dir = Path(__file__).resolve().parent.parent / "sample_data"
    files = [
        sample_dir / "pelanggan_area.xlsx",
        sample_dir / "pelanggan_tambahan.xlsx",
        sample_dir / "log_gangguan_noc.csv",
        sample_dir / "rekap_billing.xlsx",
    ]
    hasil = ingest_files(files)

    assert hasil["kolom_wajib_hilang"] == []
    assert len(hasil["datasets"]["pelanggan"]) == 320
    assert len(hasil["datasets"]["gangguan"]) == 600
    assert len(hasil["datasets"]["billing"]) == 584

    pel = clean_dataframe(hasil["datasets"]["pelanggan"])
    gang = clean_dataframe(hasil["datasets"]["gangguan"])
    bill = clean_dataframe(hasil["datasets"]["billing"])

    # Baris kotor tapi benar pada pelanggan_area & pelanggan_tambahan (header alias)
    nx_1097 = pel[pel["id_pelanggan"] == "NX-1097"].iloc[0]
    assert nx_1097["status_pelanggan"] == "Aktif"
    assert nx_1097["wilayah"] == "Kudus"
    assert bool(nx_1097["_gagal_parse_tanggal_aktivasi"]) is False

    nx_1308 = pel[pel["id_pelanggan"] == "NX-1308"].iloc[0]
    assert nx_1308["status_pelanggan"] == "Aktif"
    assert nx_1308["wilayah"] == "Salatiga"

    # Baris kotor tapi benar pada log_gangguan_noc.csv
    tkt_385 = gang[gang["id_tiket"] == "TKT-2026-0385"].iloc[0]
    assert tkt_385["waktu_lapor"] == pd.Timestamp(2026, 11, 8, 4, 44)
    assert bool(tkt_385["_gagal_parse_waktu_lapor"]) is False

    # Hanya baris error yang memicu _gagal_parse_*
    assert int(pel["_gagal_parse_tanggal_aktivasi"].sum()) == 1
    assert int(pel["_gagal_parse_biaya_langganan"].sum()) == 0
    assert int(gang["_gagal_parse_waktu_lapor"].sum()) == 2
    assert int(bill["_gagal_parse_periode_tagihan"].sum()) == 2
    assert int(bill["_gagal_parse_nominal_tagihan"].sum()) == 0
