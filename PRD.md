# PRD — Nexa Data Audit (Web Application)

**Versi:** 1.2 (Spesifikasi Final untuk Pengembangan)
**Tanggal revisi:** 30 November 2026
**Status:** Siap Pengembangan (mulai dari M1)
**Target Domain:** Operasional ISP (PT Internet Mulia Untuk Negeri / Nexa)
**Stack Teknologi:** Python 3.11+, FastAPI, Pandas, OpenPyXL, SQLite, HTML/Tailwind CSS, Chart.js

> **Cara membaca dokumen ini:** Bagian 5 (Model Data) dan Bagian 6 (Modul) adalah sumber kebenaran untuk semua aturan. Bagian 9 (Data Sampel & Kunci Jawaban) adalah acuan hasil yang harus persis sama saat pengujian. Jika ada konflik antara teks dan kunci jawaban, perbaiki PRD-nya, bukan kodenya.

---

## 1. Ringkasan Produk

**Nexa Data Audit** adalah aplikasi web lokal untuk membantu staf administrasi, operasional (NOC/Helpdesk), dan billing mengumpulkan, memvalidasi, dan menganalisis laporan harian (Excel/CSV) tanpa perlu menguasai pemrograman atau rumus Excel yang rumit.

Aplikasi menerapkan konsep **Karantina Data**: setiap baris yang bermasalah (duplikat, format salah, logika waktu terbalik, atau pelanggan aktif yang belum tertagih) otomatis dipisahkan ke daftar khusus lengkap dengan alasan error berbahasa manusia dan saran perbaikannya. Baris yang lolos audit diolah menjadi KPI dan grafik performa.

### Tujuan Utama
1. **Otomatisasi pengumpulan data:** menyatukan banyak file Excel/CSV dari lintas divisi menjadi satu dataset terstandarisasi dalam hitungan detik.
2. **Menjaga validitas data:** mencegah data kotor masuk ke laporan manajemen lewat pembersihan otomatis dan karantina.
3. **Analisa operasional cepat:** menyajikan MTTR, kepatuhan SLA, tren gangguan, dan potensi selisih tagihan secara visual untuk pengguna non-IT.
4. **Privasi lokal:** seluruh pemrosesan berjalan di komputer/jaringan lokal tanpa mengirim data ke server eksternal.

### Non-Tujuan (Cakupan Versi 1.x)
- Bukan pengganti sistem billing utama atau aplikasi ticketing NOC real-time.
- Tidak ada login, hak akses multi-level, SSO, atau LDAP.
- Tidak menarik data langsung dari router/Mikrotik (SSH/SNMP). Input hanya berupa file Excel/CSV hasil ekspor.
- Tidak mengedit atau memperbaiki data di dalam aplikasi. Perbaikan dilakukan di file sumber, lalu file diunggah ulang.

---

## 2. Profil Pengguna & Skenario

### Target Pengguna
1. **Staf Administrasi & Operasional (non-IT):** butuh antarmuka bahasa Indonesia yang sederhana dan petunjuk jelas bagian data mana yang harus diperbaiki.
2. **Tim Billing & Finance:** butuh rekonsiliasi cepat antara pelanggan aktif dan data tagihan untuk mencegah kebocoran pendapatan.
3. **Supervisor / Manajemen Operasional:** butuh ringkasan KPI per wilayah, MTTR, dan laporan Excel siap rapat.

### Skenario Inti
1. **Pra-pengecekan & validasi harian:** staf mengunggah file harian (mis. `pelanggan_area.xlsx`, `log_gangguan_noc.csv`, `rekap_billing.xlsx`). Sistem menampilkan *Pre-Flight Check*, lalu menjalankan pipeline. Baris bermasalah masuk karantina dan dapat diunduh sebagai `Data_Perlu_Revisi.xlsx`. Baris valid diolah menjadi KPI.
2. **Evaluasi SLA mingguan:** supervisor memfilter wilayah **Semarang** dan layanan **Dedicated Corporate**, melihat grafik, lalu mengunduh laporan lengkap.
3. **Penelusuran riwayat:** tim membuka panel **Riwayat Audit** untuk melihat perubahan jumlah data valid dari waktu ke waktu dan mengunduh ulang hasil sesi lama.

---

## 3. Prinsip Desain & Pengalaman Pengguna (UX)

- **Bahasa sehari-hari:** gunakan label seperti "Data Perlu Diperbaiki" (bukan *Quarantine*). Setiap indikator KPI punya tooltip bantuan `(?)`.
- **Transparansi format tanggal:** tampilkan catatan di dekat area unggah: *"Tanggal dibaca sebagai Hari/Bulan/Tahun (DD/MM/YYYY)."*
- **Pre-Flight Check:** sebelum audit penuh, tampilkan tabel per file/sheet: jenis data terdeteksi, jumlah baris, kolom wajib yang ditemukan (centang hijau) atau hilang (peringatan kuning/merah), serta dropdown **Periode Tagihan yang Diperiksa**.
- **Saran Tindakan yang spesifik:** setiap baris karantina punya kolom `saran_perbaikan`.
- **Zero-Overwrite:** file asli pengguna tidak pernah diubah. Semua keluaran adalah file baru.
- **Offline-capable:** pada rilis, semua aset frontend (Chart.js, ikon, CSS) disajikan dari folder lokal, bukan CDN. CDN boleh dipakai saat pengembangan.

