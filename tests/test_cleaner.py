"""Pengujian modul backend.core.cleaner."""

from __future__ import annotations

import pandas as pd

from backend.core.cleaner import normalisasi_teks_dan_kunci


def test_normalisasi_teks_dan_kunci_dasar() -> None:
    """Memastikan spasi, karakter tak terlihat, kapital ID, dan Title Case wilayah bekerja."""
    df_awal = pd.DataFrame([
        {
            "id_pelanggan": " nx-1042\n",
            "nama_pelanggan": "\tBudi\r\nSantoso ",
            "wilayah": "  semarang ",
            "biaya_langganan": 350000,
        },
        {
            "id_pelanggan": "   ",
            "nama_pelanggan": None,
            "wilayah": "DEMAK",
            "biaya_langganan": 500000,
        },
    ])
    salinan_asli = df_awal.copy()

    hasil = normalisasi_teks_dan_kunci(df_awal)

    pd.testing.assert_frame_equal(df_awal, salinan_asli)
    assert hasil.loc[0, "id_pelanggan"] == "NX-1042"
    assert hasil.loc[0, "nama_pelanggan"] == "Budi Santoso"
    assert hasil.loc[0, "wilayah"] == "Semarang"
    assert pd.isna(hasil.loc[1, "id_pelanggan"])
    assert pd.isna(hasil.loc[1, "nama_pelanggan"])
    assert hasil.loc[1, "wilayah"] == "Demak"


def test_normalisasi_id_tiket() -> None:
    """Memastikan id_tiket diubah ke huruf kapital tanpa mengubah baris kosong."""
    df = pd.DataFrame([{"id_tiket": " tkt-2026-0001\t"}, {"id_tiket": None}])
    hasil = normalisasi_teks_dan_kunci(df)
    assert hasil.loc[0, "id_tiket"] == "TKT-2026-0001"
    assert pd.isna(hasil.loc[1, "id_tiket"])
