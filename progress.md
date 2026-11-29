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
- [x] M4 Analyzer & Exporter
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

## 2026-11-30 — M4: KPI dasar pada fixture mini
- Dikerjakan: Membuat `backend/core/analyzer.py` dengan `_durasi_closed`, `_metrik_dasar`, dan `hitung_kpi(df_gangguan_valid, df_master=None, wilayah=None, layanan=None)`. Membuat `tests/test_analyzer.py` dengan Master mini `NX-2001..NX-2006` dan fixture `tests/fixtures/kpi_mini.csv`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `48 passed in 3.48s`; fixture menghasilkan `N_total=6`, `N_closed=5`, `N_open=1`, MTTR `4,0`, SLA `60%`, status `Memenuhi SLA`.
- Keputusan penting: Hitung tangan ditunjukkan sebelum kode: 20,0 jam ÷ 5 = 4,0 jam dan 3/5 × 100 = 60%; batas SLA inklusif memakai `SLA_TARGET_JAM` dari `config.py`. Sementara itu `N_closed = 0` mengembalikan `None` untuk MTTR/SLA/status, akan diperiksa lagi pada langkah berikutnya.
- Berikutnya: M4 Langkah 2a — volume & persen selesai, lalu distribusi penyebab.

## 2026-11-30 — M4: Distribusi penyebab & kasus tanpa Closed
- Dikerjakan: Menambahkan `_distribusi_penyebab` di `backend/core/analyzer.py` dan memasukkan `distribusi_penyebab` ke hasil `hitung_kpi`. Menambah dua tes di `tests/test_analyzer.py` untuk `N_closed = 0` dan DataFrame kosong; tes fixture diperbarui dengan distribusi `33,33/16,67/16,67/33,33`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `50 passed in 3.21s`.
- Keputusan penting: Distribusi memakai seluruh tiket valid sebagai penyebut (`N_total`), bukan hanya `Closed`; kategori kosong jatuh ke `Lainnya`; `N_closed = 0` mengembalikan `None` untuk MTTR/SLA/status tanpa pembagian nol.
- Berikutnya: M4 Langkah 2b — pencarian wilayah/layanan dari Master (termasuk "Tidak Diketahui" dan ID duplikat ambigu).

