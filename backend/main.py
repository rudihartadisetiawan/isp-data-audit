"""Aplikasi FastAPI untuk Nexa Data Audit."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from backend.core.analyzer import hitung_kpi
from backend.core.cleaner import clean_dataframe
from backend.core.exporter import (
    ekspor_data_perlu_revisi,
    ekspor_laporan_operasional,
    ekspor_template,
)
from backend.core.config import KODE_ATURAN_URUTAN
from backend.core.ingester import IngestError, ingest_files
from backend.core.validator import validasi_entitas
from backend.database import (
    baca_dataframe_sesi,
    baca_riwayat,
    baca_sesi,
    folder_sesi,
    simpan_artefak_sesi,
    simpan_dataframe_sesi,
    simpan_file_unggahan,
    simpan_sesi,
    validasi_session_id,
    waktu_sekarang,
)
from backend.schemas import (
    FileRingkas,
    HasilAuditResponse,
    KpiFilterResponse,
    PreflightResponse,
    Ringkasan,
    RiwayatItem,
)

app = FastAPI(title="Nexa Data Audit", version="1.0.0")
STORAGE_BASE = Path("storage")
DB_PATH = STORAGE_BASE / "audit.db"
SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_data"
BATAS_KARANTINA_RESPON = 500
URUTAN_ENTITAS = ("pelanggan", "gangguan", "billing")
SAMPLE_FILES = (
    "pelanggan_area.xlsx",
    "pelanggan_tambahan.xlsx",
    "log_gangguan_noc.csv",
    "rekap_billing.xlsx",
)


def _periode_tersedia(datasets: dict[str, pd.DataFrame]) -> list[str]:
    """Mengambil daftar periode tagihan unik yang berhasil dibaca."""
    billing = datasets.get("billing")
    if billing is None or "periode_tagihan" not in billing.columns:
        return []
    nilai = billing["periode_tagihan"].dropna().astype(str).str.strip()
    nilai = nilai[nilai.ne("")]
    return sorted(nilai.unique().tolist())


def _catatan_preflight(hasil_ingest: dict[str, Any]) -> list[str]:
    """Menyusun catatan hasil pre-flight dengan bahasa Indonesia sehari-hari."""
    catatan: list[str] = []
    if not any(item["entitas"] for item in hasil_ingest["files_summary"]):
        catatan.append("Belum ada tabel yang dikenali dari file yang diunggah.")
    for item in hasil_ingest["kolom_wajib_hilang"]:
        daftar = ", ".join(item["kolom_hilang"])
        catatan.append(
            f"Kolom wajib hilang pada {item['file']} ({item['entitas']}): {daftar}."
        )
    return catatan


def _nilai_json(nilai: Any) -> Any:
    """Mengubah nilai Pandas menjadi nilai yang aman dikirim sebagai JSON."""
    if nilai is None:
        return None
    if isinstance(nilai, pd.Timestamp):
        return nilai.isoformat()
    if not isinstance(nilai, (list, tuple, dict)) and pd.isna(nilai):
        return None
    if hasattr(nilai, "item"):
        return nilai.item()
    return nilai


def _ringkasan_audit(
    bersih: dict[str, pd.DataFrame],
    validasi: dict[str, dict[str, pd.DataFrame]],
) -> dict[str, Any]:
    """Menyusun ringkasan jumlah baris dan pelanggaran per aturan."""
    per_entitas: dict[str, dict[str, int]] = {}
    per_aturan = {kode: 0 for kode in KODE_ATURAN_URUTAN}
    for entitas in URUTAN_ENTITAS:
        karantina = validasi[entitas]["karantina"]
        per_entitas[entitas] = {
            "masuk": int(len(bersih.get(entitas, pd.DataFrame()))),
            "valid": int(len(validasi[entitas]["valid"])),
            "karantina": int(len(karantina)),
        }
        if "kode_aturan" not in karantina.columns:
            continue
        for kode in karantina["kode_aturan"].fillna("").astype(str):
            for potongan in kode.split("; "):
                if potongan in per_aturan:
                    per_aturan[potongan] += 1

    return {
        "total_baris": sum(item["masuk"] for item in per_entitas.values()),
        "valid": sum(item["valid"] for item in per_entitas.values()),
        "karantina": sum(item["karantina"] for item in per_entitas.values()),
        "per_entitas": per_entitas,
        "per_aturan": per_aturan,
    }


def _daftar_karantina(
    validasi: dict[str, dict[str, pd.DataFrame]],
) -> list[dict[str, Any]]:
    """Menggabungkan seluruh baris karantina menjadi daftar siap JSON."""
    hasil: list[dict[str, Any]] = []
    for entitas in URUTAN_ENTITAS:
        karantina = validasi[entitas]["karantina"]
        for _, baris in karantina.iterrows():
            item: dict[str, Any] = {"entitas": entitas}
            for kolom, nilai in baris.items():
                item[str(kolom)] = _nilai_json(nilai)
            hasil.append(item)
    return hasil


def _grafik_dari_kpi(kpi: dict[str, Any]) -> dict[str, Any]:
    """Memisahkan bagian KPI yang dipakai grafik frontend."""
    return {
        kunci: kpi.get(kunci, {})
        for kunci in ("distribusi_penyebab", "per_wilayah", "per_layanan", "tren_harian")
    }


def _filter_tersedia(kpi: dict[str, Any]) -> dict[str, list[str]]:
    """Mengambil nilai filter wilayah dan layanan yang tersedia."""
    return {
        "wilayah": sorted((kpi.get("per_wilayah") or {}).keys()),
        "layanan": sorted((kpi.get("per_layanan") or {}).keys()),
    }


def _simpan_artefak_hasil(
    session_id: str,
    hasil_ingest: dict[str, Any],
    validasi: dict[str, dict[str, pd.DataFrame]],
    ringkasan: dict[str, Any],
    kpi: dict[str, Any],
    grafik: dict[str, Any],
    filter_tersedia: dict[str, list[str]],
    dibuat_pada: str,
    periode_target: str,
    nama_file: list[str],
) -> None:
    """Menyimpan CSV dan JSON hasil audit agar ekspor tetap bekerja setelah restart."""
    for entitas in URUTAN_ENTITAS:
        simpan_dataframe_sesi(
            session_id,
            f"valid_{entitas}",
            validasi[entitas]["valid"],
            STORAGE_BASE,
        )
        simpan_dataframe_sesi(
            session_id,
            f"karantina_{entitas}",
            validasi[entitas]["karantina"],
            STORAGE_BASE,
        )
        mentah = hasil_ingest["raw_datasets"].get(entitas)
        if mentah is not None:
            simpan_dataframe_sesi(session_id, f"mentah_{entitas}", mentah, STORAGE_BASE)

    simpan_artefak_sesi(
        session_id,
        "kpi.json",
        json.dumps(kpi, ensure_ascii=False, default=str),
        STORAGE_BASE,
    )
    simpan_artefak_sesi(
        session_id,
        "hasil.json",
        json.dumps(
            {
                "session_id": session_id,
                "dibuat_pada": dibuat_pada,
                "periode_target": periode_target,
                "file_names": nama_file,
                "ringkasan": ringkasan,
                "grafik": grafik,
                "filter_tersedia": filter_tersedia,
            },
            ensure_ascii=False,
            default=str,
        ),
        STORAGE_BASE,
    )


@app.post("/api/audit/preflight", response_model=PreflightResponse)
async def preflight(files: list[UploadFile] = File(...)) -> PreflightResponse:
    """Memeriksa struktur file unggahan tanpa menjalankan audit penuh."""
    if not files:
        raise HTTPException(status_code=400, detail="Belum ada file yang diunggah.")

    sesi_sementara = str(uuid.uuid4())
    with TemporaryDirectory() as folder:
        daftar_file: list[tuple[Path, str]] = []
        for berkas in files:
            isi = await berkas.read()
            try:
                tujuan = simpan_file_unggahan(
                    sesi_sementara,
                    berkas.filename or "",
                    isi,
                    folder,
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            daftar_file.append((tujuan, berkas.filename or tujuan.name))
        try:
            hasil_ingest = ingest_files(daftar_file)
        except IngestError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    bersih = {
        entitas: clean_dataframe(df)
        for entitas, df in hasil_ingest["datasets"].items()
    }
    is_ready = bool(
        any(item["entitas"] for item in hasil_ingest["files_summary"])
    ) and not hasil_ingest["kolom_wajib_hilang"]

    return PreflightResponse(
        files_summary=[FileRingkas(**item) for item in hasil_ingest["files_summary"]],
        periode_tersedia=_periode_tersedia(bersih),
        is_ready=is_ready,
        catatan=_catatan_preflight(hasil_ingest),
    )


async def _simpan_unggahan_sesi(
    files: list[UploadFile],
    session_id: str,
) -> tuple[list[str], list[tuple[Path, str]]]:
    """Menyimpan unggahan dengan nama UUID dan mengembalikan nama aslinya."""
    nama_file: list[str] = []
    daftar_file: list[tuple[Path, str]] = []
    for berkas in files:
        isi = await berkas.read()
        try:
            tujuan = simpan_file_unggahan(
                session_id,
                berkas.filename or "",
                isi,
                STORAGE_BASE,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        nama_asli = berkas.filename or tujuan.name
        nama_file.append(nama_asli)
        daftar_file.append((tujuan, nama_asli))
    return nama_file, daftar_file


def _baca_unggahan(daftar_file: list[tuple[Path, str]]) -> dict[str, Any]:
    """Membaca unggahan menjadi dataset mentah yang dikenali."""
    try:
        return ingest_files(daftar_file)
    except IngestError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _tolak_jika_tidak_siap(hasil_ingest: dict[str, Any]) -> None:
    """Menolak unggahan dengan kolom wajib hilang atau tanpa entitas dikenali."""
    if hasil_ingest["kolom_wajib_hilang"] or not any(
        item["entitas"] for item in hasil_ingest["files_summary"]
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "catatan": _catatan_preflight(hasil_ingest),
                "kolom_wajib_hilang": hasil_ingest["kolom_wajib_hilang"],
            },
        )


def _hitung_hasil_audit(
    hasil_ingest: dict[str, Any],
    periode_target: str | None,
) -> dict[str, Any]:
    """Menjalankan clean, validate, dan analyze lalu merangkum hasilnya."""
    bersih = {
        entitas: clean_dataframe(df)
        for entitas, df in hasil_ingest["datasets"].items()
    }
    daftar_periode = _periode_tersedia(bersih)
    periode_efektif = (periode_target or "").strip()
    if not periode_efektif and daftar_periode:
        periode_efektif = daftar_periode[-1]

    validasi = {
        entitas: validasi_entitas(
            bersih.get(entitas, pd.DataFrame()),
            entitas,
            df_billing=bersih.get("billing"),
            periode_target=periode_efektif or None,
        )
        for entitas in URUTAN_ENTITAS
    }
    ringkasan_data = _ringkasan_audit(bersih, validasi)
    master_semua = pd.concat(
        [validasi["pelanggan"]["valid"], validasi["pelanggan"]["karantina"]],
        ignore_index=True,
    )
    kpi = hitung_kpi(validasi["gangguan"]["valid"], df_master=master_semua)
    return {
        "bersih": bersih,
        "validasi": validasi,
        "ringkasan": ringkasan_data,
        "periode_efektif": periode_efektif,
        "kpi": kpi,
        "grafik": _grafik_dari_kpi(kpi),
        "filter_tersedia": _filter_tersedia(kpi),
        "daftar_karantina": _daftar_karantina(validasi),
    }


def _simpan_hasil_audit(
    session_id: str,
    dibuat_pada: str,
    hasil_ingest: dict[str, Any],
    nama_file: list[str],
    periode_target: str | None,
) -> HasilAuditResponse:
    """Menyusun respons audit, menyimpan artefak, dan mencatat sesi ke SQLite."""
    _tolak_jika_tidak_siap(hasil_ingest)
    hitungan = _hitung_hasil_audit(hasil_ingest, periode_target)
    daftar_karantina = hitungan["daftar_karantina"]
    ringkasan_data = hitungan["ringkasan"]

    hasil = HasilAuditResponse(
        session_id=session_id,
        dibuat_pada=dibuat_pada,
        periode_target=hitungan["periode_efektif"],
        ringkasan=Ringkasan(**ringkasan_data),
        karantina=daftar_karantina[:BATAS_KARANTINA_RESPON],
        karantina_total=len(daftar_karantina),
        karantina_terpotong=len(daftar_karantina) > BATAS_KARANTINA_RESPON,
        kpi=hitungan["kpi"],
        grafik=hitungan["grafik"],
        filter_tersedia=hitungan["filter_tersedia"],
    )

    _simpan_artefak_hasil(
        session_id,
        hasil_ingest,
        hitungan["validasi"],
        ringkasan_data,
        hitungan["kpi"],
        hitungan["grafik"],
        hitungan["filter_tersedia"],
        dibuat_pada,
        hitungan["periode_efektif"],
        nama_file,
    )
    simpan_sesi(
        {
            "session_id": session_id,
            "created_at": dibuat_pada,
            "file_names": nama_file,
            "periode_target": hitungan["periode_efektif"],
            "total_rows": ringkasan_data["total_baris"],
            "valid_rows": ringkasan_data["valid"],
            "error_rows": ringkasan_data["karantina"],
        },
        DB_PATH,
    )
    return hasil


@app.post("/api/audit/process", response_model=HasilAuditResponse)
async def proses_audit(
    files: list[UploadFile] = File(...),
    periode_target: str | None = Form(None),
) -> HasilAuditResponse:
    """Menjalankan pipeline audit penuh dan menyimpan hasilnya sebagai sesi."""
    if not files:
        raise HTTPException(status_code=400, detail="Belum ada file yang diunggah.")

    session_id = str(uuid.uuid4())
    dibuat_pada = waktu_sekarang()
    nama_file, daftar_file = await _simpan_unggahan_sesi(files, session_id)
    hasil_ingest = _baca_unggahan(daftar_file)
    return _simpan_hasil_audit(
        session_id, dibuat_pada, hasil_ingest, nama_file, periode_target
    )


def _simpan_sample_sesi(
    session_id: str,
) -> tuple[list[str], list[tuple[Path, str]]]:
    """Menyalin berkas sampel ke folder unggahan sesi dengan nama UUID."""
    nama_file: list[str] = []
    daftar_file: list[tuple[Path, str]] = []
    for nama in SAMPLE_FILES:
        sumber = SAMPLE_DIR / nama
        if not sumber.is_file():
            raise HTTPException(status_code=404, detail="Data sampel tidak ditemukan.")
        try:
            tujuan = simpan_file_unggahan(
                session_id,
                nama,
                sumber.read_bytes(),
                STORAGE_BASE,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        nama_file.append(nama)
        daftar_file.append((tujuan, nama))
    return nama_file, daftar_file


@app.post("/api/audit/sample", response_model=HasilAuditResponse)
def proses_sample() -> HasilAuditResponse:
    """Menjalankan pipeline audit penuh pada berkas contoh yang disediakan."""
    session_id = str(uuid.uuid4())
    dibuat_pada = waktu_sekarang()
    nama_file, daftar_file = _simpan_sample_sesi(session_id)
    hasil_ingest = _baca_unggahan(daftar_file)
    return _simpan_hasil_audit(session_id, dibuat_pada, hasil_ingest, nama_file, None)


@app.get("/api/template/download")
def unduh_template() -> FileResponse:
    """Mengunduh template Excel tiga sheet untuk pembuatan data baru."""
    tujuan = STORAGE_BASE / "exports" / "Template_Operasional_Nexa.xlsx"
    ekspor_template(tujuan)
    return FileResponse(
        tujuan,
        filename="Template_Operasional_Nexa.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def _perbaiki_flag_csv(df: pd.DataFrame) -> pd.DataFrame:
    """Mengubah flag booleans dari CSV menjadi nilai bool asli."""
    kolom = "_gagal_parse_biaya_langganan"
    if kolom in df.columns:
        df[kolom] = df[kolom].astype(str).str.strip().str.lower().eq("true")
    return df


def _data_valid_sesi(session_id: str) -> dict[str, pd.DataFrame]:
    """Mengambil seluruh DataFrame valid dari artefak sesi."""
    if baca_sesi(session_id, DB_PATH) is None:
        raise HTTPException(status_code=404, detail="Sesi tidak ditemukan.")
    data_valid: dict[str, pd.DataFrame] = {}
    for entitas in URUTAN_ENTITAS:
        try:
            df = baca_dataframe_sesi(
                session_id, f"valid_{entitas}.csv", STORAGE_BASE
            )
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=404, detail="Hasil sesi tidak ditemukan."
            ) from exc
        data_valid[entitas] = _perbaiki_flag_csv(df)
    return data_valid


def _data_audit_sesi(session_id: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Mengambil tiket valid dan Master pelanggan dari artefak sesi."""
    data_valid = _data_valid_sesi(session_id)
    try:
        pelanggan_karantina = baca_dataframe_sesi(
            session_id, "karantina_pelanggan.csv", STORAGE_BASE
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Hasil sesi tidak ditemukan.") from exc
    master = pd.concat(
        [data_valid["pelanggan"], _perbaiki_flag_csv(pelanggan_karantina)],
        ignore_index=True,
    )
    return data_valid["gangguan"], master


def _info_filter(
    wilayah: str | None,
    layanan: str | None,
) -> dict[str, str]:
    """Menyusun keterangan filter yang dipakai pada laporan."""
    hasil: dict[str, str] = {}
    if wilayah and wilayah.strip():
        hasil["wilayah"] = wilayah.strip()
    if layanan and layanan.strip():
        hasil["layanan"] = layanan.strip()
    return hasil


@app.get("/api/audit/{session_id}/kpi", response_model=KpiFilterResponse)
def kpi_tersaring(
    session_id: str,
    wilayah: str | None = Query(None),
    layanan: str | None = Query(None),
) -> KpiFilterResponse:
    """Mengembalikan KPI dan grafik sesi setelah filter opsional diterapkan."""
    try:
        id_sesi = validasi_session_id(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Sesi tidak ditemukan.") from exc

    gangguan, master = _data_audit_sesi(id_sesi)
    kpi = hitung_kpi(
        gangguan,
        master,
        wilayah=(wilayah or "").strip() or None,
        layanan=(layanan or "").strip() or None,
    )
    return KpiFilterResponse(kpi=kpi, grafik=_grafik_dari_kpi(kpi))


def _data_mentah_opsional(session_id: str, entitas: str) -> pd.DataFrame | None:
    """Membaca data mentah sesi bila artefaknya tersedia."""
    try:
        return baca_dataframe_sesi(
            session_id, f"mentah_{entitas}.csv", STORAGE_BASE
        )
    except FileNotFoundError:
        return None


def _data_karantina_sesi(
    session_id: str,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Mengambil seluruh karantina dan data mentah dari artefak sesi."""
    if baca_sesi(session_id, DB_PATH) is None:
        raise HTTPException(status_code=404, detail="Sesi tidak ditemukan.")
    karantina: dict[str, pd.DataFrame] = {}
    data_mentah: dict[str, pd.DataFrame] = {}
    for entitas in URUTAN_ENTITAS:
        try:
            karantina[entitas] = baca_dataframe_sesi(
                session_id, f"karantina_{entitas}.csv", STORAGE_BASE
            )
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=404, detail="Hasil sesi tidak ditemukan."
            ) from exc
        mentah = _data_mentah_opsional(session_id, entitas)
        if mentah is not None:
            data_mentah[entitas] = mentah
    return karantina, data_mentah


@app.get("/api/audit/{session_id}/export-invalid")
def ekspor_invalid(session_id: str) -> FileResponse:
    """Mengunduh berkas Excel berisi seluruh baris yang perlu diperbaiki."""
    try:
        id_sesi = validasi_session_id(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Sesi tidak ditemukan.") from exc

    karantina, data_mentah = _data_karantina_sesi(id_sesi)
    tujuan = folder_sesi(id_sesi, STORAGE_BASE) / "Data_Perlu_Revisi.xlsx"
    ekspor_data_perlu_revisi(karantina, tujuan, data_mentah)
    return FileResponse(
        tujuan,
        filename="Data_Perlu_Revisi.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.get("/api/audit/{session_id}/export-report")
def ekspor_laporan(
    session_id: str,
    wilayah: str | None = Query(None),
    layanan: str | None = Query(None),
) -> FileResponse:
    """Mengunduh laporan operasional Excel dengan filter wilayah/layanan."""
    try:
        id_sesi = validasi_session_id(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Sesi tidak ditemukan.") from exc

    info = _info_filter(wilayah, layanan)
    data_valid = _data_valid_sesi(id_sesi)
    karantina, _ = _data_karantina_sesi(id_sesi)
    karantina["pelanggan"] = _perbaiki_flag_csv(karantina["pelanggan"])
    master = pd.concat(
        [data_valid["pelanggan"], karantina["pelanggan"]],
        ignore_index=True,
    )
    kpi = hitung_kpi(
        data_valid["gangguan"],
        master,
        wilayah=info.get("wilayah"),
        layanan=info.get("layanan"),
    )
    tujuan = folder_sesi(id_sesi, STORAGE_BASE) / "Laporan_Operasional_Nexa.xlsx"
    ekspor_laporan_operasional(kpi, data_valid, karantina, tujuan, info)
    return FileResponse(
        tujuan,
        filename="Laporan_Operasional_Nexa.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.get("/api/history", response_model=list[RiwayatItem])
def riwayat_audit() -> list[RiwayatItem]:
    """Mengembalikan maksimal 20 sesi terbaru dari SQLite."""
    return [RiwayatItem(**item) for item in baca_riwayat(DB_PATH, batas=20)]


@app.get("/", response_class=HTMLResponse)
def halaman_utama() -> HTMLResponse:
    """Menampilkan halaman utama minimal dan tautan dokumentasi API."""
    return HTMLResponse(
        """<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Nexa Data Audit</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 3rem auto; max-width: 46rem; padding: 0 1rem; }
    h1 { font-size: 2rem; }
    li { margin-bottom: 0.4rem; }
    a { color: #1d4ed8; }
  </style>
</head>
<body>
  <h1>Nexa Data Audit</h1>
  <p>API audit data ISP berjalan di mesin lokal.</p>
  <p><a href="/docs">Buka dokumentasi API interaktif</a></p>
  <h2>Endpoint tersedia</h2>
  <ul>
    <li><code>POST /api/audit/preflight</code> — periksa struktur berkas</li>
    <li><code>POST /api/audit/process</code> — jalankan audit dari unggahan</li>
    <li><code>POST /api/audit/sample</code> — jalankan audit pada data contoh</li>
    <li><code>GET /api/audit/&#123;session_id&#125;/kpi</code> — lihat KPI dan grafik</li>
    <li><code>GET /api/audit/&#123;session_id&#125;/export-invalid</code> — unduh data perlu revisi</li>
    <li><code>GET /api/audit/&#123;session_id&#125;/export-report</code> — unduh laporan operasional</li>
    <li><code>GET /api/template/download</code> — unduh template Excel</li>
    <li><code>GET /api/history</code> — lihat riwayat audit</li>
  </ul>
</body>
</html>"""
    )
