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


def _hitung_per_aturan(catatan_error: list[CatatanError], entitas: str) -> dict[str, int]:
    """Menjumlahkan jumlah_baris per kode_aturan untuk satu entitas."""
    hasil: dict[str, int] = {}
    for item in catatan_error:
        if item.entitas == entitas:
            hasil[item.kode_aturan] = hasil.get(item.kode_aturan, 0) + item.jumlah_baris
    return hasil


def _verifikasi_master_dan_billing(
    df_area: pd.DataFrame,
    df_tambahan: pd.DataFrame,
    df_billing: pd.DataFrame,
    catatan_error: list[CatatanError],
) -> None:
    """Memastikan jumlah baris, keunikan skenario Master, dan hitungan error Billing."""
    master_notes = [c for c in catatan_error if c.entitas == "pelanggan"]
    aturan_per_id: dict[str, list[str]] = {}
    for item in master_notes:
        aturan_per_id.setdefault(item.kunci_baris, []).append(item.kode_aturan)

    for id_pel, aturan in aturan_per_id.items():
        if id_pel == "NX-1070":
            assert sorted(aturan) == ["VAL-01", "VAL-04"], f"NX-1070 harusnya VAL-01+VAL-04, dapat {aturan}"
        else:
            assert len(aturan) == 1, f"{id_pel} muncul di lebih dari satu skenario: {aturan}"

    assert len(df_area) == 300
    assert len(df_tambahan) == 20
    assert len(df_billing) == 584, f"Harusnya 584 baris billing, dapat {len(df_billing)}"
    assert _hitung_per_aturan(catatan_error, "pelanggan") == {
        "VAL-01": 5, "VAL-02": 6, "VAL-04": 4, "VAL-05": 12
    }
    assert _hitung_per_aturan(catatan_error, "billing") == {
        "VAL-01": 3, "VAL-02": 4, "VAL-04": 4
    }


def main() -> None:
    """Menjalankan generator sampai tahap 4b (Master + Billing) di memori."""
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

    _verifikasi_master_dan_billing(df_area, df_tambahan, df_billing, catatan_error)

    print("\n=== Pemeriksaan Baris Contoh Master ===")
    print("NX-1062 & NX-1070 (area):")
    print(df_area[df_area["id_pelanggan"].isin(["NX-1062", "NX-1070"])].to_string(index=False))
    print("\nNX-1010 (area):")
    print(df_area[df_area["id_pelanggan"] == "NX-1010"].to_string(index=False))
    print("\nNX-1010 (tambahan):")
    print(df_tambahan[df_tambahan["id_pelanggan"] == "NX-1010"].to_string(index=False))

    print("\n=== Ringkasan Billing 4b ===")
    print(f"Total baris billing: {len(df_billing)}")
    hitungan_billing = _hitung_per_aturan(catatan_error, "billing")
    for kode in ("VAL-01", "VAL-02", "VAL-04"):
        print(f"  {kode}: {hitungan_billing.get(kode, 0)}")


if __name__ == "__main__":
    main()
