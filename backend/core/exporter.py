"""Modul ekspor Excel untuk data karantina, laporan operasional, dan template."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

from backend.core.config import METADATA_COLUMNS, SKEMA_ENTITAS
from backend.core.validator import KOLOM_HASIL_VALIDASI

_AWALAN_BERBAHAYA: tuple[str, ...] = ("=", "+", "-", "@", "\t", "\r")
_WARNA_HEADER = "1F4E78"
_WARNA_SOROTAN = "FCE4D6"


def _sanitasi_sel(nilai: Any) -> Any:
    """Menambah awalan apostrof pada teks yang bisa dibaca Excel sebagai rumus."""
    if nilai is None:
        return None
    if not isinstance(nilai, (list, tuple, dict)) and pd.isna(nilai):
        return None
    if isinstance(nilai, str) and nilai and nilai[0] in _AWALAN_BERBAHAYA:
        return f"'{nilai}"
    return nilai


def _sanitasi_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Menyalin DataFrame dan membersihkan semua sel teks dari injeksi rumus."""
    return df.map(_sanitasi_sel)


def _kolom_data_entitas(
    entitas: str,
    karantina: pd.DataFrame,
    data_mentah: pd.DataFrame | None,
) -> list[str]:
    """Menentukan kolom data yang layak ditampilkan untuk satu entitas."""
    hasil: list[str] = []
    for kolom in SKEMA_ENTITAS[entitas]["semua_kolom"]:
        ada_di_karantina = kolom in karantina.columns
        ada_di_mentah = data_mentah is not None and kolom in data_mentah.columns
        if ada_di_karantina or ada_di_mentah:
            hasil.append(kolom)
    return hasil


def _nilai_asli(
    karantina: pd.DataFrame,
    data_mentah: pd.DataFrame | None,
    kolom: str,
) -> pd.Series:
    """Mengambil nilai kolom dari data mentah berdasarkan tiga kolom metadata."""
    dari_karantina = (
        karantina[kolom] if kolom in karantina.columns else pd.Series(pd.NA, index=karantina.index)
    )
    if data_mentah is None or data_mentah.empty or kolom not in data_mentah.columns:
        return dari_karantina
    if any(kolom_meta not in data_mentah.columns for kolom_meta in METADATA_COLUMNS):
        return dari_karantina
    if any(kolom_meta not in karantina.columns for kolom_meta in METADATA_COLUMNS):
        return dari_karantina

    mentah = data_mentah.copy()
    for kolom_meta in METADATA_COLUMNS:
        mentah[kolom_meta] = mentah[kolom_meta].fillna("")
    lookup = mentah.drop_duplicates(subset=list(METADATA_COLUMNS), keep="first").set_index(
        list(METADATA_COLUMNS)
    )
    kunci = pd.MultiIndex.from_frame(
        pd.DataFrame(
            {
                kolom_meta: karantina[kolom_meta].fillna("")
                for kolom_meta in METADATA_COLUMNS
            }
        )
    )
    nilai = pd.Series(lookup[kolom].reindex(kunci).to_numpy(), index=karantina.index)
    return nilai.where(nilai.notna(), dari_karantina)


def _siapkan_sheet_entitas(
    entitas: str,
    karantina: pd.DataFrame,
    data_mentah: pd.DataFrame | None,
) -> pd.DataFrame:
    """Menyusun tabel karantina satu entitas dengan nilai asli dan kolom audit."""
    hasil = pd.DataFrame(index=karantina.index)
    for kolom_meta in METADATA_COLUMNS:
        hasil[kolom_meta] = (
            karantina[kolom_meta] if kolom_meta in karantina.columns else pd.NA
        )
    for kolom in _kolom_data_entitas(entitas, karantina, data_mentah):
        hasil[kolom] = _nilai_asli(karantina, data_mentah, kolom)
    for kolom in KOLOM_HASIL_VALIDASI:
        hasil[kolom] = karantina[kolom] if kolom in karantina.columns else ""
    return _sanitasi_dataframe(hasil)