---

## 4. Arsitektur Sistem & Struktur Folder

Arsitektur tiga lapis (API → logika `core/` → penyimpanan). Logika pengolahan data **tidak boleh** mengimpor FastAPI. Urutan pipeline wajib:

```text
Ingest (baca & petakan) → Clean (normalisasi nilai) → Validate (audit & karantina) → Analyze (hitung KPI) → Export (Excel)
```

```text
nexa-data-audit/
├── backend/
│   ├── main.py                 # FastAPI: routing API + static file server
│   ├── database.py             # SQLite: riwayat audit
│   ├── schemas.py              # Model request/response (Pydantic)
│   └── core/
│       ├── config.py           # Konstanta: SLA_TARGET_JAM, MAX_FILE_MB, skema entitas, kamus alias & nilai
│       ├── ingester.py         # Baca file/sheet, deteksi entitas, petakan kolom, simpan nilai asli
│       ├── cleaner.py          # Normalisasi teks, angka, tanggal, kamus nilai
│       ├── validator.py        # Aturan VAL-01..VAL-05, gabung multi-error, pisah karantina
│       ├── analyzer.py         # KPI: MTTR, SLA, volume, per wilayah/layanan, selisih tagihan
│       └── exporter.py         # Excel: karantina, laporan multi-sheet, template
├── frontend/
│   ├── index.html              # Single page (Tailwind CSS + Chart.js + ikon)
│   ├── app.js                  # Pre-flight, upload, filter, grafik, riwayat
│   ├── styles.css              # Hasil kompilasi Tailwind (di-commit)
│   └── vendor/                 # Chart.js & ikon versi lokal
├── scripts/
│   └── generate_sample_data.py # Generator data sampel + _expected.json (kunci jawaban)
├── sample_data/                # 4 file sampel + _expected.json
├── storage/
│   ├── audit_history.db        # SQLite riwayat sesi
│   ├── uploads/<session_id>/   # Salinan file unggahan (tidak pernah diubah)
│   ├── sessions/<session_id>/  # Hasil sesi: valid_*.csv, karantina.csv, kpi.json
│   └── exports/                # File Excel hasil ekspor sementara
├── tests/
│   ├── fixtures/               # Termasuk kpi_mini.csv (Lampiran A)
│   └── test_*.py               # Satu file uji per modul core/
├── PRD.md
├── CATATAN.md                  # (opsional) catatan belajar pribadi per modul
├── README.md
└── requirements.txt            # fastapi, uvicorn, python-multipart, pandas, openpyxl, pytest, httpx
```

Server dijalankan dengan `uvicorn` pada `127.0.0.1` secara default (tidak terbuka ke jaringan kecuali diubah sengaja).

---

## 5. Model Data

### 5.1 Tiga Entitas

**Master Pelanggan** (penciri: ada kolom `status_pelanggan`)

| Kolom | Wajib | Catatan |
| :--- | :--- | :--- |
| `id_pelanggan` | Ya | Kunci; huruf kapital, mis. `NX-1042` |
| `nama_pelanggan` | Ya | Teks |
| `status_pelanggan` | Ya | `Aktif` / `Nonaktif` |
| `wilayah` | Ya | Title Case: Semarang, Demak, Kudus, Salatiga |
| `layanan` | Ya | `Broadband` / `Dedicated Corporate` |
| `biaya_langganan` | Ya | Angka, rupiah per bulan |
| `tanggal_aktivasi` | Tidak | Tanggal; kosong boleh |

**Log Gangguan NOC** (penciri: ada kolom `id_tiket`)

| Kolom | Wajib | Catatan |
| :--- | :--- | :--- |
| `id_tiket` | Ya | Kunci |
| `id_pelanggan` | Ya | Dipakai untuk mencari wilayah/layanan di Master |
| `waktu_lapor` | Ya | Tanggal + jam |
| `waktu_selesai` | Bersyarat | Wajib bila `status_tiket` = `Closed` |
| `status_tiket` | Ya | `Open` / `In Progress` / `Closed` |
| `kategori_penyebab` | Tidak | Kosong atau kolom tidak ada → `Lainnya` |

**Rekap Billing** (penciri: ada kolom `nominal_tagihan`)

| Kolom | Wajib | Catatan |
| :--- | :--- | :--- |
| `id_pelanggan` | Ya | |
| `periode_tagihan` | Ya | Dinormalisasi ke `YYYY-MM` |
| `nominal_tagihan` | Ya | Angka rupiah |

### 5.2 Kolom Metadata (ditambah ingester)
- `sumber_file`: nama file asli unggahan.
- `sumber_sheet`: nama sheet (kosong untuk CSV).
- `nomor_baris_asal`: nomor baris di file asal, dengan baris header = baris 1 (data pertama = baris 2).

### 5.3 Kamus Alias Kolom (awal)
Nama kolom dinormalisasi dulu (huruf kecil, trim, spasi/tanda hubung → `_`), lalu dicocokkan ke kamus di `core/config.py`. Tidak memakai pencocokan fuzzy.

