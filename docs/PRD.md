# PRD — Mini Road Atlas (portfolio demo GIS)

| | |
|---|---|
| Versi | v1.0 — 2026-12-05 |
| Pemilik | Agus M. (Mas Jawa) |
| Status | Disetujui untuk dikerjakan |
| Label wajib | **"Portfolio demo — not client work"** |
| Dokumen pendamping | `prompt-claude-code-mini-road-atlas.md` (prompt bertahap Fase 0–4) |

Legenda status informasi di dokumen ini:
- **[dicek]** = sudah dicocokkan dengan sumber resmi/terbaru per 2026-12-05.
- **[asumsi]** = dari pengetahuan umum, **wajib** dicek ulang di Fase 0/1 sebelum dipakai.
- **[putuskan]** = keputusan yang sengaja ditunda sampai ada bukti dari data nyata.

---

## 1. Ringkasan

Pipeline otomatis yang mengubah **data publik (US Census TIGER + OpenStreetMap)** menjadi **atlas jalan PDF ukuran Letter** dengan gaya seragam. Satu template gaya, satu perintah (`make atlas`), dan jumlah wilayah bisa ditambah lewat satu baris config.

Yang dijual adalah **reproducibility dan konsistensi** (peran Geospatial Data Engineer), bukan keindahan ilustratif (peran kartografer/ilustrator).

## 2. Tujuan & non-tujuan

### Tujuan
1. `make atlas` dari repo bersih menghasilkan `output/atlas.pdf` tanpa langkah manual.
2. Halaman peta, grid referensi, dan indeks kota dihitung dari **satu sumber geometri** (`carto.atlas_pages`), sehingga isinya tidak mungkin saling bertentangan.
3. Menambah negara bagian cukup dengan mengubah `config/regions.yaml` (dibuktikan dengan Vermont).
4. README jujur: cara menjalankan, screenshot, waktu build dari run nyata, keterbatasan, sumber data, dan lisensi.
5. Mas belajar dasar GIS dan kartografi: layer, CRS, Atlas, labeling, dan hierarki visual.

### Non-tujuan (di luar scope)
- 50 negara bagian dan negara bagian besar (TX, CA, dll.).
- Peta inset kota dan peta lokasi (locator) kecil.
- ArcGIS, Adobe Illustrator, dan polesan manual.
- Cetak komersial: CMYK, bleed, crop mark, PDF/X.
- Hosting web dan peta interaktif.
- Klaim akurasi navigasi atau kelayakan cetak komersial.
- QGIS MCP (boleh dieksplorasi **setelah** semua kriteria selesai lolos, tidak masuk v1).

## 3. Keputusan yang sudah terkunci

| # | Keputusan | Alasan |
|---|---|---|
| K1 | Wilayah: **RI, CT, MA**. Dikerjakan berurutan **RI → CT → MA**. Vermont (VT) hanya untuk bukti "tambah via config". | Kecil, data ringan. RI paling kecil, jadi cocok untuk walking skeleton. |
| K2 | **Walking skeleton**: Fase 0–3 selesai end-to-end untuk RI dulu (gaya boleh jelek), baru tambah CT & MA. | Cara paling cepat menemukan masalah integrasi. Kartografi itu lubang kelinci, jadi dibatasi waktu. |
| K3 | **QGIS native** (GUI) untuk *mendesain* template, **QGIS Docker** untuk *build*. **Versi harus sama persis.** | Template butuh GUI. Build harus reproducible. |
| K4 | Kandidat versi: **QGIS 4.2.x** (Qt6). Fallback **3.44.x LTR** bila image Docker/paket Ubuntu 4.2 belum tersedia atau bermasalah. | [dicek] 3.44 = rilis 3.x terakhir dan LTR. 4.2 direncanakan jadi LTR 4.x pertama (Okt 2026). Roadmap terakhir yang terlihat: LTR 3.44.15, Latest 4.2.3. Cek ulang di Fase 0. |
| K5 | Tanpa QGIS MCP di v1. | Mengurangi komponen. Mas belajar langsung di GUI. |
| K6 | Jalan wisata **opsional**, diputuskan di Fase 1 berdasarkan data. | [dicek] Ada layer garis "National Scenic Byways" (All-American Roads + National Scenic Byways) di ArcGIS FeatureServer. Umur, lisensi, dan cakupan CT/RI/MA **belum** dicek. |
| K7 | `carto.atlas_pages` = **satu sumber kebenaran** untuk halaman, grid, dan indeks. | Konsistensi dijamin oleh desain, bukan oleh pengecekan manual. |
| K8 | **Orientasi campur** (portrait & landscape), ditentukan **otomatis dari data** (rasio footprint), bisa di-override di config. | Pilihan Mas, untuk nilai belajar. Konsekuensinya: 2 layout. |
| K9 | Orkestrasi: **Makefile + docker compose**. Tanpa Airflow. | Berlebihan untuk demo ini. |
| K10 | Font open-license (keluarga **Noto Sans**, OFL) disimpan di repo dan di-install di image. | Mencegah label diam-diam berganti font di Docker. |
| K11 | Shield nomor jalan: **3 bentuk generik buatan sendiri** (SVG), sengaja tidak meniru shield resmi. | [asumsi] Desain shield Interstate resmi adalah merek milik US DOT. Bentuk generik menghindari masalah dan tetap jujur. |

