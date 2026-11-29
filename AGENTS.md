# AGENTS.md — Nexa Data Audit

Instruksi untuk semua AI agent yang bekerja di repo ini. Baca seluruh file ini dan `PRD.md` sebelum menulis kode apa pun.

## 1. Tentang Proyek

Nexa Data Audit adalah aplikasi web lokal (FastAPI + Pandas + SQLite + HTML/Tailwind + Chart.js) untuk mengaudit file Excel/CSV operasional ISP: membersihkan data, memisahkan baris bermasalah ke karantina, lalu menghitung KPI (MTTR, SLA, selisih tagihan). Proyek ini dibuat sebagai portofolio dan **pemilik proyek ingin benar-benar memahami setiap bagiannya**.

**Sumber kebenaran:** `PRD.md` (v1.2). Bagian 5 (Model Data), Bagian 6 (Modul), dan Bagian 9 (Kunci Jawaban Sampel) bersifat mengikat.
- Jika kode, tes, dan PRD berbeda, **jangan putuskan sendiri**. Hentikan pekerjaan, jelaskan konfliknya, dan tunggu keputusan pemilik.
- Jangan mengubah `PRD.md` tanpa izin. Usulkan perubahan di chat.

## 2. Cara Kerja (Mode Belajar)

Prioritas utama adalah pemahaman pemilik, bukan kecepatan.

1. **Satu milestone per sesi** (M1–M7 di PRD Bagian 10). Jangan mengerjakan milestone berikutnya sebelum diminta.
2. **Satu modul/fungsi per langkah.** Jangan menulis beberapa modul sekaligus.
3. Sebelum menulis kode, jelaskan rencananya dalam 3–5 kalimat dan tunggu persetujuan.
4. Setelah menulis kode:
   - Jelaskan fungsi yang baru dibuat dengan bahasa sederhana (apa input, apa output, kenapa begitu).
   - Beri tahu perintah untuk menjalankannya dan hasil yang seharusnya terlihat, supaya pemilik bisa mencoba sendiri.
   - Ajukan pertanyaan "Cek Paham" milestone itu (lihat PRD Bagian 10) setelah milestone selesai.
5. Jangan menyelesaikan "Cek Paham" atas nama pemilik. Catatan pribadi di `CATATAN.md` ditulis oleh pemilik, bukan agent.
6. Jika pemilik meminta penjelasan, jelaskan dulu, jangan langsung mengubah kode.
7. Jangan menebak spesifikasi. Jika ada yang ambigu, tanyakan satu pertanyaan spesifik.

## 3. Progress Log

Setelah setiap langkah selesai, tambahkan entri ke `progress.md` (buat jika belum ada):

```markdown
## 2026-MM-DD — M2: cleaner.py
- Dikerjakan: <apa yang dibuat/diubah, file apa>
- Hasil tes: <jumlah lulus/gagal>
- Keputusan penting: <jika ada>
- Berikutnya: <langkah selanjutnya, sesuai PRD>
```

Jangan menulis ulang atau menghapus entri lama.

## 4. Perintah

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q                                           # semua tes
pytest tests/test_validator.py -q                   # satu modul
python scripts/generate_sample_data.py              # buat data sampel + _expected.json
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Selalu jalankan `pytest -q` sebelum menyatakan suatu langkah selesai.

## 5. Arsitektur & Batasan Kode

- Pipeline wajib berurutan: `ingest → clean → validate → analyze → export`.
- `backend/core/` adalah logika murni: **tidak boleh mengimpor FastAPI, Pydantic, atau SQLite**. Fungsi menerima dan mengembalikan DataFrame/struktur data biasa. Hanya `main.py` dan `database.py` yang boleh menyentuh web dan database.
- Semua konstanta (`SLA_TARGET_JAM`, `MAX_FILE_MB`, kamus alias, kamus nilai, skema entitas) hanya ada di `core/config.py`. Dilarang menaruh angka atau kamus ajaib di modul lain.
- Nama kolom, kode aturan (`VAL-01`..`VAL-05`), dan label pesan harus **persis** seperti di PRD.
- Gunakan operasi vektor Pandas untuk validasi. Jangan memakai loop per-baris kecuali ada alasan yang dijelaskan.
- Jangan pernah memodifikasi DataFrame masukan di tempat; kembalikan salinan.
- File asli unggahan tidak pernah diubah (Zero-Overwrite). Hasil selalu berupa file baru.

