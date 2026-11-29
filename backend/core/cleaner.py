"""Modul pembersihan dan normalisasi data sebelum validasi."""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np
import pandas as pd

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
