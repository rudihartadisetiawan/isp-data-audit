"""Modul perhitungan KPI operasional dari baris yang sudah lolos validasi."""

from __future__ import annotations

from typing import Any

import pandas as pd

from backend.core.config import SLA_TARGET_JAM


def _durasi_closed(df: pd.DataFrame) -> pd.Series:
    """Menghitung durasi jam tiket Closed yang kedua waktunya terbaca."""
    kolom = {"status_tiket", "waktu_lapor", "waktu_selesai"}
    if not kolom.issubset(df.columns):
        return pd.Series(float("nan"), index=df.index)

    closed = df["status_tiket"].eq("Closed")
    lapor = pd.to_datetime(df["waktu_lapor"], errors="coerce")
    selesai = pd.to_datetime(df["waktu_selesai"], errors="coerce")
    terbaca = closed & lapor.notna() & selesai.notna()
    durasi = (selesai - lapor).dt.total_seconds() / 3600
    return durasi.where(terbaca)


def _metrik_dasar(df: pd.DataFrame, durasi: pd.Series) -> dict[str, Any]:
    """Menyusun metrik volume, MTTR, kepatuhan SLA, dan status SLA."""
    n_total = int(len(df))
    n_closed = int(durasi.notna().sum())
    n_open = n_total - n_closed

    if n_closed == 0:
        return {
            "N_total": n_total,
            "N_closed": 0,
            "N_open": n_open,
            "persen_selesai": 0.0,
            "mttr_jam": None,
            "sla_persen": None,
            "status_sla": None,
        }

    sesuai_sla = int((durasi <= SLA_TARGET_JAM).sum())
    mttr = float(durasi.sum()) / n_closed
    return {
        "N_total": n_total,
        "N_closed": n_closed,
        "N_open": n_open,
        "persen_selesai": round(n_closed / n_total * 100, 2),
        "mttr_jam": round(mttr, 4),
        "sla_persen": round(sesuai_sla / n_closed * 100, 2),
        "status_sla": "Memenuhi SLA" if mttr <= SLA_TARGET_JAM else "Belum Memenuhi SLA",
    }


def _distribusi_penyebab(df: pd.DataFrame) -> dict[str, float]:
    """Menghitung persentase tiket valid per kategori penyebab."""
    if df.empty or "kategori_penyebab" not in df.columns:
        return {}
    kategori = (
        df["kategori_penyebab"]
        .fillna("Lainnya")
        .astype(str)
        .str.strip()
        .replace("", "Lainnya")
    )
    jumlah = kategori.value_counts().sort_index()
    return {
        str(nama): round(float(n) / len(df) * 100, 2)
        for nama, n in jumlah.items()
    }


def _id_bersih(series: pd.Series) -> pd.Series:
    """Menyeragamkan ID untuk pencocokan tanpa mengubah DataFrame masukan."""
    return series.astype("string").str.strip().str.upper()


def _teks_terisi(series: pd.Series) -> pd.Series:
    """Menandai teks yang tidak kosong setelah spasi tepi dibuang."""
    return series.astype("string").str.strip().ne("").fillna(False)


def _tabel_lookup_master(df_master: pd.DataFrame | None) -> pd.DataFrame:
    """Menyusun pencarian wilayah/layanan, mengecualikan ID duplikat yang ambigu."""
    kolom = pd.DataFrame(columns=["wilayah", "layanan"])
    if df_master is None or df_master.empty:
        return kolom
    if not {"id_pelanggan", "wilayah", "layanan"}.issubset(df_master.columns):
        return kolom

    id_master = _id_bersih(df_master["id_pelanggan"])
    id_ada = id_master.notna() & id_master.ne("")
    id_duplikat = set(id_master.loc[id_ada & id_master.duplicated(keep=False)].tolist())
    layak = (
        id_ada
        & ~id_master.isin(id_duplikat)
        & _teks_terisi(df_master["wilayah"])
        & _teks_terisi(df_master["layanan"])
    )

    tabel = pd.DataFrame(
        {
            "wilayah": df_master.loc[layak, "wilayah"].to_numpy(),
            "layanan": df_master.loc[layak, "layanan"].to_numpy(),
        },
        index=id_master.loc[layak].astype(str).to_numpy(),
    )
    return tabel.loc[~tabel.index.duplicated(keep="first")]


def _beri_wilayah_layanan(
    df_tiket: pd.DataFrame,
    tabel_lookup: pd.DataFrame,
) -> pd.DataFrame:
    """Menambahkan wilayah/layanan tiket dari Master; tak ditemukan jadi 'Tidak Diketahui'."""
    hasil = df_tiket.copy()
    if "id_pelanggan" not in hasil.columns:
        hasil["_wilayah_tiket"] = "Tidak Diketahui"
        hasil["_layanan_tiket"] = "Tidak Diketahui"
        return hasil

    id_tiket = _id_bersih(hasil["id_pelanggan"])
    wilayah = id_tiket.map(tabel_lookup["wilayah"]).astype(object)
    layanan = id_tiket.map(tabel_lookup["layanan"]).astype(object)
    hasil["_wilayah_tiket"] = wilayah.fillna("Tidak Diketahui")
    hasil["_layanan_tiket"] = layanan.fillna("Tidak Diketahui")
    return hasil


