"use strict";

const state = {
  files: [],
  preflight: null,
  sessionId: null,
  hasil: null,
};

const el = {};

const ambil = (id) => document.getElementById(id);

function buatElemen(tag, kelas, teks) {
  const node = document.createElement(tag);
  if (kelas) node.className = kelas;
  if (teks !== undefined) node.textContent = teks;
  return node;
}

function tetapkanStatus(pesan, jenis) {
  el.statusPesan.textContent = pesan;
  el.statusPesan.className = "status";
  if (jenis) el.statusPesan.classList.add(jenis);
}

function pesanDariDetail(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail?.catatan) && detail.catatan.length) {
    return detail.catatan.join(" ");
  }
  if (Array.isArray(detail)) {
    return detail.map((item) => (typeof item === "string" ? item : item.msg || "")).join(" ");
  }
  if (detail?.detail) return pesanDariDetail(detail.detail);
  return "Permintaan tidak dapat diproses.";
}

function selDaftar(nilai, kelas) {
  const sel = buatElemen("span", `tanda ${kelas || ""}`);
  if (!nilai || !nilai.length) {
    sel.textContent = kelas === "baik" ? "Ada" : "Tidak ada";
    return sel;
  }
  sel.textContent = nilai.join(", ");
  return sel;
}

function tampilkanPreflight(hasil) {
  el.preflightResult.replaceChildren();
  if (!hasil || !hasil.files_summary || !hasil.files_summary.length) {
    el.preflightResult.appendChild(buatElemen("p", "tempat-kosong", "Belum ada berkas yang diperiksa."));
    return;
  }

  const tabel = buatElemen("table", "tabel-preflight");
  const kepala = buatElemen("thead");
  const barisKepala = buatElemen("tr");
  for (const judul of ["Berkas", "Sheet", "Jenis Data", "Baris", "Kolom Ditemukan", "Kolom Hilang", "Keterangan"]) {
    const sel = buatElemen("th", "", judul);
    sel.scope = "col";
    barisKepala.appendChild(sel);
  }
  kepala.appendChild(barisKepala);
  tabel.appendChild(kepala);

  const isi = buatElemen("tbody");
  for (const item of hasil.files_summary) {
    const baris = buatElemen("tr");
    baris.appendChild(buatElemen("td", "", item.file));
    baris.appendChild(buatElemen("td", "", item.sheet || "—"));
    baris.appendChild(buatElemen("td", "", item.entitas || "Tidak dikenali"));
    baris.appendChild(buatElemen("td", "", String(item.jumlah_baris)));

    const ditemukan = buatElemen("td");
    ditemukan.appendChild(selDaftar(item.kolom_ditemukan, "baik"));
    baris.appendChild(ditemukan);

    const hilang = buatElemen("td");
    hilang.appendChild(selDaftar(item.kolom_hilang, "perhatian"));
    baris.appendChild(hilang);

    const keterangan = buatElemen("td");
    const tanda = !item.entitas
      ? buatElemen("span", "tanda bahaya", "Jenis data belum dikenali")
      : item.kolom_hilang && item.kolom_hilang.length
        ? buatElemen("span", "tanda perhatian", "Ada kolom wajib yang hilang")
        : buatElemen("span", "tanda baik", "Struktur siap");
    keterangan.appendChild(tanda);
    baris.appendChild(keterangan);
    isi.appendChild(baris);
  }
  tabel.appendChild(isi);
  el.preflightResult.appendChild(tabel);

  if (hasil.catatan && hasil.catatan.length) {
    const daftar = buatElemen("ul", "daftar-catatan");
    for (const catatan of hasil.catatan) daftar.appendChild(buatElemen("li", "", catatan));
    el.preflightResult.appendChild(daftar);
  }
}

function isiPeriode(daftar) {
  el.periodeSelect.replaceChildren();
  const awal = buatElemen("option", "", "Pilih periode setelah pemeriksaan");
  awal.value = "";
  el.periodeSelect.appendChild(awal);

  for (const periode of daftar || []) {
    const pilihan = buatElemen("option", "", periode);
    pilihan.value = periode;
    el.periodeSelect.appendChild(pilihan);
  }

  el.periodeSelect.disabled = !daftar || !daftar.length;
  if (daftar && daftar.length) el.periodeSelect.value = daftar[daftar.length - 1];
}

