"""Generator data sampel operasional ISP dan _expected.json untuk Nexa Data Audit."""

from __future__ import annotations

import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, NamedTuple

import openpyxl
import pandas as pd

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent / "sample_data"
SLA_TARGET_JAM = 4.0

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
ALIAS_KOLOM_TAMBAHAN = {
    "id_pelanggan": "ID Pelanggan",
    "nama_pelanggan": "Nama",
    "status_pelanggan": "Status_Cust",
    "wilayah": "Area",
    "layanan": "Jenis Layanan",
    "biaya_langganan": "Tarif",
    "tanggal_aktivasi": "Tgl Aktivasi",
}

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
    nilai_asli: Any
    nilai_kotor: Any


def _buat_nama(rng: random.Random, layanan: str, nomor: int) -> str:
    """Membuat nama pelanggan yang deterministik berdasarkan layanan."""
    if layanan == "Dedicated Corporate":
        return f"{rng.choice(NAMA_PERUSAHAAN)} {nomor}"
    return f"{rng.choice(NAMA_DEPAN)} {rng.choice(NAMA_BELAKANG)}"


def _tentukan_layanan(rng: random.Random, nomor: int) -> str:
    """Menentukan layanan pelanggan dengan aturan khusus untuk ID tertentu."""
    if 1100 <= nomor <= 1107:
        return "Broadband"
    if 1108 <= nomor <= 1111:
        return "Dedicated Corporate"
    return "Dedicated Corporate" if rng.random() < 0.2 else "Broadband"


def buat_pelanggan_bersih(rng: random.Random) -> pd.DataFrame:
    """Membuat DataFrame 317 pelanggan unik yang bersih (NX-1001..NX-1317)."""
    tanggal_awal = datetime(2023, 1, 1)
    baris: list[dict[str, Any]] = []

    for nomor in range(1001, 1318):
        id_pelanggan = f"NX-{nomor}"
        status = "Nonaktif" if 1200 <= nomor <= 1219 else "Aktif"
        wilayah = rng.choice(WILAYAH_LIST)
        layanan = _tentukan_layanan(rng, nomor)
        biaya = LAYANAN_BIAYA[layanan]
        tgl_aktivasi = tanggal_awal + timedelta(days=rng.randint(0, 1000))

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
    """Membuat DataFrame tagihan bersih periode 09/2026 dan 10/2026 untuk semua pelanggan Aktif."""
    pelanggan_aktif = df_pelanggan[df_pelanggan["status_pelanggan"] == "Aktif"]
    baris: list[dict[str, Any]] = []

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
    """Membuat DataFrame 597 tiket gangguan unik yang bersih (termasuk 5 tiket NX-9999)."""
    aktif_ids = df_pelanggan.loc[df_pelanggan["status_pelanggan"] == "Aktif", "id_pelanggan"].tolist()
    mulai_periode = datetime(2026, 10, 1, 0, 0)
    baris: list[dict[str, Any]] = []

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


