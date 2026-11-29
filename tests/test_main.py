"""Pengujian endpoint FastAPI Nexa Data Audit."""

from __future__ import annotations

import io
import json
import uuid
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient
from openpyxl import load_workbook

import backend.main as modul_main
from backend.database import baca_riwayat, folder_sesi, simpan_sesi
from backend.main import app

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_data"
URUTAN_FILE: tuple[str, ...] = (
    "pelanggan_area.xlsx",
    "pelanggan_tambahan.xlsx",
    "log_gangguan_noc.csv",
    "rekap_billing.xlsx",
)
client = TestClient(app)


def _excel_bytes(df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False)
    return buffer.getvalue()


def _arahkan_penyimpanan(tmp_path: Path, monkeypatch: object) -> Path:
    storage = tmp_path / "storage"
    monkeypatch.setattr(modul_main, "STORAGE_BASE", storage)
    monkeypatch.setattr(modul_main, "DB_PATH", storage / "audit.db")
    return storage


def _proses_sample(tmp_path: Path, monkeypatch: object) -> dict[str, object]:
    _arahkan_penyimpanan(tmp_path, monkeypatch)
    berkas = [
        ("files", (nama, (SAMPLE_DIR / nama).read_bytes(), "application/octet-stream"))
        for nama in URUTAN_FILE
    ]
    respons = client.post(
        "/api/audit/process",
        files=berkas,
        data={"periode_target": "2026-10"},
    )
    assert respons.status_code == 200
    return respons.json()


def test_preflight_sample_data() -> None:
    """Memastikan pre-flight empat file sampel siap dan periode terbaca."""
    berkas = [
        ("files", (nama, (SAMPLE_DIR / nama).read_bytes(), "application/octet-stream"))
        for nama in URUTAN_FILE
    ]

    respons = client.post("/api/audit/preflight", files=berkas)

    assert respons.status_code == 200
    data = respons.json()
    assert set(data) == {
        "files_summary",
        "periode_tersedia",
        "is_ready",
        "catatan",
    }
    assert data["is_ready"] is True
    assert data["catatan"] == []
    assert len(data["files_summary"]) == 4
    assert "2026-09" in data["periode_tersedia"]
    assert "2026-10" in data["periode_tersedia"]


def test_preflight_menolak_ekstensi_salah() -> None:
    """Memastikan berkas di luar .xlsx/.csv ditolak dengan HTTP 400."""
    respons = client.post(
        "/api/audit/preflight",
        files=[("files", ("virus.exe", b"isi", "application/octet-stream"))],
    )

    assert respons.status_code == 400
    assert "tidak didukung" in respons.json()["detail"]


def test_preflight_menolak_file_kosong() -> None:
    """Memastikan berkas kosong ditolak dengan HTTP 400."""
    respons = client.post(
        "/api/audit/preflight",
        files=[("files", ("kosong.csv", b"", "text/csv"))],
    )

    assert respons.status_code == 400
    assert respons.json()["detail"] == "File kosong."


def test_preflight_kolom_wajib_hilang() -> None:
    """Memastikan kolom wajib hilang membuat is_ready false dan catatan jelas."""
    df = pd.DataFrame([{
        "id_pelanggan": "NX-1",
        "nama_pelanggan": "Contoh",
        "status_pelanggan": "Aktif",
    }])

    respons = client.post(
        "/api/audit/preflight",
        files=[("files", ("pelanggan.xlsx", _excel_bytes(df), "application/octet-stream"))],
    )

    assert respons.status_code == 200
    data = respons.json()
    assert data["is_ready"] is False
    assert any("Kolom wajib hilang" in item for item in data["catatan"])


def test_preflight_tanpa_entitas_dikenali() -> None:
    """Memastikan berkas tanpa penciri entitas tidak dinyatakan siap."""
    df = pd.DataFrame([{"nama": "Contoh"}])

    respons = client.post(
        "/api/audit/preflight",
        files=[("files", ("acak.xlsx", _excel_bytes(df), "application/octet-stream"))],
    )

    assert respons.status_code == 200
    data = respons.json()
    assert data["is_ready"] is False
    assert "Belum ada tabel yang dikenali" in data["catatan"][0]