async function jalankanPreflight() {
  const daftar = Array.from(el.fileInput.files || []);
  if (!daftar.length) {
    tetapkanStatus("Pilih berkas Excel atau CSV terlebih dahulu.", "peringatan");
    return;
  }

  state.files = daftar;
  tetapkanStatus("Memeriksa struktur berkas...", "info");
  el.btnPreflight.disabled = true;
  const bentuk = new FormData();
  for (const berkas of daftar) bentuk.append("files", berkas, berkas.name);

  try {
    const respons = await fetch("/api/audit/preflight", { method: "POST", body: bentuk });
    const hasil = await respons.json();
    if (!respons.ok) {
      state.preflight = null;
      tampilkanPreflight(null);
      isiPeriode([]);
      el.btnProcess.disabled = true;
      tetapkanStatus(pesanDariDetail(hasil), "bahaya");
      return;
    }

    state.preflight = hasil;
    tampilkanPreflight(hasil);
    isiPeriode(hasil.periode_tersedia);
    el.btnProcess.disabled = !hasil.is_ready;
    tetapkanStatus(
      hasil.is_ready
        ? "Struktur berkas siap. Pilih periode lalu jalankan audit penuh."
        : "Struktur berkas perlu diperbaiki. Lihat keterangan pada tabel.",
      hasil.is_ready ? "baik" : "peringatan"
    );
  } catch (kesalahan) {
    state.preflight = null;
    tampilkanPreflight(null);
    isiPeriode([]);
    el.btnProcess.disabled = true;
    tetapkanStatus("Tidak dapat menghubungi server. Pastikan aplikasi sedang berjalan.", "bahaya");
  } finally {
    el.btnPreflight.disabled = false;
  }
}

function pilihPeriode(periode) {
  if (!periode) return;
  const sudahAda = Array.from(el.periodeSelect.options).some((item) => item.value === periode);
  if (!sudahAda) {
    const pilihan = buatElemen("option", "", periode);
    pilihan.value = periode;
    el.periodeSelect.appendChild(pilihan);
  }
  el.periodeSelect.disabled = false;
  el.periodeSelect.value = periode;
}

const grafikAktif = {};

function siapkanGrafik(id, judul) {
  const wadah = ambil(id);
  wadah.replaceChildren();
  wadah.appendChild(buatElemen("h3", "", judul));
  if (grafikAktif[id]) {
    grafikAktif[id].destroy();
    delete grafikAktif[id];
  }
  return wadah;
}

function muatGrafik(grafik) {
  if (!grafik || typeof Chart === "undefined") {
    for (const [id, judul] of [
      ["grafik-tren", "Tren harian"],
      ["grafik-penyebab", "Penyebab gangguan"],
      ["grafik-wilayah", "MTTR per wilayah"],
    ]) {
      const wadah = ambil(id);
      wadah.replaceChildren();
      wadah.appendChild(buatElemen("h3", "", judul));
      wadah.appendChild(buatElemen("p", "tempat-kosong", "Grafik belum tersedia."));
    }
    return;
  }

  const tren = grafik.tren_harian || {};
  const trenWadah = siapkanGrafik("grafik-tren", "Tren tiket per hari");
  const kanvasTren = buatElemen("canvas");
  trenWadah.appendChild(kanvasTren);
  grafikAktif["grafik-tren"] = new Chart(kanvasTren, {
    type: "line",
    data: {
      labels: Object.keys(tren),
      datasets: [{ label: "Tiket", data: Object.values(tren), borderColor: "#2563eb", backgroundColor: "#93c5fd", tension: 0.25 }],
    },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });

  const penyebab = grafik.distribusi_penyebab || {};
  const penyebabWadah = siapkanGrafik("grafik-penyebab", "Penyebab gangguan");
  const kanvasPenyebab = buatElemen("canvas");
  penyebabWadah.appendChild(kanvasPenyebab);
  grafikAktif["grafik-penyebab"] = new Chart(kanvasPenyebab, {
    type: "doughnut",
    data: {
      labels: Object.keys(penyebab),
      datasets: [{ label: "Persentase", data: Object.values(penyebab) }],
    },
    options: { responsive: true },
  });

  const wilayah = grafik.per_wilayah || {};
  const wilayahWadah = siapkanGrafik("grafik-wilayah", "MTTR per wilayah");
  const kanvasWilayah = buatElemen("canvas");
  wilayahWadah.appendChild(kanvasWilayah);
  grafikAktif["grafik-wilayah"] = new Chart(kanvasWilayah, {
    type: "bar",
    data: {
      labels: Object.keys(wilayah),
      datasets: [{ label: "MTTR (jam)", data: Object.values(wilayah).map((item) => item.mttr_jam), backgroundColor: "#0f766e" }],
    },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });
}