def _hitung_per_aturan(karantina: dict[str, pd.DataFrame]) -> dict[str, int]:
    """Menghitung jumlah baris terdampak untuk tiap kode aturan."""
    kode: list[pd.Series] = []
    for df in karantina.values():
        if df is not None and "kode_aturan" in df.columns:
            kode.append(df["kode_aturan"])
    if not kode:
        return {}

    semua = pd.concat(kode, ignore_index=True).fillna("").astype(str)
    potongan = semua.str.split("; ").explode().str.strip()
    potongan = potongan[potongan.ne("")]
    return {str(nama): int(n) for nama, n in potongan.value_counts().sort_index().items()}


def _stil_header(baris: Any) -> None:
    """Memberi warna dan huruf tebal pada baris header."""
    for sel in baris:
        sel.fill = PatternFill("solid", fgColor=_WARNA_HEADER)
        sel.font = Font(color="FFFFFF", bold=True)
        sel.alignment = Alignment(vertical="center")


def _stil_sheet(ws: Any, nama_header: tuple[str, ...], kolom_sorot: tuple[str, ...]) -> None:
    """Merapikan lebar kolom, filter, pembekuan, dan sorotan kolom tertentu."""
    header_by_baris: dict[int, list[Any]] = {}
    for baris in ws.iter_rows():
        nilai_pertama = baris[0].value
        if isinstance(nilai_pertama, str) and nilai_pertama in nama_header:
            _stil_header(baris)
            header_by_baris[baris[0].row] = list(baris)

    for indeks, kolom in enumerate(ws.columns, start=1):
        panjang = [len(str(sel.value)) for sel in kolom if sel.value is not None]
        lebar = min(max(panjang, default=10) + 2, 50)
        ws.column_dimensions[kolom[0].column_letter].width = lebar

    for nomor_baris, header in header_by_baris.items():
        indeks_sorot = [
            sel.column for sel in header if sel.value in kolom_sorot
        ]
        for baris in ws.iter_rows(min_row=nomor_baris + 1):
            if baris[0].value in nama_header and baris[0].row != nomor_baris:
                break
            for sel in baris:
                if sel.column in indeks_sorot:
                    sel.fill = PatternFill("solid", fgColor=_WARNA_SOROTAN)
                    sel.alignment = Alignment(vertical="top", wrap_text=True)


def _tambah_baris(ws: Any, nilai: tuple[Any, ...]) -> None:
    """Menulis satu baris ke sheet setelah menyanitasi setiap selnya."""
    ws.append([_sanitasi_sel(item) for item in nilai])


def _tulis_tabel(
    ws: Any,
    header: tuple[str, ...],
    baris: list[tuple[Any, ...]],
) -> None:
    """Menulis header dan isi tabel, lalu menyisipkan satu baris kosong."""
    _tambah_baris(ws, header)
    for item in baris:
        _tambah_baris(ws, item)
    ws.append([])


def _nilai_tampil(nilai: Any) -> Any:
    """Menampilkan tanda hubung untuk nilai kosong atau tidak tersedia."""
    if nilai is None:
        return "—"
    if not isinstance(nilai, (list, tuple, dict)) and pd.isna(nilai):
        return "—"
    return nilai


def _baris_agregasi(
    data: dict[str, dict[str, Any]],
) -> list[tuple[Any, ...]]:
    """Mengubah metrik per wilayah/layanan menjadi baris tabel Excel."""
    return [
        (
            nama,
            nilai.get("N_total", 0),
            nilai.get("N_closed", 0),
            nilai.get("N_open", 0),
            _nilai_tampil(nilai.get("mttr_jam")),
            _nilai_tampil(nilai.get("sla_persen")),
        )
        for nama, nilai in data.items()
    ]