## 2026-11-30 — M4: Lookup wilayah/layanan dari Master
- Dikerjakan: Menambahkan `_id_bersih`, `_teks_terisi`, `_tabel_lookup_master`, dan `_beri_wilayah_layanan` di `backend/core/analyzer.py`. Lookup memakai seluruh Master lengkap (termasuk yang dikarantina), membuang ID duplikat, dan memetakan tiket tak ditemukan ke "Tidak Diketahui". Menambah tiga tes helper di `tests/test_analyzer.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `53 passed in 3.14s`.
- Keputusan penting: Perbaikan konstruksi DataFrame lookup memakai `.to_numpy()` agar index string tidak menyebabkan misalignment; hasil `.map()` dicast ke `object` sebelum `fillna` agar tidak ada peringatan tipe Pandas.
- Berikutnya: M4 Langkah 2c — agregasi per wilayah/layanan dengan MTTR gabungan = total durasi ÷ total tiket selesai.

## 2026-11-30 — M4: Agregasi wilayah/layanan & filter
- Dikerjakan: Menambahkan `_metrik_grup` di `backend/core/analyzer.py`; `hitung_kpi` kini memetakan tiket ke wilayah/layanan, menerapkan filter opsional, lalu menghasilkan `per_wilayah` dan `per_layanan`. Menambah dua tes agregasi/filter dan memperbarui tiga tes lama dengan kunci baru.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `55 passed in 3.62s`.
- Keputusan penting: MTTR grup = total durasi ÷ total tiket Closed dalam grup; kasus 1+1+7 jam menghasilkan 3,0 jam, bukan rata-rata 1 dan 7 (4,0 jam). Filter diterapkan sebelum perhitungan sehingga KPI utama dan kedua tabel agregasi konsisten.
- Berikutnya: M4 Langkah 2d — tren harian jumlah tiket valid per tanggal `waktu_lapor`.

## 2026-11-30 — M4: Tren harian tiket valid
- Dikerjakan: Menambahkan `_tren_harian` di `backend/core/analyzer.py` dan `tren_harian` ke hasil `hitung_kpi`. Menambah tes langsung untuk urutan tanggal dan pengabaian `NaT`, serta memperbarui tiga tes lama dengan kunci baru.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `56 passed in 3.19s`.
- Keputusan penting: Tren memakai tanggal `waktu_lapor` (bukan `waktu_selesai`), diformat `YYYY-MM-DD`, diurutkan menaik; hanya tanggal yang ada yang dibuatkan entri.
- Berikutnya: M4 Langkah 2e — potensi selisih tagihan dari baris Master dengan VAL-05.

## 2026-11-30 — M4: Potensi selisih tagihan
- Dikerjakan: Menambahkan `_potensi_selisih_tagihan` di `backend/core/analyzer.py` dan `potensi_selisih_tagihan` ke hasil `hitung_kpi`. Menambah dua tes (kasus campuran dan angka sampel) serta memperbarui tiga expected dict lama.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `58 passed in 3.40s`.
- Keputusan penting: Semua baris dengan `VAL-05` ikut dihitung walau punya aturan lain; biaya kosong, non-positif, atau gagal-parse tidak dijumlahkan dan masuk `tanpa_estimasi`. Metrik ini tidak ikut filter tiket karena dihitung dari seluruh Master.
- Berikutnya: M4 Langkah 3 — buat `backend/core/exporter.py` dengan `ekspor_laporan_auditable()` dan `ekspor_excel()` memakai `openpyxl` via `ExcelWriter` Pandas.

## 2026-11-30 — M4: Data_Perlu_Revisi.xlsx
- Dikerjakan: Membuat `backend/core/exporter.py` dengan `ekspor_data_perlu_revisi`, `_sanitasi_sel`, `_nilai_asli`, `_siapkan_sheet_entitas`, `_hitung_per_aturan`, dan penataan sheet. Membuat `tests/test_exporter.py` untuk sanitasi rumus, nilai asli dari `data_mentah`, Ringkasan per entitas/aturan, urutan kolom, dan sorotan warna.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `69 passed in 3.58s`.
- Keputusan penting: Nilai asli diambil dari `data_mentah` lewat kunci `sumber_file`, `sumber_sheet`, `nomor_baris_asal`; bila tidak ada, exporter memakai nilai dari DataFrame karantina. Sel teks berawalan `=`, `+`, `-`, `@`, tab, atau CR diberi apostrof sebelum ditulis.
- Berikutnya: M4 Langkah 3b — `Laporan_Operasional_Nexa.xlsx` lima sheet: `Ringkasan KPI`, `Valid_Pelanggan`, `Valid_Gangguan`, `Valid_Billing`, `Log Audit & Karantina`.

## 2026-11-30 — M4: Laporan_Operasional_Nexa.xlsx
- Dikerjakan: Menambahkan `ekspor_laporan_operasional` di `backend/core/exporter.py` beserta helper `_tulis_ringkasan_kpi`, `_siapkan_sheet_valid`, `_tulis_log_audit`, `_nilai_tampil`, dan `_tulis_tabel`. Menambah dua tes di `tests/test_exporter.py` untuk lima sheet, filter, nilai `None` → "—", data valid tanpa filter, statistik audit, dan sanitasi ringkasan karantina.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `71 passed in 4.46s`.
- Keputusan penting: Sheet `Valid_*` selalu memuat seluruh baris valid dan tidak dipengaruhi filter; hanya `Ringkasan KPI` yang terfilter. Keterangan tanpa filter ditulis "Tanpa filter" agar tidak tersirat sebagai rumus oleh aturan sanitasi awalan `-`.
- Berikutnya: M4 Langkah 3c — `Template_Operasional_Nexa.xlsx` tiga sheet dengan contoh baris dan tanggal DD/MM/YYYY.

## 2026-11-30 — M4: Template_Operasional_Nexa.xlsx
- Dikerjakan: Menambahkan `ekspor_template` di `backend/core/exporter.py` dengan tiga sheet (`Pelanggan`, `Gangguan`, `Billing`), header dari `SKEMA_ENTITAS`, satu baris contoh per sheet, dan format sel teks `@` pada kolom tanggal/waktu/periode. Menambah tes di `tests/test_exporter.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `72 passed in 3.60s`.
- Keputusan penting: Semua contoh tanggal ditulis sebagai teks (`03/04/2026`, `03/04/2026 08:00`, `04/2026`) supaya sesuai aturan baca tanggal DD/MM/YYYY dan tidak diubah Excel saat dibuka.
- Berikutnya: M4 Langkah 4 — cocokkan hasil KPI sampel dengan `sample_data/_expected.json`, lalu buka kedua file Excel dan tunjukkan isinya.

