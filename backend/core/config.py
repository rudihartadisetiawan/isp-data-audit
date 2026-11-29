"""Pusat konstanta, skema entitas, kamus alias kolom, dan kamus nilai untuk Nexa Data Audit."""

from __future__ import annotations

from typing import Any

SLA_TARGET_JAM: float = 4.0
MAX_FILE_MB: int = 25
MAX_FILE_BYTES: int = MAX_FILE_MB * 1024 * 1024
ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".xlsx", ".csv"})

METADATA_COLUMNS: tuple[str, ...] = ("sumber_file", "sumber_sheet", "nomor_baris_asal")

FORMAT_TANGGAL_EKSPLISIT: tuple[str, ...] = (
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%d-%m-%Y %H:%M:%S",
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)

FORMAT_PERIODE_EKSPLISIT: tuple[str, ...] = (
    "%m/%Y",
    "%m-%Y",
    "%Y-%m",
)

SKEMA_ENTITAS: dict[str, dict[str, Any]] = {
    "pelanggan": {
        "penciri": "status_pelanggan",
        "wajib": (
            "id_pelanggan",
            "nama_pelanggan",
            "status_pelanggan",
            "wilayah",
            "layanan",
            "biaya_langganan",
        ),
        "opsional": ("tanggal_aktivasi",),
        "semua_kolom": (
            "id_pelanggan",
            "nama_pelanggan",
            "status_pelanggan",
            "wilayah",
            "layanan",
            "biaya_langganan",
            "tanggal_aktivasi",
        ),
    },
    "gangguan": {
        "penciri": "id_tiket",
        "wajib": (
            "id_tiket",
            "id_pelanggan",
            "waktu_lapor",
            "status_tiket",
        ),
        "opsional": ("waktu_selesai", "kategori_penyebab"),
        "semua_kolom": (
            "id_tiket",
            "id_pelanggan",
            "waktu_lapor",
            "waktu_selesai",
            "status_tiket",
            "kategori_penyebab",
        ),
    },
    "billing": {
        "penciri": "nominal_tagihan",
        "wajib": (
            "id_pelanggan",
            "periode_tagihan",
            "nominal_tagihan",
        ),
        "opsional": (),
        "semua_kolom": (
            "id_pelanggan",
            "periode_tagihan",
            "nominal_tagihan",
        ),
    },
}

KAMUS_ALIAS_KOLOM: dict[str, str] = {
    # Master Pelanggan
    "id_pelanggan": "id_pelanggan",
    "no_pelanggan": "id_pelanggan",
    "id_cust": "id_pelanggan",
    "idpel": "id_pelanggan",
    "customer_id": "id_pelanggan",
    "nama_pelanggan": "nama_pelanggan",
    "nama": "nama_pelanggan",
    "customer_name": "nama_pelanggan",
    "status_pelanggan": "status_pelanggan",
    "status_cust": "status_pelanggan",
    "wilayah": "wilayah",
    "area": "wilayah",
    "region": "wilayah",
    "layanan": "layanan",
    "jenis_layanan": "layanan",
    "tipe_layanan": "layanan",
    "service": "layanan",
    "biaya_langganan": "biaya_langganan",
    "tarif": "biaya_langganan",
    "tarif_bulanan": "biaya_langganan",
    "harga_paket": "biaya_langganan",
    "biaya_bulanan": "biaya_langganan",
    "tanggal_aktivasi": "tanggal_aktivasi",
    "tgl_aktivasi": "tanggal_aktivasi",
    "tanggal_aktif": "tanggal_aktivasi",
    # Log Gangguan NOC
    "id_tiket": "id_tiket",
    "no_tiket": "id_tiket",
    "ticket_id": "id_tiket",
    "waktu_lapor": "waktu_lapor",
    "tgl_lapor": "waktu_lapor",
    "tanggal_lapor": "waktu_lapor",
    "reported_at": "waktu_lapor",
    "waktu_selesai": "waktu_selesai",
    "tgl_selesai": "waktu_selesai",
    "tanggal_selesai": "waktu_selesai",
    "resolved_at": "waktu_selesai",
    "closed_at": "waktu_selesai",
    "status_tiket": "status_tiket",
    "ticket_status": "status_tiket",
    "kategori_penyebab": "kategori_penyebab",
    "penyebab": "kategori_penyebab",
    "kategori": "kategori_penyebab",
    "root_cause": "kategori_penyebab",
    # Rekap Billing
    "periode_tagihan": "periode_tagihan",
    "periode": "periode_tagihan",
    "bulan_tagihan": "periode_tagihan",
    "nominal_tagihan": "nominal_tagihan",
    "nominal": "nominal_tagihan",
    "total_tagihan": "nominal_tagihan",
    "jumlah_tagihan": "nominal_tagihan",
    "amount": "nominal_tagihan",
}

KAMUS_NILAI: dict[str, dict[str, str]] = {
    "status_pelanggan": {
        "aktif": "Aktif",
        "active": "Aktif",
        "nonaktif": "Nonaktif",
        "non-aktif": "Nonaktif",
        "tidak aktif": "Nonaktif",
        "inactive": "Nonaktif",
    },
    "layanan": {
        "broadband": "Broadband",
        "home": "Broadband",
        "dedicated": "Dedicated Corporate",
        "corporate": "Dedicated Corporate",
        "dedicated corporate": "Dedicated Corporate",
    },
    "status_tiket": {
        "open": "Open",
        "baru": "Open",
        "new": "Open",
        "in progress": "In Progress",
        "proses": "In Progress",
        "diproses": "In Progress",
        "progress": "In Progress",
        "closed": "Closed",
        "selesai": "Closed",
        "done": "Closed",
        "resolved": "Closed",
    },
    "kategori_penyebab": {
        "fo cut": "FO Cut",
        "putus fo": "FO Cut",
        "kabel fo": "FO Cut",
        "ont": "Perangkat ONT",
        "perangkat ont": "Perangkat ONT",
        "modem": "Perangkat ONT",
        "router": "Konfigurasi Router/IP",
        "konfigurasi": "Konfigurasi Router/IP",
        "ip": "Konfigurasi Router/IP",
        "setting": "Konfigurasi Router/IP",
        "konfigurasi router/ip": "Konfigurasi Router/IP",
        "lainnya": "Lainnya",
        "kosong": "Lainnya",
        "nilai lain": "Lainnya",
    },
}

KODE_ATURAN_URUTAN: tuple[str, ...] = ("VAL-01", "VAL-02", "VAL-03", "VAL-04", "VAL-05")
