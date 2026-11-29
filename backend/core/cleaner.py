"""Modul pembersihan dan normalisasi data sebelum validasi."""

from __future__ import annotations

import math
import re
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd

from backend.core.config import FORMAT_PERIODE_EKSPLISIT, FORMAT_TANGGAL_EKSPLISIT, KAMUS_NILAI

_RE_TAK_TERLIHAT = re.compile(r"[\n\t\r]+")
_RE_PREFIX_RP = re.compile(r"^rp\.?\s*", re.IGNORECASE)


def _bersihkan_teks_sel(nilai: Any) -> Any:
    """Membersihkan karakter tak terlihat dan spasi tepi pada nilai string; kosong jadi None."""
    if pd.isna(nilai):
        return None
    if not isinstance(nilai, str):
        return nilai
    teks = _RE_TAK_TERLIHAT.sub(" ", nilai).strip()
    return teks if teks else None


def normalisasi_teks_dan_kunci(df: pd.DataFrame) -> pd.DataFrame:
    """Menormalisasi kolom teks, ID (kapital), dan wilayah (Title Case) pada salinan DataFrame.

    Input:
        df: DataFrame mentah hasil ingester.
    Output:
        Salinan DataFrame dengan teks bersih, id_pelanggan/id_tiket kapital, dan wilayah Title Case.
    """
    hasil = df.copy()

    for kolom in hasil.columns:
        if hasil[kolom].dtype == object or pd.api.types.is_string_dtype(hasil[kolom]):
            hasil[kolom] = hasil[kolom].map(_bersihkan_teks_sel)

    for kolom_id in ("id_pelanggan", "id_tiket"):
        if kolom_id in hasil.columns:
            hasil[kolom_id] = hasil[kolom_id].map(
                lambda v: v.upper() if isinstance(v, str) else v
            )

    if "wilayah" in hasil.columns:
        hasil["wilayah"] = hasil["wilayah"].map(
            lambda v: v.title() if isinstance(v, str) else v
        )

    return hasil


def _konversi_satu_angka(nilai: Any) -> tuple[float, bool]:
    """Mengonversi satu nilai menjadi (float_atau_nan, gagal_parse)."""
    if nilai is None or (isinstance(nilai, float) and math.isnan(nilai)):
        return float("nan"), False
    if pd.isna(nilai):
        return float("nan"), False
    if isinstance(nilai, bool):
        return float("nan"), True
    if isinstance(nilai, (int, float)):
        return float(nilai), False

    teks = _RE_TAK_TERLIHAT.sub(" ", str(nilai)).strip()
    if not teks:
        return float("nan"), False

    teks = _RE_PREFIX_RP.sub("", teks).replace(" ", "")
    if "." in teks and "," in teks:
        teks = teks.replace(".", "").replace(",", ".")
    elif "." in teks:
        bagian = teks.split(".")
        if all(len(b) == 3 for b in bagian[1:]) and len(bagian) >= 2:
            teks = "".join(bagian)
    elif "," in teks:
        teks = teks.replace(",", ".")

    try:
        angka = float(teks)
        if math.isnan(angka) or math.isinf(angka):
            return float("nan"), True
        return angka, False
    except ValueError:
        return float("nan"), True


def normalisasi_angka(
    df: pd.DataFrame,
    kolom_angka: tuple[str, ...] = ("biaya_langganan", "nominal_tagihan"),
) -> pd.DataFrame:
    """Menormalisasi kolom angka (Rp, titik ribuan, koma desimal) pada salinan DataFrame.

    Menambahkan kolom penanda `_gagal_parse_<kolom>` agar sel kosong (VAL-01)
    terpisah dari sel terisi yang gagal dikonversi (VAL-04).

    Input:
        df: DataFrame yang akan dinormalisasi.
        kolom_angka: Daftar nama kolom numerik yang diperiksa.
    Output:
        Salinan DataFrame dengan kolom angka bertipe float dan penanda gagal-parse.
    """
    hasil = df.copy()
    for kolom in kolom_angka:
        if kolom not in hasil.columns:
            continue
        pasangan = hasil[kolom].map(_konversi_satu_angka)
        hasil[kolom] = pd.Series([p[0] for p in pasangan], index=hasil.index, dtype="float64")
        hasil[f"_gagal_parse_{kolom}"] = pd.Series(
            [p[1] for p in pasangan], index=hasil.index, dtype="bool"
        )
    return hasil


def _konversi_satu_tanggal(nilai: Any) -> tuple[pd.Timestamp | Any, bool]:
    """Mengonversi satu nilai tanggal/waktu menjadi (Timestamp_atau_NaT, gagal_parse)."""
    if nilai is None or pd.isna(nilai):
        return pd.NaT, False
    if isinstance(nilai, pd.Timestamp):
        return nilai, False
    if isinstance(nilai, datetime):
        return pd.Timestamp(nilai), False
    if isinstance(nilai, date):
        return pd.Timestamp(nilai.year, nilai.month, nilai.day), False

    teks = _RE_TAK_TERLIHAT.sub(" ", str(nilai)).strip()
    if not teks:
        return pd.NaT, False

    for fmt in FORMAT_TANGGAL_EKSPLISIT:
        try:
            return pd.Timestamp(datetime.strptime(teks, fmt)), False
        except ValueError:
            continue

    return pd.NaT, True


