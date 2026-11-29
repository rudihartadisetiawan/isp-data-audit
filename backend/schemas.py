"""Model Pydantic untuk respons API Nexa Data Audit."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class FileRingkas(BaseModel):
    """Ringkasan satu tabel hasil pembacaan file."""

    file: str
    sheet: str
    entitas: str | None
    jumlah_baris: int
    kolom_ditemukan: list[str]
    kolom_hilang: list[str]


class PreflightResponse(BaseModel):
    """Hasil pemeriksaan struktur berkas sebelum audit penuh."""

    files_summary: list[FileRingkas]
    periode_tersedia: list[str]
    is_ready: bool
    catatan: list[str]


class RiwayatItem(BaseModel):
    """Satu baris riwayat sesi audit dari SQLite."""

    session_id: str
    created_at: str
    file_names: list[str]
    periode_target: str
    total_rows: int
    valid_rows: int
    error_rows: int


class Ringkasan(BaseModel):
    """Statistik baris masuk, valid, karantina, dan pelanggaran per aturan."""

    total_baris: int
    valid: int
    karantina: int
    per_entitas: dict[str, dict[str, int]]
    per_aturan: dict[str, int]


class KpiFilterResponse(BaseModel):
    """KPI dan data grafik setelah filter wilayah/layanan diterapkan."""

    kpi: dict[str, Any]
    grafik: dict[str, Any]


class HasilAuditResponse(BaseModel):
    """Hasil lengkap satu sesi audit yang siap ditampilkan frontend."""

    session_id: str
    dibuat_pada: str
    periode_target: str
    ringkasan: Ringkasan
    karantina: list[dict[str, Any]]
    karantina_total: int
    karantina_terpotong: bool
    kpi: dict[str, Any]
    grafik: dict[str, Any]
    filter_tersedia: dict[str, list[str]]
