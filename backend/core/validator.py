"""Modul validasi aturan VAL-01 hingga VAL-05 dan pemisahan baris karantina."""

from __future__ import annotations

import pandas as pd

from backend.core.config import KAMUS_NILAI, SKEMA_ENTITAS

KOLOM_HASIL_VALIDASI: tuple[str, ...] = (
    "kode_aturan",
    "alasan_error",
    "saran_perbaikan",
)

SARAN_VAL01 = "Lengkapi kolom yang kosong pada file sumber"
ALASAN_VAL02 = "ID/kunci tercatat ganda (termasuk lintas file)"
SARAN_VAL02 = "Bandingkan baris kembar, lalu hapus yang salah di file asal"
ALASAN_VAL03 = "Waktu selesai lebih awal dari waktu lapor"
SARAN_VAL03 = "Periksa kembali jam penyelesaian tiket di sistem NOC"
ALASAN_VAL04_FORMAT = "Format tanggal salah"
ALASAN_VAL04_NOMINAL = "nominal tidak wajar"
SARAN_VAL04 = "Ubah tanggal ke DD/MM/YYYY, cek nominal, atau samakan nilai dengan pilihan baku"
KOLOM_TANGGAL_VAL04: tuple[str, ...] = (
    "tanggal_aktivasi",
    "waktu_lapor",
    "waktu_selesai",
    "periode_tagihan",
)
KOLOM_ANGKA_VAL04: tuple[str, ...] = ("biaya_langganan", "nominal_tagihan")
KOLOM_KAMUS_VAL04: tuple[str, ...] = ("status_pelanggan", "layanan", "status_tiket")
SARAN_VAL05 = "Koordinasikan dengan tim Billing untuk penerbitan invoice"


def _kolom_kosong(df: pd.DataFrame, kolom: str) -> pd.Series:
    """Menandai sel kosong pada sebuah kolom, kecuali sel yang gagal dibaca cleaner."""
    if kolom not in df.columns:
        return pd.Series(True, index=df.index)

    nilai = df[kolom]
    kosong = nilai.isna()
    if nilai.dtype == object or pd.api.types.is_string_dtype(nilai):
        kosong = kosong | nilai.map(lambda v: isinstance(v, str) and not v.strip())

    penanda_gagal = f"_gagal_parse_{kolom}"
    if penanda_gagal in df.columns:
        kosong = kosong & ~df[penanda_gagal].fillna(False).astype(bool)
    return kosong


def _tambah_pelanggaran(
    df: pd.DataFrame,
    mask: pd.Series,
    kode: str,
    alasan: str,
    saran: str,
) -> pd.DataFrame:
    """Menambahkan satu pesan pelanggaran ke baris yang terpilih tanpa mengubah masukan."""
    hasil = df.copy()
    for kolom, pesan in (
        ("kode_aturan", kode),
        ("alasan_error", alasan),
        ("saran_perbaikan", saran),
    ):
        lama = hasil.loc[mask, kolom].fillna("").astype(str)
        hasil.loc[mask, kolom] = lama.map(lambda v, p=pesan: _gabungkan_pesan(v, p))
    return hasil


def _gabungkan_pesan(lama: str, baru: str) -> str:
    """Menggabungkan pesan dengan '; ' dan mencegah pesan yang sama berulang."""
    if not lama:
        return baru
    if baru in lama.split("; "):
        return lama
    return f"{lama}; {baru}"


def _validasi_val01(df: pd.DataFrame, entitas: str) -> pd.DataFrame:
    """Menandai kolom wajib kosong dan `waktu_selesai` kosong pada tiket Closed."""
    hasil = df.copy()
    kolom_wajib = SKEMA_ENTITAS[entitas]["wajib"]
    daftar_kosong = [kolom for kolom in kolom_wajib if _kolom_kosong(hasil, kolom).any()]

    if daftar_kosong:
        mask = pd.Series(False, index=hasil.index)
        for kolom in daftar_kosong:
            mask = mask | _kolom_kosong(hasil, kolom)
        daftar_nama = ", ".join(daftar_kosong)
        alasan = f"Data wajib tidak lengkap (kolom {daftar_nama} kosong)"
        hasil = _tambah_pelanggaran(hasil, mask, "VAL-01", alasan, SARAN_VAL01)

    if entitas == "gangguan" and "status_tiket" in hasil.columns:
        mask_closed = hasil["status_tiket"].eq("Closed") & _kolom_kosong(
            hasil, "waktu_selesai"
        )
        if mask_closed.any():
            alasan = "Data wajib tidak lengkap (kolom waktu_selesai kosong)"
            hasil = _tambah_pelanggaran(hasil, mask_closed, "VAL-01", alasan, SARAN_VAL01)

    return hasil


