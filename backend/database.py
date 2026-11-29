"""Modul penyimpanan riwayat sesi audit ke SQLite."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from backend.core.config import ALLOWED_EXTENSIONS, MAX_FILE_BYTES

_WAKTU_WIB = timezone(timedelta(hours=7))


def _siapkan_path(db_path: str | Path) -> Path:
    """Memastikan folder induk database ada dan mengembalikan Path database."""
    tujuan = Path(db_path)
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    return tujuan


def validasi_session_id(session_id: str) -> str:
    """Memvalidasi session_id sebagai UUID4 dan mengembalikan bentuk bakuannya."""
    try:
        objek = uuid.UUID(str(session_id))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValueError("session_id tidak valid") from exc
    if objek.version != 4:
        raise ValueError("session_id bukan UUID4")
    return str(objek)


def waktu_sekarang() -> str:
    """Mengembalikan waktu saat ini dalam ISO 8601 dengan offset Asia/Jakarta."""
    return datetime.now(_WAKTU_WIB).isoformat(timespec="seconds")


def init_db(db_path: str | Path = "storage/audit.db") -> None:
    """Membuat tabel `audit_sessions` bila belum ada."""
    with sqlite3.connect(_siapkan_path(db_path)) as koneksi:
        koneksi.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                file_names TEXT NOT NULL,
                periode_target TEXT NOT NULL,
                total_rows INTEGER NOT NULL,
                valid_rows INTEGER NOT NULL,
                error_rows INTEGER NOT NULL
            )
            """
        )


