"""Pengujian backend.database."""

from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from backend.database import (
    baca_artefak_sesi,
    baca_dataframe_sesi,
    baca_riwayat,
    baca_sesi,
    folder_sesi,
    folder_uploads,
    init_db,
    siapkan_folder_sesi,
    simpan_artefak_sesi,
    simpan_dataframe_sesi,
    simpan_file_unggahan,
    simpan_sesi,
    validasi_session_id,
)


def _sesi(session_id: str, created_at: str, nama_file: str = "a.xlsx") -> dict[str, Any]:
    return {
        "session_id": session_id,
        "created_at": created_at,
        "file_names": [nama_file, "b.csv"],
        "periode_target": "2026-10",
        "total_rows": 10,
        "valid_rows": 8,
        "error_rows": 2,
    }


def test_init_db_membuat_tabel(tmp_path: Path) -> None:
    """Memastikan tabel audit_sessions dibuat beserta kolom sesuai PRD."""
    db = tmp_path / "bertingkat" / "audit.db"

    init_db(db)

    with sqlite3.connect(db) as koneksi:
        kolom = [baris[1] for baris in koneksi.execute("PRAGMA table_info(audit_sessions)")]
    assert kolom == [
        "session_id",
        "created_at",
        "file_names",
        "periode_target",
        "total_rows",
        "valid_rows",
        "error_rows",
    ]


def test_simpan_dan_baca_sesi(tmp_path: Path) -> None:
    """Memastikan sesi tersimpan utuh dan file_names kembali menjadi list."""
    db = tmp_path / "audit.db"
    session_id = str(uuid.uuid4())
    sesi = _sesi(session_id, "2026-11-30T09:15:00+07:00")

    assert simpan_sesi(sesi, db) == session_id
    assert baca_sesi(session_id, db) == sesi
    assert baca_riwayat(db) == [sesi]


def test_created_at_default_memakai_offset_wib(tmp_path: Path) -> None:
    """Memastikan created_at otomatis memakai offset +07:00."""
    db = tmp_path / "audit.db"
    session_id = str(uuid.uuid4())
    sesi = _sesi(session_id, "2026-11-30T09:15:00+07:00")
    sesi.pop("created_at")

    simpan_sesi(sesi, db)

    assert baca_sesi(session_id, db)["created_at"].endswith("+07:00")


def test_riwayat_terbaru_dulu(tmp_path: Path) -> None:
    """Memastikan riwayat diurutkan dari created_at terbaru."""
    db = tmp_path / "audit.db"
    lama = _sesi(str(uuid.uuid4()), "2026-11-29T09:15:00+07:00", "lama.xlsx")
    baru = _sesi(str(uuid.uuid4()), "2026-11-30T09:15:00+07:00", "baru.xlsx")

    simpan_sesi(lama, db)
    simpan_sesi(baru, db)

    assert [item["session_id"] for item in baca_riwayat(db)] == [
        baru["session_id"],
        lama["session_id"],
    ]
    assert len(baca_riwayat(db, batas=1)) == 1


@pytest.mark.parametrize(
    "nilai",
    [
        "bukan-uuid",
        "../audit.db",
        "' OR 1=1 --",
        str(uuid.uuid1()),
        "",
    ],
)
def test_validasi_session_id_menolak_nilai_tidak_valid(nilai: str) -> None:
    """Memastikan session_id bukan UUID4 ditolak sebelum dipakai."""
    with pytest.raises(ValueError):
        validasi_session_id(nilai)


def test_validasi_session_id_huruf_besar() -> None:
    """Memastikan UUID4 huruf besar diterima dan dikembalikan huruf kecil."""
    session_id = str(uuid.uuid4())

    assert validasi_session_id(session_id.upper()) == session_id


def test_folder_sesi_memakai_uuid(tmp_path: Path) -> None:
    """Memastikan folder sesi dibuat di bawah UUID tervalidasi."""
    session_id = str(uuid.uuid4())

    folder = siapkan_folder_sesi(session_id, tmp_path)

    assert folder["uploads"] == tmp_path / "uploads" / session_id
    assert folder["sessions"] == tmp_path / "sessions" / session_id
    assert folder["uploads"].is_dir()
    assert folder["sessions"].is_dir()
    with pytest.raises(ValueError):
        folder_uploads("../../audit.db", tmp_path)
    with pytest.raises(ValueError):
        folder_sesi("bukan-uuid", tmp_path)


def test_simpan_file_unggahan_memakai_nama_acak(tmp_path: Path) -> None:
    """Memastikan unggahan disimpan dengan nama UUID dan ekstensi asli."""
    session_id = str(uuid.uuid4())
    isi = b"id_pelanggan,nama\nNX-1,Contoh\n"

    tujuan = simpan_file_unggahan(session_id, "../../data.csv", isi, tmp_path)

    assert tujuan.parent == folder_uploads(session_id, tmp_path)
    assert tujuan.suffix == ".csv"
    assert tujuan.name != "data.csv"
    assert tujuan.read_bytes() == isi
    with pytest.raises(ValueError):
        simpan_file_unggahan(session_id, "virus.exe", isi, tmp_path)
    with pytest.raises(ValueError):
        simpan_file_unggahan(session_id, "kosong.csv", b"", tmp_path)


def test_simpan_file_unggahan_menolak_ukuran_lebih_besar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Memastikan batas ukuran diperiksa sebelum menulis berkas."""
    monkeypatch.setattr("backend.database.MAX_FILE_BYTES", 4)
    session_id = str(uuid.uuid4())

    with pytest.raises(ValueError):
        simpan_file_unggahan(session_id, "besar.csv", b"12345", tmp_path)


def test_artefak_sesi_putar_balik(tmp_path: Path) -> None:
    """Memastikan artefak teks dan biner dapat dibaca kembali dari folder sesi."""
    session_id = str(uuid.uuid4())

    teks = simpan_artefak_sesi(session_id, "../kpi.json", '{"N_total": 574}', tmp_path)
    biner = simpan_artefak_sesi(session_id, "laporan.xlsx", b"PK\x03\x04", tmp_path)

    assert teks.parent == folder_sesi(session_id, tmp_path)
    assert teks.name == "kpi.json"
    assert baca_artefak_sesi(session_id, "kpi.json", tmp_path).read_text(
        encoding="utf-8"
    ) == '{"N_total": 574}'
    assert baca_artefak_sesi(session_id, "laporan.xlsx", tmp_path).read_bytes() == b"PK\x03\x04"
    assert biner.is_file()
    with pytest.raises(FileNotFoundError):
        baca_artefak_sesi(session_id, "tidak_ada.json", tmp_path)


def test_dataframe_sesi_putar_balik(tmp_path: Path) -> None:
    """Memastikan CSV sesi dibaca kembali sebagai DataFrame tanpa mengubah isi."""
    session_id = str(uuid.uuid4())
    df = pd.DataFrame([
        {"id_pelanggan": "NX-1", "nama_pelanggan": "Contoh"},
        {"id_pelanggan": "NX-2", "nama_pelanggan": "Rp 350.000"},
    ])

    simpan_dataframe_sesi(session_id, "valid_pelanggan", df, tmp_path)

    hasil = baca_dataframe_sesi(session_id, "valid_pelanggan.csv", tmp_path)

    assert list(hasil.columns) == ["id_pelanggan", "nama_pelanggan"]
    assert hasil["nama_pelanggan"].tolist() == ["Contoh", "Rp 350.000"]