def pecah_master_pelanggan(df_pelanggan: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Memecah Master Pelanggan bersih menjadi area (300) dan tambahan awal (17)."""
    nomor = df_pelanggan["id_pelanggan"].str.removeprefix("NX-").astype(int)
    df_area = df_pelanggan[nomor <= 1300].copy().reset_index(drop=True)
    df_tambahan = df_pelanggan[nomor > 1300].copy().reset_index(drop=True)
    return df_area, df_tambahan


def tanam_error_master_val01(df_area: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menanam error VAL-01 (wilayah kosong) pada NX-1050..NX-1053 (4 baris)."""
    hasil = df_area.copy()
    hasil["wilayah"] = hasil["wilayah"].astype(object)
    target_ids = [f"NX-{n}" for n in range(1050, 1054)]
    hasil.loc[hasil["id_pelanggan"].isin(target_ids), "wilayah"] = None
    for id_pel in target_ids:
        catatan_error.append(CatatanError("pelanggan", id_pel, "VAL-01", 1))
    return hasil


def tanam_error_master_val04(df_area: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menanam error VAL-04 (biaya <= 0 dan tanggal tidak valid) pada NX-1060..NX-1062 (3 baris)."""
    hasil = df_area.copy()
    hasil["tanggal_aktivasi"] = hasil["tanggal_aktivasi"].astype(object)
    hasil.loc[hasil["id_pelanggan"] == "NX-1060", "biaya_langganan"] = 0
    hasil.loc[hasil["id_pelanggan"] == "NX-1061", "biaya_langganan"] = -150000
    hasil.loc[hasil["id_pelanggan"] == "NX-1062", "tanggal_aktivasi"] = "31/02/2026"
    for id_pel in ("NX-1060", "NX-1061", "NX-1062"):
        catatan_error.append(CatatanError("pelanggan", id_pel, "VAL-04", 1))
    return hasil


def tanam_error_master_multi(df_area: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menanam multi-error VAL-01 + VAL-04 pada NX-1070 (1 baris)."""
    hasil = df_area.copy()
    hasil["wilayah"] = hasil["wilayah"].astype(object)
    mask = hasil["id_pelanggan"] == "NX-1070"
    hasil.loc[mask, "wilayah"] = None
    hasil.loc[mask, "biaya_langganan"] = 0
    catatan_error.append(CatatanError("pelanggan", "NX-1070", "VAL-01", 1))
    catatan_error.append(CatatanError("pelanggan", "NX-1070", "VAL-04", 1))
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
    return hasil_tambahan


def tanam_error_master_val05(df_billing: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menghapus tagihan 10/2026 untuk NX-1100..NX-1111 (12 pelanggan) agar memicu VAL-05."""
    target_ids = [f"NX-{n}" for n in range(1100, 1112)]
    mask_hapus = (df_billing["periode_tagihan"] == "10/2026") & (
        df_billing["id_pelanggan"].isin(target_ids)
    )
    hasil_billing = df_billing.loc[~mask_hapus].copy().reset_index(drop=True)
    for id_pel in target_ids:
        catatan_error.append(CatatanError("pelanggan", id_pel, "VAL-05", 1))
    return hasil_billing


def tanam_error_billing_val01(df_billing: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menanam error VAL-01 (nominal_tagihan kosong) pada NX-1160..NX-1162 periode 09/2026."""
    hasil = df_billing.copy()
    hasil["nominal_tagihan"] = hasil["nominal_tagihan"].astype(object)
    target_ids = ["NX-1160", "NX-1161", "NX-1162"]
    mask = (hasil["periode_tagihan"] == "09/2026") & (hasil["id_pelanggan"].isin(target_ids))
    hasil.loc[mask, "nominal_tagihan"] = None
    for id_pel in target_ids:
        catatan_error.append(CatatanError("billing", f"{id_pel} (09/2026)", "VAL-01", 1))
    return hasil


def tanam_error_billing_val04(df_billing: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menanam error VAL-04 (nominal <= 0 dan periode tak terbaca) pada NX-1170..NX-1173."""
    hasil = df_billing.copy()
    hasil["nominal_tagihan"] = hasil["nominal_tagihan"].astype(object)
    hasil["periode_tagihan"] = hasil["periode_tagihan"].astype(object)
    p09 = hasil["periode_tagihan"] == "09/2026"
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1170"), "nominal_tagihan"] = 0
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1171"), "nominal_tagihan"] = -350000
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1172"), "periode_tagihan"] = "13/2026"
    hasil.loc[p09 & (hasil["id_pelanggan"] == "NX-1173"), "periode_tagihan"] = "bulan lalu"
    for id_pel, per in (
        ("NX-1170", "09/2026"),
        ("NX-1171", "09/2026"),
        ("NX-1172", "13/2026"),
        ("NX-1173", "bulan lalu"),
    ):
        catatan_error.append(CatatanError("billing", f"{id_pel} ({per})", "VAL-04", 1))
    return hasil


def tanam_error_billing_val02(df_billing: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menambahkan 1 baris ganda untuk NX-1150 dan NX-1151 pada periode 10/2026 (4 baris terdampak)."""
    duplikat_ids = ["NX-1150", "NX-1151"]
    mask = (df_billing["periode_tagihan"] == "10/2026") & (df_billing["id_pelanggan"].isin(duplikat_ids))
    baris_ganda = df_billing.loc[mask].copy()
    hasil = pd.concat([df_billing, baris_ganda], ignore_index=True)
    for id_pel in duplikat_ids:
        catatan_error.append(CatatanError("billing", f"{id_pel} (10/2026)", "VAL-02", 2))
    return hasil


def tanam_error_gangguan_val01_pelanggan(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Mengosongkan id_pelanggan pada TKT-2026-0101..0103 (VAL-01, 3 baris)."""
    hasil = df_gangguan.copy()
    hasil["id_pelanggan"] = hasil["id_pelanggan"].astype(object)
    target_ids = [f"TKT-2026-{n:04d}" for n in range(101, 104)]
    hasil.loc[hasil["id_tiket"].isin(target_ids), "id_pelanggan"] = None
    for id_tiket in target_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
    return hasil


def tanam_error_gangguan_val01_waktu_lapor(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Mengosongkan waktu_lapor pada TKT-2026-0111..0112 (VAL-01, 2 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_lapor"] = hasil["waktu_lapor"].astype(object)
    target_ids = [f"TKT-2026-{n:04d}" for n in range(111, 113)]
    hasil.loc[hasil["id_tiket"].isin(target_ids), "waktu_lapor"] = None
    for id_tiket in target_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
    return hasil


def tanam_error_gangguan_val01_waktu_selesai(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Memaksa status Closed lalu mengosongkan waktu_selesai pada TKT-2026-0121..0123 (3 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_selesai"] = hasil["waktu_selesai"].astype(object)
    target_ids = [f"TKT-2026-{n:04d}" for n in range(121, 124)]
    mask = hasil["id_tiket"].isin(target_ids)
    hasil.loc[mask, "status_tiket"] = "Closed"
    hasil.loc[mask, "waktu_selesai"] = None
    for id_tiket in target_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
    return hasil


def tanam_error_gangguan_val02(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menyalin persis tiket TKT-2026-0131..0133 ke akhir DataFrame (6 baris terdampak)."""
    duplikat_ids = [f"TKT-2026-{n:04d}" for n in range(131, 134)]
    baris_ganda = df_gangguan[df_gangguan["id_tiket"].isin(duplikat_ids)].copy()
    hasil = pd.concat([df_gangguan, baris_ganda], ignore_index=True)
    for id_tiket in duplikat_ids:
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-02", 2))
    return hasil


def tanam_error_gangguan_val03(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Membuat waktu_selesai < waktu_lapor (1-3 jam mundur) pada TKT-2026-0141..0146 (6 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_selesai"] = hasil["waktu_selesai"].astype(object)
    for idx, n in enumerate(range(141, 147)):
        id_tiket = f"TKT-2026-{n:04d}"
        mask = hasil["id_tiket"] == id_tiket
        lapor = pd.Timestamp(hasil.loc[mask, "waktu_lapor"].iloc[0])
        hasil.loc[mask, "status_tiket"] = "Closed"
        hasil.loc[mask, "waktu_selesai"] = lapor.to_pydatetime() - timedelta(hours=1 + (idx % 3))
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-03", 1))
    return hasil


def tanam_error_gangguan_val04_waktu_lapor(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Mengganti waktu_lapor menjadi teks tak terbaca pada TKT-2026-0151..0152 (2 baris)."""
    hasil = df_gangguan.copy()
    hasil["waktu_lapor"] = hasil["waktu_lapor"].astype(object)
    hasil.loc[hasil["id_tiket"] == "TKT-2026-0151", "waktu_lapor"] = "32/13/2026 08:00"
    hasil.loc[hasil["id_tiket"] == "TKT-2026-0152", "waktu_lapor"] = "kemarin sore"
    for id_tiket in ("TKT-2026-0151", "TKT-2026-0152"):
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-04", 1))
    return hasil


def tanam_error_gangguan_val04_status(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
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
    return hasil


def tanam_error_gangguan_multi(df_gangguan: pd.DataFrame, catatan_error: list[CatatanError]) -> pd.DataFrame:
    """Menanam multi-error VAL-01 (id_pelanggan kosong) + VAL-03 pada TKT-2026-0171..0172 (2 baris)."""
    hasil = df_gangguan.copy()
    hasil["id_pelanggan"] = hasil["id_pelanggan"].astype(object)
    hasil["waktu_selesai"] = hasil["waktu_selesai"].astype(object)
    for id_tiket in ("TKT-2026-0171", "TKT-2026-0172"):
        mask = hasil["id_tiket"] == id_tiket
        lapor = pd.Timestamp(hasil.loc[mask, "waktu_lapor"].iloc[0])
        hasil.loc[mask, "id_pelanggan"] = None
        hasil.loc[mask, "status_tiket"] = "Closed"
        hasil.loc[mask, "waktu_selesai"] = lapor.to_pydatetime() - timedelta(hours=2)
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-01", 1))
        catatan_error.append(CatatanError("gangguan", id_tiket, "VAL-03", 1))
    return hasil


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
    return [int(idx) for idx in df.index if _kunci_baris_df(df, entitas, int(idx)) not in kunci_error]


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
        kotor = rng.choice([" {v}", "{v} ", " {v} ", "  {v}"]).format(v=asal.lower())
        hasil.at[idx, kolom] = kotor
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "spasi_dan_huruf_kecil", asal, kotor))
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
        kotor = rng.choice([asal.lower(), asal.upper(), f" {asal.lower()}", f"{asal.upper()} "])
        hasil.at[idx, "wilayah"] = kotor
        catatan_kotor.append(CatatanKotor("pelanggan", kunci_bersih[idx], "wilayah", "kapital_dan_spasi", asal, kotor))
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
        asal = int(hasil.at[idx, kolom])
        ribuan = f"{asal:,}".replace(",", ".")
        kotor = f"Rp {ribuan}" if rng.random() < 0.6 else ribuan
        hasil.at[idx, kolom] = kotor
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "format_rupiah_teks", asal, kotor))
    return hasil


def kotori_tanggal(
    df: pd.DataFrame,
    kolom: str,
    indeks_target: list[int],
    kunci_bersih: dict[int, str],
    catatan_kotor: list[CatatanKotor],
    entitas: str,
    dengan_jam: bool,
) -> pd.DataFrame:
    """Mengubah tanggal/waktu asli menjadi teks DD/MM/YYYY (HH:MM) tanpa mengubah nilai tanggalnya."""
    hasil = df.copy()
    hasil[kolom] = hasil[kolom].astype(object)
    fmt = "%d/%m/%Y %H:%M" if dengan_jam else "%d/%m/%Y"
    for idx in indeks_target:
        nilai = hasil.at[idx, kolom]
        if pd.isna(nilai):
            continue
        dt_asli = pd.Timestamp(nilai).to_pydatetime()
        if not dengan_jam:
            dt_asli = dt_asli.replace(hour=0, minute=0, second=0, microsecond=0)
        kotor = dt_asli.strftime(fmt)
        hasil.at[idx, kolom] = kotor
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "tanggal_teks_ddmmyyyy", dt_asli, kotor))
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
        kotor = rng.choice(pilihan)
        hasil.at[idx, kolom] = kotor
        catatan_kotor.append(CatatanKotor(entitas, kunci_bersih[idx], kolom, "sinonim_kamus", asal, kotor))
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
        kotor = rng.choice([f"{tahun}-{bulan}", f"{bulan}-{tahun}", asal])
        hasil.at[idx, "periode_tagihan"] = kotor
        catatan_kotor.append(CatatanKotor("billing", kunci_bersih[idx], "periode_tagihan", "variasi_periode", asal, kotor))
    return hasil


def _pilih_indeks_dengan_tanggal_kecil(
    df: pd.DataFrame,
    kolom: str,
    kandidat: list[int],
    jumlah: int,
    rng: random.Random,
) -> list[int]:
    """Memilih indeks acak sambil memastikan ada minimal satu baris bertanggal hari <= 12."""
    terpilih = rng.sample(kandidat, min(jumlah, len(kandidat)))
    ada_hari_kecil = any(pd.Timestamp(df.at[i, kolom]).day <= 12 for i in terpilih if pd.notna(df.at[i, kolom]))
    if not ada_hari_kecil:
        kandidat_hari_kecil = [i for i in kandidat if pd.notna(df.at[i, kolom]) and pd.Timestamp(df.at[i, kolom]).day <= 12]
        if kandidat_hari_kecil:
            terpilih[0] = kandidat_hari_kecil[0]
    return terpilih


def _terapkan_kotor_pelanggan(
    df: pd.DataFrame,
    jumlah_target: int,
    catatan_error: list[CatatanError],
    catatan_kotor: list[CatatanKotor],
    rng: random.Random,
) -> tuple[pd.DataFrame, list[int]]:
    """Menerapkan variasi kotor tapi benar pada DataFrame pelanggan."""
    kandidat = _kandidat_indeks_bersih(df, "pelanggan", catatan_error)
    terpilih = _pilih_indeks_dengan_tanggal_kecil(df, "tanggal_aktivasi", kandidat, jumlah_target, rng)
    kunci_bersih = {idx: _kunci_baris_df(df, "pelanggan", idx) for idx in terpilih}

    sinonim_status = {"Aktif": ["aktif", "AKTIF", "active"], "Nonaktif": ["nonaktif", "tidak aktif"]}
    n = len(terpilih)
    hasil = kotori_wilayah(df, terpilih[: max(1, n // 2)], kunci_bersih, catatan_kotor, rng)
    hasil = kotori_nominal(hasil, "biaya_langganan", terpilih[n // 4 : (3 * n) // 4], kunci_bersih, catatan_kotor, "pelanggan", rng)
    hasil = kotori_tanggal(hasil, "tanggal_aktivasi", terpilih, kunci_bersih, catatan_kotor, "pelanggan", False)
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
    """Menerapkan variasi kotor tapi benar pada Log Gangguan."""
    kandidat = _kandidat_indeks_bersih(df, "gangguan", catatan_error)
    terpilih = _pilih_indeks_dengan_tanggal_kecil(df, "waktu_lapor", kandidat, jumlah_target, rng)
    kunci_bersih = {idx: _kunci_baris_df(df, "gangguan", idx) for idx in terpilih}

    sinonim_status = {"Closed": ["Selesai", "closed", "done"], "In Progress": ["proses"], "Open": ["baru"]}
    sinonim_kat = {"FO Cut": ["putus fo", "kabel fo"], "Perangkat ONT": ["ont", "modem"], "Konfigurasi Router/IP": ["router"]}

    n = len(terpilih)
    hasil = kotori_tanggal(df, "waktu_lapor", terpilih[: n // 2], kunci_bersih, catatan_kotor, "gangguan", True)
    hasil = kotori_tanggal(hasil, "waktu_selesai", terpilih[n // 4 : (3 * n) // 4], kunci_bersih, catatan_kotor, "gangguan", True)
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
    """Menerapkan variasi kotor tapi benar pada Rekap Billing."""
    kandidat = _kandidat_indeks_bersih(df, "billing", catatan_error)
    terpilih = rng.sample(kandidat, min(jumlah_target, len(kandidat)))
    kunci_bersih = {idx: _kunci_baris_df(df, "billing", idx) for idx in terpilih}

    n = len(terpilih)
    hasil = kotori_nominal(df, "nominal_tagihan", terpilih[: (2 * n) // 3], kunci_bersih, catatan_kotor, "billing", rng)
    hasil = kotori_periode_tagihan(hasil, terpilih[n // 3 :], kunci_bersih, catatan_kotor, rng)
    hasil = kotori_id_teks(hasil, "id_pelanggan", terpilih[: n // 2], kunci_bersih, catatan_kotor, "billing", rng)
    return hasil, terpilih


def hitung_baris_unik(catatan_error: list[CatatanError]) -> dict[str, int]:
    """Menurunkan jumlah baris unik terkarantina per entitas dari catatan_error."""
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


def _verifikasi_invarian_prd_91(
    df_area: pd.DataFrame,
    df_tambahan: pd.DataFrame,
    df_gangguan: pd.DataFrame,
    df_billing: pd.DataFrame,
    df_pelanggan_bersih: pd.DataFrame,
    df_billing_bersih: pd.DataFrame,
    catatan_error: list[CatatanError],
    catatan_kotor: list[CatatanKotor],
) -> None:
    """Memeriksa seluruh invarian PRD Bagian 9.1 dan tanggal kotor sebelum menulis file."""
    if len(df_area) != 300 or len(df_tambahan) != 20 or len(df_gangguan) != 600 or len(df_billing) != 584:
        raise AssertionError("Invarian jumlah baris file gagal (harus 300, 20, 600, 584).")

    aktif_unik = int((df_pelanggan_bersih["status_pelanggan"] == "Aktif").sum())
    if aktif_unik != 297:
        raise AssertionError(f"Invarian pelanggan Aktif unik gagal: {aktif_unik} != 297.")

    if int((df_billing_bersih["periode_tagihan"] == "09/2026").sum()) != 297:
        raise AssertionError("Invarian billing 09/2026 harus 297.")
    if int((df_billing_bersih["periode_tagihan"] == "10/2026").sum()) != 297:
        raise AssertionError("Invarian billing 10/2026 dasar harus 297 sebelum pengurangan VAL-05.")

    kunci_error = {(c.entitas, c.kunci_baris) for c in catatan_error}
    for item in catatan_kotor:
        if (item.entitas, item.kunci_baris) in kunci_error:
            raise AssertionError(f"Irisan baris kotor & error terdeteksi: {item}")
        if item.jenis_variasi == "tanggal_teks_ddmmyyyy":
            fmt = "%d/%m/%Y %H:%M" if " " in str(item.nilai_kotor) else "%d/%m/%Y"
            parsed = datetime.strptime(str(item.nilai_kotor), fmt)
            if parsed != item.nilai_asli:
                raise AssertionError(f"Tanggal kotor tidak cocok nilai asli: {item.nilai_kotor} != {item.nilai_asli}")

    ada_hari_kecil = any(
        datetime.strptime(str(c.nilai_kotor).split(" ")[0], "%d/%m/%Y").day <= 12
        for c in catatan_kotor
        if c.jenis_variasi == "tanggal_teks_ddmmyyyy"
    )
    if not ada_hari_kecil:
        raise AssertionError("Harus ada minimal satu tanggal kotor dengan hari <= 12.")

    unik = hitung_baris_unik(catatan_error)
    if unik != {"pelanggan": 26, "gangguan": 26, "billing": 11}:
        raise AssertionError(f"Invarian karantina unik gagal: {unik}")


def _hitung_kpi_referensi(
    df_pelanggan_bersih: pd.DataFrame,
    df_gangguan_bersih: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> dict[str, Any]:
    """Menghitung KPI referensi dari data bersih dikurangi tiket error (tanpa mengimpor core/)."""
    tiket_error = {c.kunci_baris for c in catatan_error if c.entitas == "gangguan"}
    pelanggan_error = {c.kunci_baris for c in catatan_error if c.entitas == "pelanggan"}

    valid_tiket = df_gangguan_bersih[~df_gangguan_bersih["id_tiket"].isin(tiket_error)].copy()

    master_lookup = df_pelanggan_bersih[~df_pelanggan_bersih["id_pelanggan"].isin({"NX-1010", "NX-1020", "NX-1030", "NX-1050", "NX-1051", "NX-1052", "NX-1053", "NX-1070"})]
    peta_wilayah = dict(zip(master_lookup["id_pelanggan"], master_lookup["wilayah"]))
    peta_layanan = dict(zip(master_lookup["id_pelanggan"], master_lookup["layanan"]))

    valid_tiket["wilayah"] = valid_tiket["id_pelanggan"].map(peta_wilayah).fillna("Tidak Diketahui")
    valid_tiket["layanan"] = valid_tiket["id_pelanggan"].map(peta_layanan).fillna("Tidak Diketahui")

    def _metrik_grup(sub: pd.DataFrame) -> dict[str, Any]:
        n_total = int(len(sub))
        closed = sub[sub["status_tiket"] == "Closed"]
        n_closed = int(len(closed))
        n_open = n_total - n_closed
        if n_closed == 0:
            return {"N_total": n_total, "N_closed": 0, "N_open": n_open, "mttr_jam": None, "sla_persen": None}
        durasi = (closed["waktu_selesai"] - closed["waktu_lapor"]).dt.total_seconds() / 3600.0
        mttr = round(float(durasi.mean()), 4)
        sla = round(float((durasi <= SLA_TARGET_JAM).sum() / n_closed * 100.0), 2)
        return {"N_total": n_total, "N_closed": n_closed, "N_open": n_open, "mttr_jam": mttr, "sla_persen": sla}

    ringkas = _metrik_grup(valid_tiket)
    dist_penyebab = {
        str(k): round(float(v / len(valid_tiket) * 100.0), 2)
        for k, v in valid_tiket["kategori_penyebab"].value_counts().items()
    }
    per_wilayah = {str(w): _metrik_grup(grp) for w, grp in valid_tiket.groupby("wilayah")}
    per_layanan = {str(l): _metrik_grup(grp) for l, grp in valid_tiket.groupby("layanan")}

    return {
        **ringkas,
        "distribusi_penyebab": dist_penyebab,
        "per_wilayah": per_wilayah,
        "per_layanan": per_layanan,
    }


def _bangun_daftar_karantina(
    df_area: pd.DataFrame,
    df_tambahan: pd.DataFrame,
    df_gangguan: pd.DataFrame,
    df_billing: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> list[dict[str, Any]]:
    """Menyusun daftar 63 baris karantina beserta nomor_baris_asal dari DataFrame akhir."""
    aturan_pelanggan: dict[str, list[str]] = {}
    aturan_gangguan: dict[str, list[str]] = {}
    aturan_billing: dict[str, list[str]] = {}
    for c in catatan_error:
        target = {"pelanggan": aturan_pelanggan, "gangguan": aturan_gangguan, "billing": aturan_billing}[c.entitas]
        target.setdefault(c.kunci_baris, []).append(c.kode_aturan)

    daftar: list[dict[str, Any]] = []
    for nama_file, df in (("pelanggan_area.xlsx", df_area), ("pelanggan_tambahan.xlsx", df_tambahan)):
        for idx, row in df.iterrows():
            kunci = str(row["id_pelanggan"]).strip().upper()
            if kunci in aturan_pelanggan:
                kode = "; ".join(sorted(set(aturan_pelanggan[kunci])))
                daftar.append({"entitas": "pelanggan", "sumber_file": nama_file, "nomor_baris_asal": int(idx) + 2, "kode_aturan": kode})

    for idx, row in df_gangguan.iterrows():
        kunci = str(row["id_tiket"]).strip().upper()
        if kunci in aturan_gangguan:
            kode = "; ".join(sorted(set(aturan_gangguan[kunci])))
            daftar.append({"entitas": "gangguan", "sumber_file": "log_gangguan_noc.csv", "nomor_baris_asal": int(idx) + 2, "kode_aturan": kode})

    for idx, row in df_billing.iterrows():
        kunci = f"{str(row['id_pelanggan']).strip().upper()} ({row['periode_tagihan']})"
        if kunci in aturan_billing:
            kode = "; ".join(sorted(set(aturan_billing[kunci])))
            daftar.append({"entitas": "billing", "sumber_file": "rekap_billing.xlsx", "nomor_baris_asal": int(idx) + 2, "kode_aturan": kode})

    return daftar


def _tulis_file_sampel(
    output_dir: Path,
    df_area: pd.DataFrame,
    df_tambahan: pd.DataFrame,
    df_gangguan: pd.DataFrame,
    df_billing: pd.DataFrame,
    expected: dict[str, Any],
) -> None:
    """Menulis 4 file sampel dan _expected.json ke output_dir lalu memverifikasi pembacaan ulang."""
    output_dir.mkdir(parents=True, exist_ok=True)
    df_tambahan_alias = df_tambahan.rename(columns=ALIAS_KOLOM_TAMBAHAN)

    df_area.to_excel(output_dir / "pelanggan_area.xlsx", index=False, engine="openpyxl")
    df_tambahan_alias.to_excel(output_dir / "pelanggan_tambahan.xlsx", index=False, engine="openpyxl")
    df_gangguan.to_csv(output_dir / "log_gangguan_noc.csv", index=False, encoding="utf-8")
    df_billing.to_excel(output_dir / "rekap_billing.xlsx", index=False, engine="openpyxl")

    with (output_dir / "_expected.json").open("w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2, sort_keys=True)

    assert len(pd.read_excel(output_dir / "pelanggan_area.xlsx")) == 300
    assert len(pd.read_excel(output_dir / "pelanggan_tambahan.xlsx")) == 20
    assert len(pd.read_csv(output_dir / "log_gangguan_noc.csv")) == 600
    assert len(pd.read_excel(output_dir / "rekap_billing.xlsx")) == 584

    wb = openpyxl.load_workbook(output_dir / "pelanggan_area.xlsx", read_only=True)
    ws = wb.active
    baris_header = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    idx_tgl = baris_header.index("tanggal_aktivasi") + 1
    idx_id = baris_header.index("id_pelanggan") + 1
    idx_wil = baris_header.index("wilayah") + 1
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[idx_id - 1] == "NX-1062":
            assert isinstance(row[idx_tgl - 1], str) and row[idx_tgl - 1] == "31/02/2026"
        if row[idx_id - 1] == "NX-1050":
            assert row[idx_wil - 1] is None
        if row[idx_id - 1] == "NX-1001":
            assert isinstance(row[idx_tgl - 1], (datetime, date))
    wb.close()


def generate_all(output_dir: Path = DEFAULT_OUTPUT_DIR, verbose: bool = True) -> dict[str, Any]:
    """Menjalankan seluruh pipeline generator data sampel dan menulis hasilnya ke output_dir."""
    rng = random.Random(42)

    df_pelanggan_bersih = buat_pelanggan_bersih(rng)
    df_billing_bersih = buat_billing_bersih(df_pelanggan_bersih)
    df_gangguan_bersih = buat_gangguan_bersih(rng, df_pelanggan_bersih)

    catatan_error: list[CatatanError] = []
    df_area, df_tambahan = pecah_master_pelanggan(df_pelanggan_bersih)
    df_area = tanam_error_master_val01(df_area, catatan_error)
    df_area = tanam_error_master_val04(df_area, catatan_error)
    df_area = tanam_error_master_multi(df_area, catatan_error)
    df_tambahan = tanam_error_master_val02(df_area, df_tambahan, catatan_error)
    df_billing = tanam_error_master_val05(df_billing_bersih, catatan_error)

    df_billing = tanam_error_billing_val01(df_billing, catatan_error)
    df_billing = tanam_error_billing_val04(df_billing, catatan_error)
    df_billing = tanam_error_billing_val02(df_billing, catatan_error)

    df_gangguan = tanam_error_gangguan_val01_pelanggan(df_gangguan_bersih, catatan_error)
    df_gangguan = tanam_error_gangguan_val01_waktu_lapor(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val01_waktu_selesai(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val02(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val03(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val04_waktu_lapor(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_val04_status(df_gangguan, catatan_error)
    df_gangguan = tanam_error_gangguan_multi(df_gangguan, catatan_error)

    catatan_kotor: list[CatatanKotor] = []
    df_area_kotor, _ = _terapkan_kotor_pelanggan(df_area, 45, catatan_error, catatan_kotor, rng)
    df_tambahan_kotor, _ = _terapkan_kotor_pelanggan(df_tambahan, 30, catatan_error, catatan_kotor, rng)
    df_gangguan_kotor, _ = _terapkan_kotor_gangguan(df_gangguan, 60, catatan_error, catatan_kotor, rng)
    df_billing_kotor, _ = _terapkan_kotor_billing(df_billing, 60, catatan_error, catatan_kotor, rng)

    _verifikasi_invarian_prd_91(
        df_area_kotor, df_tambahan_kotor, df_gangguan_kotor, df_billing_kotor,
        df_pelanggan_bersih, df_billing_bersih, catatan_error, catatan_kotor,
    )

    unik = hitung_baris_unik(catatan_error)
    per_aturan_total: dict[str, int] = {}
    for a in ("VAL-01", "VAL-02", "VAL-03", "VAL-04", "VAL-05"):
        per_aturan_total[a] = sum(_hitung_per_aturan(catatan_error, e).get(a, 0) for e in ("pelanggan", "gangguan", "billing"))

    expected: dict[str, Any] = {
        "periode_target": "2026-10",
        "ringkasan": {
            "total_baris": 320 + 600 + 584,
            "karantina": sum(unik.values()),
            "valid": (320 + 600 + 584) - sum(unik.values()),
            "per_entitas": {
                "pelanggan": {"masuk": 320, "karantina": unik["pelanggan"], "valid": 320 - unik["pelanggan"]},
                "gangguan": {"masuk": 600, "karantina": unik["gangguan"], "valid": 600 - unik["gangguan"]},
                "billing": {"masuk": 584, "karantina": unik["billing"], "valid": 584 - unik["billing"]},
            },
            "per_aturan": per_aturan_total,
        },
        "potensi_selisih_tagihan": {"jumlah_pelanggan": 12, "estimasi_rupiah": 12800000, "tanpa_estimasi": 0},
        "daftar_karantina": _bangun_daftar_karantina(df_area_kotor, df_tambahan_kotor, df_gangguan_kotor, df_billing_kotor, catatan_error),
        "kpi": _hitung_kpi_referensi(df_pelanggan_bersih, df_gangguan_bersih, catatan_error),
    }

    _tulis_file_sampel(output_dir, df_area_kotor, df_tambahan_kotor, df_gangguan_kotor, df_billing_kotor, expected)

    if verbose:
        print("=== 5 Contoh Kotor waktu_lapor (Asli vs Kotor) ===")
        for item in [c for c in catatan_kotor if c.kolom == "waktu_lapor"][:5]:
            print(f"  {item.kunci_baris}: {item.nilai_asli}  ->  '{item.nilai_kotor}'")
        print("\n=== 5 Contoh Kotor tanggal_aktivasi (Asli vs Kotor) ===")
        for item in [c for c in catatan_kotor if c.kolom == "tanggal_aktivasi"][:5]:
            print(f"  {item.kunci_baris}: {item.nilai_asli}  ->  '{item.nilai_kotor}'")
        print(f"\nFile sampel & _expected.json berhasil ditulis ke: {output_dir}")

    return expected


if __name__ == "__main__":
    generate_all()