def normalisasi_tanggal(
    df: pd.DataFrame,
    kolom_tanggal: tuple[str, ...] = ("tanggal_aktivasi", "waktu_lapor", "waktu_selesai"),
) -> pd.DataFrame:
    """Menormalisasi kolom tanggal/waktu memakai format eksplisit pada salinan DataFrame.

    Sel bertipe tanggal dipakai apa adanya; teks dicoba memakai FORMAT_TANGGAL_EKSPLISIT.
    Menambahkan penanda `_gagal_parse_<kolom>` untuk membedakan kosong vs gagal-parse.

    Input:
        df: DataFrame yang akan dinormalisasi.
        kolom_tanggal: Daftar nama kolom tanggal/waktu.
    Output:
        Salinan DataFrame dengan kolom tanggal bertipe datetime64 dan penanda gagal-parse.
    """
    hasil = df.copy()
    for kolom in kolom_tanggal:
        if kolom not in hasil.columns:
            continue
        pasangan = hasil[kolom].map(_konversi_satu_tanggal)
        hasil[kolom] = pd.to_datetime(
            pd.Series([p[0] for p in pasangan], index=hasil.index)
        )
        hasil[f"_gagal_parse_{kolom}"] = pd.Series(
            [p[1] for p in pasangan], index=hasil.index, dtype="bool"
        )
    return hasil


def _konversi_satu_periode(nilai: Any) -> tuple[str | None, bool]:
    """Mengonversi satu nilai periode_tagihan menjadi ('YYYY-MM' atau None, gagal_parse)."""
    if nilai is None or pd.isna(nilai):
        return None, False
    if isinstance(nilai, (pd.Timestamp, datetime, date)):
        return f"{nilai.year:04d}-{nilai.month:02d}", False

    teks = _RE_TAK_TERLIHAT.sub(" ", str(nilai)).strip()
    if not teks:
        return None, False

    for fmt in FORMAT_PERIODE_EKSPLISIT + FORMAT_TANGGAL_EKSPLISIT:
        try:
            dt = datetime.strptime(teks, fmt)
            return f"{dt.year:04d}-{dt.month:02d}", False
        except ValueError:
            continue

    return None, True


def normalisasi_periode_tagihan(df: pd.DataFrame) -> pd.DataFrame:
    """Menormalisasi kolom `periode_tagihan` ke format string 'YYYY-MM' pada salinan DataFrame.

    Input:
        df: DataFrame yang memiliki kolom `periode_tagihan`.
    Output:
        Salinan DataFrame dengan `periode_tagihan` berformat 'YYYY-MM' dan penanda `_gagal_parse_periode_tagihan`.
    """
    hasil = df.copy()
    if "periode_tagihan" not in hasil.columns:
        return hasil

    pasangan = hasil["periode_tagihan"].map(_konversi_satu_periode)
    hasil["periode_tagihan"] = pd.Series([p[0] for p in pasangan], index=hasil.index, dtype=object)
    hasil["_gagal_parse_periode_tagihan"] = pd.Series(
        [p[1] for p in pasangan], index=hasil.index, dtype="bool"
    )
    return hasil


def _petakan_nilai(nilai: Any, peta: dict[str, str], default_tak_dikenal: str | None = None) -> Any:
    """Memetakan satu nilai memakai kamus nilai; mengembalikan nilai asli atau default bila tak dikenal."""
    if nilai is None or pd.isna(nilai):
        return default_tak_dikenal
    teks = str(nilai).strip()
    if not teks:
        return default_tak_dikenal
    kunci = teks.lower()
    if kunci in peta:
        return peta[kunci]
    return default_tak_dikenal if default_tak_dikenal is not None else teks


def terapkan_kamus_nilai(df: pd.DataFrame) -> pd.DataFrame:
    """Menerapkan KAMUS_NILAI pada kolom status_pelanggan, layanan, status_tiket, dan kategori_penyebab.

    Nilai tak dikenal pada status_pelanggan, layanan, dan status_tiket tidak ditebak
    (dibiarkan apa adanya untuk ditangkap VAL-04). Hanya kategori_penyebab yang jatuh ke 'Lainnya'.

    Input:
        df: DataFrame yang sudah dinormalisasi teksnya.
    Output:
        Salinan DataFrame dengan nilai baku sesuai kamus.
    """
    hasil = df.copy()

    for kolom in ("status_pelanggan", "layanan", "status_tiket"):
        if kolom not in hasil.columns:
            continue
        peta = KAMUS_NILAI[kolom]
        hasil[kolom] = hasil[kolom].map(lambda v, p=peta: _petakan_nilai(v, p, None))

    if "kategori_penyebab" in hasil.columns:
        peta_kat = KAMUS_NILAI["kategori_penyebab"]
        hasil["kategori_penyebab"] = hasil["kategori_penyebab"].map(
            lambda v, p=peta_kat: _petakan_nilai(v, p, "Lainnya")
        )
    elif "id_tiket" in hasil.columns:
        hasil["kategori_penyebab"] = "Lainnya"

    return hasil


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Menjalankan seluruh pipeline pembersihan (2a-2e) secara berurutan pada salinan DataFrame.

    Input:
        df: DataFrame mentah hasil ingester.
    Output:
        Salinan DataFrame bersih beserta kolom penanda `_gagal_parse_<kolom>`.
    """
    hasil = normalisasi_teks_dan_kunci(df)
    hasil = normalisasi_angka(hasil)
    hasil = normalisasi_tanggal(hasil)
    hasil = normalisasi_periode_tagihan(hasil)
    hasil = terapkan_kamus_nilai(hasil)
    return hasil
