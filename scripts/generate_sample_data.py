"""Generator data sampel operasional ISP untuk Nexa Data Audit."""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from typing import NamedTuple

import pandas as pd


class CatatanError(NamedTuple):
    """Catatan satu skenario error yang ditanam pada data sampel."""

    entitas: str
    kunci_baris: str
    kode_aturan: str
    jumlah_baris: int


class CatatanKotor(NamedTuple):
    """Catatan satu variasi 'kotor tapi benar' yang diterapkan pada baris valid."""

    entitas: str
    kunci_baris: str
    kolom: str
    jenis_variasi: str

WILAYAH_LIST = ["Semarang", "Demak", "Kudus", "Salatiga"]
LAYANAN_BIAYA = {
    "Broadband": 350000,
    "Dedicated Corporate": 2500000,
}
KATEGORI_LIST = [
    "FO Cut",
    "Perangkat ONT",
    "Konfigurasi Router/IP",
    "Lainnya",
]

NAMA_DEPAN = [
    "Andi", "Budi", "Citra", "Dewi", "Eko", "Fajar", "Gita", "Hadi",
    "Indah", "Joko", "Kartika", "Lukman", "Maya", "Nugroho", "Putri", "Rudi",
]
NAMA_BELAKANG = [
    "Pratama", "Saputra", "Wijaya", "Santoso", "Kusuma", "Hidayat",
    "Lestari", "Nugraha", "Permana", "Rahayu", "Setiawan", "Utami",
]
NAMA_PERUSAHAAN = [
    "PT Maju Jaya", "CV Berkah Abadi", "PT Sinar Nusantara", "CV Karya Mandiri",
    "PT Graha Teknologi", "PT Mitra Sejahtera", "CV Cipta Solusi", "PT Bintang Timur",
]


def _buat_nama(rng: random.Random, layanan: str, nomor: int) -> str:
    """Membuat nama pelanggan yang deterministik berdasarkan layanan."""
    if layanan == "Dedicated Corporate":
        prefix = rng.choice(NAMA_PERUSAHAAN)
        return f"{prefix} {nomor}"
    return f"{rng.choice(NAMA_DEPAN)} {rng.choice(NAMA_BELAKANG)}"


def _tentukan_layanan(rng: random.Random, nomor: int) -> str:
    """Menentukan layanan pelanggan dengan aturan khusus untuk ID tertentu."""
    if 1100 <= nomor <= 1107:
        return "Broadband"
    if 1108 <= nomor <= 1111:
        return "Dedicated Corporate"
    return "Dedicated Corporate" if rng.random() < 0.2 else "Broadband"


def buat_pelanggan_bersih(rng: random.Random) -> pd.DataFrame:
    """Membuat DataFrame 317 pelanggan unik yang bersih (NX-1001..NX-1317).

    Input:
        rng: Instance random.Random dengan seed tetap.
    Output:
        DataFrame Master Pelanggan bersih (297 Aktif, 20 Nonaktif).
    """
    tanggal_awal = date(2023, 1, 1)
    baris: list[dict] = []

    for nomor in range(1001, 1318):
        id_pelanggan = f"NX-{nomor}"
        status = "Nonaktif" if 1200 <= nomor <= 1219 else "Aktif"
        wilayah = rng.choice(WILAYAH_LIST)
        layanan = _tentukan_layanan(rng, nomor)
        biaya = LAYANAN_BIAYA[layanan]
        tgl_aktivasi = (tanggal_awal + timedelta(days=rng.randint(0, 1000))).strftime("%d/%m/%Y")

        baris.append({
            "id_pelanggan": id_pelanggan,
            "nama_pelanggan": _buat_nama(rng, layanan, nomor),
            "status_pelanggan": status,
            "wilayah": wilayah,
            "layanan": layanan,
            "biaya_langganan": biaya,
            "tanggal_aktivasi": tgl_aktivasi,
        })

    return pd.DataFrame(baris)


def buat_billing_bersih(df_pelanggan: pd.DataFrame) -> pd.DataFrame:
    """Membuat DataFrame tagihan bersih periode 09/2026 dan 10/2026 untuk semua pelanggan Aktif.

    Input:
        df_pelanggan: DataFrame Master Pelanggan bersih.
    Output:
        DataFrame Rekap Billing bersih (297 baris per periode).
    """
    pelanggan_aktif = df_pelanggan[df_pelanggan["status_pelanggan"] == "Aktif"]
    baris: list[dict] = []

    for periode in ("09/2026", "10/2026"):
        for _, row in pelanggan_aktif.iterrows():
            baris.append({
                "id_pelanggan": row["id_pelanggan"],
                "periode_tagihan": periode,
                "nominal_tagihan": int(row["biaya_langganan"]),
            })

    return pd.DataFrame(baris)


def _pilih_status_tiket(rng: random.Random) -> str:
    """Memilih status tiket: mayoritas Closed, sisanya Open dan In Progress."""
    p = rng.random()
    if p < 0.85:
        return "Closed"
    if p < 0.93:
        return "Open"
    return "In Progress"