def simpan_sesi(
    session: dict[str, Any],
    db_path: str | Path = "storage/audit.db",
) -> str:
    """Menyimpan satu sesi audit dan mengembalikan session_id yang tersimpan."""
    session_id = validasi_session_id(str(session["session_id"]))
    init_db(db_path)
    file_names = json.dumps(list(session.get("file_names", [])), ensure_ascii=False)
    created_at = str(session.get("created_at") or waktu_sekarang())
    periode_target = str(session.get("periode_target") or "")

    with sqlite3.connect(_siapkan_path(db_path)) as koneksi:
        koneksi.execute(
            """
            INSERT OR REPLACE INTO audit_sessions (
                session_id, created_at, file_names, periode_target,
                total_rows, valid_rows, error_rows
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                created_at,
                file_names,
                periode_target,
                int(session.get("total_rows", 0)),
                int(session.get("valid_rows", 0)),
                int(session.get("error_rows", 0)),
            ),
        )
    return session_id


def _baris_ke_sesi(baris: sqlite3.Row) -> dict[str, Any]:
    """Mengubah satu baris SQLite menjadi dictionary sesi dengan file_names terurai."""
    return {
        "session_id": baris["session_id"],
        "created_at": baris["created_at"],
        "file_names": json.loads(baris["file_names"]),
        "periode_target": baris["periode_target"],
        "total_rows": baris["total_rows"],
        "valid_rows": baris["valid_rows"],
        "error_rows": baris["error_rows"],
    }


def baca_sesi(
    session_id: str,
    db_path: str | Path = "storage/audit.db",
) -> dict[str, Any] | None:
    """Membaca satu sesi berdasarkan UUID4; None bila tidak ditemukan."""
    session_id_baku = validasi_session_id(session_id)
    init_db(db_path)
    with sqlite3.connect(_siapkan_path(db_path)) as koneksi:
        koneksi.row_factory = sqlite3.Row
        baris = koneksi.execute(
            "SELECT * FROM audit_sessions WHERE session_id = ?",
            (session_id_baku,),
        ).fetchone()
    return None if baris is None else _baris_ke_sesi(baris)


def baca_riwayat(
    db_path: str | Path = "storage/audit.db",
    batas: int | None = None,
) -> list[dict[str, Any]]:
    """Membaca daftar sesi terbaru lebih dulu, dengan batas opsional."""
    init_db(db_path)
    query = """
        SELECT * FROM audit_sessions
        ORDER BY created_at DESC, rowid DESC
    """
    parameter: tuple[Any, ...] = ()
    if batas is not None:
        query += " LIMIT ?"
        parameter = (int(batas),)

    with sqlite3.connect(_siapkan_path(db_path)) as koneksi:
        koneksi.row_factory = sqlite3.Row
        baris = koneksi.execute(query, parameter).fetchall()
    return [_baris_ke_sesi(item) for item in baris]


def folder_uploads(session_id: str, dasar: str | Path = "storage") -> Path:
    """Membuat dan mengembalikan folder unggahan untuk satu sesi."""
    tujuan = Path(dasar) / "uploads" / validasi_session_id(session_id)
    tujuan.mkdir(parents=True, exist_ok=True)
    return tujuan


def folder_sesi(session_id: str, dasar: str | Path = "storage") -> Path:
    """Membuat dan mengembalikan folder artefak hasil untuk satu sesi."""
    tujuan = Path(dasar) / "sessions" / validasi_session_id(session_id)
    tujuan.mkdir(parents=True, exist_ok=True)
    return tujuan


def siapkan_folder_sesi(
    session_id: str,
    dasar: str | Path = "storage",
) -> dict[str, Path]:
    """Menyiapkan kedua folder sesi dan mengembalikan keduanya."""
    return {
        "uploads": folder_uploads(session_id, dasar),
        "sessions": folder_sesi(session_id, dasar),
    }


def _nama_artefak(nama: str) -> str:
    """Mengambil nama berkas artefak tanpa komponen path."""
    hasil = Path(str(nama)).name
    if hasil in ("", ".", ".."):
        raise ValueError("Nama artefak tidak valid")
    return hasil


def simpan_file_unggahan(
    session_id: str,
    nama_asli: str,
    isi: bytes,
    dasar: str | Path = "storage",
) -> Path:
    """Menyimpan unggahan dengan nama UUID dan memeriksa ekstensi serta ukuran."""
    ekstensi = Path(str(nama_asli)).suffix.lower()
    if ekstensi not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Format file '{nama_asli}' tidak didukung. Gunakan .xlsx atau .csv.")
    if not isi:
        raise ValueError("File kosong.")
    if len(isi) > MAX_FILE_BYTES:
        raise ValueError("Ukuran file melebihi batas 25 MB.")

    tujuan = folder_uploads(session_id, dasar) / f"{uuid.uuid4().hex}{ekstensi}"
    tujuan.write_bytes(isi)
    return tujuan


def simpan_artefak_sesi(
    session_id: str,
    nama: str,
    isi: str | bytes,
    dasar: str | Path = "storage",
) -> Path:
    """Menulis artefak sesi seperti `kpi.json` atau berkas ekspor."""
    tujuan = folder_sesi(session_id, dasar) / _nama_artefak(nama)
    if isinstance(isi, str):
        tujuan.write_text(isi, encoding="utf-8")
    else:
        tujuan.write_bytes(isi)
    return tujuan


def baca_artefak_sesi(
    session_id: str,
    nama: str,
    dasar: str | Path = "storage",
) -> Path:
    """Mengembalikan path artefak sesi setelah memvalidasi UUID dan nama berkas."""
    tujuan = folder_sesi(session_id, dasar) / _nama_artefak(nama)
    if not tujuan.is_file():
        raise FileNotFoundError("Artefak sesi tidak ditemukan")
    return tujuan


def simpan_dataframe_sesi(
    session_id: str,
    nama: str,
    df: pd.DataFrame,
    dasar: str | Path = "storage",
) -> Path:
    """Menyimpan DataFrame sesi sebagai CSV di folder sesi."""
    nama_aman = _nama_artefak(nama)
    if not nama_aman.endswith(".csv"):
        nama_aman += ".csv"
    tujuan = folder_sesi(session_id, dasar) / nama_aman
    df.to_csv(tujuan, index=False)
    return tujuan


def baca_dataframe_sesi(
    session_id: str,
    nama: str,
    dasar: str | Path = "storage",
) -> pd.DataFrame:
    """Membaca CSV artefak sesi sebagai DataFrame dengan semua nilai sebagai teks."""
    tujuan = baca_artefak_sesi(session_id, nama, dasar)
    return pd.read_csv(tujuan, dtype=object, keep_default_na=True)
