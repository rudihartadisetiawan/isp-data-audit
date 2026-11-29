"""Modul pembacaan file Excel/CSV, pemetaan alias kolom, dan deteksi entitas."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pandas as pd

from backend.core.config import (
    ALLOWED_EXTENSIONS,
    KAMUS_ALIAS_KOLOM,
    MAX_FILE_BYTES,
    SKEMA_ENTITAS,
)

_RE_SPASI_HUBUNG = re.compile(r"[\s\-]+")


class IngestError(ValueError):
    """Error validasi awal file unggahan (ekstensi, ukuran, atau file rusak)."""


def normalisasi_nama_kolom(nama: Any) -> str:
    """Menormalisasi nama kolom dan memetakannya lewat KAMUS_ALIAS_KOLOM."""
    teks = _RE_SPASI_HUBUNG.sub("_", str(nama).strip().lower()).strip("_")
    return KAMUS_ALIAS_KOLOM.get(teks, teks)


def deteksi_entitas(kolom: Iterable[str]) -> str | None:
    """Mendeteksi entitas dari kolom penciri; None jika 0 atau >1 penciri ditemukan."""
    kolom_set = set(kolom)
    cocok = [
        entitas
        for entitas, skema in SKEMA_ENTITAS.items()
        if skema["penciri"] in kolom_set
    ]
    if len(cocok) == 1:
        return cocok[0]
    return None


def _validasi_file_dasar(file_path: Path, nama_asli: str) -> str:
    """Memeriksa ekstensi dan ukuran file sebelum dibaca."""
    ekstensi = Path(nama_asli).suffix.lower()
    if ekstensi not in ALLOWED_EXTENSIONS:
        raise IngestError(f"Format file '{nama_asli}' tidak didukung. Gunakan .xlsx atau .csv.")
    if not file_path.exists():
        raise IngestError(f"File '{nama_asli}' tidak ditemukan.")
    ukuran = file_path.stat().st_size
    if ukuran == 0:
        raise IngestError(f"File '{nama_asli}' kosong.")
    if ukuran > MAX_FILE_BYTES:
        raise IngestError(f"Ukuran file '{nama_asli}' melebihi batas 25 MB.")
    return ekstensi


def _siapkan_tabel(
    df_mentah: pd.DataFrame,
    nama_file: str,
    nama_sheet: str,
) -> dict[str, Any] | None:
    """Membersihkan baris kosong penuh, memetakan kolom, dan membentuk ringkasan tabel."""
    if df_mentah.empty and len(df_mentah.columns) == 0:
        return None

    df = df_mentah.copy()
    df["nomor_baris_asal"] = [int(i) + 2 for i in range(len(df))]

    kolom_data = [c for c in df.columns if c != "nomor_baris_asal"]
    mask_isi = df[kolom_data].apply(
        lambda col: col.map(lambda v: pd.notna(v) and str(v).strip() != "")
    ).any(axis=1)
    df = df.loc[mask_isi].reset_index(drop=True)

    if df.empty:
        return None

    kolom_baru = [normalisasi_nama_kolom(c) for c in kolom_data]
    df.columns = [*kolom_baru, "nomor_baris_asal"]
    df["sumber_file"] = nama_file
    df["sumber_sheet"] = nama_sheet

    entitas = deteksi_entitas(kolom_baru)
    kolom_ditemukan: list[str] = []
    kolom_hilang: list[str] = []
    if entitas is not None:
        wajib = SKEMA_ENTITAS[entitas]["wajib"]
        kolom_set = set(kolom_baru)
        kolom_ditemukan = [k for k in wajib if k in kolom_set]
        kolom_hilang = [k for k in wajib if k not in kolom_set]

    return {
        "file": nama_file,
        "sheet": nama_sheet,
        "entitas": entitas,
        "jumlah_baris": int(len(df)),
        "kolom_ditemukan": kolom_ditemukan,
        "kolom_hilang": kolom_hilang,
        "df": df,
    }


def baca_file_tabel(file_path: Path, nama_asli: str | None = None) -> list[dict[str, Any]]:
    """Membaca satu file CSV atau Excel (per sheet) menjadi daftar tabel terpetakan.

    Input:
        file_path: Path menuju file di disk.
        nama_asli: Nama file asli (opsional, default memakai file_path.name).
    Output:
        Daftar dictionary tabel berisi metadata, entitas, kolom, dan DataFrame.
    """
    nama = nama_asli or file_path.name
    ekstensi = _validasi_file_dasar(file_path, nama)

    hasil: list[dict[str, Any]] = []
    if ekstensi == ".csv":
        try:
            df_csv = pd.read_csv(file_path, dtype=object, keep_default_na=True)
        except pd.errors.EmptyDataError:
            return []
        tabel = _siapkan_tabel(df_csv, nama, "")
        if tabel is not None:
            hasil.append(tabel)
        return hasil

    sheets = pd.read_excel(file_path, sheet_name=None, dtype=object, engine="openpyxl")
    for nama_sheet, df_sheet in sheets.items():
        tabel = _siapkan_tabel(df_sheet, nama, str(nama_sheet))
        if tabel is not None:
            hasil.append(tabel)
    return hasil


def ingest_files(files: list[Path | tuple[Path, str]]) -> dict[str, Any]:
    """Membaca banyak file, menggabungkan tabel per entitas, dan menyimpan salinan nilai asli.

    Input:
        files: Daftar Path atau tuple (Path, nama_asli).
    Output:
        Dictionary berisi `files_summary`, `datasets`, `raw_datasets`, dan `kolom_wajib_hilang`.
    """
    files_summary: list[dict[str, Any]] = []
    kolom_wajib_hilang: list[dict[str, Any]] = []
    kumpulan: dict[str, list[pd.DataFrame]] = {}

    for item in files:
        file_path, nama_asli = item if isinstance(item, tuple) else (item, item.name)
        tabel_list = baca_file_tabel(file_path, nama_asli)
        for tabel in tabel_list:
            files_summary.append({
                "file": tabel["file"],
                "sheet": tabel["sheet"],
                "entitas": tabel["entitas"],
                "jumlah_baris": tabel["jumlah_baris"],
                "kolom_ditemukan": tabel["kolom_ditemukan"],
                "kolom_hilang": tabel["kolom_hilang"],
            })
            entitas = tabel["entitas"]
            if entitas is None:
                continue
            if tabel["kolom_hilang"]:
                kolom_wajib_hilang.append({
                    "file": tabel["file"],
                    "sheet": tabel["sheet"],
                    "entitas": entitas,
                    "kolom_hilang": tabel["kolom_hilang"],
                })
            kumpulan.setdefault(entitas, []).append(tabel["df"])

    datasets = {
        ent: pd.concat(dfs, ignore_index=True)
        for ent, dfs in kumpulan.items()
    }
    raw_datasets = {ent: df.copy() for ent, df in datasets.items()}

    return {
        "files_summary": files_summary,
        "datasets": datasets,
        "raw_datasets": raw_datasets,
        "kolom_wajib_hilang": kolom_wajib_hilang,
    }