def _kunci_val02(entitas: str) -> tuple[str, ...]:
    """Menentukan kolom kunci duplikasi untuk tiap entitas."""
    if entitas == "pelanggan":
        return ("id_pelanggan",)
    if entitas == "gangguan":
        return ("id_tiket",)
    if entitas == "billing":
        return ("id_pelanggan", "periode_tagihan")
    return ()


def _nilai_terbaca(df: pd.DataFrame, kolom: str) -> pd.Series:
    """Menandai nilai yang terisi dan berhasil dibaca oleh cleaner."""
    dapat = ~_kolom_kosong(df, kolom)
    penanda_gagal = f"_gagal_parse_{kolom}"
    if penanda_gagal in df.columns:
        dapat = dapat & ~df[penanda_gagal].fillna(False).astype(bool)
    return dapat


def _validasi_val02(df: pd.DataFrame, entitas: str) -> pd.DataFrame:
    """Mengarantina seluruh baris dengan kunci duplikat, termasuk duplikat lintas file."""
    kunci = _kunci_val02(entitas)
    if not kunci or any(kolom not in df.columns for kolom in kunci):
        return df.copy()

    dapat_dicek = pd.Series(True, index=df.index)
    for kolom in kunci:
        dapat_dicek = dapat_dicek & _nilai_terbaca(df, kolom)

    duplikat = pd.Series(False, index=df.index)
    if dapat_dicek.any():
        duplikat.loc[dapat_dicek] = df.loc[dapat_dicek].duplicated(
            subset=list(kunci), keep=False
        )

    if duplikat.any():
        return _tambah_pelanggaran(df, duplikat, "VAL-02", ALASAN_VAL02, SARAN_VAL02)
    return df.copy()


def _validasi_val03(df: pd.DataFrame, entitas: str) -> pd.DataFrame:
    """Mengarantina tiket Closed yang waktu selesainya lebih awal dari waktu lapor."""
    if entitas != "gangguan":
        return df.copy()
    if "waktu_lapor" not in df.columns or "waktu_selesai" not in df.columns:
        return df.copy()

    terbaca = _nilai_terbaca(df, "waktu_lapor") & _nilai_terbaca(df, "waktu_selesai")
    if "status_tiket" in df.columns:
        status_closed = df["status_tiket"].eq("Closed")
    else:
        status_closed = pd.Series(False, index=df.index)
    terbalik = terbaca & status_closed & (
        pd.to_datetime(df["waktu_selesai"]) < pd.to_datetime(df["waktu_lapor"])
    )

    if terbalik.any():
        return _tambah_pelanggaran(df, terbalik, "VAL-03", ALASAN_VAL03, SARAN_VAL03)
    return df.copy()


def _gagal_parse(df: pd.DataFrame, kolom: str) -> pd.Series:
    """Menandai sel yang terisi tetapi gagal dibaca oleh cleaner."""
    penanda = f"_gagal_parse_{kolom}"
    if penanda in df.columns:
        return df[penanda].fillna(False).astype(bool)
    return pd.Series(False, index=df.index)


def _nominal_tidak_wajar(df: pd.DataFrame, kolom: str) -> pd.Series:
    """Menandai angka bukan angka atau bernilai nol/negatif."""
    if kolom not in df.columns:
        return pd.Series(False, index=df.index)
    angka = pd.to_numeric(df[kolom], errors="coerce")
    return _gagal_parse(df, kolom) | (angka.notna() & (angka <= 0))


def _nilai_di_luar_kamus(df: pd.DataFrame, kolom: str) -> pd.Series:
    """Menandai nilai terisi yang tidak ada di kamus nilai baku."""
    if kolom not in df.columns or kolom not in KAMUS_NILAI:
        return pd.Series(False, index=df.index)
    baku = set(KAMUS_NILAI[kolom].values())
    return ~_kolom_kosong(df, kolom) & ~df[kolom].isin(baku)


def _validasi_val04(df: pd.DataFrame) -> pd.DataFrame:
    """Menandai format tanggal, nominal, dan nilai di luar kamus yang tidak wajar."""
    hasil = df.copy()
    gagal_tanggal = pd.Series(False, index=hasil.index)
    for kolom in KOLOM_TANGGAL_VAL04:
        gagal_tanggal = gagal_tanggal | _gagal_parse(hasil, kolom)
    if gagal_tanggal.any():
        hasil = _tambah_pelanggaran(
            hasil, gagal_tanggal, "VAL-04", ALASAN_VAL04_FORMAT, SARAN_VAL04
        )

    nominal_buruk = pd.Series(False, index=hasil.index)
    for kolom in KOLOM_ANGKA_VAL04:
        nominal_buruk = nominal_buruk | _nominal_tidak_wajar(hasil, kolom)
    if nominal_buruk.any():
        hasil = _tambah_pelanggaran(
            hasil, nominal_buruk, "VAL-04", ALASAN_VAL04_NOMINAL, SARAN_VAL04
        )

    for kolom in KOLOM_KAMUS_VAL04:
        mask = _nilai_di_luar_kamus(hasil, kolom)
        if not mask.any():
            continue
        for nilai in hasil.loc[mask, kolom].dropna().unique():
            alasan = f'nilai "{nilai}" tidak dikenali di kolom {kolom}'
            hasil = _tambah_pelanggaran(
                hasil, mask & hasil[kolom].eq(nilai), "VAL-04", alasan, SARAN_VAL04
            )
    return hasil