| Kolom baku | Alias |
| :--- | :--- |
| `id_pelanggan` | no_pelanggan, id_cust, idpel, customer_id |
| `nama_pelanggan` | nama, customer_name |
| `status_pelanggan` | status_cust |
| `wilayah` | area, region |
| `layanan` | jenis_layanan, tipe_layanan, service |
| `biaya_langganan` | tarif, tarif_bulanan, harga_paket, biaya_bulanan |
| `tanggal_aktivasi` | tgl_aktivasi, tanggal_aktif |
| `id_tiket` | no_tiket, ticket_id |
| `waktu_lapor` | tgl_lapor, tanggal_lapor, reported_at |
| `waktu_selesai` | tgl_selesai, tanggal_selesai, resolved_at, closed_at |
| `status_tiket` | ticket_status |
| `kategori_penyebab` | penyebab, kategori, root_cause |
| `periode_tagihan` | periode, bulan_tagihan |
| `nominal_tagihan` | nominal, total_tagihan, jumlah_tagihan, amount |

Kata `status` saja sengaja **tidak** dijadikan alias karena ambigu antara status pelanggan dan status tiket.

### 5.4 Kamus Nilai (dipakai cleaner)

| Kolom | Nilai asli (tidak peka huruf besar/kecil) | Menjadi |
| :--- | :--- | :--- |
| `status_pelanggan` | aktif, active | `Aktif` |
| | nonaktif, non-aktif, tidak aktif, inactive | `Nonaktif` |
| `layanan` | broadband, home | `Broadband` |
| | dedicated, corporate, dedicated corporate | `Dedicated Corporate` |
| `status_tiket` | open, baru, new | `Open` |
| | in progress, proses, diproses, progress | `In Progress` |
| | closed, selesai, done, resolved | `Closed` |
| `kategori_penyebab` | fo cut, putus fo, kabel fo | `FO Cut` |
| | ont, perangkat ont, modem | `Perangkat ONT` |
| | router, konfigurasi, ip, setting | `Konfigurasi Router/IP` |
| | lainnya, kosong, nilai lain | `Lainnya` |

Nilai `status_pelanggan`, `layanan`, atau `status_tiket` yang tidak ada di kamus **tidak ditebak**; baris ditandai VAL-04. Hanya `kategori_penyebab` yang jatuh ke `Lainnya`.

---

## 6. Spesifikasi Modul

### 6.1 Ingester (`core/ingester.py`)
- Menerima satu atau banyak file `.xlsx` dan `.csv` (maks. 25 MB per file).
- **Excel:** setiap sheet dibaca sebagai tabel terpisah (sheet kosong dilewati). Template unduhan berisi tiga sheet, sehingga satu file template harus bisa diunggah utuh. **CSV:** satu tabel.
- Baris pertama adalah header. Baris yang seluruh selnya kosong dibuang tanpa dihitung dan tanpa masuk karantina.
- Nama kolom dipetakan memakai kamus alias (5.3). Jenis entitas ditentukan dari kolom penciri (5.1). Tabel tanpa penciri, atau dengan lebih dari satu penciri, berstatus **tidak dikenali**: dilaporkan di pre-flight dan diabaikan di proses penuh.
- Beberapa tabel dengan entitas sama (mis. `pelanggan_area.xlsx` dan `pelanggan_tambahan.xlsx`) digabung menjadi satu DataFrame per entitas.
- Tabel yang entitasnya dikenali tetapi kolom wajibnya kurang: pre-flight menandai merah, dan `/api/audit/process` menolak dengan HTTP 422 beserta daftar kolom yang hilang. Ini mencegah seluruh baris terkarantina karena satu kolom hilang.
- Ingester menyimpan **salinan nilai asli** (sebelum dibersihkan) selaras dengan DataFrame, supaya tabel karantina dapat menampilkan isi persis seperti di file sumber.
- Fitur pendukung: **Muat Data Sampel ISP** dan **Unduh Template Excel**.

### 6.2 Cleaner (`core/cleaner.py`)
Dijalankan **sebelum** validasi supaya pencocokan ID dan pengecekan format akurat.

- **Teks & kunci:** `strip()`, hapus karakter tak terlihat (`\n`, `\t`, `\r`), `id_pelanggan` dan `id_tiket` menjadi huruf kapital (`" nx-1042 "` → `"NX-1042"`), `wilayah` menjadi Title Case (`"semarang "` → `"Semarang"`). Terapkan kamus nilai (5.4).
- **Angka:** hapus `Rp`, spasi, dan titik ribuan; koma dianggap desimal (`"Rp 350.000"` → `350000.0`, `"1.250.000,50"` → `1250000.5`). Sel yang sudah berupa angka tidak diubah. Teks tidak kosong yang gagal dikonversi menjadi `NaN` (ditangkap VAL-04).
- **Tanggal & waktu:** sel Excel yang sudah bertipe tanggal dipakai apa adanya. Untuk teks, coba format eksplisit berurutan: `DD/MM/YYYY HH:MM[:SS]`, `DD/MM/YYYY`, `DD-MM-YYYY`, `YYYY-MM-DD HH:MM[:SS]`, `YYYY-MM-DD`. Jangan hanya mengandalkan `dayfirst=True`, karena perilakunya berbeda untuk string ISO. Contoh wajib: `"03/04/2026"` = **3 April 2026**. Tanggal tanpa jam diberi `00:00:00`. Yang gagal menjadi `NaT` (ditangkap VAL-04). Tanggal yang tidak ada di kalender (`"31/02/2026"`) juga `NaT`.
- **Periode tagihan:** terima `MM/YYYY`, `MM-YYYY`, `YYYY-MM`, atau tanggal lengkap; hasil akhir string `YYYY-MM`. Gagal → kosong dengan penanda gagal-parse (VAL-04).
- Cleaner membedakan **kosong** (VAL-01) dari **terisi tetapi tidak terbaca** (VAL-04). Satu nilai tidak boleh terkena keduanya.