## 2026-11-30 — M4: KPI sampel & dua file Excel akhir
- Dikerjakan: Menambahkan `test_kpi_sample_data_sama_dengan_expected` di `tests/test_analyzer.py` yang menjalankan `ingest → clean → validate → analyze` pada empat file sampel. Menghasilkan `storage/exports/Data_Perlu_Revisi.xlsx` dan `storage/exports/Laporan_Operasional_Nexa.xlsx`, lalu membaca keduanya dengan `openpyxl` dan menampilkan isi tiap sheet.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `73 passed in 3.83s`; `KPI_COCOK_DENGAN_EXPECTED: True` dan `POTENSI_COCOK: True`.
- Keputusan penting: KPI sampel persis: N_total 574, N_closed 481, N_open 93, MTTR 5,2779 jam, SLA 36,59%, potensi Rp 12.800.000 untuk 12 pelanggan. Berkas ekspor berada di `storage/exports/` yang diabaikan Git; `git status` tidak menampilkan berkas tersebut.
- Berikutnya: Ajukan Cek Paham M4 — *apa beda MTTR dan SLA Compliance, dan mengapa tiket Open tidak ikut dihitung?* Tunggu jawaban pemilik sebelum menandai M4 selesai dan sebelum M5.

## 2026-11-30 — M4: Cek Paham dijawab
- Dikerjakan: Pemilik menjawab bahwa MTTR adalah rata-rata durasi perbaikan tiket selesai, SLA Compliance adalah persentase tiket selesai dalam batas ≤ 4,0 jam, dan tiket Open tidak dihitung karena belum punya `waktu_selesai` sah sehingga akan bias.
- Hasil tes: Tidak ada perubahan kode; status tes tetap `73 passed` dari langkah sebelumnya.
- Keputusan penting: Cek Paham M4 selesai dan M4 ditandai selesai di `Status Milestone`.
- Berikutnya: M5 Backend API & Database, menunggu rencana langkah pertama disetujui.

## 2026-11-30 — M5: database.py & riwayat SQLite
- Dikerjakan: Membuat `backend/database.py` dengan `init_db`, `simpan_sesi`, `baca_sesi`, `baca_riwayat`, `validasi_session_id`, dan `waktu_sekarang`. Membuat `tests/test_database.py` untuk skema tabel, putar-balik JSON `file_names`, urutan terbaru, batas riwayat, offset WIB, dan penolakan session_id bukan UUID4.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `83 passed in 4.10s`.
- Keputusan penting: Semua SELECT/INSERT memakai parameterized query; `session_id` divalidasi UUID4 sebelum query dan sebelum dipakai membentuk path. `created_at` otomatis memakai offset `+07:00` tanpa dependency baru.
- Berikutnya: M5 Langkah 2 — penyimpanan sesi di `storage/uploads/<session_id>/` dan `storage/sessions/<session_id>/`, dengan tes.

## 2026-11-30 — M5: Folder & artefak sesi
- Dikerjakan: Menambahkan `folder_uploads`, `folder_sesi`, `siapkan_folder_sesi`, `simpan_file_unggahan`, `simpan_artefak_sesi`, `baca_artefak_sesi`, `simpan_dataframe_sesi`, dan `baca_dataframe_sesi` di `backend/database.py`. Menambah lima tes di `tests/test_database.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `88 passed in 4.07s`.
- Keputusan penting: Helper ditempatkan di `database.py` karena M5 membatasi perubahan pada tiga file backend. Nama unggahan diganti UUID, ekstensi dibatasi `.xlsx`/`.csv`, ukuran maksimal 25 MB, dan nama artefak dibersihkan dari komponen path.
- Berikutnya: M5 Langkah 3 — endpoint satu per satu dengan TestClient dan `/docs`, mulai dari `/api/audit/preflight`.

## 2026-11-30 — M5: Endpoint /api/audit/preflight
- Dikerjakan: Membuat `backend/schemas.py` (`FileRingkas`, `PreflightResponse`) dan `backend/main.py` dengan endpoint `POST /api/audit/preflight`. Membuat `tests/test_main.py` untuk sampel lengkap, ekstensi salah, file kosong, kolom wajib hilang, tanpa entitas dikenali, serta ketersediaan `/docs` dan `/openapi.json`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `94 passed, 1 warning in 4.66s`. Warning bawaan: `StarletteDeprecationWarning` tentang `httpx2`; tidak ada kegagalan.
- Keputusan penting: Pre-flight memakai folder sementara dengan nama unggahan UUID, mengembalikan `is_ready: false` untuk kolom wajib hilang/entitas tak dikenali, dan menyisihkan kode 422 untuk endpoint `/process`.
- Berikutnya: M5 Langkah 3b — endpoint `/api/audit/process` dengan pipeline lengkap, penyimpanan sesi, dan SQLite.

## 2026-11-30 — M5: Endpoint /api/audit/process
- Dikerjakan: Menambah `Ringkasan` dan `HasilAuditResponse` di `backend/schemas.py`; menambah `POST /api/audit/process` di `backend/main.py` beserta helper penyimpanan unggahan, konversi baris karantina, grafik, filter, dan artefak sesi. Menambah dua tes di `tests/test_main.py` untuk integrasi sample data dan penolakan kolom wajib hilang.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `96 passed, 1 warning in 5.09s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: `periode_target` diambil dari form atau periode billing terbaru; karantina dibatasi 500 baris di respons tetapi daftar lengkap tetap disimpan sebagai CSV sesi; artefak `kpi.json` dan `hasil.json` ditulis agar ekspor tidak bergantung memori proses; file diunggah disimpan dengan nama UUID dan riwayat SQLite memakai query berparameter.
- Berikutnya: M5 Langkah 3c — endpoint `GET /api/audit/{session_id}/kpi?wilayah=&layanan=` dengan filter wilayah/layanan dan validasi UUID.

