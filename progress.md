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

- [x] M1 Fondasi & Data Sampel
- [x] M2 Ingester & Cleaner
- [x] M3 Validator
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

## 2026-11-30 — M1: Penanaman error Master (4a)
- Dikerjakan: Memecah Master menjadi `pelanggan_area` (300) dan `pelanggan_tambahan` awal (17) lewat `pecah_master_pelanggan`, lalu menanam error Master satu fungsi per skenario (`tanam_error_master_val01`, `tanam_error_master_val04`, `tanam_error_master_multi`, `tanam_error_master_val02`, `tanam_error_master_val05`) dengan `catatan_error`.
- Hasil tes: Generator berjalan sukses (`pelanggan_area` = 300, `pelanggan_tambahan` = 20, `VAL-01=5, VAL-02=6, VAL-04=4, VAL-05=12`, tagihan 10/2026 = 285); `pytest -q` → `no tests ran in 0.01s`.
- Keputusan penting: Setiap fungsi error mengembalikan salinan DataFrame baru tanpa mengubah DataFrame input di tempat.
- Berikutnya: M1 Langkah 4b — menanam error pada data Billing dan Log Gangguan.

## 2026-11-30 — M1: Penanaman error Billing (4b) & catatan_error berstruktur
- Dikerjakan: Memperbarui `CatatanError` dengan field `jumlah_baris` (duplikat = 2 per ID), menambah assert keunikan skenario Master (kecuali `NX-1070`), mencetak contoh baris `NX-1062`, `NX-1070`, dan `NX-1010`, serta menambah `tanam_error_billing_val01`, `tanam_error_billing_val04`, dan `tanam_error_billing_val02` di `scripts/generate_sample_data.py`.
- Hasil tes: Generator berjalan sukses (`df_billing` = 584 baris; Billing `VAL-01=3, VAL-02=4, VAL-04=4`); `pytest -q` → `no tests ran in 0.01s`.
- Keputusan penting: Kolom `nominal_tagihan` dan `periode_tagihan` diubah ke tipe `object` sebelum penanaman nilai kosong/teks agar kompatibel dengan pandas 3.
- Berikutnya: M1 Langkah 4c — menanam error pada Log Gangguan NOC.

## 2026-11-30 — M1: Penanaman error Log Gangguan (4c) & verifikasi tabel PRD 9.3
- Dikerjakan: Menambahkan 8 fungsi skenario error Log Gangguan (`tanam_error_gangguan_val01_pelanggan`, `_waktu_lapor`, `_waktu_selesai`, `val02`, `val03`, `val04_waktu_lapor`, `val04_status`, `multi`), fungsi `hitung_baris_unik(catatan_error)`, serta verifikasi dan cetak tabel gabungan PRD 9.3 di `scripts/generate_sample_data.py`.
- Hasil tes: Generator berjalan sukses (Masuk 320/600/584 = 1.504, Karantina unik 26/26/11 = 63, Valid 294/574/573 = 1.441, VAL-01=18, VAL-02=16, VAL-03=8, VAL-04=12, VAL-05=12); `pytest -q` → `no tests ran in 0.01s`.
- Keputusan penting: `hitung_baris_unik` mengambil nilai `jumlah_baris` maksimum per `(entitas, kunci_baris)` sehingga baris multi-error hanya dihitung 1 baris unik.
- Berikutnya: M1 Langkah 5 — menambahkan baris "kotor tapi benar" minimal 30 baris per file.

## 2026-11-30 — M1: Penambahan baris "kotor tapi benar"
- Dikerjakan: Menambahkan `CatatanKotor` dan 6 fungsi variasi kotor (`kotori_id_teks`, `kotori_wilayah`, `kotori_nominal`, `kotori_tanggal`, `kotori_status_atau_kategori`, `kotori_periode_tagihan`) beserta verifikasi anti-irisan dengan `catatan_error` di `scripts/generate_sample_data.py`.
- Hasil tes: Generator berjalan sukses (`pelanggan_area`=45 baris kotor, `pelanggan_tambahan`=17 baris kotor dari 17 baris non-error, `log_gangguan`=60, `rekap_billing`=60; tabel PRD 9.3 tetap identik); `pytest -q` → `no tests ran in 0.01s`.
- Keputusan penting: Karena `pelanggan_tambahan` hanya memiliki 20 baris total (3 di antaranya error `VAL-02`), seluruh 17 baris non-error-nya dikotori; tiga file lainnya masing-masing dikotori >= 45 baris.
- Berikutnya: M1 Langkah 6 — menambahkan invarian PRD 9.1, menulis 4 file sampel + `sample_data/_expected.json`, dan uji deterministik.