def _tulis_ringkasan_kpi(
    ws: Any,
    kpi: dict[str, Any],
    filter_info: dict[str, str] | None,
) -> None:
    """Menulis ringkasan KPI, filter, agregasi, dan tren ke satu sheet."""
    bagian_filter = [
        f"{nama}: {nilai}"
        for nama, nilai in (filter_info or {}).items()
        if nilai not in (None, "")
    ]
    _tulis_tabel(
        ws,
        ("Filter", "Nilai"),
        [("Filter", "; ".join(bagian_filter) if bagian_filter else "Tanpa filter")],
    )

    tagihan = kpi.get("potensi_selisih_tagihan") or {}
    _tulis_tabel(
        ws,
        ("Metrik", "Nilai"),
        [
            ("Total tiket valid", _nilai_tampil(kpi.get("N_total"))),
            ("Tiket selesai", _nilai_tampil(kpi.get("N_closed"))),
            ("Tiket terbuka", _nilai_tampil(kpi.get("N_open"))),
            ("Persentase selesai", _nilai_tampil(kpi.get("persen_selesai"))),
            ("MTTR (jam)", _nilai_tampil(kpi.get("mttr_jam"))),
            ("SLA Compliance (%)", _nilai_tampil(kpi.get("sla_persen"))),
            ("Status SLA", _nilai_tampil(kpi.get("status_sla"))),
            (
                "Pelanggan terlewat tagihan",
                _nilai_tampil(tagihan.get("jumlah_pelanggan")),
            ),
            ("Estimasi selisih (Rp)", _nilai_tampil(tagihan.get("estimasi_rupiah"))),
            ("Tanpa estimasi", _nilai_tampil(tagihan.get("tanpa_estimasi"))),
        ],
    )

    header_agregasi = (
        "Wilayah",
        "N_total",
        "N_closed",
        "N_open",
        "MTTR (jam)",
        "SLA Compliance (%)",
    )
    _tulis_tabel(
        ws,
        header_agregasi,
        _baris_agregasi(kpi.get("per_wilayah") or {}),
    )
    _tulis_tabel(
        ws,
        ("Layanan",) + header_agregasi[1:],
        _baris_agregasi(kpi.get("per_layanan") or {}),
    )
    _tulis_tabel(
        ws,
        ("Tanggal", "Jumlah Tiket"),
        [
            (tanggal, jumlah)
            for tanggal, jumlah in (kpi.get("tren_harian") or {}).items()
        ],
    )


def _siapkan_sheet_valid(entitas: str, df: pd.DataFrame) -> pd.DataFrame:
    """Menyiapkan sheet baris valid dengan metadata dan kolom sesuai skema."""
    hasil = pd.DataFrame(index=df.index)
    for kolom_meta in METADATA_COLUMNS:
        hasil[kolom_meta] = df[kolom_meta] if kolom_meta in df.columns else pd.NA
    for kolom in SKEMA_ENTITAS[entitas]["semua_kolom"]:
        if kolom in df.columns:
            hasil[kolom] = df[kolom]
    return _sanitasi_dataframe(hasil)


def _tulis_log_audit(
    ws: Any,
    data_valid: dict[str, pd.DataFrame],
    karantina: dict[str, pd.DataFrame],
) -> None:
    """Menulis statistik audit dan daftar karantina ringkas."""
    statistik: list[tuple[Any, ...]] = []
    for entitas in SKEMA_ENTITAS:
        jumlah_valid = len(data_valid.get(entitas, pd.DataFrame()))
        jumlah_karantina = len(karantina.get(entitas, pd.DataFrame()))
        statistik.append(
            (entitas.title(), jumlah_valid + jumlah_karantina, jumlah_valid, jumlah_karantina)
        )
    _tulis_tabel(ws, ("Entitas", "Masuk", "Valid", "Karantina"), statistik)

    _tulis_tabel(
        ws,
        ("Aturan", "Jumlah Baris Terdampak"),
        [
            (kode, jumlah)
            for kode, jumlah in _hitung_per_aturan(karantina).items()
        ],
    )

    kolom_ringkas = [
        "sumber_file",
        "nomor_baris_asal",
        "kode_aturan",
        "alasan_error",
        "saran_perbaikan",
    ]
    potongan: list[pd.DataFrame] = []
    for entitas, df in karantina.items():
        if df is None or df.empty:
            continue
        bagian = pd.DataFrame({"Entitas": entitas.title()}, index=df.index)
        for kolom in kolom_ringkas:
            bagian[kolom] = df[kolom] if kolom in df.columns else ""
        potongan.append(bagian)
    if potongan:
        ringkas = pd.concat(potongan, ignore_index=True)
    else:
        ringkas = pd.DataFrame(columns=["Entitas", *kolom_ringkas])
    _tulis_tabel(
        ws,
        tuple(ringkas.columns),
        list(ringkas.itertuples(index=False, name=None)),
    )