def buat_gangguan_bersih(rng: random.Random, df_pelanggan: pd.DataFrame) -> pd.DataFrame:
    """Membuat DataFrame 597 tiket gangguan unik yang bersih (termasuk 5 tiket NX-9999).

    Input:
        rng: Instance random.Random dengan seed tetap.
        df_pelanggan: DataFrame Master Pelanggan bersih (untuk mengambil ID aktif).
    Output:
        DataFrame Log Gangguan NOC bersih sebanyak 597 baris.
    """
    aktif_ids = df_pelanggan.loc[df_pelanggan["status_pelanggan"] == "Aktif", "id_pelanggan"].tolist()
    mulai_periode = datetime(2026, 10, 1, 0, 0)
    baris: list[dict] = []

    for idx in range(1, 598):
        id_tiket = f"TKT-2026-{idx:04d}"
        if idx <= 5:
            id_pelanggan = "NX-9999"
            status_tiket = "Closed"
        else:
            id_pelanggan = rng.choice(aktif_ids)
            status_tiket = _pilih_status_tiket(rng)

        offset_menit = rng.randint(0, 55 * 24 * 60)
        waktu_lapor = mulai_periode + timedelta(minutes=offset_menit)
        waktu_selesai = None
        if status_tiket == "Closed":
            durasi_menit = rng.randint(30, 600)
            waktu_selesai = waktu_lapor + timedelta(minutes=durasi_menit)

        baris.append({
            "id_tiket": id_tiket,
            "id_pelanggan": id_pelanggan,
            "waktu_lapor": waktu_lapor,
            "waktu_selesai": waktu_selesai,
            "status_tiket": status_tiket,
            "kategori_penyebab": rng.choice(KATEGORI_LIST),
        })

    return pd.DataFrame(baris)


def _verifikasi_data_bersih(
    df_pelanggan: pd.DataFrame,
    df_billing: pd.DataFrame,
    df_gangguan: pd.DataFrame,
) -> None:
    """Memastikan jumlah dan aturan data bersih sesuai ketentuan sebelum lanjut."""
    assert df_pelanggan["id_pelanggan"].nunique() == 317
    assert int((df_pelanggan["status_pelanggan"] == "Aktif").sum()) == 297
    assert int((df_pelanggan["status_pelanggan"] == "Nonaktif").sum()) == 20

    target_selisih = [f"NX-{n}" for n in range(1100, 1112)]
    total_selisih = int(df_pelanggan.loc[df_pelanggan["id_pelanggan"].isin(target_selisih), "biaya_langganan"].sum())
    assert total_selisih == 12_800_000, f"Harusnya 12_800_000, dapat {total_selisih}"

    assert int((df_billing["periode_tagihan"] == "09/2026").sum()) == 297
    assert int((df_billing["periode_tagihan"] == "10/2026").sum()) == 297

    assert len(df_gangguan) == 597
    assert df_gangguan["id_tiket"].nunique() == 597
    assert int((df_gangguan["id_pelanggan"] == "NX-9999").sum()) == 5

    closed = df_gangguan[df_gangguan["status_tiket"] == "Closed"]
    assert (closed["waktu_selesai"] > closed["waktu_lapor"]).all()
    open_or_prog = df_gangguan[df_gangguan["status_tiket"] != "Closed"]
    assert open_or_prog["waktu_selesai"].isna().all()


