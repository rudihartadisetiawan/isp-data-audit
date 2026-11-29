"""Pengujian konstanta dan kamus pada backend.core.config."""

from __future__ import annotations

from backend.core import config


def test_konstanta_dasar() -> None:
    """Memastikan konstanta utama sesuai PRD."""
    assert config.SLA_TARGET_JAM == 4.0
    assert config.MAX_FILE_MB == 25
    assert config.ALLOWED_EXTENSIONS == frozenset({".xlsx", ".csv"})


def test_skema_tiga_entitas() -> None:
    """Memastikan kolom penciri dan kolom wajib tiap entitas lengkap."""
    assert set(config.SKEMA_ENTITAS.keys()) == {"pelanggan", "gangguan", "billing"}
    assert config.SKEMA_ENTITAS["pelanggan"]["penciri"] == "status_pelanggan"
    assert config.SKEMA_ENTITAS["gangguan"]["penciri"] == "id_tiket"
    assert config.SKEMA_ENTITAS["billing"]["penciri"] == "nominal_tagihan"


def test_kamus_alias_dan_nilai() -> None:
    """Memastikan alias penting terdaftar dan 'status' saja tidak dijadikan alias."""
    assert config.KAMUS_ALIAS_KOLOM["id_cust"] == "id_pelanggan"
    assert config.KAMUS_ALIAS_KOLOM["tarif"] == "biaya_langganan"
    assert "status" not in config.KAMUS_ALIAS_KOLOM
    assert config.KAMUS_NILAI["status_tiket"]["selesai"] == "Closed"
    assert config.KAMUS_NILAI["kategori_penyebab"]["putus fo"] == "FO Cut"