### 6.3 Validator (`core/validator.py`)
Setiap aturan dievaluasi **independen** pada setiap baris (tidak berhenti di error pertama). Jika satu baris melanggar lebih dari satu aturan, `kode_aturan`, `alasan_error`, dan `saran_perbaikan` digabung dengan pemisah `; ` sesuai urutan VAL-01 → VAL-05.

| Kode | Pemeriksaan | Kondisi error | Pesan alasan (non-teknis) | Saran tindakan |
| :--- | :--- | :--- | :--- | :--- |
| `VAL-01` | Kelengkapan wajib | Kolom wajib entitas kosong. Khusus Log: `waktu_selesai` kosong padahal `status_tiket` = `Closed` | Data wajib tidak lengkap (kolom {kolom} kosong) | Lengkapi kolom yang kosong pada file sumber |
| `VAL-02` | Duplikasi | Master: `id_pelanggan` muncul >1 kali di seluruh tabel Master (termasuk lintas file). Billing: pasangan (`id_pelanggan`, `periode_tagihan`) muncul >1 kali. Log: `id_tiket` muncul >1 kali (satu file atau lintas file) | ID/kunci tercatat ganda (termasuk lintas file) | Bandingkan baris kembar, lalu hapus yang salah di file asal |
| `VAL-03` | Logika waktu | Log: `waktu_selesai` < `waktu_lapor` (hanya jika keduanya terbaca) | Waktu selesai lebih awal dari waktu lapor | Periksa kembali jam penyelesaian tiket di sistem NOC |
| `VAL-04` | Format & rentang | Tanggal/periode terisi tetapi tidak terbaca (`NaT`); `nominal_tagihan` atau `biaya_langganan` ≤ 0 atau bukan angka; nilai `status_pelanggan`/`layanan`/`status_tiket` di luar kamus | Format tanggal salah / nominal tidak wajar / nilai "{nilai}" tidak dikenali di kolom {kolom} | Ubah tanggal ke DD/MM/YYYY, cek nominal, atau samakan nilai dengan pilihan baku |
| `VAL-05` | Rekonsiliasi silang | Pelanggan `Aktif` di Master, tetapi tidak punya baris Billing untuk **periode target** | Pelanggan aktif belum masuk daftar tagihan periode {periode} | Koordinasikan dengan tim Billing untuk penerbitan invoice |

**Aturan tambahan:**
- **VAL-02:** *seluruh* baris kembar dikarantina (kemunculan pertama maupun berikutnya). Baris dengan kunci kosong tidak ikut dicek duplikat (sudah kena VAL-01).
- **VAL-03:** tiket `Open`/`In Progress` yang `waktu_selesai`-nya kebetulan terisi tidak diperiksa dan dihitung sebagai belum selesai.
- **VAL-05, periode target:** default adalah periode terbaru yang terbaca di data Billing. Pengguna dapat memilih periode lain lewat parameter `periode_target` (`YYYY-MM`). Sebuah pelanggan dianggap **sudah ditagih** bila ada baris Billing dengan `id_pelanggan` dan periode itu, *apa pun* kualitas barisnya (kesalahan nominal ditangani VAL-04, tidak menimbulkan VAL-05 turunan). Bila tidak ada data Master atau tidak ada data Billing, VAL-05 dilewati dan pre-flight memberi peringatan kuning.
- Pencocokan VAL-05 memakai ID yang sudah dibersihkan (huruf kapital, tanpa spasi).

Keluaran validator: per entitas, DataFrame `valid` (0 pelanggaran) dan `karantina` (≥1 pelanggaran) plus kolom `kode_aturan`, `alasan_error`, `saran_perbaikan`.

### 6.4 Analyzer (`core/analyzer.py`)
Konstanta `SLA_TARGET_JAM = 4.0` ada di `config.py`. Analyzer hanya memakai baris **valid (0 pelanggaran)**, kecuali metrik selisih tagihan (di bawah).

**Pencarian wilayah & layanan untuk tiket:** dibuat tabel pencarian dari seluruh baris Master bersih-format (setelah cleaner) yang `id_pelanggan`, `wilayah`, dan `layanan`-nya terisi, **termasuk yang dikarantina karena alasan lain**, kecuali ID yang duplikat (ambigu). Tiket yang `id_pelanggan`-nya tidak ditemukan masuk kelompok **"Tidak Diketahui"**. Tiket valid tetap dihitung di KPI total.