def pecah_master_pelanggan(df_pelanggan: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Memecah Master Pelanggan bersih menjadi area (300) dan tambahan awal (17).

    Input:
        df_pelanggan: DataFrame 317 pelanggan bersih.
    Output:
        Tuple (df_area, df_tambahan_awal) sebagai salinan independen.
    """
    nomor = df_pelanggan["id_pelanggan"].str.removeprefix("NX-").astype(int)
    df_area = df_pelanggan[nomor <= 1300].copy().reset_index(drop=True)
    df_tambahan = df_pelanggan[nomor > 1300].copy().reset_index(drop=True)
    return df_area, df_tambahan


def tanam_error_master_val01(
    df_area: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menanam error VAL-01 (wilayah kosong) pada NX-1050..NX-1053 (4 baris)."""
    hasil = df_area.copy()
    hasil["wilayah"] = hasil["wilayah"].astype(object)
    target_ids = [f"NX-{n}" for n in range(1050, 1054)]
    hasil.loc[hasil["id_pelanggan"].isin(target_ids), "wilayah"] = None

    for id_pel in target_ids:
        catatan_error.append(CatatanError("pelanggan", id_pel, "VAL-01", 1))
    print(f"[Master 4a] VAL-01 (wilayah kosong): {len(target_ids)} baris ditanam")
    return hasil


def tanam_error_master_val04(
    df_area: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menanam error VAL-04 (biaya <= 0 dan tanggal tidak valid) pada NX-1060..NX-1062 (3 baris)."""
    hasil = df_area.copy()
    hasil["tanggal_aktivasi"] = hasil["tanggal_aktivasi"].astype(object)

    hasil.loc[hasil["id_pelanggan"] == "NX-1060", "biaya_langganan"] = 0
    hasil.loc[hasil["id_pelanggan"] == "NX-1061", "biaya_langganan"] = -150000
    hasil.loc[hasil["id_pelanggan"] == "NX-1062", "tanggal_aktivasi"] = "31/02/2026"

    for id_pel in ("NX-1060", "NX-1061", "NX-1062"):
        catatan_error.append(CatatanError("pelanggan", id_pel, "VAL-04", 1))
    print("[Master 4a] VAL-04 (biaya/tanggal tidak valid): 3 baris ditanam")
    return hasil


def tanam_error_master_multi(
    df_area: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menanam multi-error VAL-01 + VAL-04 pada NX-1070 (1 baris)."""
    hasil = df_area.copy()
    hasil["wilayah"] = hasil["wilayah"].astype(object)
    mask = hasil["id_pelanggan"] == "NX-1070"
    hasil.loc[mask, "wilayah"] = None
    hasil.loc[mask, "biaya_langganan"] = 0

    catatan_error.append(CatatanError("pelanggan", "NX-1070", "VAL-01", 1))
    catatan_error.append(CatatanError("pelanggan", "NX-1070", "VAL-04", 1))
    print("[Master 4a] Multi-error VAL-01+VAL-04 (NX-1070): 1 baris ditanam")
    return hasil


def tanam_error_master_val02(
    df_area: pd.DataFrame,
    df_tambahan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menambahkan 3 duplikat lintas file (NX-1010, NX-1020, NX-1030) ke pelanggan_tambahan."""
    duplikat_ids = ["NX-1010", "NX-1020", "NX-1030"]
    baris_duplikat = df_area[df_area["id_pelanggan"].isin(duplikat_ids)].copy()
    hasil_tambahan = pd.concat([df_tambahan, baris_duplikat], ignore_index=True)

    for id_pel in duplikat_ids:
        catatan_error.append(CatatanError("pelanggan", id_pel, "VAL-02", 2))
    print(f"[Master 4a] VAL-02 (duplikat lintas file): {len(duplikat_ids) * 2} baris terdampak (3 ditambah)")
    return hasil_tambahan


def tanam_error_master_val05(
    df_billing: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menghapus tagihan 10/2026 untuk NX-1100..NX-1111 (12 pelanggan) agar memicu VAL-05."""
    target_ids = [f"NX-{n}" for n in range(1100, 1112)]
    mask_hapus = (df_billing["periode_tagihan"] == "10/2026") & (
        df_billing["id_pelanggan"].isin(target_ids)
    )
    hasil_billing = df_billing.loc[~mask_hapus].copy().reset_index(drop=True)

    for id_pel in target_ids:
        catatan_error.append(CatatanError("pelanggan", id_pel, "VAL-05", 1))
    print(f"[Master 4a] VAL-05 (hapus tagihan 10/2026): {len(target_ids)} pelanggan ditanam")
    return hasil_billing


def tanam_error_billing_val01(
    df_billing: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menanam error VAL-01 (nominal_tagihan kosong) pada NX-1160..NX-1162 periode 09/2026."""
    hasil = df_billing.copy()
    hasil["nominal_tagihan"] = hasil["nominal_tagihan"].astype(object)
    target_ids = ["NX-1160", "NX-1161", "NX-1162"]
    mask = (hasil["periode_tagihan"] == "09/2026") & (hasil["id_pelanggan"].isin(target_ids))
    hasil.loc[mask, "nominal_tagihan"] = None

    for id_pel in target_ids:
        catatan_error.append(CatatanError("billing", f"{id_pel} (09/2026)", "VAL-01", 1))
    print(f"[Billing 4b] VAL-01 (nominal kosong): {len(target_ids)} baris ditanam")
    return hasil


def tanam_error_billing_val04(
    df_billing: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menanam error VAL-04 (nominal <= 0 dan periode tak terbaca) pada NX-1170..NX-1173."""
    hasil = df_billing.copy()
    hasil["nominal_tagihan"] = hasil["nominal_tagihan"].astype(object)
    hasil["periode_tagihan"] = hasil["periode_tagihan"].astype(object)

    p09 = hasil["periode_tagihan"] == "09/2026"
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1170"), "nominal_tagihan"] = 0
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1171"), "nominal_tagihan"] = -350000
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1172"), "periode_tagihan"] = "13/2026"
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1173"), "periode_tagihan"] = "bulan lalu"

    for id_pel in ("NX-1170", "NX-1171", "NX-1172", "NX-1173"):
        catatan_error.append(CatatanError("billing", f"{id_pel} (09/2026)", "VAL-04", 1))
    print("[Billing 4b] VAL-04 (nominal <= 0 / periode tak terbaca): 4 baris ditanam")
    return hasil


def tanam_error_billing_val02(
    df_billing: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menambahkan 1 baris ganda untuk NX-1150 dan NX-1151 pada periode 10/2026 (4 baris terdampak)."""
    duplikat_ids = ["NX-1150", "NX-1151"]
    mask = (df_billing["periode_tagihan"] == "10/2026") & (df_billing["id_pelanggan"].isin(duplikat_ids))
    baris_ganda = df_billing.loc[mask].copy()
    hasil = pd.concat([df_billing, baris_ganda], ignore_index=True)

    for id_pel in duplikat_ids:
        catatan_error.append(CatatanError("billing", f"{id_pel} (10/2026)", "VAL-02", 2))
    print(f"[Billing 4b] VAL-02 (duplikat 10/2026): {len(duplikat_ids) * 2} baris terdampak (2 ditambahkan)")
    return hasil


def tanam_error_gangguan_val01_pelanggan(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Mengosongkan id_pelanggan pada TKT-2026-0101..0103 (VAL-01, 3 baris)."""
    hasil = df_gangguan.copy()
    hasil["id_pelanggan"] = hasil["id_pelanggan"].astype(object)
    target_ids = [f"TKT-2026-{n:04d}" for n in range(101, 104)]
    hasil.loc[hasil["id_tiket"].isin(target_ids), "id_pelanggan"] = None

    for id_tiket in target_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
    print(f"[Gangguan 4c] VAL-01 (id_pelanggan kosong): {len(target_ids)} baris ditanam")
    return hasil


def tanam_error_gangguan_val01_waktu_lapor(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Mengosongkan waktu_lapor pada TKT-2026-0111..0112 (VAL-01, 2 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_lapor"] = hasil["waktu_lapor"].astype(object)
    target_ids = [f"TKT-2026-{n:04d}" for n in range(111, 113)]
    hasil.loc[hasil["id_tiket"].isin(target_ids), "waktu_lapor"] = None

    for id_tiket in target_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
    print(f"[Gangguan 4c] VAL-01 (waktu_lapor kosong): {len(target_ids)} baris ditanam")
    return hasil


def tanam_error_gangguan_val01_waktu_selesai(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Memaksa status Closed lalu mengosongkan waktu_selesai pada TKT-2026-0121..0123 (3 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_selesai"] = hasil["waktu_selesai"].astype(object)
    target_ids = [f"TKT-2026-{n:04d}" for n in range(121, 124)]
    mask = hasil["id_tiket"].isin(target_ids)
    hasil.loc[mask, "status_tiket"] = "Closed"
    hasil.loc[mask, "waktu_selesai"] = None

    for id_tiket in target_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
    print(f"[Gangguan 4c] VAL-01 (Closed tanpa waktu_selesai): {len(target_ids)} baris ditanam")
    return hasil


def tanam_error_gangguan_val02(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menyalin persis tiket TKT-2026-0131..0133 ke akhir DataFrame (6 baris terdampak)."""
    duplikat_ids = [f"TKT-2026-{n:04d}" for n in range(131, 134)]
    baris_ganda = df_gangguan[df_gangguan["id_tiket"].isin(duplikat_ids)].copy()
    hasil = pd.concat([df_gangguan, baris_ganda], ignore_index=True)

    for id_tiket in duplikat_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-02", 2))
    print(f"[Gangguan 4c] VAL-02 (duplikat id_tiket): {len(duplikat_ids) * 2} baris terdampak (3 ditambahkan)")
    return hasil


def tanam_error_gangguan_val03(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Membuat waktu_selesai < waktu_lapor (1-3 jam mundur) pada TKT-2026-0141..0146 (6 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_selesai"] = hasil["waktu_selesai"].astype(object)
    target_ids = [f"TKT-2026-{n:04d}" for n in range(141, 147)]

    for idx, id_tiket in enumerate(target_ids):
        mask = hasil["id_tiket"] == id_tiket
        lapor = pd.Timestamp(hasil.loc[mask, "waktu_lapor"].iloc[0])
        hasil.loc[mask, "status_tiket"] = "Closed"
        hasil.loc[mask, "waktu_selesai"] = lapor.to_pydatetime() - timedelta(hours=1 + (idx % 3))
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-03", 1))

    print(f"[Gangguan 4c] VAL-03 (waktu_selesai < waktu_lapor): {len(target_ids)} baris ditanam")
    return hasil


def tanam_error_gangguan_val04_waktu_lapor(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Mengganti waktu_lapor menjadi teks tak terbaca pada TKT-2026-0151..0152 (2 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_lapor"] = hasil["waktu_lapor"].astype(object)
    hasil.loc[hasil["id_tiket"] == "TKT-2026-0151", "waktu_lapor"] = "32/13/2026 08:00"
    hasil.loc[hasil["id_tiket"] == "TKT-2026-0152", "waktu_lapor"] = "kemarin sore"

    for id_tiket in ("TKT-2026-0151", "TKT-2026-0152"):
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-04", 1))
    print("[Gangguan 4c] VAL-04 (waktu_lapor tak terbaca): 2 baris ditanam")
    return hasil


def tanam_error_gangguan_val04_status(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Mengubah status_tiket menjadi 'Tertunda' dan waktu_selesai kosong pada 0161..0162 (2 baris)."""
    hasil = df_gangguan.copy()
    hasil["status_tiket"] = hasil["status_tiket"].astype(object)
    hasil["waktu_selesai"] = hasil["waktu_selesai"].astype(object)
    target_ids = ["TKT-2026-0161", "TKT-2026-0162"]
    mask = hasil["id_tiket"].isin(target_ids)
    hasil.loc[mask, "status_tiket"] = "Tertunda"
    hasil.loc[mask, "waktu_selesai"] = None

    for id_tiket in target_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-04", 1))
    print("[Gangguan 4c] VAL-04 (status_tiket = Tertunda): 2 baris ditanam")
    return hasil


def tanam_error_gangguan_multi(
    df_gangguan: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> pd.DataFrame:
    """Menanam multi-error VAL-01 (id_pelanggan kosong) + VAL-03 pada TKT-2026-0171..0172 (2 baris)."""
    hasil = df_gangguan.copy()
    hasil["id_pelanggan"] = hasil["id_pelanggan"].astype(object)
    hasil["waktu_selesai"] = hasil["waktu_selesai"].astype(object)
    target_ids = ["TKT-2026-0171", "TKT-2026-0172"]

    for id_tiket in target_ids:
        mask = hasil["id_tiket"] == id_tiket
        lapor = pd.Timestamp(hasil.loc[mask, "waktu_lapor"].iloc[0])
        hasil.loc[mask, "id_pelanggan"] = None
        hasil.loc[mask, "status_tiket"] = "Closed"
        hasil.loc[mask, "waktu_selesai"] = lapor.to_pydatetime() - timedelta(hours=2)
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-03", 1))

    print(f"[Gangguan 4c] Multi-error VAL-01+VAL-03: {len(target_ids)} baris ditanam")
    return hasil


def hitung_baris_unik(catatan_error: list[CatatanError]) -> dict[str, int]:
    """Menurunkan jumlah baris unik terkarantina per entitas dari catatan_error.

    Mengambil nilai jumlah_baris maksimum per kunci unik per entitas, lalu menjumlahkannya.
    """
    maks_per_kunci: dict[tuple[str, str], int] = {}
    for item in catatan_error:
        kunci = (item.entitas, item.kunci_baris)
        maks_per_kunci[kunci] = max(maks_per_kunci.get(kunci, 0), item.jumlah_baris)

    total_per_entitas: dict[str, int] = {}
    for (entitas, _), jml in maks_per_kunci.items():
        total_per_entitas[entitas] = total_per_entitas.get(entitas, 0) + jml
    return total_per_entitas


def _hitung_per_aturan(catatan_error: list[CatatanError], entitas: str) -> dict[str, int]:
    """Menjumlahkan jumlah_baris per kode_aturan untuk satu entitas."""
    hasil: dict[str, int] = {}
    for item in catatan_error:
        if item.entitas == entitas:
            hasil[item.kode_aturan] = hasil.get(item.kode_aturan, 0) + item.jumlah_baris
    return hasil


def _verifikasi_semua_error(
    df_area: pd.DataFrame,
    df_tambahan: pd.DataFrame,
    df_gangguan: pd.DataFrame,
    df_billing: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> None:
    """Memastikan jumlah baris, keunikan skenario, dan kesesuaian total dengan tabel PRD 9.3."""
    for entitas, pengecualian in (
        ("pelanggan", {"NX-1070": ["VAL-01", "VAL-04"]}),
        ("gangguan", {"TKT-2026-0171": ["VAL-01", "VAL-03"], "TKT-2026-0172": ["VAL-01", "VAL-03"]}),
    ):
        aturan_per_kunci: dict[str, list[str]] = {}
        for item in catatan_error:
            if item.entitas == entitas:
                aturan_per_kunci.setdefault(item.kunci_baris, []).append(item.kode_aturan)
        for kunci, aturan in aturan_per_kunci.items():
            if kunci in pengecualian:
                assert sorted(aturan) == pengecualian[kunci], f"{kunci}: {aturan}"
            else:
                assert len(aturan) == 1, f"{kunci} muncul di lebih dari satu skenario: {aturan}"

    assert len(df_area) == 300 and len(df_tambahan) == 20
    assert len(df_gangguan) == 600, f"Harusnya 600 baris gangguan, dapat {len(df_gangguan)}"
    assert len(df_billing) == 584, f"Harusnya 584 baris billing, dapat {len(df_billing)}"

    unik = hitung_baris_unik(catatan_error)
    assert unik == {"pelanggan": 26, "gangguan": 26, "billing": 11}, unik
    assert _hitung_per_aturan(catatan_error, "pelanggan") == {"VAL-01": 5, "VAL-02": 6, "VAL-04": 4, "VAL-05": 12}
    assert _hitung_per_aturan(catatan_error, "gangguan") == {"VAL-01": 10, "VAL-02": 6, "VAL-03": 8, "VAL-04": 4}
    assert _hitung_per_aturan(catatan_error, "billing") == {"VAL-01": 3, "VAL-02": 4, "VAL-04": 4}


def _cetak_ringkasan_prd_93(
    masuk_per_entitas: dict[str, int],
    catatan_error: list[CatatanError],
) -> None:
    """Mencetak tabel gabungan sesuai format PRD Bagian 9.3."""
    unik = hitung_baris_unik(catatan_error)
    aturan_list = ("VAL-01", "VAL-02", "VAL-03", "VAL-04", "VAL-05")
    print("\n=== Tabel Ringkasan Gabungan (PRD 9.3) ===")
    header = f"{'Entitas':<10} {'Masuk':>6} {'Karantina':>10} {'Valid':>6}  " + "  ".join(f"{a:>6}" for a in aturan_list)
    print(header)
    print("-" * len(header))

    total_masuk, total_karantina, total_valid = 0, 0, 0
    total_aturan = {a: 0 for a in aturan_list}
    for ent, label in (("pelanggan", "Pelanggan"), ("gangguan", "Gangguan"), ("billing", "Billing")):
        masuk = masuk_per_entitas[ent]
        kar = unik[ent]
        val = masuk - kar
        total_masuk += masuk
        total_karantina += kar
        total_valid += val
        per_a = _hitung_per_aturan(catatan_error, ent)
        for a in aturan_list:
            total_aturan[a] += per_a.get(a, 0)
        kolom_a = "  ".join(f"{per_a.get(a, 0):>6}" if per_a.get(a, 0) else f"{'—':>6}" for a in aturan_list)
        print(f"{label:<10} {masuk:>6} {kar:>10} {val:>6}  {kolom_a}")

    print("-" * len(header))
    kolom_tot = "  ".join(f"{total_aturan[a]:>6}" for a in aturan_list)
    print(f"{'Total':<10} {total_masuk:>6} {total_karantina:>10} {total_valid:>6}  {kolom_tot}")


def _kunci_baris_df(df: pd.DataFrame, entitas: str, idx: int) -> str:
    """Mengembalikan kunci baris bersih untuk pencatatan catatan_kotor."""
    if entitas == "billing":
        return f"{df.at[idx, 'id_pelanggan']} ({df.at[idx, 'periode_tagihan']})"
    kolom_kunci = "id_pelanggan" if entitas == "pelanggan" else "id_tiket"
    return str(df.at[idx, kolom_kunci])


def _kandidat_indeks_bersih(
    df: pd.DataFrame,
    entitas: str,
    catatan_error: list[CatatanError],
) -> list[int]:
    """Mengembalikan indeks baris yang tidak terlibat skenario error mana pun."""
    kunci_error = {c.kunci_baris for c in catatan_error if c.entitas == entitas}
    kandidat: list[int] = []
    for idx in df.index:
        if _kunci_baris_df(df, entitas, int(idx)) not in kunci_error:
            kandidat.append(int(idx))
    return kandidat


def kotori_id_teks(
    df: pd.DataFrame,
    kolom: str,
    indeks_target: list[int],
    kunci_bersih: dict[int, str],
    catatan_kotor: list[CatatanKotor],
    entitas: str,
    rng: random.Random,
) -> pd.DataFrame:
    """Mengotori kolom ID (spasi di tepi + huruf kecil) pada baris terpilih."""
    hasil = df.copy()
    hasil[kolom] = hasil[kolom].astype(object)
    for idx in indeks_target:
        asal = str(hasil.at[idx, kolom])
        pola = rng.choice([" {v}", "{v} ", " {v} ", "  {v}"])
        hasil.at[idx, kolom] = pola.format(v=asal.lower())
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "spasi_dan_huruf_kecil"))
    return hasil


def kotori_wilayah(
    df: pd.DataFrame,
    indeks_target: list[int],
    kunci_bersih: dict[int, str],
    catatan_kotor: list[CatatanKotor],
    rng: random.Random,
) -> pd.DataFrame:
    """Mengotori kolom wilayah (huruf kecil/kapital semua + spasi)."""
    hasil = df.copy()
    hasil["wilayah"] = hasil["wilayah"].astype(object)
    for idx in indeks_target:
        asal = str(hasil.at[idx, "wilayah"])
        gaya = rng.choice([asal.lower(), asal.upper(), f" {asal.lower()}", f"{asal.upper()} "])
        hasil.at[idx, "wilayah"] = gaya
        catatan_kotor.append(CatatanKotor("pelanggan", kunci_bersih[idx], "wilayah", "kapital_dan_spasi"))
    return hasil


def kotori_nominal(
    df: pd.DataFrame,
    kolom: str,
    indeks_target: list[int],
    kunci_bersih: dict[int, str],
    catatan_kotor: list[CatatanKotor],
    entitas: str,
    rng: random.Random,
) -> pd.DataFrame:
    """Mengubah angka nominal/biaya menjadi teks 'Rp 350.000' atau '350.000'."""
    hasil = df.copy()
    hasil[kolom] = hasil[kolom].astype(object)
    for idx in indeks_target:
        nilai = int(hasil.at[idx, kolom])
        ribuan = f"{nilai:,}".replace(",", ".")
        teks = f"Rp {ribuan}" if rng.random() < 0.6 else ribuan
        hasil.at[idx, kolom] = teks
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "format_rupiah_teks"))
    return hasil


def kotori_tanggal(
    df: pd.DataFrame,
    kolom: str,
    indeks_target: list[int],
    kunci_bersih: dict[int, str],
    catatan_kotor: list[CatatanKotor],
    entitas: str,
    dengan_jam: bool,
    rng: random.Random,
) -> pd.DataFrame:
    """Mengubah sebagian tanggal/waktu ke teks DD/MM/YYYY (HH:MM) dengan minimal satu hari <= 12."""
    hasil = df.copy()
    hasil[kolom] = hasil[kolom].astype(object)
    ada_ambiguous = False
    for pos, idx in enumerate(indeks_target):
        nilai = hasil.at[idx, kolom]
        if pd.isna(nilai):
            continue
        if isinstance(nilai, str):
            dt = datetime.strptime(nilai, "%d/%m/%Y")
        else:
            dt = pd.Timestamp(nilai).to_pydatetime()
        if pos == 0 and not ada_ambiguous:
            dt = dt.replace(day=3, month=4, year=2026)
            ada_ambiguous = True
        fmt = "%d/%m/%Y %H:%M" if dengan_jam else "%d/%m/%Y"
        hasil.at[idx, kolom] = dt.strftime(fmt)
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "tanggal_teks_ddmmyyyy"))
    return hasil


def kotori_status_atau_kategori(
    df: pd.DataFrame,
    kolom: str,
    kamus_sinonim: dict[str, list[str]],
    indeks_target: list[int],
    kunci_bersih: dict[int, str],
    catatan_kotor: list[CatatanKotor],
    entitas: str,
    rng: random.Random,
) -> pd.DataFrame:
    """Mengganti nilai baku status/kategori dengan sinonim kotor yang valid di kamus PRD 5.4."""
    hasil = df.copy()
    hasil[kolom] = hasil[kolom].astype(object)
    for idx in indeks_target:
        asal = str(hasil.at[idx, kolom])
        pilihan = kamus_sinonim.get(asal)
        if not pilihan:
            continue
        hasil.at[idx, kolom] = rng.choice(pilihan)
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "sinonim_kamus"))
    return hasil


def kotori_periode_tagihan(
    df: pd.DataFrame,
    indeks_target: list[int],
    kunci_bersih: dict[int, str],
    catatan_kotor: list[CatatanKotor],
    rng: random.Random,
) -> pd.DataFrame:
    """Memvariasikan format periode_tagihan menjadi MM/YYYY, YYYY-MM, atau MM-YYYY."""
    hasil = df.copy()
    hasil["periode_tagihan"] = hasil["periode_tagihan"].astype(object)
    for idx in indeks_target:
        asal = str(hasil.at[idx, "periode_tagihan"])
        bulan, tahun = asal.split("/")
        hasil.at[idx, "periode_tagihan"] = rng.choice([f"{tahun}-{bulan}", f"{bulan}-{tahun}", asal])
        catatan_kotor.append(CatatanKotor("billing", kunci_bersih[idx], "periode_tagihan", "variasi_periode"))
    return hasil


def _terapkan_kotor_pelanggan(
    df: pd.DataFrame,
    entitas_file: str,
    jumlah_target: int,
    catatan_error: list[CatatanError],
    catatan_kotor: list[CatatanKotor],
    rng: random.Random,
) -> tuple[pd.DataFrame, list[int]]:
    """Menerapkan variasi kotor tapi benar pada DataFrame pelanggan (area atau tambahan)."""
    kandidat = _kandidat_indeks_bersih(df, "pelanggan", catatan_error)
    terpilih = rng.sample(kandidat, min(jumlah_target, len(kandidat)))
    kunci_bersih = {idx: _kunci_baris_df(df, "pelanggan", idx) for idx in terpilih}

    hasil = df.copy()
    sinonim_status = {"Aktif": ["aktif", "AKTIF", "active"], "Nonaktif": ["nonaktif", "tidak aktif"]}
    n = len(terpilih)
    hasil = kotori_wilayah(hasil, terpilih[: max(1, n // 2)], kunci_bersih, catatan_kotor, rng)
    hasil = kotori_nominal(hasil, "biaya_langganan", terpilih[n // 4 : (3 * n) // 4], kunci_bersih, catatan_kotor, "pelanggan", rng)
    hasil = kotori_tanggal(hasil, "tanggal_aktivasi", terpilih[n // 3 :], kunci_bersih, catatan_kotor, "pelanggan", False, rng)
    hasil = kotori_status_atau_kategori(hasil, "status_pelanggan", sinonim_status, terpilih[: n // 2], kunci_bersih, catatan_kotor, "pelanggan", rng)
    hasil = kotori_id_teks(hasil, "id_pelanggan", terpilih[n // 5 :], kunci_bersih, catatan_kotor, "pelanggan", rng)
    return hasil, terpilih


def _terapkan_kotor_gangguan(
    df: pd.DataFrame,
    jumlah_target: int,
    catatan_error: list[CatatanError],
    catatan_kotor: list[CatatanKotor],
    rng: random.Random,
) -> tuple[pd.DataFrame, list[int]]:
    """Menerapkan variasi kotor tapi benar pada Log Gangguan (minimal 30 baris)."""
    kandidat = _kandidat_indeks_bersih(df, "gangguan", catatan_error)
    terpilih = rng.sample(kandidat, min(jumlah_target, len(kandidat)))
    kunci_bersih = {idx: _kunci_baris_df(df, "gangguan", idx) for idx in terpilih}

    sinonim_status = {"Closed": ["Selesai", "closed", "done"], "In Progress": ["proses"], "Open": ["baru"]}
    sinonim_kat = {"FO Cut": ["putus fo", "kabel fo"], "Perangkat ONT": ["ont", "modem"], "Konfigurasi Router/IP": ["router"]}

    hasil = df.copy()
    n = len(terpilih)
    hasil = kotori_tanggal(hasil, "waktu_lapor", terpilih[: n // 2], kunci_bersih, catatan_kotor, "gangguan", True, rng)
    hasil = kotori_tanggal(hasil, "waktu_selesai", terpilih[n // 4 : (3 * n) // 4], kunci_bersih, catatan_kotor, "gangguan", True, rng)
    hasil = kotori_status_atau_kategori(hasil, "status_tiket", sinonim_status, terpilih[n // 3 :], kunci_bersih, catatan_kotor, "gangguan", rng)
    hasil = kotori_status_atau_kategori(hasil, "kategori_penyebab", sinonim_kat, terpilih[: (2 * n) // 3], kunci_bersih, catatan_kotor, "gangguan", rng)
    hasil = kotori_id_teks(hasil, "id_tiket", terpilih[: n // 2], kunci_bersih, catatan_kotor, "gangguan", rng)
    hasil = kotori_id_teks(hasil, "id_pelanggan", terpilih[n // 2 :], kunci_bersih, catatan_kotor, "gangguan", rng)
    return hasil, terpilih


def _terapkan_kotor_billing(
    df: pd.DataFrame,
    jumlah_target: int,
    catatan_error: list[CatatanError],
    catatan_kotor: list[CatatanKotor],
    rng: random.Random,
) -> tuple[pd.DataFrame, list[int]]:
    """Menerapkan variasi kotor tapi benar pada Rekap Billing (minimal 30 baris)."""
    kandidat = _kandidat_indeks_bersih(df, "billing", catatan_error)
    terpilih = rng.sample(kandidat, min(jumlah_target, len(kandidat)))
    kunci_bersih = {idx: _kunci_baris_df(df, "billing", idx) for idx in terpilih}

    hasil = df.copy()
    n = len(terpilih)
    hasil = kotori_nominal(hasil, "nominal_tagihan", terpilih[: (2 * n) // 3], kunci_bersih, catatan_kotor, "billing", rng)
    hasil = kotori_periode_tagihan(hasil, terpilih[n // 3 :], kunci_bersih, catatan_kotor, rng)
    hasil = kotori_id_teks(hasil, "id_pelanggan", terpilih[: n // 2], kunci_bersih, catatan_kotor, "billing", rng)
    return hasil, terpilih


def _cetak_contoh_kotor(nama_file: str, df_sebelum: pd.DataFrame, df_sesudah: pd.DataFrame, indeks: list[int]) -> None:
    """Mencetak jumlah baris dikotori serta 3 contoh sebelum/sesudah per file."""
    print(f"\n=== Kotor Tapi Benar: {nama_file} ({len(indeks)} baris dikotori) ===")
    for idx in indeks[:3]:
        print(f"  [Baris idx={idx}]")
        print(f"    Sebelum: {df_sebelum.loc[idx].to_dict()}")
        print(f"    Sesudah: {df_sesudah.loc[idx].to_dict()}")


def _verifikasi_data_kotor(
    catatan_error: list[CatatanError],
    catatan_kotor: list[CatatanKotor],
    indeks_per_file: dict[str, list[int]],
) -> None:
    """Memastikan baris kotor tidak beririsan dengan baris error dan jumlah minimal terpenuhi."""
    kunci_error = {(c.entitas, c.kunci_baris) for c in catatan_error}
    for item in catatan_kotor:
        assert (item.entitas, item.kunci_baris) not in kunci_error, f"Irisan error & kotor: {item}"

    assert len(indeks_per_file["pelanggan_area"]) >= 30
    assert len(indeks_per_file["pelanggan_tambahan"]) == 17  # seluruh baris non-error dari 20 baris
    assert len(indeks_per_file["log_gangguan"]) >= 30
    assert len(indeks_per_file["rekap_billing"]) >= 30


def main() -> None:
    """Menjalankan generator sampai tahap 5 (termasuk baris kotor tapi benar) di memori."""
    rng = random.Random(42)

    df_pelanggan = buat_pelanggan_bersih(rng)
    df_billing = buat_billing_bersih(df_pelanggan)
    df_gangguan = buat_gangguan_bersih(rng, df_pelanggan)
    _verifikasi_data_bersih(df_pelanggan, df_billing, df_gangguan)

    catatan_error: list[CatatanError] = []
    df_area, df_tambahan = pecah_master_pelanggan(df_pelanggan)
    df_area = tanam_error_master_val01(df_area, catatan_error)
    df_area = tanam_error_master_val04(df_area, catatan_error)
    df_area = tanam_error_master_multi(df_area, catatan_error)
    df_tambahan = tanam_error_master_val02(df_area, df_tambahan, catatan_error)
    df_billing = tanam_error_master_val05(df_billing, catatan_error)

    df_billing = tanam_error_billing_val01(df_billing, catatan_error)
    df_billing = tanam_error_billing_val04(df_billing, catatan_error)
    df_billing = tanam_error_billing_val02(df_billing, catatan_error)

    df_gangguan = tanam_error_gangguan_val01_pelanggan(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val01_waktu_lapor(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val01_waktu_selesai(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val02(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val03(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val04_waktu_lapor(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val04_status(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_multi(df_gangguan, catatan_error)

    catatan_kotor: list[CatatanKotor] = []
    df_area_kotor, idx_area = _terapkan_kotor_pelanggan(df_area, "pelanggan_area", 45, catatan_error, catatan_kotor, rng)
    df_tambahan_kotor, idx_tambahan = _terapkan_kotor_pelanggan(df_tambahan, "pelanggan_tambahan", 30, catatan_error, catatan_kotor, rng)
    df_gangguan_kotor, idx_gangguan = _terapkan_kotor_gangguan(df_gangguan, 60, catatan_error, catatan_kotor, rng)
    df_billing_kotor, idx_billing = _terapkan_kotor_billing(df_billing, 60, catatan_error, catatan_kotor, rng)

    _verifikasi_semua_error(df_area_kotor, df_tambahan_kotor, df_gangguan_kotor, df_billing_kotor, catatan_error)
    _verifikasi_data_kotor(
        catatan_error,
        catatan_kotor,
        {
            "pelanggan_area": idx_area,
            "pelanggan_tambahan": idx_tambahan,
            "log_gangguan": idx_gangguan,
            "rekap_billing": idx_billing,
        },
    )

    _cetak_contoh_kotor("pelanggan_area.xlsx", df_area, df_area_kotor, idx_area)
    _cetak_contoh_kotor("pelanggan_tambahan.xlsx", df_tambahan, df_tambahan_kotor, idx_tambahan)
    _cetak_contoh_kotor("log_gangguan_noc.csv", df_gangguan, df_gangguan_kotor, idx_gangguan)
    _cetak_contoh_kotor("rekap_billing.xlsx", df_billing, df_billing_kotor, idx_billing)

    _cetak_ringkasan_prd_93(
        {
            "pelanggan": len(df_area_kotor) + len(df_tambahan_kotor),
            "gangguan": len(df_gangguan_kotor),
            "billing": len(df_billing_kotor),
        },
        catatan_error,
    )


if __name__ == "__main__":
    main()