## 2026-11-30 — M5: Endpoint GET /api/audit/{session_id}/kpi
- Dikerjakan: Menambah `KpiFilterResponse` di `backend/schemas.py`; menambah endpoint `GET /api/audit/{session_id}/kpi` di `backend/main.py` dengan validasi UUID4, pencarian sesi di SQLite, pembacaan artefak CSV, filter `wilayah`/`layanan`, dan perhitungan ulang `hitung_kpi`. Menambah empat tes di `tests/test_main.py` untuk KPI tanpa filter, KPI berfilter, UUID salah, dan sesi tidak ditemukan.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `100 passed, 1 warning in 5.88s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: KPI dihitung ulang dari CSV sesi agar tetap konsisten setelah restart; flag `_gagal_parse_biaya_langganan` dikonversi kembali dari teks CSV menjadi bool supaya estimasi VAL-05 tidak berubah; `session_id` tidak valid atau tidak ditemukan menghasilkan 404.
- Berikutnya: M5 Langkah 3d — endpoint `GET /api/audit/{session_id}/export-invalid` untuk mengunduh `Data_Perlu_Revisi.xlsx`.

## 2026-11-30 — M5: Endpoint GET /api/audit/{session_id}/export-invalid
- Dikerjakan: Menambah endpoint `GET /api/audit/{session_id}/export-invalid` di `backend/main.py` dengan validasi UUID4, pembacaan karantina dan data mentah per entitas, pemanggilan `ekspor_data_perlu_revisi`, penyimpanan berkas di folder sesi, dan pengembalian lewat `FileResponse`. Menambah tiga tes di `tests/test_main.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `103 passed, 1 warning in 6.64s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: Berkas ekspor dibuat ulang dari CSV sesi setiap kali diminta agar tidak bergantung pada memori proses; data mentah dimuat opsional supaya sheet karantina memakai nilai asli; UUID salah dan sesi tidak ada menghasilkan 404.
- Berikutnya: M5 Langkah 3e — endpoint `GET /api/audit/{session_id}/export-report?wilayah=&layanan=` untuk mengunduh laporan operasional terfilter.

## 2026-11-30 — M5: Endpoint GET /api/audit/{session_id}/export-report
- Dikerjakan: Menambah endpoint `GET /api/audit/{session_id}/export-report` di `backend/main.py` dengan validasi UUID4, pembacaan seluruh CSV valid/karantina, perhitungan ulang KPI terfilter, pemanggilan `ekspor_laporan_operasional`, dan pengembalian lewat `FileResponse`. Menambah empat tes di `tests/test_main.py`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `107 passed, 1 warning in 10.58s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: `filter_info` hanya berisi parameter yang benar-benar diisi agar laporan tanpa filter menampilkan "Tanpa filter"; KPI laporan diverifikasi sama dengan endpoint `/kpi` untuk parameter yang sama.
- Berikutnya: M5 Langkah 3f — endpoint `GET /api/history` dengan batas 20 sesi terbaru.