def ekspor_laporan_operasional(
    kpi: dict[str, Any],
    data_valid: dict[str, pd.DataFrame],
    karantina: dict[str, pd.DataFrame],
    path: str | Path = "Laporan_Operasional_Nexa.xlsx",
    filter_info: dict[str, str] | None = None,
) -> Path:
    """Menulis laporan operasional Excel lima sheet dari hasil audit.

    Input:
        kpi: Hasil `hitung_kpi` yang sudah difilter bila ada.
        data_valid: Dict entitas ke DataFrame baris valid seluruh sesi.
        karantina: Dict entitas ke DataFrame baris karantina seluruh sesi.
        path: Tujuan berkas Excel.
        filter_info: Keterangan filter yang dipakai pada KPI (opsional).
    Output:
        Path berkas `Laporan_Operasional_Nexa.xlsx` yang sudah ditulis.
    """
    tujuan = Path(path)
    tujuan.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(tujuan, engine="openpyxl") as writer:
        ws_ringkasan = writer.book.create_sheet("Ringkasan KPI", 0)
        _tulis_ringkasan_kpi(ws_ringkasan, kpi, filter_info)
        _stil_sheet(
            ws_ringkasan,
            ("Filter", "Metrik", "Wilayah", "Layanan", "Tanggal"),
            (),
        )

        for entitas in SKEMA_ENTITAS:
            df_valid = data_valid.get(entitas)
            if df_valid is None:
                df_valid = pd.DataFrame()
            sheet = _siapkan_sheet_valid(entitas, df_valid)
            nama_sheet = f"Valid_{entitas.title()}"
            sheet.to_excel(writer, sheet_name=nama_sheet, index=False)
            _stil_sheet(writer.book[nama_sheet], tuple(sheet.columns), ())

        ws_log = writer.book.create_sheet("Log Audit & Karantina")
        _tulis_log_audit(ws_log, data_valid, karantina)
        _stil_sheet(ws_log, ("Entitas", "Aturan"), ())

    return tujuan