## 2026-11-30 — M1: Penulisan 4 file sampel, _expected.json, dan tes deterministik
- Dikerjakan: Memperbaiki `kotori_tanggal` agar tidak menimpa tanggal asli (plus verifikasi `nilai_asli == nilai_kotor` di `CatatanKotor`), menambahkan `_verifikasi_invarian_prd_91`, `_hitung_kpi_referensi`, `_bangun_daftar_karantina`, `_tulis_file_sampel`, dan `generate_all(output_dir)` di `scripts/generate_sample_data.py`, serta membuat `tests/test_sample_data.py`.
- Hasil tes: Generator menulis `pelanggan_area.xlsx` (300), `pelanggan_tambahan.xlsx` (20, header alias), `log_gangguan_noc.csv` (600), `rekap_billing.xlsx` (584), dan `_expected.json`; `pytest -q` → `2 passed in 2.05s`.
- Keputusan penting: KPI referensi dihitung langsung dari data bersih dikurangi tiket error tanpa mengimpor `backend/core/`, dan determinisme diuji lewat perbandingan isi DataFrame Excel serta byte-for-byte CSV/JSON.
- Berikutnya: Menunggu jawaban Cek Paham M1 sebelum lanjut ke M2.

## 2026-11-30 — M2: Konstanta & kamus di core/config.py
- Dikerjakan: Membuat `backend/core/config.py` (konstanta, skema tiga entitas, kamus alias kolom PRD 5.3, kamus nilai PRD 5.4, format tanggal eksplisit) dan `tests/test_config.py`.
- Hasil tes: `pytest -q` → `5 passed in 2.16s`.
- Keputusan penting: Kolom `status` saja sengaja tidak dimasukkan ke `KAMUS_ALIAS_KOLOM` karena ambigu antara pelanggan dan tiket.
- Berikutnya: M2 Langkah 2a — normalisasi teks & kunci di `backend/core/cleaner.py`.

## 2026-11-30 — M2: Normalisasi teks & kunci (cleaner.py 2a)
- Dikerjakan: Membuat `normalisasi_teks_dan_kunci` di `backend/core/cleaner.py` dan tes di `tests/test_cleaner.py`.
- Hasil tes: `pytest -q` → `7 passed in ...`.
- Keputusan penting: String kosong/spasi saja diubah ke `None` agar konsisten terdeteksi sebagai kosong, dan DataFrame input tidak pernah dimodifikasi di tempat.
- Berikutnya: M2 Langkah 2b — normalisasi angka (`Rp 350.000` → `350000.0`, `1.250.000,50` → `1250000.5`).

## 2026-11-30 — M2: Normalisasi angka (cleaner.py 2b)
- Dikerjakan: Menambahkan `normalisasi_angka` di `backend/core/cleaner.py` dan tes di `tests/test_cleaner.py`.
- Hasil tes: `pytest -q` → `8 passed in ...`.
- Keputusan penting: Menggunakan kolom penanda `_gagal_parse_<kolom>` untuk membedakan sel kosong (VAL-01) dari sel terisi yang gagal dikonversi (VAL-04).
- Berikutnya: M2 Langkah 2c — normalisasi tanggal dengan format eksplisit (`DD/MM/YYYY`, `31/02/2026` → `NaT`).