## 4. Pengguna dokumen & hasil

| Pengguna | Yang mereka lihat | Yang harus mereka yakini |
|---|---|---|
| Calon klien Upwork | README, 3–4 screenshot, `atlas.pdf` | "Dia bisa membuat banyak peta seragam secara otomatis dari data publik." |
| Reviewer teknis | Repo, Makefile, SQL, tes | "Pipeline-nya bersih, reproducible, dan teruji." |
| Mas sendiri | Seluruh repo | Paham setiap langkah dan bisa menjelaskannya saat interview. |

## 5. Isi atlas (page plan)

Perkiraan **8–11 halaman**. Angka final dihitung pipeline, bukan ditulis tangan.

| Urutan | Halaman | Sumber | Orientasi |
|---|---|---|---|
| 1 | Sampul (judul, wilayah, label portfolio demo) | layout QGIS statis atau reportlab | portrait |
| 2 | Ikhtisar: semua wilayah + interstate & US route saja | layout QGIS (1 halaman) | otomatis |
| 3..n | Halaman negara bagian (urut sesuai config) | Atlas QGIS dari `carto.atlas_pages` | otomatis per halaman |
| n+1.. | Indeks kota: `Nama ... halaman, sel` (contoh `Providence ... 3, D-4`) | reportlab dari `carto.place_index` | portrait |
| akhir | Legenda + atribusi + lisensi + catatan "portfolio demo" | layout QGIS atau reportlab | portrait |

Perkiraan halaman negara bagian **[asumsi, hitungan kasar]**:
- RI: 1 halaman, portrait.
- CT: 1 halaman, landscape.
- MA: 2 halaman (barat/timur), atau 1 halaman landscape bila skala masih terbaca. Diputuskan oleh algoritma §8.3.

## 6. Sumber data

Semua URL, vintage, dan nama kolom **dicek ulang di Fase 0/1** dan dicatat di `DATA_SOURCES.md`.

| Layer | Sumber | Lisensi | Status | Catatan |
|---|---|---|---|---|
| Batas negara bagian & county | Census **Cartographic Boundary** `cb_<tahun>_us_state_500k`, `cb_<tahun>_us_county_500k` | Domain publik | [asumsi] | **Bukan** TIGER/Line: batas TIGER/Line ikut menjorok ke laut, sehingga pantai terlihat seperti kotak. |
| Jalan utama & sekunder | TIGER/Line **Primary & Secondary Roads** per negara bagian | Domain publik | [asumsi] | Kolom yang diharapkan: `MTFCC` (S1100 primary, S1200 secondary), `RTTYP` (I/U/S/C/M/O), `FULLNAME` (mis. "I- 95", "US Hwy 1"). Nomor shield di-parse dari sini. |
| Kota/town (posisi) | **Opsi A:** OSM `place=city|town` (node). **Opsi B:** TIGER `COUSUB` + `PLACE` | ODbL / domain publik | [putuskan] Fase 1 | Di New England, "town" adalah *county subdivision*, bukan *place*. Lihat §8.2. |
| Populasi | Census API: **ACS 5-year terbaru** (`B01003_001E`) pada geografi yang sama dengan vintage TIGER | Domain publik | [asumsi] | Jangan pakai Decennial 2020 untuk CT: sejak 2022 county-equivalent CT berganti menjadi *planning regions*, sehingga GEOID 2020 dan TIGER baru bisa tidak cocok. [asumsi, cek] |
| Rest area | OSM `highway=rest_area`, `highway=services` (Geofabrik per negara bagian) | ODbL | [asumsi] | |
| SPBU | OSM `amenity=fuel` | ODbL | [asumsi] | Disaring (§8.4). |
| Air | TIGER **AREAWATER** (per county) atau OSM `natural=water`, dengan ambang luas minimum | Domain publik / ODbL | [putuskan] Fase 1 | Pilih yang lebih bersih untuk RI. |
| Jalan wisata | Layer "National Scenic Byways" (FHWA, via ArcGIS FeatureServer) | [asumsi] domain publik | [dicek: layer ada] / [putuskan] | Kalau tidak layak: tulis sebagai keterbatasan, **jangan diarang**. |