function isiFilter(tersedia) {
  for (const [id, kunci, label] of [
    ["filter-wilayah", "wilayah", "Semua wilayah"],
    ["filter-layanan", "layanan", "Semua layanan"],
  ]) {
    const pilihan = ambil(id);
    pilihan.replaceChildren();
    pilihan.appendChild(buatElemen("option", "", label));
    pilihan.firstChild.value = "";
    for (const nilai of tersedia?.[kunci] || []) {
      const opsi = buatElemen("option", "", nilai);
      opsi.value = nilai;
      pilihan.appendChild(opsi);
    }
    pilihan.disabled = false;
  }
}

async function unduhBerkas(url, nama) {
  const respons = await fetch(url);
  if (!respons.ok) {
    const detail = await respons.json().catch(() => null);
    throw new Error(pesanDariDetail(detail));
  }
  const berkas = await respons.blob();
  const tautan = document.createElement("a");
  const alamat = URL.createObjectURL(berkas);
  tautan.href = alamat;
  tautan.download = nama;
  document.body.appendChild(tautan);
  tautan.click();
  tautan.remove();
  URL.revokeObjectURL(alamat);
}

async function eksporHasil(jenis) {
  if (!state.sessionId) {
    tetapkanStatus("Jalankan audit terlebih dahulu sebelum mengunduh hasil.", "peringatan");
    return;
  }

  tetapkanStatus("Menyiapkan berkas hasil audit...", "info");
  try {
    if (jenis === "invalid") {
      await unduhBerkas(`/api/audit/${state.sessionId}/export-invalid`, "Data_Perlu_Revisi.xlsx");
    } else {
      const parameter = new URLSearchParams();
      if (el.filterWilayah.value) parameter.set("wilayah", el.filterWilayah.value);
      if (el.filterLayanan.value) parameter.set("layanan", el.filterLayanan.value);
      const akhir = parameter.toString() ? `?${parameter.toString()}` : "";
      await unduhBerkas(
        `/api/audit/${state.sessionId}/export-report${akhir}`,
        "Laporan_Operasional_Nexa.xlsx"
      );
    }
    tetapkanStatus("Berkas hasil audit diunduh.", "baik");
  } catch (kesalahan) {
    tetapkanStatus(kesalahan.message || "Berkas hasil audit tidak dapat diunduh.", "bahaya");
  }
}

function tutupRiwayat() {
  el.drawerRiwayat.classList.remove("buka");
  el.drawerRiwayat.setAttribute("aria-hidden", "true");
  document.body.classList.remove("riwayat-terbuka");
}

async function bukaSesi(item) {
  state.sessionId = item.session_id;
  pilihPeriode(item.periode_target);
  el.btnGrafik.disabled = false;
  el.btnExportInvalid.disabled = false;
  el.btnExportReport.disabled = false;

  try {
    const respons = await fetch(`/api/audit/${item.session_id}/kpi`);
    const hasil = await respons.json();
    if (!respons.ok) {
      tetapkanStatus(pesanDariDetail(hasil), "bahaya");
      return;
    }
    tampilkanKpi(hasil.kpi);
    muatGrafik(hasil.grafik);
    el.sumberGrafik.textContent = `Menampilkan hasil riwayat: periode ${item.periode_target}.`;
    tetapkanStatus(`Sesi ${item.periode_target} dimuat dari riwayat.`, "info");
    bukaGrafik();
  } catch (kesalahan) {
    tetapkanStatus("Tidak dapat menghubungi server. Pastikan aplikasi sedang berjalan.", "bahaya");
  }
}