## 2026-11-30 — M2: Normalisasi tanggal (cleaner.py 2c)
- Dikerjakan: Menambahkan `normalisasi_tanggal` di `backend/core/cleaner.py` dan tes di `tests/test_cleaner.py`.
- Hasil tes: `pytest -q` → `9 passed in ...`.
- Keputusan penting: Memakai `FORMAT_TANGGAL_EKSPLISIT` secara berurutan (bukan `dayfirst=True`) agar `"03/04/2026"` dan string ISO sama-sama terbaca konsisten.
- Berikutnya: M2 Langkah 2d — normalisasi `periode_tagihan` ke `YYYY-MM`.

## 2026-11-30 — M2: Normalisasi periode tagihan (cleaner.py 2d)
- Dikerjakan: Menambahkan `normalisasi_periode_tagihan` di `backend/core/cleaner.py` dan tes di `tests/test_cleaner.py`.
- Hasil tes: `pytest -q` → `10 passed in ...`.
- Keputusan penting: Menerima `MM/YYYY`, `MM-YYYY`, `YYYY-MM`, dan tanggal lengkap menjadi `YYYY-MM`, serta memisahkan gagal-parse (`13/2026`, `bulan lalu`) dari sel kosong.
- Berikutnya: M2 Langkah 2e & 2f — penerapan `KAMUS_NILAI` dan fungsi orkestrasi `clean_dataframe`.

## 2026-11-30 — M2: Kamus nilai & orkestrasi clean_dataframe (cleaner.py 2e/2f)
- Dikerjakan: Menambahkan `terapkan_kamus_nilai` dan `clean_dataframe` di `backend/core/cleaner.py` beserta tes di `tests/test_cleaner.py`.
- Hasil tes: `pytest -q` → `12 passed in ...`.
- Keputusan penting: Nilai tak dikenal pada `status_pelanggan`, `layanan`, dan `status_tiket` dibiarkan apa adanya agar tertangkap VAL-04, sedangkan hanya `kategori_penyebab` yang jatuh ke `Lainnya`.
- Berikutnya: M2 Langkah 3 — membuat `backend/core/ingester.py` (CSV/Excel per sheet, alias kolom, deteksi entitas, metadata, nilai asli, validasi kolom wajib).

## 2026-11-30 — M2: Pembacaan & pemetaan file di core/ingester.py
- Dikerjakan: Membuat `backend/core/ingester.py` (`normalisasi_nama_kolom`, `deteksi_entitas`, `baca_file_tabel`, `ingest_files`) dan tes di `tests/test_ingester.py`.
- Hasil tes: `pytest -q` → `15 passed in ...`.
- Keputusan penting: Baris kosong penuh dibuang tanpa dihitung sambil mempertahankan `nomor_baris_asal` asli (header = baris 1, data pertama = baris 2), dan `raw_datasets` disimpan selaras sebelum cleaning.
- Berikutnya: M2 Langkah 4 — menguji `ingester` + `cleaner` pada 4 file di `sample_data/` untuk memastikan baris "kotor tapi benar" rapi setelah cleaner.

## 2026-11-30 — M2: Uji integrasi ingester + cleaner pada sample_data/
- Dikerjakan: Menambahkan `test_ingest_dan_clean_sample_data` di `tests/test_ingester.py` yang membaca 4 file di `sample_data/` dan menjalankannya ke `clean_dataframe`.
- Hasil tes: `pytest -q` → `16 passed in 2.38s`.
- Keputusan penting: Memastikan seluruh baris "kotor tapi benar" rapi tanpa memicu `_gagal_parse_*`, dan hanya baris error yang ditanam yang terdeteksi gagal-parse.
- Berikutnya: Menunggu jawaban Cek Paham M2 sebelum lanjut ke M3.

## 2026-11-30 — M3: Kerangka validator.py
- Dikerjakan: Membuat `backend/core/validator.py` dengan `validasi_entitas(df, entitas, df_billing=None, periode_target=None)` yang mengembalikan DataFrame `valid` dan `karantina` beserta kolom `kode_aturan`, `alasan_error`, `saran_perbaikan`; belum ada aturan yang dijalankan. Menambah `tests/test_validator.py` untuk output kosong, ketidakubahan input, dan penolakan entitas asing.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `19 passed in 2.82s`.
- Keputusan penting: Parameter `df_billing` dan `periode_target` disiapkan sejak kerangka agar aturan VAL-05 tidak mengubah kontrak fungsi nanti.
- Berikutnya: M3 Langkah 2a — VAL-01 (kolom wajib kosong dan `Closed` tanpa `waktu_selesai`) beserta tesnya.

