"""Generator data sampel operasional ISP untuk Nexa Data Audit."""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta

import pandas as pd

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


def main() -> None:
    """Menjalankan generator data bersih di memori dan mencetak ringkasannya."""
    rng = random.Random(42)

    df_pelanggan = buat_pelanggan_bersih(rng)
    df_billing = buat_billing_bersih(df_pelanggan)
    df_gangguan = buat_gangguan_bersih(rng, df_pelanggan)

    _verifikasi_data_bersih(df_pelanggan, df_billing, df_gangguan)

    print("=== 5 Baris Pertama Pelanggan ===")
    print(df_pelanggan.head(5).to_string(index=False))
    print("\n=== Distribusi Wilayah ===")
    print(df_pelanggan["wilayah"].value_counts().to_string())
    print("\n=== Distribusi Layanan ===")
    print(df_pelanggan["layanan"].value_counts().to_string())

    print("\n=== Ringkasan Hitungan ===")
    print(f"Pelanggan unik     : {df_pelanggan['id_pelanggan'].nunique()}")
    print(f"Pelanggan Aktif    : {(df_pelanggan['status_pelanggan'] == 'Aktif').sum()}")
    print(f"Tagihan 09/2026    : {(df_billing['periode_tagihan'] == '09/2026').sum()}")
    print(f"Tagihan 10/2026    : {(df_billing['periode_tagihan'] == '10/2026').sum()}")
    print(f"Tiket unik         : {df_gangguan['id_tiket'].nunique()}")
    print(f"Tiket NX-9999      : {(df_gangguan['id_pelanggan'] == 'NX-9999').sum()}")
    print("Status tiket:\n" + df_gangguan["status_tiket"].value_counts().to_string())


if __name__ == "__main__":
    main()