async function muatRiwayat() {
  el.daftarRiwayat.replaceChildren();
  el.daftarRiwayat.appendChild(buatElemen("p", "tempat-kosong", "Memuat riwayat..."));

  try {
    const respons = await fetch("/api/history");
    const daftar = await respons.json();
    if (!respons.ok) {
      el.daftarRiwayat.replaceChildren(buatElemen("p", "tempat-kosong", pesanDariDetail(daftar)));
      return;
    }
    el.daftarRiwayat.replaceChildren();
    if (!daftar.length) {
      el.daftarRiwayat.appendChild(buatElemen("p", "tempat-kosong", "Belum ada riwayat audit."));
      return;
    }

    for (const item of daftar) {
      const kartu = buatElemen("article", "riwayat-item");
      kartu.appendChild(buatElemen("h3", "", `Periode ${item.periode_target}`));
      kartu.appendChild(
        buatElemen("p", "", `${item.created_at} — ${item.valid_rows} baris valid, ${item.error_rows} perlu diperbaiki.`)
      );
      kartu.appendChild(buatElemen("p", "riwayat-berkas", item.file_names.join(", ") || "Tidak ada nama berkas."));
      const tombol = buatElemen("button", "tombol kecil", "Lihat KPI");
      tombol.type = "button";
      tombol.addEventListener("click", () => bukaSesi(item));
      kartu.appendChild(tombol);
      el.daftarRiwayat.appendChild(kartu);
    }
  } catch (kesalahan) {
    el.daftarRiwayat.replaceChildren(
      buatElemen("p", "tempat-kosong", "Riwayat tidak dapat dimuat. Pastikan aplikasi sedang berjalan.")
    );
  }
}

function bukaGrafik() {
  if (!state.sessionId) {
    tetapkanStatus("Jalankan audit terlebih dahulu sebelum melihat grafik.", "peringatan");
    return;
  }
  el.modalGrafik.classList.add("buka");
  el.modalGrafik.setAttribute("aria-hidden", "false");
}

function tutupGrafik() {
  el.modalGrafik.classList.remove("buka");
  el.modalGrafik.setAttribute("aria-hidden", "true");
}

function bukaRiwayat() {
  el.drawerRiwayat.classList.add("buka");
  el.drawerRiwayat.setAttribute("aria-hidden", "false");
  document.body.classList.add("riwayat-terbuka");
  muatRiwayat();
}

async function terapkanFilter() {
  if (!state.sessionId) return;
  const parameter = new URLSearchParams();
  if (el.filterWilayah.value) parameter.set("wilayah", el.filterWilayah.value);
  if (el.filterLayanan.value) parameter.set("layanan", el.filterLayanan.value);
  const akhir = parameter.toString() ? `?${parameter.toString()}` : "";

  try {
    const respons = await fetch(`/api/audit/${state.sessionId}/kpi${akhir}`);
    const hasil = await respons.json();
    if (!respons.ok) {
      tetapkanStatus(pesanDariDetail(hasil), "bahaya");
      return;
    }
    tampilkanKpi(hasil.kpi);
    muatGrafik(hasil.grafik);
    tetapkanStatus(
      `Filter diterapkan: ${el.filterWilayah.value || "semua wilayah"}, ${el.filterLayanan.value || "semua layanan"}.`,
      "info"
    );
  } catch (kesalahan) {
    tetapkanStatus("Tidak dapat menghubungi server. Pastikan aplikasi sedang berjalan.", "bahaya");
  }
}

const LABEL_ENTITAS = {
  pelanggan: "Pelanggan",
  gangguan: "Gangguan",
  billing: "Tagihan",
};

function penandaBaris(item) {
  for (const kunci of ["id_tiket", "id_pelanggan", "periode_tagihan", "nominal_tagihan"]) {
    if (item[kunci] !== undefined && item[kunci] !== null && item[kunci] !== "") {
      return String(item[kunci]);
    }
  }
  return "—";
}

function tampilkanKarantina(daftar, total, terpotong) {
  const badan = el.tabelRevisi.querySelector("tbody");
  const petunjuk = ambil("petunjuk-revisi");
  badan.replaceChildren();

  const jumlah = Number(total || daftar?.length || 0);
  petunjuk.textContent = terpotong
    ? `Menampilkan ${daftar.length} dari ${jumlah} baris bermasalah. Unduh berkas ekspor untuk melihat semuanya.`
    : jumlah
      ? `Baris bermasalah dipisahkan dan tidak ikut dihitung sebagai data bersih. Total ${jumlah} baris.`
      : "Baris bermasalah dipisahkan dan tidak ikut dihitung sebagai data bersih.";

  if (!daftar || !daftar.length) {
    const baris = buatElemen("tr");
    const sel = buatElemen("td", "", "Tidak ada data yang perlu diperbaiki.");
    sel.colSpan = 5;
    baris.appendChild(sel);
    badan.appendChild(baris);
    return;
  }

  for (const item of daftar) {
    const baris = buatElemen("tr");
    baris.appendChild(buatElemen("td", "", LABEL_ENTITAS[item.entitas] || item.entitas || "—"));
    baris.appendChild(buatElemen("td", "", item.kode_aturan || "—"));
    baris.appendChild(buatElemen("td", "", penandaBaris(item)));
    baris.appendChild(buatElemen("td", "", item.alasan_error || "—"));
    baris.appendChild(buatElemen("td", "", item.saran_perbaikan || "—"));
    badan.appendChild(baris);
  }
}