**MTTR (Mean Time to Repair)**
- Cakupan: hanya tiket valid berstatus `Closed` dengan `waktu_lapor` dan `waktu_selesai` terbaca.
- Tiket `Open`/`In Progress` tidak masuk pembilang maupun pembagi; dihitung terpisah sebagai "Tiket Masih Terbuka".
- Tiket melintasi hari memakai selisih timestamp penuh (tanggal + jam).

```text
durasi_jam(i) = (waktu_selesai(i) - waktu_lapor(i)).total_seconds() / 3600
MTTR (jam)    = jumlah(durasi_jam) / N_closed
```

**Kepatuhan SLA**

```text
SLA Compliance (%) = (jumlah tiket Closed dengan durasi_jam <= 4.0) / N_closed x 100
Status SLA         = "Memenuhi SLA" bila MTTR <= 4.0 jam, selain itu "Belum Memenuhi SLA"
```

Batas 4,0 jam bersifat **inklusif**. Bila `N_closed` = 0, MTTR dan SLA bernilai `null` (ditampilkan "—"), bukan 0.

**Volume & status:** `N_total` (tiket valid), `N_closed`, `N_open = N_total − N_closed`, `persen_selesai = N_closed / N_total × 100`, serta distribusi persentase `kategori_penyebab`.

**Agregasi:** semua metrik di atas juga dihitung per `wilayah` dan per `layanan` (dan kombinasinya saat difilter). MTTR gabungan **selalu** dihitung dari total durasi ÷ total tiket selesai, bukan rata-rata dari rata-rata.

**Potensi Selisih Tagihan:** dihitung dari **semua** baris Master yang melanggar VAL-05 (apa pun pelanggaran lainnya):
- `jumlah_pelanggan` = jumlah baris itu.
- `estimasi_rupiah` = jumlah `biaya_langganan` yang valid dari baris tersebut.
- `tanpa_estimasi` = jumlah baris yang `biaya_langganan`-nya kosong/tidak valid (tidak ikut dijumlahkan, dilaporkan terpisah).

**Tren harian:** jumlah tiket valid per tanggal `waktu_lapor`.

### 6.5 Exporter & Riwayat (`core/exporter.py`, `backend/database.py`)

**`Data_Perlu_Revisi.xlsx`**
- Sheet `Ringkasan` (jumlah baris karantina per entitas dan per aturan).
- Satu sheet per entitas yang punya baris karantina (`Pelanggan`, `Gangguan`, `Billing`). Kolom: `sumber_file`, `sumber_sheet`, `nomor_baris_asal`, kolom data **dengan nilai asli** dari file sumber, `kode_aturan`, `alasan_error`, `saran_perbaikan`. Kolom `alasan_error` dan `saran_perbaikan` diberi sorotan warna.

**`Laporan_Operasional_Nexa.xlsx`** (lima sheet, tertata rapi):
1. `Ringkasan KPI`: MTTR, SLA Compliance, status SLA, tiket selesai/terbuka, potensi selisih tagihan, tabel per wilayah dan per layanan. Bila endpoint dipanggil dengan filter, sheet ini hanya memuat hasil terfilter dan menuliskan filternya di bagian atas.
2. `Valid_Pelanggan`, 3. `Valid_Gangguan`, 4. `Valid_Billing`: seluruh baris lolos audit (tidak terpengaruh filter).
5. `Log Audit & Karantina`: statistik masuk/valid/karantina per entitas dan per aturan, lalu daftar baris karantina format ringkas (entitas, sumber_file, nomor_baris_asal, kode_aturan, alasan_error, saran_perbaikan).

**Riwayat Audit (SQLite)** — tabel `audit_sessions`:

| Kolom | Tipe | Isi |
| :--- | :--- | :--- |
| `session_id` | TEXT PK | UUID4 |
| `created_at` | TEXT | Waktu ISO 8601, zona Asia/Jakarta |
| `file_names` | TEXT | JSON array nama file |
| `periode_target` | TEXT | `YYYY-MM` atau kosong |
| `total_rows` | INTEGER | Total baris masuk (semua entitas) |
| `valid_rows` | INTEGER | |
| `error_rows` | INTEGER | Baris unik terkarantina |

Hasil lengkap sesi disimpan di `storage/sessions/<session_id>/` agar endpoint ekspor bekerja walau server di-restart, dan agar sesi lama dapat diunduh dari drawer Riwayat.

---

## 7. Spesifikasi API Backend (FastAPI)

| Method | Endpoint | Deskripsi | Request → Response utama |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Halaman utama | HTML |
| `POST` | `/api/audit/preflight` | Cek struktur file sebelum audit penuh | `multipart` files → JSON `files_summary[]` (file, sheet, entitas, jumlah_baris, kolom_ditemukan[], kolom_hilang[]), `periode_tersedia[]`, `is_ready: bool`, `catatan[]` |
| `POST` | `/api/audit/process` | Pipeline lengkap, simpan sesi, catat ke SQLite | `multipart` files + opsional `periode_target` → JSON hasil sesi (di bawah) |
| `POST` | `/api/audit/sample` | Pipeline pada `sample_data/` | Struktur identik dengan `/process` |
| `GET` | `/api/audit/{session_id}/kpi?wilayah=&layanan=` | KPI & grafik dengan filter (kedua parameter opsional) | JSON `kpi`, `grafik` |
| `GET` | `/api/audit/{session_id}/export-invalid` | Unduh `Data_Perlu_Revisi.xlsx` | File `.xlsx` |
| `GET` | `/api/audit/{session_id}/export-report?wilayah=&layanan=` | Unduh `Laporan_Operasional_Nexa.xlsx` | File `.xlsx` |
| `GET` | `/api/template/download` | `Template_Operasional_Nexa.xlsx` (3 sheet, contoh baris, tanggal DD/MM/YYYY) | File `.xlsx` |
| `GET` | `/api/history` | Daftar sesi dari SQLite, terbaru dulu | JSON array |