**Atribusi wajib** di setiap halaman peta (footer) dan di halaman atribusi:
`Map data © OpenStreetMap contributors (ODbL) · US Census Bureau TIGER/Line & Cartographic Boundary Files · Portfolio demo — not for navigation`.

## 7. Arsitektur

```
config/regions.yaml
  │
  ├─ 01_download  (python)      → data/raw/<sumber>/<state>/...   (+ manifest.json: URL, ukuran, sha256, tanggal)
  ├─ 02_load      (ogr2ogr, osmium) → PostGIS schema raw.*
  ├─ 03_transform (SQL + python) → schema carto.*
  │     roads, places, poi, water, boundaries,
  │     atlas_pages, grid_cells, place_index
  ├─ 04_render    (PyQGIS headless di Docker)
  │     template portrait  → atlas → output/pages/p_###.pdf
  │     template landscape → atlas → output/pages/p_###.pdf
  │     overview + legend  → output/pages/...
  ├─ 05_assemble  (python: reportlab untuk sampul/indeks, pypdf untuk merge sesuai page_no)
  │     → output/atlas.pdf
  └─ 06_qa        (pytest: data + output) → output/qa_report.json
```

### 7.1 Container
| Service | Image | Tugas |
|---|---|---|
| `postgis` | `postgis/postgis:<pin>` | Database spasial. Volume bernama. |
| `etl` | Python slim + GDAL/ogr2ogr + osmium-tool, versi dipin | 01–03, 05, 06 |
| `qgis` | `qgis/qgis:<pin sesuai K4>` + font Noto | 04 (headless, `QT_QPA_PLATFORM=offscreen`) |

[asumsi] Image `qgis/qgis` berisi PyQGIS dan `qgis_process`. Tag yang tersedia untuk 4.2/3.44 dicek di Fase 0.

### 7.2 Koneksi database dari QGIS (penting)
Template `.qgz` **tidak boleh** menyimpan host/password secara langsung. Pakai **PostgreSQL service file** (`pg_service.conf`) dengan nama service yang sama, misalnya `atlas`:
- native: `host=localhost port=5433`
- Docker: `host=postgis port=5432`

Template yang sama bisa dibuka di dua lingkungan tanpa diubah. Password diambil dari `.pgpass`/env, tidak masuk repo.

### 7.3 CRS kerja
- **EPSG:5070** (NAD83 / Conus Albers) untuk seluruh data `carto.*` dan semua halaman. [asumsi: distorsi kecil di lintang New England karena berada di antara standard parallel 29,5° dan 45,5°.]
- Satuan meter. Semua jarak di config dalam meter.
- Alasan memakai satu CRS: konsisten, dan semua perhitungan footprint/grid di SQL jadi sederhana.

## 8. Model data & aturan transformasi

### 8.1 Tabel utama (schema `carto`)

**`carto.roads`**
| Kolom | Tipe | Isi |
|---|---|---|
| `road_id` | bigint | |
| `state` | text | kode 2 huruf |
| `road_class` | text | `interstate`, `us`, `state`, `secondary` |
| `ref` | text | nomor jalan, mis. `95`, `1`, `146` (nullable) |
| `shield_type` | text | `interstate`, `us`, `state`, null |
| `name` | text | `FULLNAME` asli |
| `geom` | MultiLineString, 5070 | |
| `geom_overview` | MultiLineString, 5070 | versi disederhanakan untuk halaman ikhtisar |

