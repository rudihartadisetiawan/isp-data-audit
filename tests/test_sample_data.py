"""Pengujian generator data sampel dan determinisme output."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from scripts.generate_sample_data import generate_all


def test_generate_sample_data_counts_and_expected(tmp_path: Path) -> None:
    """Memastikan jumlah baris 4 file dan ringkasan _expected.json sesuai PRD 9."""
    generate_all(output_dir=tmp_path, verbose=False)

    assert len(pd.read_excel(tmp_path / "pelanggan_area.xlsx")) == 300
    assert len(pd.read_excel(tmp_path / "pelanggan_tambahan.xlsx")) == 20
    assert len(pd.read_csv(tmp_path / "log_gangguan_noc.csv")) == 600
    assert len(pd.read_excel(tmp_path / "rekap_billing.xlsx")) == 584

    expected = json.loads((tmp_path / "_expected.json").read_text(encoding="utf-8"))
    ringkasan = expected["ringkasan"]
    assert ringkasan["total_baris"] == 1504
    assert ringkasan["karantina"] == 63
    assert ringkasan["valid"] == 1441
    assert len(expected["daftar_karantina"]) == 63
    assert expected["potensi_selisih_tagihan"]["estimasi_rupiah"] == 12_800_000


def test_generate_sample_data_deterministic(tmp_path: Path) -> None:
    """Menjalankan generator dua kali harus menghasilkan isi file yang identik."""
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"

    generate_all(output_dir=dir_a, verbose=False)
    generate_all(output_dir=dir_b, verbose=False)

    assert (dir_a / "log_gangguan_noc.csv").read_bytes() == (dir_b / "log_gangguan_noc.csv").read_bytes()
    assert (dir_a / "_expected.json").read_bytes() == (dir_b / "_expected.json").read_bytes()

    for nama_xlsx in ("pelanggan_area.xlsx", "pelanggan_tambahan.xlsx", "rekap_billing.xlsx"):
        df_a = pd.read_excel(dir_a / nama_xlsx)
        df_b = pd.read_excel(dir_b / nama_xlsx)
        pd.testing.assert_frame_equal(df_a, df_b)