**Bentuk hasil `/process` dan `/sample`:**

```json
{
  "session_id": "uuid4",
  "dibuat_pada": "2026-11-30T09:15:00+07:00",
  "periode_target": "2026-10",
  "ringkasan": {
    "total_baris": 0, "valid": 0, "karantina": 0,
    "per_entitas": {"pelanggan": {"masuk": 0, "valid": 0, "karantina": 0}, "gangguan": {}, "billing": {}},
    "per_aturan": {"VAL-01": 0, "VAL-02": 0, "VAL-03": 0, "VAL-04": 0, "VAL-05": 0}
  },
  "karantina": [], "karantina_total": 0, "karantina_terpotong": false,
  "kpi": {}, "grafik": {}, "filter_tersedia": {"wilayah": [], "layanan": []}
}
```

`karantina` di respons dibatasi 500 baris pertama (`karantina_terpotong: true` bila lebih); daftar lengkap ada di file ekspor. `per_aturan` menghitung **baris terdampak per aturan** (baris dengan dua pelanggaran dihitung di dua aturan), sedangkan `karantina` menghitung **baris unik**.

**Kode error:** `400` ekstensi/ukuran tidak valid atau file kosong; `404` `session_id` tidak ditemukan; `422` kolom wajib hilang atau tidak ada tabel yang dikenali.

---

## 8. Keamanan & Kualitas

1. **Sanitasi unggahan:** hanya `.xlsx`/`.csv`; tolak selain itu dan file >25 MB. File disimpan dengan nama acak (UUID), bukan nama asli. Nama asli hanya disimpan sebagai metadata.
2. **`session_id`** divalidasi sebagai UUID sebelum dipakai membentuk path (cegah *path traversal*).
3. **Formula injection:** sel **teks** yang diawali `=`, `+`, `-`, `@`, tab, atau carriage return diberi awalan `'` saat diekspor. Sel numerik tidak terpengaruh.
4. **SQL aman:** seluruh akses SQLite memakai *parameterized queries*.
5. **Pengujian `pytest`:** setiap fungsi publik di `core/` punya uji, minimal mencakup:
   - file kosong dan sheet kosong;
   - kolom wajib hilang;
   - alias kolom (`ID Pelanggan`, `id_cust` → `id_pelanggan`);
   - duplikat lintas file (kedua baris masuk karantina);
   - Billing: dua baris `id_pelanggan` sama dengan periode **berbeda** tidak dianggap duplikat;
   - satu baris melanggar dua aturan (pesan tergabung dengan `; `);
   - `"03/04/2026"` terbaca 3 April 2026, `"31/02/2026"` menjadi `NaT`;
   - tiket `Closed` tanpa `waktu_selesai` terkena VAL-01, tiket `Open` tanpa `waktu_selesai` **tidak**;
   - VAL-05 memakai periode target; pelanggan `Nonaktif` tidak pernah terkena VAL-05;
   - KPI pada fixture mini (Lampiran A), termasuk tiket melintasi tengah malam;
   - tiket dengan pelanggan tak dikenal masuk kelompok "Tidak Diketahui";
   - hasil pada data sampel sama persis dengan `_expected.json` (Bagian 9).

---

## 9. Data Sampel & Kunci Jawaban

`scripts/generate_sample_data.py` menghasilkan empat file dengan *seed* tetap, sehingga hasilnya selalu identik, dan menulis `sample_data/_expected.json` berisi kunci jawaban di bawah. Selain error yang ditanam, minimal 30 baris per file sengaja dibuat "kotor tapi benar" (spasi berlebih, ID huruf kecil, `wilayah` huruf kecil, `Rp 350.000` sebagai teks, tanggal teks DD/MM/YYYY, status `aktif`/`Selesai`). Baris-baris itu harus **lolos setelah dibersihkan**, bukan masuk karantina.

### 9.1 Isi File

| File | Baris | Isi |
| :--- | :--- | :--- |
| `pelanggan_area.xlsx` | 300 | `NX-1001`..`NX-1300`, empat wilayah, dua layanan. `NX-1200`..`NX-1219` berstatus `Nonaktif`, sisanya `Aktif` |
| `pelanggan_tambahan.xlsx` | 20 | 17 pelanggan baru `NX-1301`..`NX-1317` (Aktif) + 3 baris yang `id_pelanggan`-nya sama dengan `NX-1010`, `NX-1020`, `NX-1030` di file area |
| `log_gangguan_noc.csv` | 600 | Tiket gangguan; termasuk 5 tiket valid dengan `id_pelanggan` = `NX-9999` (tidak ada di Master) |
| `rekap_billing.xlsx` | 584 | Periode `09/2026` untuk semua pelanggan Aktif (297 baris) dan periode `10/2026` untuk semua Aktif kecuali 12 (285 baris), ditambah 2 baris sengaja ganda |

