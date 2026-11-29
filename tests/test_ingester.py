"""Pengujian modul backend.core.ingester."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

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