Aturan **[asumsi, verifikasi pada data]**:
- `RTTYP=I` → interstate. `U` → us. `S` → state. Sisanya dengan `MTFCC=S1200` → secondary.
- `ref` di-parse dengan regex dari `FULLNAME`. Baris yang gagal di-parse dicatat jumlahnya di log QA, jangan dibuang diam-diam.
- Segmen yang sama bisa punya lebih dari satu rute (concurrency, mis. I-95/US-1). v1: satu label untuk kelas tertinggi. Catat sebagai keterbatasan.

**`carto.places`**
| Kolom | Tipe | Isi |
|---|---|---|
| `place_id` | bigint | |
| `state` | text | |
| `name` | text | |
| `population` | int | dari ACS |
| `pop_source_geoid` | text | GEOID tempat populasi diambil (audit) |
| `rank` | smallint | 1 = terbesar. Dipakai untuk ukuran label & prioritas |
| `geom` | Point, 5070 | posisi label |

**`carto.poi`**: `poi_id, state, poi_type (rest_area|services|fuel), name, keep (bool), drop_reason, geom`.
Baris yang disaring **tidak dihapus**. Cukup diberi `keep=false` + alasan, supaya filtering bisa diaudit.

**`carto.atlas_pages`** (jantung desain)
| Kolom | Tipe | Isi |
|---|---|---|
| `page_no` | int | nomor halaman final di PDF |
| `kind` | text | `overview` atau `state` |
| `state` | text | null untuk overview |
| `part` | smallint | 1, 2, ... bila satu negara bagian dibagi |
| `title` | text | mis. "Massachusetts — West" |
| `orientation` | text | `portrait` / `landscape` |
| `scale_denom` | int | mis. 500000 |
| `footprint` | Polygon, 5070 | persis area yang tampil di map frame |
| `grid_cols` | smallint | default 8 (A–H) |
| `grid_rows` | smallint | dihitung supaya sel mendekati persegi |

**`carto.grid_cells`**: `page_no, col_letter, row_num, cell_label ('C-3'), geom`.

**`carto.place_index`**: `place_id, name, state, page_no, cell_label, is_primary`.

### 8.2 Kota di New England [putuskan di Fase 1 dengan bukti]
Masalahnya **[asumsi, cek]**: di CT, RI, dan MA unit kota yang dikenal orang adalah *town*, yang di Census masuk *County Subdivision*. File *Place* kebanyakan berisi city dan CDP. Hanya memakai PLACE bisa membuat kota hilang, dobel, atau bernama aneh.

Dua opsi diuji pada RI, lalu dipilih yang hasilnya lebih masuk akal:
- **Opsi A (kandidat utama):** posisi dari OSM `place=city|town`, populasi dari COUSUB/PLACE ACS lewat `ST_Within` + pencocokan nama.
- **Opsi B:** titik dari COUSUB (`INTPTLAT/INTPTLON`), nama dan populasi resmi Census.

Kriteria pilih: jumlah kota terlabel, kota besar yang pasti ada (Providence, Warwick, Cranston untuk RI), posisi label dekat pusat kota sebenarnya, dan tidak ada nama dobel. Keputusan + angka perbandingan ditulis di `docs/DECISIONS.md`.

### 8.3 Algoritma halaman (`atlas_pages`)
Parameter di config (default **[asumsi, disetel nanti]**):
- Ukuran map frame: portrait ≈ 7,75 × 9,25 in, landscape ≈ 10,25 × 6,75 in (dihitung dari margin layout final, tidak boleh beda dengan template).
- Daftar skala "bulat": `[250000, 300000, 400000, 500000, 600000, 750000]`.
- `max_scale_denom` untuk halaman negara bagian: 750000 (lebih kecil dari ini label tidak terbaca).
- `landscape_ratio`: bila lebar/tinggi bbox negara bagian (+ buffer) > 1,15 maka landscape.

Langkah per negara bagian:
1. Ambil bbox batas negara bagian di 5070 + buffer (mis. 5%).
2. Tentukan orientasi (atau pakai override `orientation:` di config).
3. Cari skala bulat **terbesar** (angka penyebut terkecil) yang membuat bbox muat di 1 frame.
4. Kalau tidak ada yang ≤ `max_scale_denom`, bagi menjadi 2 di sumbu terpanjang dengan overlap (mis. 5%), lalu ulangi untuk tiap bagian. Override `pages: 2` di config diperbolehkan.
5. Footprint = persegi panjang seukuran frame × skala, berpusat di bbox (bagian).
6. `page_no` diberikan setelah semua halaman dibuat, sesuai urutan config.

