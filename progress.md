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

## 2026-11-30 — M1: Data bersih pelanggan & tagihan
- Dikerjakan: Membuat `scripts/generate_sample_data.py` dengan fungsi `buat_pelanggan_bersih` (317 unik: 297 Aktif, 20 Nonaktif) dan `buat_billing_bersih` (297 tagihan 09/2026 dan 297 tagihan 10/2026) menggunakan `random.Random(42)` lokal.
- Hasil tes: Generator berjalan sukses (317 unik, 297 Aktif, 20 Nonaktif, 297 tagihan 09/2026, 297 tagihan 10/2026); `pytest -q` → `no tests ran in 0.01s`.
- Keputusan penting: Menggunakan `random.Random(42)` lokal agar deterministik tanpa memengaruhi state random global; belum menulis file `.xlsx`/`.csv`.
- Berikutnya: M1 Langkah 3 — menambahkan generator log gangguan bersih (600 baris termasuk 5 tiket `NX-9999`).

## 2026-11-30 — M1: Log gangguan bersih (597 tiket unik) & verifikasi pelanggan
- Dikerjakan: Menambahkan cetak 5 baris pertama pelanggan, distribusi `wilayah` dan `layanan`, assert `biaya_langganan` `NX-1100..NX-1111 == 12_800_000`, serta fungsi `buat_gangguan_bersih` (597 tiket unik `TKT-2026-0001..0597`, termasuk 5 tiket `NX-9999`, objek `datetime`, durasi `Closed` 0,5–10 jam).
- Hasil tes: Generator berjalan sukses (597 tiket unik: 502 Closed, 48 In Progress, 47 Open; 5 tiket `NX-9999`); `pytest -q` → `no tests ran in 0.01s`.
- Keputusan penting: Membuat 597 tiket unik terlebih dahulu; 3 baris duplikat akan ditambahkan di Langkah 4 sehingga total menjadi 600 baris.
- Berikutnya: M1 Langkah 4 — menanam error satu skenario per kali sesuai tabel PRD 9.2.