def _metrik_grup(
    df: pd.DataFrame,
    kolom_grup: str,
    durasi: pd.Series,
) -> dict[str, dict[str, Any]]:
    """Menghitung metrik per kelompok dengan MTTR dari total durasi dibagi total tiket."""
    if df.empty or kolom_grup not in df.columns:
        return {}

    kerja = pd.DataFrame({"_grup": df[kolom_grup].astype(str), "_durasi": durasi})
    hasil: dict[str, dict[str, Any]] = {}
    for nama, potongan in kerja.groupby("_grup", sort=True):
        durasi_grup = potongan["_durasi"]
        n_total = int(len(potongan))
        n_closed = int(durasi_grup.notna().sum())
        if n_closed == 0:
            mttr: float | None = None
            sla: float | None = None
        else:
            mttr = round(float(durasi_grup.sum()) / n_closed, 4)
            sla = round(float((durasi_grup <= SLA_TARGET_JAM).sum()) / n_closed * 100, 2)
        hasil[str(nama)] = {
            "N_total": n_total,
            "N_closed": n_closed,
            "N_open": n_total - n_closed,
            "mttr_jam": mttr,
            "sla_persen": sla,
        }
    return hasil


def _tren_harian(df: pd.DataFrame) -> dict[str, int]:
    """Menghitung jumlah tiket valid per tanggal waktu_lapor."""
    if df.empty or "waktu_lapor" not in df.columns:
        return {}
    tanggal = pd.to_datetime(df["waktu_lapor"], errors="coerce").dt.strftime("%Y-%m-%d")
    jumlah = tanggal.dropna().value_counts().sort_index()
    return {str(nama): int(n) for nama, n in jumlah.items()}


def _potensi_selisih_tagihan(df_master: pd.DataFrame | None) -> dict[str, float | int]:
    """Menghitung estimasi tagihan yang terlewat dari seluruh baris Master VAL-05."""
    kosong: dict[str, float | int] = {
        "jumlah_pelanggan": 0,
        "estimasi_rupiah": 0.0,
        "tanpa_estimasi": 0,
    }
    if df_master is None or df_master.empty:
        return kosong
    if "kode_aturan" not in df_master.columns or "biaya_langganan" not in df_master.columns:
        return kosong

    terpilih = df_master.loc[
        df_master["kode_aturan"].fillna("").astype(str).str.contains("VAL-05", regex=False)
    ]
    if terpilih.empty:
        return kosong

    nilai = pd.to_numeric(terpilih["biaya_langganan"], errors="coerce")
    if "_gagal_parse_biaya_langganan" in terpilih.columns:
        gagal = terpilih["_gagal_parse_biaya_langganan"].fillna(False).astype(bool)
    else:
        gagal = pd.Series(False, index=terpilih.index)
    valid = nilai.notna() & (nilai > 0) & ~gagal

    return {
        "jumlah_pelanggan": int(len(terpilih)),
        "estimasi_rupiah": round(float(nilai.loc[valid].sum()), 2),
        "tanpa_estimasi": int((~valid).sum()),
    }


def hitung_kpi(
    df_gangguan_valid: pd.DataFrame,
    df_master: pd.DataFrame | None = None,
    wilayah: str | None = None,
    layanan: str | None = None,
) -> dict[str, Any]:
    """Menghitung KPI dasar dari tiket gangguan yang sudah divalidasi.

    Input:
        df_gangguan_valid: DataFrame tiket valid hasil validator.
        df_master: DataFrame Master bersih beserta kolom kode_aturan (opsional).
        wilayah: Filter wilayah opsional.
        layanan: Filter layanan opsional.
    Output:
        Dict berisi N_total, N_closed, N_open, persen_selesai, mttr_jam,
        sla_persen, status_sla, distribusi_penyebab, per_wilayah, per_layanan,
        tren_harian, dan potensi_selisih_tagihan.
    """
    tiket = _beri_wilayah_layanan(df_gangguan_valid, _tabel_lookup_master(df_master))
    if wilayah is not None:
        tiket = tiket.loc[tiket["_wilayah_tiket"].eq(wilayah)].copy()
    if layanan is not None:
        tiket = tiket.loc[tiket["_layanan_tiket"].eq(layanan)].copy()

    durasi = _durasi_closed(tiket)
    hasil = _metrik_dasar(tiket, durasi)
    hasil["distribusi_penyebab"] = _distribusi_penyebab(tiket)
    hasil["per_wilayah"] = _metrik_grup(tiket, "_wilayah_tiket", durasi)
    hasil["per_layanan"] = _metrik_grup(tiket, "_layanan_tiket", durasi)
    hasil["tren_harian"] = _tren_harian(tiket)
    hasil["potensi_selisih_tagihan"] = _potensi_selisih_tagihan(df_master)
    return hasil