## 2026-11-30 — M5: Endpoint GET /api/history
- Dikerjakan: Menambah `RiwayatItem` di `backend/schemas.py` dan endpoint `GET /api/history` di `backend/main.py` yang mengembalikan array maksimal 20 sesi terbaru dari SQLite. Menambah tiga tes di `tests/test_main.py` untuk riwayat kosong, urutan terbaru, dan batas 20.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `110 passed, 1 warning in 9.78s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: Nama endpoint mengikuti PRD Bagian 7 (`/api/history`), bukan `/api/audit/riwayat`; response berupa array langsung sesuai PRD.
- Berikutnya: M5 Langkah 3g — endpoint `POST /api/audit/sample` yang memproses empat berkas di `sample_data/` tanpa unggahan multipart.

## 2026-11-30 — M5: Endpoint POST /api/audit/sample
- Dikerjakan: Menambah endpoint `POST /api/audit/sample` di `backend/main.py`, helper penyalinan berkas sampel ke folder unggahan sesi, dan helper bersama `_simpan_hasil_audit` supaya `/sample` dan `/process` memakai alur penyimpanan yang sama. Menambah satu tes di `tests/test_main.py` terhadap `sample_data/_expected.json`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `111 passed, 1 warning in 10.86s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: `/sample` tidak meminta multipart dan periode diambil otomatis dari billing (`2026-10`); nama berkas asli tetap tercatat di riwayat, sedangkan berkas di `storage/uploads/` memakai nama UUID.
- Berikutnya: M5 Langkah 3h — endpoint `GET /api/template/download` untuk mengunduh template Excel tiga sheet.

## 2026-11-30 — M5: Endpoint GET /api/template/download
- Dikerjakan: Menambah impor `ekspor_template` dan endpoint `GET /api/template/download` di `backend/main.py`; berkas ditulis ke `storage/exports/Template_Operasional_Nexa.xlsx` dan dikembalikan lewat `FileResponse`. Menambah tes di `tests/test_main.py` untuk unduhan, tiga sheet, serta contoh tanggal `DD/MM/YYYY`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `112 passed, 1 warning in 9.60s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: Template dibuat ulang setiap permintaan agar selalu segar dan tidak bergantung hasil M4 di `storage/exports/`.
- Berikutnya: M5 Langkah 3i — endpoint `GET /` yang menyajikan halaman utama.

## 2026-11-30 — M5: Endpoint GET /
- Dikerjakan: Menambah endpoint `GET /` di `backend/main.py` yang mengembalikan `HTMLResponse` berbahasa Indonesia dengan tautan `/docs` dan daftar endpoint, tanpa CDN atau aset eksternal. Menambah tes halaman utama dan pendaftarannya di `/openapi.json`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `113 passed, 1 warning in 13.15s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: Halaman ini bersifat sementara sampai M6; tidak membuat file `frontend/` dan tidak mengubah kontrak API.
- Berikutnya: M5 Langkah 4 dan 5 — uji kode error 400/404/422, daftar keamanan Bagian 8, dan alur penuh sample → KPI → ekspor → riwayat termasuk ekspor sesi lama setelah restart.

## 2026-11-30 — M5: Verifikasi error, keamanan, dan alur penuh
- Dikerjakan: Menambah tes integrasi `test_alur_penuh_dan_ekspor_sesi_lama` di `tests/test_main.py` untuk sample → KPI terfilter → ekspor → riwayat → ekspor ulang dengan klien baru. Memeriksa daftar keamanan AGENTS Bagian 8 terhadap `backend/main.py`, `backend/database.py`, `backend/core/exporter.py`, dan `.gitignore`.
- Hasil tes: `.\.venv\Scripts\python.exe -m pytest -q` → `114 passed, 1 warning in 11.18s`. Warning bawaan Starlette/httpx tetap ada, bukan kegagalan.
- Keputusan penting: Audit keamanan: ekstensi/25 MB/nama UUID teruji di `tests/test_database.py`; `session_id` divalidasi UUID4 sebelum membentuk path dan sesi tak valid menghasilkan 404; seluruh query SQLite berparameter; sanitasi rumus Excel teruji di `tests/test_exporter.py`; tidak ada panggilan jaringan keluar, telemetri, atau URL eksternal di `backend/`; server mengikuti perintah `uvicorn --host 127.0.0.1`; `.gitignore` menutup `storage/`, `.venv/`, dan `.env`.
- Cek Paham M5 dijawab pemilik: file disalin aman, kolom dicek, baris bermasalah dipisahkan, KPI dihitung dari data bersih, dan hasil dicatat ke buku riwayat untuk diunduh ulang.
- Keputusan penting: Jawaban pemilik sudah tepat; penegasan tambahan: unggahan memakai nama UUID, ringkasan masuk SQLite, artefak CSV/JSON disimpan di folder sesi, dan ekspor lama dibaca dari berkas tersebut.
- Berikutnya: Tunggu pernyataan pemilik untuk lanjut ke M6. Belum ada kode M6 yang dikerjakan.