def ekspor_data_perlu_revisi(
    karantina: dict[str, pd.DataFrame],
    path: str | Path = "Data_Perlu_Revisi.xlsx",
    data_mentah: dict[str, pd.DataFrame] | None = None,
) -> Path:
    """Menulis berkas karantina Excel dengan nilai asli, ringkasan, dan sorotan warna.

    Input:
        karantina: Dict entitas ke DataFrame baris yang melanggar aturan.
        path: Tujuan berkas Excel.
        data_mentah: Dict entitas ke DataFrame nilai asli hasil ingester (opsional).
    Output:
        Path berkas `Data_Perlu_Revisi.xlsx` yang sudah ditulis.
    """
    tujuan = Path(path)
    tujuan.parent.mkdir(parents=True, exist_ok=True)

    per_entitas = _sanitasi_dataframe(
        pd.DataFrame(
            [
                {
                    "Entitas": entitas.title(),
                    "Jumlah Baris Karantina": int(len(karantina.get(entitas, pd.DataFrame()))),
                }
                for entitas in SKEMA_ENTITAS
            ]
        )
    )
    per_aturan = _hitung_per_aturan(karantina)
    ringkasan_aturan = _sanitasi_dataframe(
        pd.DataFrame(
            [
                {"Aturan": kode, "Jumlah Baris Terdampak": jumlah}
                for kode, jumlah in per_aturan.items()
            ],
            columns=["Aturan", "Jumlah Baris Terdampak"],
        )
    )

    sheet_entitas: dict[str, pd.DataFrame] = {}
    for entitas, df in karantina.items():
        if df is None or df.empty:
            continue
        sheet_entitas[entitas.title()] = _siapkan_sheet_entitas(
            entitas, df, None if data_mentah is None else data_mentah.get(entitas)
        )

    with pd.ExcelWriter(tujuan, engine="openpyxl") as writer:
        per_entitas.to_excel(writer, sheet_name="Ringkasan", index=False)
        ringkasan_aturan.to_excel(
            writer,
            sheet_name="Ringkasan",
            index=False,
            startrow=len(per_entitas) + 3,
        )
        for nama, df in sheet_entitas.items():
            df.to_excel(writer, sheet_name=nama, index=False)

        _stil_sheet(
            writer.book["Ringkasan"],
            ("Entitas", "Aturan"),
            (),
        )
        for nama, df in sheet_entitas.items():
            _stil_sheet(
                writer.book[nama],
                tuple(df.columns),
                ("alasan_error", "saran_perbaikan"),
            )

    return tujuan


_KOLOM_FORMAT_TEKS_TANGGAL: tuple[str, ...] = (
    "tanggal_aktivasi",
    "waktu_lapor",
    "waktu_selesai",
    "periode_tagihan",
)


def ekspor_template(path: str | Path = "Template_Operasional_Nexa.xlsx") -> Path:
    """Menulis template Excel tiga sheet dengan satu baris contoh per entitas.

    Input:
        path: Tujuan berkas Excel.
    Output:
        Path berkas `Template_Operasional_Nexa.xlsx` yang sudah ditulis.
    """
    tujuan = Path(path)
    tujuan.parent.mkdir(parents=True, exist_ok=True)

    contoh: dict[str, dict[str, Any]] = {
        "pelanggan": {
            "id_pelanggan": "NX-1001",
            "nama_pelanggan": "Contoh Pelanggan",
            "status_pelanggan": "Aktif",
            "wilayah": "Semarang",
            "layanan": "Broadband",
            "biaya_langganan": 350000,
            "tanggal_aktivasi": "03/04/2026",
        },
        "gangguan": {
            "id_tiket": "TIK-001",
            "id_pelanggan": "NX-1001",
            "waktu_lapor": "03/04/2026 08:00",
            "waktu_selesai": "03/04/2026 12:00",
            "status_tiket": "Closed",
            "kategori_penyebab": "FO Cut",
        },
        "billing": {
            "id_pelanggan": "NX-1001",
            "periode_tagihan": "04/2026",
            "nominal_tagihan": 350000,
        },
    }

    with pd.ExcelWriter(tujuan, engine="openpyxl") as writer:
        for entitas, nilai in contoh.items():
            sheet = _sanitasi_dataframe(
                pd.DataFrame(
                    [
                        {
                            kolom: nilai.get(kolom, "")
                            for kolom in SKEMA_ENTITAS[entitas]["semua_kolom"]
                        }
                    ]
                )
            )
            nama = entitas.title()
            sheet.to_excel(writer, sheet_name=nama, index=False)
            ws = writer.book[nama]
            _stil_sheet(ws, tuple(sheet.columns), ())
            indeks_tanggal = [
                sel.column
                for sel in ws[1]
                if sel.value in _KOLOM_FORMAT_TEKS_TANGGAL
            ]
            for baris in ws.iter_rows(min_row=2):
                for sel in baris:
                    if sel.column in indeks_tanggal:
                        sel.number_format = "@"

    return tujuan
