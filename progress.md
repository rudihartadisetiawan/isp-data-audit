# Progress — Nexa Data Audit

Log langkah yang sudah dikerjakan. Agent membaca file ini di awal setiap sesi dan menambah entri baru
di bagian paling bawah setelah setiap langkah selesai. Jangan hapus atau tulis ulang entri lama.

Format entri:

    ## YYYY-MM-DD — Mx: nama langkah
    - Dikerjakan: ...
    - Hasil tes: ...
    - Keputusan penting: ...
    - Berikutnya: ...

## Status Milestone

- [ ] M1 Fondasi & Data Sampel
- [ ] M2 Ingester & Cleaner
- [ ] M3 Validator
- [ ] M4 Analyzer & Exporter
- [ ] M5 Backend API & Database
- [ ] M6 Integrasi Web UI
- [ ] M7 Dokumentasi Portofolio

## Log

## 2026-11-30 — M1: Kerangka folder proyek
- Dikerjakan: Membuat struktur folder sesuai PRD Bagian 4 (`backend/`, `backend/core/`, `frontend/vendor/`, `scripts/`, `sample_data/`, `storage/`), `__init__.py` di `backend/`, `backend/core/`, `tests/`, file `.gitkeep` di `sample_data/`, `frontend/vendor/`, `scripts/`, serta `pytest.ini` dan virtual environment `.venv`.
- Hasil tes: `pytest -q` → `no tests ran in 0.08s` (belum ada file tes).
- Keputusan penting: Folder `storage/` (`uploads/`, `sessions/`, `exports/`) tidak diberi `.gitkeep` karena diabaikan `.gitignore`.
- Berikutnya: M1 Langkah 2 — membuat data "bersih" di `scripts/generate_sample_data.py` (pelanggan & tagihan).