def test_docs_menampilkan_preflight() -> None:
    """Memastikan dokumentasi interaktif tersedia dan mencantumkan endpoint pre-flight."""
    assert client.get("/docs").status_code == 200

    skema = client.get("/openapi.json").json()

    assert "/" in skema["paths"]
    assert "/api/audit/preflight" in skema["paths"]
    assert "/api/audit/process" in skema["paths"]
    assert "/api/audit/sample" in skema["paths"]
    assert "/api/audit/{session_id}/kpi" in skema["paths"]
    assert "/api/audit/{session_id}/export-invalid" in skema["paths"]
    assert "/api/audit/{session_id}/export-report" in skema["paths"]
    assert "/api/history" in skema["paths"]
    assert "/api/template/download" in skema["paths"]


def test_proses_sample_data(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan pipeline penuh cocok dengan angka sampel dan hasil tersimpan."""
    storage = tmp_path / "storage"
    monkeypatch.setattr(modul_main, "STORAGE_BASE", storage)
    monkeypatch.setattr(modul_main, "DB_PATH", storage / "audit.db")
    berkas = [
        ("files", (nama, (SAMPLE_DIR / nama).read_bytes(), "application/octet-stream"))
        for nama in URUTAN_FILE
    ]

    respons = client.post(
        "/api/audit/process",
        files=berkas,
        data={"periode_target": "2026-10"},
    )

    assert respons.status_code == 200
    data = respons.json()
    assert set(data) == {
        "session_id",
        "dibuat_pada",
        "periode_target",
        "ringkasan",
        "karantina",
        "karantina_total",
        "karantina_terpotong",
        "kpi",
        "grafik",
        "filter_tersedia",
    }
    assert data["periode_target"] == "2026-10"
    assert data["ringkasan"]["total_baris"] == 1504
    assert data["ringkasan"]["valid"] == 1441
    assert data["ringkasan"]["karantina"] == 63
    assert data["kpi"]["N_total"] == 574
    assert data["kpi"]["N_closed"] == 481
    assert data["kpi"]["N_open"] == 93
    assert data["kpi"]["sla_persen"] == 36.59
    assert data["karantina_total"] == 63
    assert len(data["karantina"]) == 63
    assert data["karantina_terpotong"] is False
    assert data["grafik"]["per_wilayah"] == data["kpi"]["per_wilayah"]
    assert "Semarang" in data["filter_tersedia"]["wilayah"]

    sesi = folder_sesi(data["session_id"], storage)
    for nama in (
        "valid_gangguan.csv",
        "karantina_gangguan.csv",
        "mentah_gangguan.csv",
        "kpi.json",
        "hasil.json",
    ):
        assert (sesi / nama).exists()

    riwayat = baca_riwayat(storage / "audit.db")
    assert len(riwayat) == 1
    assert riwayat[0]["session_id"] == data["session_id"]
    assert riwayat[0]["error_rows"] == 63


def test_proses_kolom_wajib_hilang(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan kolom wajib hilang ditolak dengan HTTP 422."""
    storage = tmp_path / "storage"
    monkeypatch.setattr(modul_main, "STORAGE_BASE", storage)
    monkeypatch.setattr(modul_main, "DB_PATH", storage / "audit.db")
    df = pd.DataFrame([{"status_pelanggan": "Aktif"}])

    respons = client.post(
        "/api/audit/process",
        files=[("files", ("pelanggan.xlsx", _excel_bytes(df), "application/octet-stream"))],
    )

    assert respons.status_code == 422
    detail = respons.json()["detail"]
    assert detail["kolom_wajib_hilang"]
    assert any("Kolom wajib hilang" in item for item in detail["catatan"])


def test_kpi_sesi_tanpa_filter(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan KPI sesi tanpa filter sama dengan KPI saat pemrosesan."""
    hasil = _proses_sample(tmp_path, monkeypatch)

    respons = client.get(f"/api/audit/{hasil['session_id']}/kpi")

    assert respons.status_code == 200
    data = respons.json()
    assert set(data) == {"kpi", "grafik"}
    assert data["kpi"] == hasil["kpi"]
    assert data["grafik"] == hasil["grafik"]


def test_kpi_sesi_dengan_filter(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan filter wilayah dan layanan mengubah KPI tetapi bukan potensi tagihan."""
    hasil = _proses_sample(tmp_path, monkeypatch)

    respons = client.get(
        f"/api/audit/{hasil['session_id']}/kpi",
        params={"wilayah": "Semarang", "layanan": "Dedicated Corporate"},
    )

    assert respons.status_code == 200
    data = respons.json()
    assert data["kpi"]["N_total"] < hasil["kpi"]["N_total"]
    assert list(data["kpi"]["per_wilayah"]) == ["Semarang"]
    assert list(data["kpi"]["per_layanan"]) == ["Dedicated Corporate"]
    assert (
        data["kpi"]["potensi_selisih_tagihan"]
        == hasil["kpi"]["potensi_selisih_tagihan"]
    )
    assert data["grafik"]["per_wilayah"] == data["kpi"]["per_wilayah"]


def test_kpi_menolak_session_id_bukan_uuid() -> None:
    """Memastikan session_id bukan UUID ditolak dengan HTTP 404."""
    respons = client.get("/api/audit/bukan-uuid/kpi")

    assert respons.status_code == 404
    assert respons.json()["detail"] == "Sesi tidak ditemukan."


def test_kpi_sesi_tidak_ditemukan(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan UUID valid yang belum diproses ditolak dengan HTTP 404."""
    _arahkan_penyimpanan(tmp_path, monkeypatch)

    respons = client.get(f"/api/audit/{uuid.uuid4()}/kpi")

    assert respons.status_code == 404
    assert respons.json()["detail"] == "Sesi tidak ditemukan."


def test_export_invalid_sample(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan unduhan karantina berisi empat sheet dan tersimpan di sesi."""
    storage = tmp_path / "storage"
    hasil = _proses_sample(tmp_path, monkeypatch)

    respons = client.get(f"/api/audit/{hasil['session_id']}/export-invalid")

    assert respons.status_code == 200
    assert "Data_Perlu_Revisi.xlsx" in respons.headers["content-disposition"]
    buku = load_workbook(io.BytesIO(respons.content))
    assert buku.sheetnames == ["Ringkasan", "Pelanggan", "Gangguan", "Billing"]
    assert (
        folder_sesi(hasil["session_id"], storage) / "Data_Perlu_Revisi.xlsx"
    ).exists()


def test_export_invalid_menolak_session_id_bukan_uuid() -> None:
    """Memastikan session_id bukan UUID ditolak dengan HTTP 404."""
    respons = client.get("/api/audit/bukan-uuid/export-invalid")

    assert respons.status_code == 404
    assert respons.json()["detail"] == "Sesi tidak ditemukan."


def test_export_invalid_sesi_tidak_ditemukan(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan UUID valid tanpa sesi ditolak dengan HTTP 404."""
    _arahkan_penyimpanan(tmp_path, monkeypatch)

    respons = client.get(f"/api/audit/{uuid.uuid4()}/export-invalid")

    assert respons.status_code == 404
    assert respons.json()["detail"] == "Sesi tidak ditemukan."


def test_export_report_terfilter(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan laporan memuat KPI terfilter dan lima sheet sesuai PRD."""
    storage = tmp_path / "storage"
    hasil = _proses_sample(tmp_path, monkeypatch)
    parameter = {"wilayah": "Semarang", "layanan": "Dedicated Corporate"}

    respons = client.get(
        f"/api/audit/{hasil['session_id']}/export-report",
        params=parameter,
    )

    assert respons.status_code == 200
    assert "Laporan_Operasional_Nexa.xlsx" in respons.headers["content-disposition"]
    buku = load_workbook(io.BytesIO(respons.content))
    assert buku.sheetnames == [
        "Ringkasan KPI",
        "Valid_Pelanggan",
        "Valid_Gangguan",
        "Valid_Billing",
        "Log Audit & Karantina",
    ]
    ringkasan = buku["Ringkasan KPI"]
    assert ringkasan["B2"].value == "wilayah: Semarang; layanan: Dedicated Corporate"
    nilai = {
        ringkasan.cell(baris, 1).value: ringkasan.cell(baris, 2).value
        for baris in range(1, ringkasan.max_row + 1)
    }
    kpi = client.get(
        f"/api/audit/{hasil['session_id']}/kpi",
        params=parameter,
    ).json()["kpi"]
    assert nilai["MTTR (jam)"] == kpi["mttr_jam"]
    assert (
        folder_sesi(hasil["session_id"], storage) / "Laporan_Operasional_Nexa.xlsx"
    ).exists()


def test_export_report_tanpa_filter(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan laporan tanpa filter menuliskan keterangan 'Tanpa filter'."""
    hasil = _proses_sample(tmp_path, monkeypatch)

    respons = client.get(f"/api/audit/{hasil['session_id']}/export-report")

    assert respons.status_code == 200
    buku = load_workbook(io.BytesIO(respons.content))
    assert buku["Ringkasan KPI"]["B2"].value == "Tanpa filter"


def test_export_report_menolak_session_id_bukan_uuid() -> None:
    """Memastikan session_id bukan UUID ditolak dengan HTTP 404."""
    respons = client.get("/api/audit/bukan-uuid/export-report")

    assert respons.status_code == 404
    assert respons.json()["detail"] == "Sesi tidak ditemukan."


def test_export_report_sesi_tidak_ditemukan(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan UUID valid tanpa sesi ditolak dengan HTTP 404."""
    _arahkan_penyimpanan(tmp_path, monkeypatch)

    respons = client.get(f"/api/audit/{uuid.uuid4()}/export-report")

    assert respons.status_code == 404
    assert respons.json()["detail"] == "Sesi tidak ditemukan."


def test_history_kosong(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan riwayat awal berupa array kosong."""
    storage = _arahkan_penyimpanan(tmp_path, monkeypatch)

    respons = client.get("/api/history")

    assert respons.status_code == 200
    assert respons.json() == []
    assert (storage / "audit.db").exists()


def test_history_terbaru_lebih_dulu(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan dua sesi ditampilkan dengan sesi terakhir lebih dulu."""
    hasil_pertama = _proses_sample(tmp_path, monkeypatch)
    hasil_kedua = _proses_sample(tmp_path, monkeypatch)

    respons = client.get("/api/history")

    assert respons.status_code == 200
    data = respons.json()
    assert len(data) == 2
    assert data[0]["session_id"] == hasil_kedua["session_id"]
    assert data[1]["session_id"] == hasil_pertama["session_id"]
    assert set(data[0]) == {
        "session_id",
        "created_at",
        "file_names",
        "periode_target",
        "total_rows",
        "valid_rows",
        "error_rows",
    }
    assert data[0]["error_rows"] == 63


def test_history_dibatasi_20(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan endpoint hanya mengembalikan 20 sesi terbaru."""
    storage = _arahkan_penyimpanan(tmp_path, monkeypatch)
    for indeks in range(21):
        simpan_sesi(
            {
                "session_id": str(uuid.uuid4()),
                "created_at": f"2026-11-30T09:{indeks:02d}:00+07:00",
                "file_names": ["contoh.csv"],
                "periode_target": "2026-10",
                "total_rows": 1,
                "valid_rows": 1,
                "error_rows": 0,
            },
            storage / "audit.db",
        )

    respons = client.get("/api/history")

    assert respons.status_code == 200
    assert len(respons.json()) == 20
    assert respons.json()[0]["created_at"] == "2026-11-30T09:20:00+07:00"


def test_sample_endpoint(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan endpoint sample menghasilkan angka sesuai _expected.json."""
    storage = _arahkan_penyimpanan(tmp_path, monkeypatch)
    expected = json.loads((SAMPLE_DIR / "_expected.json").read_text(encoding="utf-8"))

    respons = client.post("/api/audit/sample")

    assert respons.status_code == 200
    data = respons.json()
    assert data["periode_target"] == expected["periode_target"]
    assert data["ringkasan"] == expected["ringkasan"]
    for kunci in ("N_total", "N_closed", "N_open", "mttr_jam", "sla_persen"):
        assert data["kpi"][kunci] == expected["kpi"][kunci]

    unggahan = storage / "uploads" / data["session_id"]
    berkas_unggahan = list(unggahan.iterdir())
    assert len(berkas_unggahan) == 4
    assert not any(berkas.name in URUTAN_FILE for berkas in berkas_unggahan)
    riwayat = baca_riwayat(storage / "audit.db")
    assert len(riwayat) == 1
    assert riwayat[0]["file_names"] == list(URUTAN_FILE)


def test_unduh_template(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan template terunduh dengan tiga sheet dan tanggal berformat teks."""
    storage = _arahkan_penyimpanan(tmp_path, monkeypatch)

    respons = client.get("/api/template/download")

    assert respons.status_code == 200
    assert "Template_Operasional_Nexa.xlsx" in respons.headers["content-disposition"]
    buku = load_workbook(io.BytesIO(respons.content))
    assert buku.sheetnames == ["Pelanggan", "Gangguan", "Billing"]
    pelanggan = pd.read_excel(
        io.BytesIO(respons.content),
        sheet_name="Pelanggan",
        dtype=object,
        engine="openpyxl",
    )
    gangguan = pd.read_excel(
        io.BytesIO(respons.content),
        sheet_name="Gangguan",
        dtype=object,
        engine="openpyxl",
    )
    billing = pd.read_excel(
        io.BytesIO(respons.content),
        sheet_name="Billing",
        dtype=object,
        engine="openpyxl",
    )
    assert pelanggan.loc[0, "tanggal_aktivasi"] == "03/04/2026"
    assert gangguan.loc[0, "waktu_lapor"] == "03/04/2026 08:00"
    assert billing.loc[0, "periode_tagihan"] == "04/2026"
    assert (
        storage / "exports" / "Template_Operasional_Nexa.xlsx"
    ).exists()


def test_halaman_utama() -> None:
    """Memastikan halaman utama tersedia dan tanpa aset eksternal."""
    respons = client.get("/")

    assert respons.status_code == 200
    assert respons.headers["content-type"].startswith("text/html")
    assert "<title>Nexa Data Audit</title>" in respons.text
    assert 'href="/docs"' in respons.text
    assert 'href="/static/styles.css"' in respons.text
    assert "DD/MM/YYYY" in respons.text
    assert "https://" not in respons.text
    assert "http://" not in respons.text
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_alur_penuh_dan_ekspor_sesi_lama(tmp_path: Path, monkeypatch: object) -> None:
    """Memastikan sample, KPI, ekspor, riwayat, dan sesi lama tetap bekerja."""
    _arahkan_penyimpanan(tmp_path, monkeypatch)
    klien = TestClient(app)
    parameter = {"wilayah": "Semarang", "layanan": "Dedicated Corporate"}

    hasil = klien.post("/api/audit/sample")
    assert hasil.status_code == 200
    session_id = hasil.json()["session_id"]

    kpi = klien.get(f"/api/audit/{session_id}/kpi", params=parameter)
    assert kpi.status_code == 200
    assert kpi.json()["kpi"]["N_total"] > 0

    invalid = klien.get(f"/api/audit/{session_id}/export-invalid")
    assert invalid.status_code == 200
    laporan = klien.get(f"/api/audit/{session_id}/export-report", params=parameter)
    assert laporan.status_code == 200
    riwayat = klien.get("/api/history")
    assert riwayat.status_code == 200
    assert riwayat.json()[0]["session_id"] == session_id

    klien_baru = TestClient(app)
    for endpoint, nama in (
        (f"/api/audit/{session_id}/export-invalid", "Data_Perlu_Revisi.xlsx"),
        (f"/api/audit/{session_id}/export-report", "Laporan_Operasional_Nexa.xlsx"),
    ):
        ulang = klien_baru.get(endpoint)
        assert ulang.status_code == 200
        assert nama in ulang.headers["content-disposition"]