Rumus kunci: `lebar_tanah_m = lebar_frame_in × 0.0254 × scale_denom`.

### 8.4 Penyaringan POI
- Rest area/services: semua yang berjarak ≤ `poi_max_dist_m` (default 1500 m) dari interstate/US route.
- SPBU: hanya yang ≤ `fuel_max_dist_m` (default 800 m) dari interstate/US route, lalu **thinning**: jarak minimum antar-SPBU `fuel_min_spacing_m` (default 8000 m). Algoritma sederhana dan deterministik: urutkan dari yang terdekat ke jalan, ambil satu, lalu buang yang lain dalam radius tersebut.
- Semua angka default di atas **asumsi awal** dan disetel saat visual review.

### 8.5 Indeks kota
- Kota masuk indeks bila `rank` lolos ambang yang ditentukan config (sama dengan ambang yang tampil di peta). Kota yang tidak terlabel di peta **tidak boleh** muncul di indeks.
- Halaman utama = halaman `kind='state'` milik negara bagian kota itu yang footprint-nya memuat titik kota. Kalau ada 2 (area overlap MA), pilih halaman yang titiknya paling jauh dari tepi frame.
- Sel = `grid_cells` dari halaman tersebut yang memuat titik.
- Urut: nama (case-insensitive), lalu kode negara bagian. Format baris: `Hartford, CT .......... 4  C-3`.

## 9. Spesifikasi layout & gaya

### 9.1 Halaman
- Letter 8,5 × 11 in (612 × 792 pt), portrait atau landscape.
- Margin luar ± 0,4 in. Ruang untuk label grid di luar frame.
- Elemen halaman peta: judul (nama negara bagian + bagian), nomor halaman, map frame, label grid A–H (atas & bawah) dan 1–N (kiri & kanan), scale bar (mil + km), footer atribusi.
- Tanpa panah utara (peta north-up, sesuai konvensi atlas).
- Halaman di luar area negara bagian ditampilkan sebagai konteks abu-abu muda (negara bagian tetangga tetap terlihat).

### 9.2 Hierarki visual (urutan menonjol → samar)
1. Interstate: garis paling tebal, warna paling kuat, shield.
2. US route: tebal sedang, shield.
3. State route: tipis, shield kecil.
4. Secondary: paling tipis, tanpa label atau label nama saja di skala besar.
5. Kota: ukuran label menurut `rank` (3–4 tingkat), dengan titik.
6. POI: ikon kecil.
7. Air: biru muda tanpa garis tepi tebal. Batas county: garis putus-putus tipis.

Prinsip: maksimal **1 keluarga font** (Noto Sans: Regular/Bold/Condensed/Italic untuk air), palet terbatas, dan cukup ruang kosong.

### 9.3 Labeling
- Prioritas: interstate shield > US shield > kota besar > state shield > kota kecil > POI.
- Label kota tidak boleh menutupi shield interstate (jalan sebagai obstacle).
- Batas visibilitas berbasis skala untuk secondary road dan kota kecil.
- Shield: label dengan background SVG generik di sepanjang garis, dengan jarak pengulangan minimum. [asumsi: fitur background SVG pada label QGIS cukup untuk ini, diverifikasi di Fase 2]

### 9.4 Template
- Dua layout di satu project `.qgz`: `atlas_portrait` dan `atlas_landscape`. Keduanya memakai coverage layer `carto.atlas_pages` yang difilter `orientation` & `kind='state'`.
- Layout tambahan: `overview`, `legend`.
- Gaya layer diekspor ke `qgis/styles/*.qml` (XML, bisa di-diff di git) sebagai cadangan dan dokumentasi.
- Path relatif. Data hanya dari service `atlas`.

## 10. Output & QA

### 10.1 Output
- `output/atlas.pdf`: hasil utama (di-.gitignore).
- `output/preview/*.png`: 3–4 halaman, ~150 dpi, untuk README (masuk git).
- `output/qa_report.json`: ringkasan hasil QA + waktu build tiap tahap.
- `output/build_log.txt`.

