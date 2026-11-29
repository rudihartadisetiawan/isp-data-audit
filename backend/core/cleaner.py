"""Modul pembersihan dan normalisasi data sebelum validasi."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

_RE_TAK_TERLIHAT = re.compile(r"[\n\t\r]+")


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