## 6. Konvensi Kode

- Python 3.11+, *type hints* pada semua fungsi publik, `snake_case`.
- Docstring singkat berbahasa Indonesia untuk setiap fungsi publik (apa, input, output).
- Pesan error dan teks yang tampil ke pengguna: bahasa Indonesia sehari-hari, tanpa jargon teknis (lihat PRD Bagian 3 dan tabel VAL).
- Satu fungsi = satu tugas. Fungsi yang lebih dari ±40 baris perlu dipecah.
- Jangan menambah dependency baru di luar `requirements.txt` tanpa izin pemilik.
- Frontend: tanpa CDN pada rilis (aset di `frontend/vendor/`); CDN hanya boleh selama pengembangan. Tidak ada framework JS tambahan.

## 7. Pengujian

- Untuk `core/`, tulis tes **bersama atau sebelum** fungsinya. Tes ada di `tests/test_<modul>.py`.
- Cakup kasus tepi di PRD Bagian 8 (duplikat lintas file, multi-error, `03/04/2026`, tiket melintasi tengah malam, dan seterusnya).
- Hasil pada data sampel harus sama persis dengan `sample_data/_expected.json` dan tabel PRD 9.3.
- **Dilarang** melonggarkan, menghapus, atau mengubah tes (termasuk `_expected.json` dan fixture) agar tes lulus. Jika tes salah, jelaskan alasannya ke pemilik dan minta persetujuan.
- Perhitungan fixture `kpi_mini.csv` (PRD Lampiran A) harus menghasilkan MTTR 4,0 jam dan SLA 60%.

## 8. Keamanan (periksa di setiap milestone, bukan hanya di akhir)

- Hanya `.xlsx` dan `.csv`, maksimal 25 MB per file; file disimpan dengan nama UUID.
- `session_id` divalidasi sebagai UUID sebelum dipakai membentuk path.
- Ekspor Excel: sel teks berawalan `=`, `+`, `-`, `@`, tab, atau CR diberi awalan `'`.
- SQLite hanya lewat *parameterized queries*.
- Server mengikat ke `127.0.0.1` secara default.
- Tidak ada panggilan jaringan keluar dan tidak ada telemetri. Data pengguna tidak boleh meninggalkan mesin lokal.
- Jangan meng-commit data nyata, isi `storage/`, `.venv/`, atau file `.env`. Pastikan `.gitignore` mencakupnya.

## 9. Git

- Satu commit per langkah yang selesai dan tesnya lulus. Format: `M3: tambah VAL-02 duplikat lintas file`.
- Jangan `git push --force`, jangan menghapus file, dan jangan menulis ulang riwayat tanpa izin.
- Branch utama harus selalu dalam keadaan tes lulus.

## 10. Definisi Selesai (setiap milestone)

1. Seluruh deliverable milestone di PRD Bagian 10 ada.
2. `pytest -q` lulus, tanpa tes yang dilewati atau dilonggarkan.
3. Hasil sesuai kunci jawaban PRD Bagian 9 (bila relevan).
4. `progress.md` diperbarui.
5. Pertanyaan "Cek Paham" sudah diajukan ke pemilik dan dijawab.
6. Pemilik menyatakan lanjut ke milestone berikutnya.

## 11. Pembagian Peran (jika memakai beberapa agent di `opencode.json`)

| Peran | Cakupan |
| :--- | :--- |
| manager | Menjaga urutan milestone, memeriksa kesesuaian dengan PRD, memperbarui `progress.md`, tidak menulis kode fitur |
| backend | M1–M5: `scripts/`, `backend/core/`, `backend/main.py`, `database.py`, `schemas.py`, tes |
| frontend | M6: `frontend/` saja, memakai API yang sudah ada dan tidak mengubah kontrak API |
| security | Audit singkat di akhir tiap milestone memakai daftar di Bagian 8; hanya melaporkan temuan, tidak mengubah kode tanpa persetujuan |

Semua peran mengikuti aturan Bagian 2 (mode belajar) dan Bagian 7 (pengujian).