### 10.2 Tes data (`tests/test_data.py`)
- Semua tabel `carto.*` ber-SRID 5070, tanpa geometri kosong/invalid (`ST_IsValid`).
- Jumlah fitur per negara bagian > 0 dan berada dalam rentang yang masuk akal (rentang ditetapkan dari run pertama, lalu dikunci).
- Kota besar yang pasti ada (daftar kecil per negara bagian di `tests/fixtures/must_have_places.yaml`) ada di `carto.places`.
- Setiap `atlas_pages.footprint` memuat ≥ 1 fitur jalan. `page_no` unik dan berurutan.
- Setiap baris `place_index` merujuk sel yang benar-benar memuat titik kotanya (tes geometris, bukan tes string).

### 10.3 Tes output (`tests/test_output.py`)
- Jumlah halaman PDF = sampul + ikhtisar + jumlah `atlas_pages` + halaman indeks + atribusi.
- Setiap halaman 612×792 atau 792×612 pt, dengan orientasi sesuai `atlas_pages`.
- Semua font ter-embed. Tidak ada font fallback yang tidak terduga.
- Halaman peta **tidak** ter-raster seluruhnya (cek: ada operator teks/vektor, bukan hanya satu gambar besar).
- Untuk sampel kota acak (seed tetap): teks nama kota ada di halaman yang disebut indeks (ekstraksi teks PDF).
- Teks atribusi OSM ada di setiap halaman peta.
- Ukuran file dicatat (tidak gagal, hanya peringatan bila > ambang).

Catatan istilah: **"300 dpi" hanya berlaku untuk elemen raster**. Peta vector tidak punya DPI. QA memeriksa ukuran halaman dan sifat vector, bukan DPI.

## 11. Fase & definisi selesai (ringkas; detail di dokumen prompt)

| Fase | Isi | Selesai bila |
|---|---|---|
| 0 | Fondasi: repo, Docker, pin versi, verifikasi URL/versi | `make up` jalan, versi QGIS native = Docker, `DATA_SOURCES.md` draf berisi URL hasil cek |
| 1 | Data RI end-to-end ke `carto.*` + `atlas_pages`, grid, indeks + tes data | `make data STATE=RI` sukses dari nol, tes data lulus, keputusan §8.2 & K6 tercatat |
| 2 | Template gaya (Mas di GUI, dibantu) + render RI headless | 1 halaman RI ter-render di Docker identik dengan di GUI (font sama) |
| 3 | Atlas lengkap: 2 orientasi, ikhtisar, indeks, atribusi, assemble + tambah CT & MA | `make atlas` menghasilkan PDF lengkap 3 negara bagian |
| 4 | QA output, perbaikan label ≥ 3 putaran, bukti Vermont, README | Semua kriteria §12 tercentang |

## 12. Kriteria selesai (acceptance)
- [ ] `make atlas` dari clone bersih menghasilkan `output/atlas.pdf` tanpa langkah manual (selain mengisi `.env`).
- [ ] Semua halaman Letter, orientasi sesuai `atlas_pages`, font ter-embed, peta vector.
- [ ] Gaya seragam di semua halaman negara bagian (satu template per orientasi, satu set gaya).
- [ ] Label tidak bertumpuk parah: minimal 3 putaran review visual, before/after didokumentasikan di `docs/LABEL_ITERATIONS.md`.
- [ ] Indeks cocok dengan halaman & sel, dites otomatis secara geometris dan lewat teks PDF.
- [ ] Vermont ditambahkan hanya dengan mengubah config, terbukti di 1 run (log + screenshot), lalu dikembalikan atau dibiarkan sesuai keputusan Mas.
- [ ] README: tujuan, arsitektur, cara menjalankan, 3–4 screenshot, **waktu build dari run nyata** (dengan spesifikasi PC), keterbatasan, sumber data & lisensi, label "Portfolio demo — not client work".
- [ ] Tidak ada secret di repo (gitleaks/detect-secrets). Tidak ada push otomatis.

