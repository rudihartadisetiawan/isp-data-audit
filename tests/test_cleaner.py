"""Pengujian modul backend.core.cleaner."""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from backend.core.cleaner import (
    clean_dataframe,
    normalisasi_angka,
    normalisasi_periode_tagihan,
    normalisasi_tanggal,
    normalisasi_teks_dan_kunci,
    terapkan_kamus_nilai,
)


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


def test_normalisasi_angka_rupiah_dan_gagal_parse() -> None:
    """Memastikan konversi Rp/ribuan/koma desimal serta pembeda kosong vs gagal-parse."""
    df = pd.DataFrame([
        {"biaya_langganan": "Rp 350.000"},
        {"biaya_langganan": "1.250.000,50"},
        {"biaya_langganan": 2500000},
        {"biaya_langganan": -150000},
        {"biaya_langganan": None},
        {"biaya_langganan": "gratis"},
    ])
    hasil = normalisasi_angka(df)

    assert hasil.loc[0, "biaya_langganan"] == 350000.0
    assert hasil.loc[1, "biaya_langganan"] == 1250000.5
    assert hasil.loc[2, "biaya_langganan"] == 2500000.0
    assert hasil.loc[3, "biaya_langganan"] == -150000.0
    assert pd.isna(hasil.loc[4, "biaya_langganan"])
    assert bool(hasil.loc[4, "_gagal_parse_biaya_langganan"]) is False
    assert pd.isna(hasil.loc[5, "biaya_langganan"])
    assert bool(hasil.loc[5, "_gagal_parse_biaya_langganan"]) is True


def test_normalisasi_tanggal_eksplisit_dan_nat() -> None:
    """Memastikan 03/04/2026 = 3 April, 31/02/2026 = NaT, dan sel datetime utuh."""
    df = pd.DataFrame([
        {"waktu_lapor": "03/04/2026"},
        {"waktu_lapor": "03/04/2026 14:30"},
        {"waktu_lapor": "2026-10-15 08:00:00"},
        {"waktu_lapor": datetime(2026, 11, 2, 22, 0)},
        {"waktu_lapor": "31/02/2026"},
        {"waktu_lapor": "kemarin sore"},
        {"waktu_lapor": None},
    ])
    hasil = normalisasi_tanggal(df, kolom_tanggal=("waktu_lapor",))

    assert hasil.loc[0, "waktu_lapor"] == pd.Timestamp(2026, 4, 3, 0, 0, 0)
    assert hasil.loc[1, "waktu_lapor"] == pd.Timestamp(2026, 4, 3, 14, 30, 0)
    assert hasil.loc[2, "waktu_lapor"] == pd.Timestamp(2026, 10, 15, 8, 0, 0)
    assert hasil.loc[3, "waktu_lapor"] == pd.Timestamp(2026, 11, 2, 22, 0, 0)
    assert pd.isna(hasil.loc[4, "waktu_lapor"])
    assert bool(hasil.loc[4, "_gagal_parse_waktu_lapor"]) is True
    assert pd.isna(hasil.loc[5, "waktu_lapor"])
    assert bool(hasil.loc[5, "_gagal_parse_waktu_lapor"]) is True
    assert pd.isna(hasil.loc[6, "waktu_lapor"])
    assert bool(hasil.loc[6, "_gagal_parse_waktu_lapor"]) is False


def test_normalisasi_periode_tagihan() -> None:
    """Memastikan format MM/YYYY, MM-YYYY, YYYY-MM, tanggal lengkap, dan error 13/2026."""
    df = pd.DataFrame([
        {"periode_tagihan": "10/2026"},
        {"periode_tagihan": "10-2026"},
        {"periode_tagihan": "2026-10"},
        {"periode_tagihan": "01/09/2026"},
        {"periode_tagihan": "13/2026"},
        {"periode_tagihan": "bulan lalu"},
        {"periode_tagihan": None},
    ])
    hasil = normalisasi_periode_tagihan(df)

    assert hasil.loc[0, "periode_tagihan"] == "2026-10"
    assert hasil.loc[1, "periode_tagihan"] == "2026-10"
    assert hasil.loc[2, "periode_tagihan"] == "2026-10"
    assert hasil.loc[3, "periode_tagihan"] == "2026-09"
    assert pd.isna(hasil.loc[4, "periode_tagihan"])
    assert bool(hasil.loc[4, "_gagal_parse_periode_tagihan"]) is True
    assert pd.isna(hasil.loc[5, "periode_tagihan"])
    assert bool(hasil.loc[5, "_gagal_parse_periode_tagihan"]) is True
    assert pd.isna(hasil.loc[6, "periode_tagihan"])
    assert bool(hasil.loc[6, "_gagal_parse_periode_tagihan"]) is False


def test_terapkan_kamus_nilai_dan_fallback() -> None:
    """Memastikan sinonim dipetakan, nilai tak dikenal tidak ditebak kecuali kategori_penyebab."""
    df = pd.DataFrame([
        {
            "id_tiket": "TKT-1",
            "status_tiket": "Selesai",
            "kategori_penyebab": "putus fo",
            "status_pelanggan": "active",
            "layanan": "home",
        },
        {
            "id_tiket": "TKT-2",
            "status_tiket": "Tertunda",
            "kategori_penyebab": "bencana alam",
            "status_pelanggan": None,
            "layanan": "VIP",
        },
    ])
    hasil = terapkan_kamus_nilai(df)

    assert hasil.loc[0, "status_tiket"] == "Closed"
    assert hasil.loc[0, "kategori_penyebab"] == "FO Cut"
    assert hasil.loc[0, "status_pelanggan"] == "Aktif"
    assert hasil.loc[0, "layanan"] == "Broadband"

    assert hasil.loc[1, "status_tiket"] == "Tertunda"
    assert hasil.loc[1, "kategori_penyebab"] == "Lainnya"
    assert pd.isna(hasil.loc[1, "status_pelanggan"])
    assert hasil.loc[1, "layanan"] == "VIP"


def test_clean_dataframe_lengkap() -> None:
    """Memastikan clean_dataframe merangkai semua langkah pembersihan tanpa mengubah input."""
    df = pd.DataFrame([{
        "id_pelanggan": " nx-1001 ",
        "nama_pelanggan": "Budi\n",
        "status_pelanggan": "aktif",
        "wilayah": " semarang",
        "layanan": "dedicated",
        "biaya_langganan": "Rp 2.500.000",
        "tanggal_aktivasi": "03/04/2026",
    }])
    asli = df.copy()
    hasil = clean_dataframe(df)

    pd.testing.assert_frame_equal(df, asli)
    assert hasil.loc[0, "id_pelanggan"] == "NX-1001"
    assert hasil.loc[0, "status_pelanggan"] == "Aktif"
    assert hasil.loc[0, "wilayah"] == "Semarang"
    assert hasil.loc[0, "layanan"] == "Dedicated Corporate"
    assert hasil.loc[0, "biaya_langganan"] == 2500000.0
    assert hasil.loc[0, "tanggal_aktivasi"] == pd.Timestamp(2026, 4, 3)