Periode target default = `2026-10`.

**Aturan penempatan baris (agar hitungan klop):**
- Pelanggan unik = 317 (300 + 17). Yang `Nonaktif` hanya `NX-1200`..`NX-1219` (20), jadi pelanggan `Aktif` unik = **297**.
- Semua pelanggan yang diberi error Master (`NX-1010`, `1020`, `1030`, `1050`..`1053`, `1060`..`1062`, `1070`) berstatus `Aktif`, termasuk kedua baris dari tiap ID duplikat, dan **wajib punya tagihan `09/2026` dan `10/2026`**. Dengan begitu mereka tidak ikut terkena VAL-05.
- Hanya `NX-1100`..`NX-1111` yang tidak punya tagihan `10/2026` (tetap punya `09/2026`).
- Baris Billing yang diberi error (`NX-1160`..`1173`, periode `09/2026`) berasal dari pelanggan Aktif biasa dan tetap dihitung dalam 297 baris periode itu. `NX-1150` dan `NX-1151` punya tepat satu baris asli plus satu baris ganda di `10/2026`.
- Billing: 297 (`09/2026`) + 285 (`10/2026`) + 2 (baris ganda) = **584**.

**Invarian yang wajib dicek generator** sebelum menulis file (gagal → hentikan dengan pesan jelas): jumlah baris per file sesuai tabel di atas; pelanggan Aktif unik = 297; jumlah baris Billing per periode = 297 dan 285 (di luar 2 baris ganda); tidak ada ID yang menerima lebih dari satu skenario error selain dua skenario multi-error yang disengaja; angka pada tabel 9.3 sama dengan isi `_expected.json`.

### 9.2 Error yang Ditanam

**Master Pelanggan (320 baris masuk → 26 karantina, 294 valid)**

| Skenario | ID | Baris |
| :--- | :--- | :--- |
| VAL-01: `wilayah` kosong | NX-1050..1053 | 4 |
| VAL-04: `biaya_langganan` = 0 (NX-1060), −150000 (NX-1061); `tanggal_aktivasi` = `31/02/2026` (NX-1062) | NX-1060..1062 | 3 |
| **Multi-error** VAL-01 + VAL-04: `wilayah` kosong dan `biaya_langganan` = 0 | NX-1070 | 1 |
| VAL-02: duplikat lintas file (ketiga ID, dua baris masing-masing) | NX-1010, 1020, 1030 | 6 |
| VAL-05: Aktif tanpa tagihan `10/2026` (ada tagihan `09/2026`). NX-1100..1107 Broadband Rp 350.000; NX-1108..1111 Dedicated Corporate Rp 2.500.000 | NX-1100..1111 | 12 |

**Rekap Billing (584 baris masuk → 11 karantina, 573 valid)**

| Skenario | Baris |
| :--- | :--- |
| VAL-01: `nominal_tagihan` kosong (NX-1160..1162, periode 09/2026) | 3 |
| VAL-04: `nominal_tagihan` = 0 (NX-1170) dan −350000 (NX-1171); `periode_tagihan` = `13/2026` (NX-1172) dan `bulan lalu` (NX-1173) | 4 |
| VAL-02: `NX-1150` dan `NX-1151` masing-masing tercatat dua kali pada periode 10/2026 | 4 |

**Log Gangguan (600 baris masuk → 26 karantina, 574 valid)**

| Skenario | Baris |
| :--- | :--- |
| VAL-01: `id_pelanggan` kosong (3), `waktu_lapor` kosong (2), `Closed` tanpa `waktu_selesai` (3) | 8 |
| VAL-02: tiga `id_tiket` masing-masing muncul dua kali | 6 |
| VAL-03: `waktu_selesai` < `waktu_lapor` | 6 |
| VAL-04: `waktu_lapor` tak terbaca (2), `status_tiket` = `Tertunda` di luar kamus (2) | 4 |
| **Multi-error** VAL-01 (`id_pelanggan` kosong) + VAL-03 | 2 |

### 9.3 Hasil yang Harus Dihasilkan Sistem

| Entitas | Masuk | Karantina (baris unik) | Valid | VAL-01 | VAL-02 | VAL-03 | VAL-04 | VAL-05 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pelanggan | 320 | 26 | 294 | 5 | 6 | — | 4 | 12 |
| Gangguan | 600 | 26 | 574 | 10 | 6 | 8 | 4 | — |
| Billing | 584 | 11 | 573 | 3 | 4 | — | 4 | — |
| **Total** | **1.504** | **63** | **1.441** | **18** | **16** | **8** | **12** | **12** |

Catatan: jumlah per aturan (66) lebih besar dari baris unik karantina (63) karena tiga baris melanggar dua aturan (1 di Pelanggan, 2 di Gangguan).

**Potensi Selisih Tagihan:** 12 pelanggan, estimasi **Rp 12.800.000** (8 × 350.000 + 4 × 2.500.000), `tanpa_estimasi` = 0.