function formatBilangan(nilai) {
  return nilai == null ? "—" : new Intl.NumberFormat("id-ID").format(nilai);
}

function formatDesimal(nilai) {
  return nilai == null
    ? "—"
    : new Intl.NumberFormat("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 2 }).format(nilai);
}

function formatRupiah(nilai) {
  return nilai == null
    ? "—"
    : `Rp${new Intl.NumberFormat("id-ID", { maximumFractionDigits: 0 }).format(nilai)}`;
}

function keteranganKpi(kunci, kpi) {
  const tagihan = kpi.potensi_selisih_tagihan || {};
  const keterangan = {
    n_total:
      kpi.persen_selesai == null
        ? "Belum ada tiket."
        : `${formatDesimal(kpi.persen_selesai)}% selesai dari total tiket.`,
    n_closed: "Ikut dihitung MTTR dan SLA.",
    n_open: "Tidak ikut dihitung MTTR dan SLA.",
    mttr_jam: kpi.mttr_jam == null ? "Belum ada tiket selesai." : "Rata-rata perbaikan tiket selesai.",
    sla_persen: kpi.status_sla || "Belum ada tiket selesai.",
    potensi_selisih_tagihan: tagihan.jumlah_pelanggan
      ? `${formatBilangan(tagihan.jumlah_pelanggan)} pelanggan perlu diperiksa.`
      : "Tidak ada potensi selisih.",
  };
  return keterangan[kunci] || "Menunggu audit.";
}

function tampilkanKpi(kpi) {
  if (!kpi) return;
  const tagihan = kpi.potensi_selisih_tagihan || {};
  const nilai = {
    n_total: formatBilangan(kpi.N_total),
    n_closed: formatBilangan(kpi.N_closed),
    n_open: formatBilangan(kpi.N_open),
    mttr_jam: kpi.mttr_jam == null ? "—" : `${formatDesimal(kpi.mttr_jam)} jam`,
    sla_persen: kpi.sla_persen == null ? "—" : `${formatDesimal(kpi.sla_persen)}%`,
    potensi_selisih_tagihan: formatRupiah(tagihan.estimasi_rupiah),
  };

  for (const [kunci, teks] of Object.entries(nilai)) {
    const kartu = el.kpiCards.querySelector(`[data-kpi="${kunci}"]`);
    if (!kartu) continue;
    kartu.querySelector(".nilai").textContent = teks;
    kartu.querySelector(".keterangan").textContent = keteranganKpi(kunci, kpi);
  }
}

function terapkanHasilAudit(hasil) {
  state.hasil = hasil;
  state.sessionId = hasil.session_id;
  pilihPeriode(hasil.periode_target);
  el.btnGrafik.disabled = false;
  el.btnExportInvalid.disabled = false;
  el.btnExportReport.disabled = false;
  el.sumberGrafik.textContent = `Menampilkan hasil audit terakhir: periode ${hasil.periode_target}.`;

  if (typeof tampilkanKpi === "function") tampilkanKpi(hasil.kpi);
  if (typeof tampilkanKarantina === "function") {
    tampilkanKarantina(hasil.karantina, hasil.karantina_total, hasil.karantina_terpotong);
  }
  if (typeof isiFilter === "function") isiFilter(hasil.filter_tersedia);
  if (typeof muatGrafik === "function") muatGrafik(hasil.grafik);

  tetapkanStatus(
    `Audit selesai. ${hasil.ringkasan.valid} baris valid dan ${hasil.ringkasan.karantina} baris perlu diperbaiki.`,
    "baik"
  );
}

async function jalankanAuditUnggahan() {
  const daftar = state.files.length ? state.files : Array.from(el.fileInput.files || []);
  if (!daftar.length) {
    tetapkanStatus("Pilih berkas dan periksa strukturnya terlebih dahulu.", "peringatan");
    return;
  }

  tetapkanStatus("Menjalankan audit penuh...", "info");
  el.btnProcess.disabled = true;
  const bentuk = new FormData();
  for (const berkas of daftar) bentuk.append("files", berkas, berkas.name);
  if (el.periodeSelect.value) bentuk.append("periode_target", el.periodeSelect.value);

  try {
    const respons = await fetch("/api/audit/process", { method: "POST", body: bentuk });
    const hasil = await respons.json();
    if (!respons.ok) {
      tetapkanStatus(pesanDariDetail(hasil), "bahaya");
      return;
    }
    state.preflight = null;
    terapkanHasilAudit(hasil);
  } catch (kesalahan) {
    tetapkanStatus("Tidak dapat menghubungi server. Pastikan aplikasi sedang berjalan.", "bahaya");
  } finally {
    el.btnProcess.disabled = false;
  }
}

async function jalankanSample() {
  tetapkanStatus("Memuat data sampel ISP...", "info");
  el.btnSample.disabled = true;

  try {
    const respons = await fetch("/api/audit/sample", { method: "POST" });
    const hasil = await respons.json();
    if (!respons.ok) {
      tetapkanStatus(pesanDariDetail(hasil), "bahaya");
      return;
    }
    state.preflight = null;
    terapkanHasilAudit(hasil);
  } catch (kesalahan) {
    tetapkanStatus("Tidak dapat menghubungi server. Pastikan aplikasi sedang berjalan.", "bahaya");
  } finally {
    el.btnSample.disabled = false;
  }
}

async function unduhTemplate() {
  tetapkanStatus("Menyiapkan template Excel...", "info");
  el.btnTemplate.disabled = true;

  try {
    await unduhBerkas("/api/template/download", "Template_Operasional_Nexa.xlsx");
    tetapkanStatus("Template Excel diunduh.", "baik");
  } catch (kesalahan) {
    tetapkanStatus(kesalahan.message || "Template Excel tidak dapat diunduh.", "bahaya");
  } finally {
    el.btnTemplate.disabled = false;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  Object.assign(el, {
    fileInput: ambil("file-input"),
    btnPreflight: ambil("btn-preflight"),
    preflightResult: ambil("preflight-result"),
    periodeSelect: ambil("periode-select"),
    kpiCards: ambil("kpi-cards"),
    tabelRevisi: ambil("tabel-revisi"),
    filterWilayah: ambil("filter-wilayah"),
    filterLayanan: ambil("filter-layanan"),
    btnProcess: ambil("btn-process"),
    btnSample: ambil("btn-sample"),
    btnTemplate: ambil("btn-template"),
    btnExportInvalid: ambil("btn-export-invalid"),
    btnExportReport: ambil("btn-export-report"),
    btnHistory: ambil("btn-history"),
    drawerRiwayat: ambil("drawer-riwayat"),
    btnTutupRiwayat: ambil("tutup-riwayat"),
    daftarRiwayat: ambil("daftar-riwayat"),
    btnGrafik: ambil("btn-grafik"),
    modalGrafik: ambil("modal-grafik"),
    btnTutupGrafik: ambil("tutup-grafik"),
    sumberGrafik: ambil("sumber-grafik"),
    statusPesan: ambil("status-pesan"),
  });

  el.fileInput.addEventListener("change", () => {
    state.files = Array.from(el.fileInput.files || []);
    el.btnProcess.disabled = true;
    tetapkanStatus(
      state.files.length ? `${state.files.length} berkas dipilih. Periksa strukturnya dulu.` : "Pilih berkas Excel atau CSV terlebih dahulu.",
      state.files.length ? "info" : "peringatan"
    );
  });
  el.btnPreflight.addEventListener("click", jalankanPreflight);
  el.btnProcess.addEventListener("click", jalankanAuditUnggahan);
  el.btnSample.addEventListener("click", jalankanSample);
  el.btnTemplate.addEventListener("click", unduhTemplate);
  el.filterWilayah.addEventListener("change", terapkanFilter);
  el.filterLayanan.addEventListener("change", terapkanFilter);
  el.btnExportInvalid.addEventListener("click", () => eksporHasil("invalid"));
  el.btnExportReport.addEventListener("click", () => eksporHasil("report"));
  el.btnHistory.addEventListener("click", bukaRiwayat);
  el.btnTutupRiwayat.addEventListener("click", tutupRiwayat);
  el.btnGrafik.addEventListener("click", bukaGrafik);
  el.btnTutupGrafik.addEventListener("click", tutupGrafik);
  el.modalGrafik.addEventListener("click", (peristiwa) => {
    if (peristiwa.target === el.modalGrafik) tutupGrafik();
  });
  document.addEventListener("keydown", (peristiwa) => {
    if (peristiwa.key !== "Escape") return;
    tutupRiwayat();
    tutupGrafik();
  });
  document.body.dataset.halaman = "siap";
});