## 2026-11-30 — M3: VAL-01 kelengkapan wajib
- Dikerjakan: Menambahkan `_kolom_kosong`, `_tambah_pelanggaran`, `_gabungkan_pesan`, dan `_validasi_val01` di `backend/core/validator.py`; `validasi_entitas` kini menjalankan VAL-01 sebelum memisahkan `valid`/`karantina`. Menambah empat tes VAL-01 di `tests/test_validator.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `23 passed in 2.58s`.
- Keputusan penting: Penanda `_gagal_parse_<kolom>` dikecualikan dari VAL-01 agar sel terisi yang gagal dibaca hanya kena VAL-04; beberapa kolom wajib kosong dirangkum dalam satu pesan VAL-01. Fixture test kerangka Langkah 1 dilengkapi kolom wajib agar tetap menguji kondisi tanpa pelanggaran, tanpa melonggarkan assertion.
- Berikutnya: M3 Langkah 2b — VAL-02 duplikat (Master lintas file, Billing per pasangan id+periode, Log per id_tiket; semua baris kembar dikarantina).

## 2026-11-30 — M3: VAL-02 duplikasi kunci
- Dikerjakan: Menambahkan `_kunci_val02`, `_kunci_dapat_dicek`, dan `_validasi_val02` di `backend/core/validator.py`; kunci Master = `id_pelanggan`, Billing = (`id_pelanggan`, `periode_tagihan`), Log = `id_tiket`. `duplicated(..., keep=False)` membuat semua baris kembar ikut karantina. Menambah lima tes VAL-02 di `tests/test_validator.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `28 passed in 2.90s`.
- Keputusan penting: Kunci kosong atau gagal parse dikecualikan dari pengecekan duplikat agar tidak menimpa VAL-01/VAL-04; tabel dengan entitas sama sudah digabung ingester, jadi duplikat lintas file terlihat sebagai dua baris dalam satu DataFrame.
- Berikutnya: M3 Langkah 2c — VAL-03 logika waktu (`waktu_selesai` < `waktu_lapor` hanya jika keduanya terbaca).

## 2026-11-30 — M3: VAL-03 logika waktu
- Dikerjakan: Menambahkan `_validasi_val03` di `backend/core/validator.py`; pemeriksaan hanya untuk tiket `Closed` dengan kedua waktu terbaca. Helper `_kunci_dapat_dicek` diganti nama menjadi `_nilai_terbaca` agar bisa dipakai VAL-02 maupun VAL-03. Menambah lima tes di `tests/test_validator.py`, termasuk tiket melintasi tengah malam dan multi-error `VAL-01; VAL-03`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `33 passed in 3.46s`.
- Keputusan penting: Tiket `Open`/`In Progress` dengan `waktu_selesai` terisi tidak diperiksa VAL-03, sesuai catatan PRD 6.3; nilai kosong/gagal-parse tetap menjadi domain VAL-01/VAL-04.
- Berikutnya: M3 Langkah 2d — VAL-04 format & rentang (tanggal/periode gagal-parse, nominal ≤ 0 atau bukan angka, nilai di luar kamus).