**KPI sampel:** nilai MTTR, SLA, dan distribusi dihitung generator dari data kebenarannya sendiri (bukan angka yang ditulis tangan) dan disimpan di `_expected.json` untuk dibandingkan dengan hasil `analyzer.py`.

---

## 10. Rencana Tahapan Pengerjaan (Milestones)

Setiap milestone selesai hanya jika kriteria uji terpenuhi **dan** pembuat dapat menjelaskan bagian "Cek Paham" tanpa melihat kode.

| Fase | Nama | Deliverable | Kriteria Selesai | Cek Paham |
| :--- | :--- | :--- | :--- | :--- |
| **M1** | Fondasi & Data Sampel | Struktur folder, `requirements.txt`, `generate_sample_data.py`, `_expected.json` | Empat file sampel terbentuk; hitungan error per aturan sama dengan Bagian 9 | Mengapa duplikat membuat dua baris terkarantina sekaligus |
| **M2** | Ingester & Cleaner | `config.py`, `ingester.py`, `cleaner.py` + uji | Alias kolom, deteksi entitas, dan semua normalisasi lulus uji; baris "kotor tapi benar" tidak error | Mengapa cleaner harus jalan sebelum validator |
| **M3** | Validator | `validator.py` + uji | VAL-01..05 dan multi-error cocok persis dengan tabel 9.3 | Mengapa VAL-05 memakai periode target dan tidak ikut menghitung kualitas baris Billing |
| **M4** | Analyzer & Exporter | `analyzer.py`, `exporter.py` + uji | Fixture mini (Lampiran A) dan `_expected.json` cocok; kedua Excel terbuka rapi | Beda MTTR dan SLA Compliance, dan mengapa tiket Open tidak ikut |
| **M5** | Backend API & Database | `main.py`, `schemas.py`, `database.py` | Semua endpoint di Bagian 7 jalan dan teruji lewat `/docs` | Perjalanan satu file dari unggahan sampai riwayat |
| **M6** | Integrasi Web UI | `index.html`, `app.js`, `styles.css` | Pre-flight, unggah, pilih periode, filter wilayah/layanan, grafik, unduh Excel, drawer riwayat | Dari mana angka di tiap kartu KPI berasal |
| **M7** | Dokumentasi Portofolio | `README.md` (instalasi, arsitektur, tangkapan layar, alur data) | Aplikasi dapat didemokan 1–2 menit untuk seleksi magang | Menjelaskan seluruh alur dalam 2 menit |

---

## Lampiran A — Fixture KPI Mini (`tests/fixtures/kpi_mini.csv`)

Semua baris valid, semua `id_pelanggan` ada di Master uji. Tanggal contoh: 02/11/2026.

| id_tiket | waktu_lapor | waktu_selesai | status_tiket | Durasi (jam) |
| :--- | :--- | :--- | :--- | ---: |
| T1 | 02/11/2026 08:00 | 02/11/2026 09:00 | Closed | 1,0 |
| T2 | 02/11/2026 10:00 | 02/11/2026 12:30 | Closed | 2,5 |
| T3 | 02/11/2026 22:00 | 03/11/2026 02:00 | Closed | 4,0 |
| T4 | 02/11/2026 09:00 | 02/11/2026 13:30 | Closed | 4,5 |
| T5 | 02/11/2026 07:00 | 02/11/2026 15:00 | Closed | 8,0 |
| T6 | 02/11/2026 11:00 | (kosong) | Open | diabaikan |

**Hasil yang diharapkan:** `N_total` = 6, `N_closed` = 5, `N_open` = 1, `persen_selesai` ≈ 83,33%, **MTTR = 4,0 jam** (20,0 ÷ 5), **SLA Compliance = 60%** (T1, T2, T3 ≤ 4,0 jam), Status SLA = **Memenuhi SLA**. Contoh ini sengaja memperlihatkan bahwa MTTR memenuhi target meski hanya 60% tiket yang tepat waktu.

---

## Lampiran B — Perubahan dari Versi 1.1

- Ditambahkan Bagian 5 (Model Data): kolom tiap entitas (termasuk `biaya_langganan`, `kategori_penyebab`, `wilayah`/`layanan` untuk tiket), kamus alias, dan kamus nilai.
- VAL-02 untuk Billing memakai kunci (`id_pelanggan`, `periode_tagihan`); sebelumnya akan mengarantina semua data multi-periode.
- VAL-05 memakai *periode target* (default periode terbaru, dapat dipilih).
- VAL-01 untuk `waktu_selesai` bersifat bersyarat (hanya bila `Closed`), supaya tiket terbuka tidak terkarantina.
- Aturan tiket tanpa pelanggan di Master ("Tidak Diketahui"), tampilan nilai asli di karantina, dan metrik selisih tagihan sebagai pengecualian eksplisit atas aturan "hanya baris valid".
- Excel dibaca per sheet (template 3 sheet dapat diunggah utuh); tanggal memakai format eksplisit, bukan hanya `dayfirst`.
- Sesi disimpan di disk; ditambahkan endpoint `/kpi` untuk filter di server; laporan menjadi lima sheet.
- Ditambahkan Bagian 9 (kunci jawaban data sampel), Lampiran A (fixture KPI), dan kolom "Cek Paham" di setiap milestone; milestone dipecah dari 5 menjadi 7.