def _periode_target_efektif(
    df_billing: pd.DataFrame | None,
    periode_target: str | None,
) -> str | None:
    """Menentukan periode target: parameter bila ada, jika tidak periode terbaru yang terbaca."""
    if periode_target is not None:
        teks = str(periode_target).strip()
        return teks or None
    if df_billing is None or df_billing.empty:
        return None
    if "periode_tagihan" not in df_billing.columns:
        return None
    terbaca = _nilai_terbaca(df_billing, "periode_tagihan")
    if not terbaca.any():
        return None
    return str(df_billing.loc[terbaca, "periode_tagihan"].max())


def _id_untuk_pencocokan(df: pd.DataFrame) -> pd.Series:
    """Menyeragamkan ID menjadi huruf kapital dan tanpa spasi untuk pencocokan VAL-05."""
    return df["id_pelanggan"].astype("string").str.strip().str.upper()


def _validasi_val05(
    df: pd.DataFrame,
    entitas: str,
    df_billing: pd.DataFrame | None,
    periode_target: str | None,
) -> pd.DataFrame:
    """Menandai pelanggan Aktif yang tidak memiliki tagihan pada periode target."""
    if entitas != "pelanggan" or df.empty or df_billing is None or df_billing.empty:
        return df.copy()
    if "id_pelanggan" not in df.columns or "status_pelanggan" not in df.columns:
        return df.copy()
    if "id_pelanggan" not in df_billing.columns or "periode_tagihan" not in df_billing.columns:
        return df.copy()

    target = _periode_target_efektif(df_billing, periode_target)
    if target is None:
        return df.copy()

    periode_billing = df_billing["periode_tagihan"].astype("string").str.strip()
    id_tertagih = _id_untuk_pencocokan(df_billing).loc[periode_billing.eq(target)].dropna()
    belum_tertagih = (
        df["status_pelanggan"].eq("Aktif")
        & _nilai_terbaca(df, "id_pelanggan")
        & ~_id_untuk_pencocokan(df).isin(id_tertagih)
    )

    if belum_tertagih.any():
        alasan = f"Pelanggan aktif belum masuk daftar tagihan periode {target}"
        return _tambah_pelanggaran(df, belum_tertagih, "VAL-05", alasan, SARAN_VAL05)
    return df.copy()


def validasi_entitas(
    df: pd.DataFrame,
    entitas: str,
    df_billing: pd.DataFrame | None = None,
    periode_target: str | None = None,
) -> dict[str, pd.DataFrame]:
    """Menyiapkan hasil validasi satu entitas sebagai DataFrame `valid` dan `karantina`.

    Input:
        df: DataFrame bersih hasil cleaner untuk entitas bersangkutan.
        entitas: Nama entitas yang tercantum di SKEMA_ENTITAS.
        df_billing: DataFrame Billing bersih yang dipakai aturan VAL-05.
        periode_target: Periode `YYYY-MM` yang diperiksa VAL-05.
    Output:
        Dict berisi `valid` (tanpa pelanggaran) dan `karantina` (ada pelanggaran),
        keduanya dengan kolom kode_aturan, alasan_error, dan saran_perbaikan.
    """
    if entitas not in SKEMA_ENTITAS:
        raise ValueError(f"Entitas tidak dikenali: {entitas}")

    hasil = df.copy()
    for kolom in KOLOM_HASIL_VALIDASI:
        hasil[kolom] = ""

    hasil = _validasi_val01(hasil, entitas)
    hasil = _validasi_val02(hasil, entitas)
    hasil = _validasi_val03(hasil, entitas)
    hasil = _validasi_val04(hasil)
    hasil = _validasi_val05(hasil, entitas, df_billing, periode_target)

    tidak_ada_pelanggaran = hasil[list(KOLOM_HASIL_VALIDASI)].eq("").all(axis=1)
    return {
        "valid": hasil[tidak_ada_pelanggaran].copy(),
        "karantina": hasil[~tidak_ada_pelanggaran].copy(),
    }