## 2026-11-30 — M3: VAL-04 format & rentang
- Dikerjakan: Menambahkan `_gagal_parse`, `_nominal_tidak_wajar`, `_nilai_di_luar_kamus`, dan `_validasi_val04` di `backend/core/validator.py`; pesan VAL-04 dirangkai dalam urutan format tanggal → nominal → nilai tak dikenali. Helper `_gabungkan_pesan` kini mencegah pesan/saran identik berulang. Menambah empat tes VAL-04 di `tests/test_validator.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `37 passed in 2.85s`.
- Keputusan penting: Uji dari langkah VAL-01/02/03 yang dulu menganggap baris gagal-parse sebagai "valid" diperbarui menjadi "kode VAL-04", karena kini VAL-04 aktif; tujuan aslinya (VAL-01/02/03 tidak menangkap kasus itu) tetap diuji. Sel nominal kosong tetap VAL-01, bukan VAL-04.
- Berikutnya: M3 Langkah 2e — VAL-05 rekonsiliasi silang dengan periode target default periode terbaru, Nonaktif tidak terkena, kualitas baris Billing tidak memengaruhi.

## 2026-11-30 — M3: VAL-05 rekonsiliasi silang
- Dikerjakan: Menambahkan `_periode_target_efektif`, `_id_untuk_pencocokan`, dan `_validasi_val05` di `backend/core/validator.py`. Default periode target adalah `YYYY-MM` terbesar yang terbaca di Billing; seluruh baris Billing dipakai apa adanya tanpa melihat kualitasnya. Menambah tujuh tes VAL-05 di `tests/test_validator.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `44 passed in 2.86s`.
- Keputusan penting: VAL-05 dilewati bila Master/Billing kosong atau tidak ada periode terbaca; ID diseragamkan (strip + kapital) hanya untuk pencocokan. Baris Billing dengan VAL-02/VAL-04 tetap dihitung sebagai bukti tagihan.
- Berikutnya: M3 Langkah 3 — penggabungan multi-error dengan pemisah '; ' sesuai urutan VAL-01 → VAL-05 (uji menyeluruh urutan lima aturan).

## 2026-11-30 — M3: Uji urutan multi-error
- Dikerjakan: Menambah dua tes di `tests/test_validator.py` tanpa mengubah logika: Master dengan `VAL-01; VAL-02; VAL-04; VAL-05` dan Log dengan `VAL-01; VAL-02; VAL-03`, lengkap dengan urutan `alasan_error` dan `saran_perbaikan` serta pemeriksaan jumlah segmen yang sama.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `46 passed in 2.89s`.
- Keputusan penting: VAL-03 dan VAL-05 tidak mungkin muncul pada baris yang sama karena cakupan entitas berbeda, sehingga urutan lengkap diuji lewat dua baris; kode aturan tidak pernah terulang berkat deduplikasi di `_gabungkan_pesan`.
- Berikutnya: M3 Langkah 4 — uji menyeluruh pada `sample_data/` terhadap tabel PRD 9.3 dan `sample_data/_expected.json` (26/26/11 unik; 18/16/8/12/12 per aturan).

## 2026-11-30 — M3: Uji menyeluruh sample_data
- Dikerjakan: Menambah `test_validasi_sample_data_sama_dengan_expected` di `tests/test_validator.py` yang menjalankan `ingest_files` → `clean_dataframe` → `validasi_entitas` pada 4 file sampel dengan `periode_target="2026-10"`, lalu membandingkan ringkasan dan 63 baris karantina dengan `sample_data/_expected.json` serta tabel PRD 9.3.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `47 passed in 3.13s`.
- Keputusan penting: Hasil persis sama: masuk 1.504, karantina unik 63 (26/26/11), valid 1.441, per aturan 18/16/8/12/12; tidak ada angka atau tes yang diubah untuk menyesuaikan hasil.
- Berikutnya: Menunggu jawaban Cek Paham M3 sebelum lanjut ke M4.

## 2026-11-30 — M3: Cek Paham dijawab pemilik
- Dikerjakan: Memperbarui status M3 menjadi selesai setelah pemilik menjawab Cek Paham dengan tepat: VAL-05 memakai periode target agar tagihan bulan lain tidak dianggap cukup, dan kualitas baris Billing tidak ikut dihitung agar satu kesalahan nominal tidak mengarantina pelanggan di Master sebagai "belum ditagih".
- Hasil tes: Tidak ada perubahan kode; terakhir `.\.venv\Scripts\python.exe -m pytest -q` → `47 passed in 3.13s`.
- Keputusan penting: Tanggung jawab aturan dipisah — VAL-01/VAL-04 menangani kualitas Billing, VAL-05 hanya mengecek keberadaan tagihan pada periode target.
- Berikutnya: Menunggu instruksi pemilik untuk memulai M4.