## 13. Risiko & mitigasi
| Risiko | Mitigasi |
|---|---|
| Label bertumpuk | Prioritas label, obstacle, batas skala, ambang `rank`, iterasi terdokumentasi |
| SPBU/rest area terlalu padat | Filter jarak + thinning (§8.4), audit `keep/drop_reason` |
| Data town New England membingungkan | Uji Opsi A/B di RI (§8.2), dokumentasikan |
| GEOID CT berubah (planning regions) | Pakai vintage ACS & TIGER yang sama. Tes "must-have places" |
| Font beda native vs Docker | Font di repo + tes font ter-embed |
| Versi QGIS beda native vs Docker | Pin keduanya. `make versions` mencetak dan membandingkan |
| Halaman ter-raster tanpa sengaja (efek/blending) | Hindari efek layer. Opsi "export as vectors" di layout. Tes §10.3 |
| PDF besar | Simplifikasi geometri per skala (`geom_overview`), kompresi saat merge |
| Data jalan wisata tidak layak | Jadikan keterbatasan. Jangan diarang |
| Scope creep kartografi | Walking skeleton + maksimal 3 putaran label di v1 |

## 14. Keterbatasan yang sudah diketahui (draf untuk README)
- Demo 3 negara bagian kecil, bukan atlas lengkap. Bukan untuk navigasi.
- Gaya fungsional, bukan setara atlas komersial yang dipoles manual.
- PDF RGB, bukan PDF/X CMYK siap cetak percetakan.
- Concurrency rute (mis. I-95/US-1) hanya diberi satu label.
- Kelengkapan POI tergantung OSM.
- (Diisi dari temuan nyata selama pengerjaan.)

## 15. Klaim yang boleh & tidak boleh dipakai di proposal
**Boleh:** "automated pipeline", "one style template, one command", "consistent pages for any number of regions", "index generated from the same geometry as the pages", "public data (US Census TIGER, OpenStreetMap)", "build time X min on a desktop PC" (angka nyata).
**Jangan:** "print-ready for commercial printing", "production atlas", "professional cartographer", "years of GIS experience", "navigation-grade", atau angka apa pun yang tidak berasal dari run nyata.

## 16. Daftar cek verifikasi di awal (Fase 0/1)
- [ ] Versi QGIS: LTR & Latest saat ini, tag image `qgis/qgis` yang tersedia, paket QGIS untuk Ubuntu host.
- [ ] Vintage TIGER/Line & Cartographic Boundary terbaru dan pola URL-nya.
- [ ] Nama kolom TIGER Primary & Secondary Roads (`MTFCC`, `RTTYP`, `FULLNAME`).
- [ ] Endpoint Census API ACS 5-year terbaru untuk county subdivision & place (perlu API key atau tidak, berikut batasnya).
- [ ] Pola URL Geofabrik per negara bagian (mis. `north-america/us/rhode-island-latest.osm.pbf`).
- [ ] Status CT planning regions di vintage yang dipakai.
- [ ] Layer National Scenic Byways: umur data, lisensi, ada fitur di CT/RI/MA atau tidak.
- [ ] Teks atribusi OSM yang direkomendasikan OSMF.

## Appendix A — Corrections after the build (approved 2026-12-05)

The text above is the original plan. These decisions, approved by the owner on
2026-12-05, take precedence where they differ (details and evidence: docs/DECISIONS.md).

| Section | Correction | Decision |
|---|---|---|
| §7.3, §8.3, §10.2 | Working CRS is `atlas.crs` in config, EPSG:26986 (north-up in New England; EPSG:5070 rotates pages 13–16°) | D8 |
| §8.1 | Road class and route number come from TIGER FEATNAMES (via TLID), not only RTTYP | D3 |
| §8.2 | City points: Option A (Census county subdivisions, OSM position) | D1 |
| §8.3 step 1 | Buffer = 2.5 % per side (5 % in total) | D9 |
| §8.3 steps 4–5 | Recursive split; each half is shrunk to the state's land inside it | D5, D10 |
| §5 | Pages: RI 1 portrait, CT 1 landscape, MA 3 landscape (West, Northeast, Southeast) | D9, D10 |
| §8.5 | City index lists only labels QGIS really printed; only 100k+ cities are forced | D11 |
| §6 | Water from TIGER AREAWATER ≥ 0.25 km²; scenic byways included; land outside the US from Natural Earth (public domain) | D4, D2, docs/VERIFICATION.md §14 |
| K3/K4, §6 | QGIS 4.4.0, Census vintage 2024 | D7 |
| §14 | Also: unprinted small towns in dense areas; same-name city/town pairs (Vermont) shown as "Name (city)" / "Name (town)" | D11 |
