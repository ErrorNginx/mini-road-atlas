# PROMPT CLAUDE CODE — Mini Road Atlas · Fase 0–4

> **Cara pakai**
> 1. Buat folder `~/projects/mini-road-atlas`, jalankan `claude` di folder itu.
> 2. Tempel **BAGIAN UMUM** + **satu fase** per sesi (mulai Fase 0). Setelah Fase 0, aturan umum sudah tersimpan di `CLAUDE.md`, jadi sesi berikutnya cukup menempel blok fasenya.
> 3. Taruh juga `PRD-mini-road-atlas.md` di `docs/PRD.md` (Fase 0 akan memintanya). Prompt ini merujuk nomor bagian PRD (§).
> 4. Jangan lanjut ke fase berikutnya sebelum "Selesai bila" terpenuhi.

---

## BAGIAN UMUM (tempel di setiap sesi sebelum blok fase)

Kamu membantu saya (Agus, Data Engineer, **baru pertama kali** di GIS) membangun portofolio **"Mini Road Atlas"**: pipeline otomatis dari data publik (US Census TIGER + OpenStreetMap) menjadi atlas jalan PDF Letter, dengan satu template gaya dan satu perintah `make atlas`. Spesifikasi lengkap ada di `docs/PRD.md`. **PRD adalah acuan. Kalau kamu ingin menyimpang, tanya saya dulu.**

### Konteks
- PC: Ubuntu 26.04, Docker 29.10.1, Compose 5.8.1, i3-10100 4C/8T, RAM 16 GB (dari catatan project sebelumnya; cetak ulang versi aktual di Fase 0).
- Python host **tidak dipakai** untuk project. Semua jalan di container. Pengecualian: **QGIS desktop native** untuk mendesain template (GUI).
- Wilayah: RI → CT → MA. Vermont hanya untuk bukti "tambah via config" di Fase 4.
- Container: `postgis`, `etl` (Python + GDAL + osmium), `qgis` (image `qgis/qgis`, headless).
- CRS kerja: EPSG:5070. Satu sumber kebenaran halaman: `carto.atlas_pages` (PRD §8).

### Aturan kerja
1. **Cek dokumentasi resmi sebelum menulis konfigurasi** atau memakai URL/kolom data. Di laporan, tandai **[dicek: sumber]** vs **[asumsi]**. Hal yang berlabel [asumsi] di PRD wajib diverifikasi saat pertama kali dipakai. Kalau ternyata salah, beri tahu saya dan usulkan koreksi PRD.
2. **Jangan mengarang data, angka, atau fitur.** Angka di README/docs harus berasal dari run nyata (sertakan tanggal). Kalau data tidak tersedia, tulis sebagai keterbatasan.
3. **Pin semua versi** (image Docker dengan tag spesifik, pip dengan `==`).
4. **Rahasia:** `.env`, `.pgpass`, `secrets/*` masuk `.gitignore` sejak commit pertama. Sediakan `.env.example`. Pasang pre-commit `gitleaks` atau `detect-secrets`.
5. **Jangan `git push`.** Commit lokal boleh, pesan commit dalam bahasa Inggris. Di akhir sesi, beri perintah `git`/`gh` untuk saya jalankan sendiri.
6. Unduhan data mentah ke `data/raw/` (di-.gitignore) dengan `manifest.json` (URL, ukuran, sha256, waktu unduh). Unduhan bersifat **idempotent**: lewati file yang sha256-nya sama.
7. Setiap SQL disimpan sebagai file di `etl/sql/` dengan nomor urut, tidak ada query ad-hoc yang hilang. Transformasi bersifat idempotent (`DROP ... IF EXISTS` di schema `carto` boleh, karena schema ini **turunan** dan bisa dibangun ulang). Schema `raw` hanya diganti lewat tahap load.
8. **Minta izin dulu** sebelum: menghapus volume Docker, `docker system prune`, menghapus `data/raw/`, atau mengubah file `qgis/atlas_template.qgz` yang sudah saya edit di GUI.
9. Saya baru belajar GIS. Saat memperkenalkan konsep baru (CRS, SRID, MTFCC, labeling engine, atlas coverage, dll.), beri **penjelasan 1–3 kalimat dengan analogi** di laporan. Jangan di kode.
10. Setelah tiap fase: **berhenti**, ringkas, beri perintah verifikasi yang bisa saya jalankan, lalu tunggu saya bilang "lanjut".
11. Laporan dalam Bahasa Indonesia. Kode, komentar, nama file, README, dan docs dalam Bahasa Inggris.

---

## FASE 0 — Fondasi & verifikasi

### Tugas
1. **Repo**
   - `git init`, `.gitignore` (Python, `data/`, `output/` kecuali `output/preview/`, `.env`, `.pgpass`, `secrets/*`, `*.qgz~`, `.venv`).
   - `LICENSE` (MIT untuk kode). Tambahkan catatan di README bahwa data punya lisensi sendiri (ODbL/domain publik).
   - `README.md` kerangka + label **"Portfolio demo — not client work"** di baris paling atas.
   - `CLAUDE.md` berisi BAGIAN UMUM di atas (diringkas, tapi semua aturan tetap ada).
   - Salin PRD yang saya berikan ke `docs/PRD.md`. Kalau saya belum menaruhnya, minta dulu.
   - Folder kosong (`.gitkeep`): `config/ etl/sql/ etl/py/ qgis/styles/ qgis/symbols/ qgis/fonts/ render/ tests/fixtures/ docs/ output/preview/ docker/`.
2. **Verifikasi versi & sumber** (catat semua di `docs/VERIFICATION.md` dengan tanggal + link sumber):
   - QGIS: versi LTR & Latest saat ini, tag image `qgis/qgis` yang tersedia untuk keduanya, dan cara install QGIS di Ubuntu 26.04 untuk versi yang sama (repo resmi qgis.org). **Rekomendasikan 4.2.x atau 3.44.x LTR beserta alasannya (PRD K4), lalu tunggu persetujuan saya sebelum mem-pin.**
   - Image `postgis/postgis`: tag stabil terbaru (PostgreSQL + PostGIS).
   - Semua butir PRD §16 yang bisa dicek tanpa mengunduh data besar (pola URL, nama kolom dari dokumentasi teknis TIGER, endpoint Census API, pola URL Geofabrik, layer byways).
3. **Docker** (`docker/` + `docker-compose.yml` di root):
   - `postgis`: port host **5433**, volume bernama, healthcheck, kredensial dari `.env`.
   - `etl`: Dockerfile dengan Python 3.12 + GDAL (`ogr2ogr`), `osmium-tool`, pip terpin: `geopandas`, `pyogrio`, `shapely`, `psycopg[binary]`, `sqlalchemy`, `pyyaml`, `requests`, `pypdf`, `reportlab`, `pymupdf` (untuk QA teks PDF), `pytest`. Pilih basis image yang membuat versi GDAL Python dan CLI cocok, lalu jelaskan pilihannya.
   - `qgis`: basis `qgis/qgis:<tag terpin>`, copy `qgis/fonts/` ke direktori font sistem + `fc-cache`, set `QT_QPA_PLATFORM=offscreen`.
   - Mount `config/`, `etl/`, `qgis/`, `render/`, `tests/`, `data/`, `output/`.
   - Network khusus project.
4. **Koneksi DB untuk QGIS** (PRD §7.2): `qgis/pg_service.conf.example` dengan service `atlas` (versi native: `localhost:5433`, versi Docker: `postgis:5432`) + instruksi `.pgpass`. Di container, service file di-mount lewat env `PGSERVICEFILE`.
5. **Font**: unduh keluarga **Noto Sans** (Regular, Bold, Italic, Condensed bila tersedia) dari sumber resmi ke `qgis/fonts/`, beserta file lisensi OFL-nya. Beri saya perintah untuk meng-install font yang sama di host (`~/.local/share/fonts` + `fc-cache`).
6. **Makefile** dengan target (yang belum ada isinya cukup `echo TODO` dulu):
   `build up down ps logs psql versions download load transform data render assemble qa atlas clean clean-all test`
   - `versions`: cetak versi QGIS di container **dan** di host (`qgis --version` bila ada), PostGIS, GDAL. Gagal kalau QGIS host ≠ container (major.minor.patch).
   - `atlas` = `data render assemble qa`, dengan waktu tiap tahap dicatat ke `output/build_log.txt`.
   - `clean-all` minta konfirmasi.
7. **config/regions.yaml** awal:
   ```yaml
   atlas:
     title: "Mini Road Atlas — Southern New England"
     crs: "EPSG:5070"
     tiger_year: null          # diisi setelah verifikasi vintage
     acs_year: null
   pages:
     frame_in: {portrait: [7.75, 9.25], landscape: [10.25, 6.75]}   # asumsi, disetel di Fase 2
     nice_scales: [250000, 300000, 400000, 500000, 600000, 750000]
     max_scale_denom: 750000
     landscape_ratio: 1.15
     bbox_buffer: 0.05
     split_overlap: 0.05
     grid_cols: 8
   filters:
     poi_max_dist_m: 1500
     fuel_max_dist_m: 800
     fuel_min_spacing_m: 8000
   regions:
     - {code: RI, fips: "44", name: Rhode Island, geofabrik: rhode-island, enabled: true}
     - {code: CT, fips: "09", name: Connecticut,  geofabrik: connecticut,  enabled: false}
     - {code: MA, fips: "25", name: Massachusetts, geofabrik: massachusetts, enabled: false}
     # - {code: VT, fips: "50", name: Vermont, geofabrik: vermont, enabled: false}
   ```
   Opsi override per wilayah (dokumentasikan di komentar): `orientation: portrait|landscape`, `pages: N`.
   Buat juga `etl/py/config.py` yang memvalidasi file ini (gagal dengan pesan jelas bila ada field yang salah).
8. **Instruksi untuk saya** (bukan kamu jalankan): perintah install QGIS native versi yang dipin, install font di host, dan membuat `~/.pg_service.conf` + `~/.pgpass`.

### Selesai bila
- `make build && make up` sukses, `make psql` bisa masuk ke PostGIS, `SELECT postgis_full_version();` jalan.
- `make versions` menunjukkan QGIS host = container (setelah saya install native).
- `docs/VERIFICATION.md` berisi hasil cek PRD §16 (yang bisa dicek) dengan link sumber.
- Commit pertama tanpa file rahasia. Pre-commit secret scan aktif.

---

## FASE 1 — Data RI end-to-end → `carto.*`

Hanya region dengan `enabled: true` (RI) yang diproses.

### Tugas
1. **01_download** (`etl/py/download.py`): untuk tiap region aktif:
   - Cartographic Boundary state & county 500k (nasional, unduh sekali), lalu di-clip saat load.
   - TIGER/Line Primary & Secondary Roads (per state).
   - TIGER/Line COUSUB & PLACE (per state).
   - TIGER/Line AREAWATER (per county; daftar county dari file county).
   - Geofabrik `.osm.pbf` per state.
   - ACS 5-year populasi (`B01003_001E`) untuk county subdivision & place via Census API, disimpan sebagai CSV. Kalau perlu API key, ambil dari `.env` (`CENSUS_API_KEY`), jangan di-hardcode.
   - Layer byways: unduh fitur yang beririsan dengan region aktif bila endpoint dan lisensinya jelas. Kalau tidak jelas, **lewati** dan catat.
   - Tulis `manifest.json`. Idempotent.
2. **02_load** (`etl/load.sh` di container `etl`):
   - `ogr2ogr` ke schema `raw` (reproject ke 5070 saat load, `-nlt PROMOTE_TO_MULTI`, nama tabel konsisten `raw.tiger_roads_<state>` atau satu tabel dengan kolom `state`; pilih salah satu dan jelaskan).
   - OSM: `osmium tags-filter` untuk `highway=rest_area,services`, `amenity=fuel`, `place=city,town,village`, `natural=water` (+ `water=*`), lalu `ogr2ogr` dari PBF hasil filter ke `raw.osm_*`.
   - Populasi CSV → `raw.acs_population`.
3. **Investigasi dulu, baru transform.** Buat `docs/DATA_PROFILE_RI.md` berisi angka nyata:
   - Distribusi `MTFCC` × `RTTYP`, 15 contoh `FULLNAME` per `RTTYP`, dan persentase yang gagal di-parse oleh regex `ref`.
   - Jumlah fitur COUSUB, PLACE, dan OSM place per tipe. Contoh nama yang bentrok/dobel.
   - Jumlah rest area, services, dan fuel.
   - Byways: ada/tidak di RI, sumbernya, tanggal datanya.
   - **Uji Opsi A vs Opsi B kota (PRD §8.2)** dengan kriteria di PRD. Tampilkan tabel perbandingan, **rekomendasikan satu, lalu tunggu persetujuan saya** sebelum menulis `carto.places`.
4. **03_transform** (`etl/sql/10_*.sql` ... + `etl/py/` bila perlu Python), sesuai PRD §8.1–§8.5:
   - `carto.boundaries` (state, county), `carto.roads` (+ `geom_overview` disederhanakan), `carto.places` (+ `rank`), `carto.poi` (dengan `keep`/`drop_reason`), `carto.water` (ambang luas minimum, parameter di config), `carto.byways` (bila ada).
   - `carto.atlas_pages` sesuai algoritma §8.3. Tulis di Python (`etl/py/pages.py`) dengan fungsi murni yang bisa dites unit (input bbox + config → daftar halaman), lalu simpan ke PostGIS. Overview = `page_no` 2, sampul = 1. Halaman negara bagian mulai dari 3.
   - `carto.grid_cells` dan `carto.place_index` sesuai §8.5, dihitung di SQL dari `atlas_pages`.
   - Index spasial (GiST) di semua kolom geometri. `ANALYZE` di akhir.
5. **Tes** (`tests/test_data.py`, `tests/test_pages.py`):
   - Semua tes data di PRD §10.2.
   - Unit test `pages.py`: bbox kecil → 1 halaman, bbox sangat lebar → landscape, bbox terlalu besar → terbelah 2 dengan overlap, override `pages`/`orientation` dipatuhi.
   - `tests/fixtures/must_have_places.yaml` untuk RI (Providence, Warwick, Cranston, Pawtucket, Newport). Daftar ini dari saya, jadi verifikasi bahwa namanya cocok dengan data.
6. `make data` = download + load + transform. Ukur waktunya.
7. Mulai `DATA_SOURCES.md` di root: tiap sumber berisi nama, URL, vintage, lisensi, teks atribusi, dan tanggal unduh.

### Selesai bila
- `make clean && make data` (tanpa menghapus `data/raw` kecuali saya izinkan) sukses dari nol untuk RI.
- `make test` lulus.
- Keputusan Opsi A/B kota dan keputusan byways tercatat di `docs/DECISIONS.md` beserta angka pendukung.
- Laporan berisi: jumlah fitur per tabel `carto.*`, isi `atlas_pages` RI (orientasi, skala, ukuran footprint dalam km), dan waktu `make data` nyata.

---

## FASE 2 — Template gaya + render RI headless

Pembagian kerja: **kamu** menyiapkan bahan, kerangka template, dan render headless. **Saya** menyempurnakan gaya di QGIS GUI. Jangan menimpa `qgis/atlas_template.qgz` setelah saya mengeditnya (aturan 8).

### Tugas
1. **Shield SVG generik** di `qgis/symbols/` (PRD K11): `shield_interstate.svg`, `shield_us.svg`, `shield_state.svg`.
   - Bentuk sederhana dan jelas berbeda satu sama lain (mis. persegi panjang sudut tumpul gelap, persegi panjang putih bergaris tepi, elips), **tidak** meniru shield resmi.
   - Siap dipakai sebagai background label QGIS (fill/stroke bisa diparameterkan bila didukung). Cek dokumentasi QGIS soal parameter SVG.
   - Ikon POI sederhana: `poi_rest_area.svg`, `poi_fuel.svg`.
2. **`qgis/bootstrap_template.py`** (PyQGIS, dijalankan **sekali** di container untuk membuat kerangka awal):
   - Project CRS 5070. Layer dari service `atlas` dengan urutan tumpukan yang benar (air → batas → jalan per kelas → POI → kota → grid).
   - Gaya awal sesuai hierarki PRD §9.2 (warna/ketebalan sederhana, font Noto Sans), labeling sesuai §9.3: prioritas, obstacle, batas skala, shield sebagai background label.
   - Layout `atlas_portrait` & `atlas_landscape`: Letter, map frame sesuai `pages.frame_in`, atlas coverage `carto.atlas_pages` dengan filter orientasi + `kind='state'`, map frame mengikuti `footprint` dengan skala tetap dari `scale_denom` (data-defined), judul, nomor halaman (`page_no` dari atribut, **bukan** penomoran atlas internal), label grid dari `carto.grid_cells` (di luar frame), scale bar mil + km, footer atribusi.
   - Layout `overview` & `legend`.
   - Pastikan opsi export "always export as vectors" (atau padanannya di versi terpin) aktif.
   - Ekspor semua gaya layer ke `qgis/styles/*.qml`.
   - Output: `qgis/atlas_template.qgz` (path relatif).
   - Jelaskan bagian mana yang **tidak bisa/tidak layak** di-script dan lebih mudah dikerjakan di GUI.
3. **Sinkronkan ukuran frame**: baca ukuran map frame aktual dari template dan bandingkan dengan `pages.frame_in` di config. Kalau beda, beri tahu saya. Satu-satunya sumber ukuran frame harus jelas (usulkan: config, dan template mengikuti).
4. **`render/render_atlas.py`** (PyQGIS headless): buka template, render semua halaman atlas per orientasi ke `output/pages/p_<page_no:03d>.pdf`, plus overview & legend. Log waktu per halaman. `make render`.
5. **`qgis/check_template.py`**: validasi template: layout yang dibutuhkan ada, atlas aktif dengan coverage yang benar, semua layer memakai service `atlas` (tidak ada host/password tertanam), semua font yang dipakai tersedia di container, dan semua path relatif. Dipanggil otomatis sebelum `make render`.
6. **`docs/STYLE_WORKFLOW.md`** untuk saya (pemula), langkah demi langkah:
   - membuka template di QGIS native dengan service `atlas`,
   - di mana mengatur gaya layer, labeling, dan layout atlas (nama menu sesuai versi terpin),
   - cara preview atlas per halaman di GUI,
   - cara menyimpan & mengekspor ulang `.qml`,
   - prinsip dasar hierarki visual (PRD §9.2) dalam 5–8 poin dengan analogi.
7. Render RI, lalu buat `output/preview/ri_v1.png` (150 dpi, via pymupdf).

### Selesai bila
- `make render` di container menghasilkan halaman RI tanpa error, dan `check_template.py` lulus.
- Halaman RI hasil Docker **sama** dengan export dari GUI saya (font, posisi label): bandingkan kedua PNG dan laporkan perbedaannya.
- Saya sudah melakukan **putaran gaya pertama** di GUI, dan commit template hasil edit saya (setelah saya bilang oke).

---

## FASE 3 — Atlas lengkap, indeks, assemble, + CT & MA

### Tugas
1. **`render/assemble_pdf.py`**:
   - Sampul (reportlab atau layout QGIS; pilih yang lebih konsisten dengan gaya dan jelaskan): judul, wilayah, tanggal build, label "Portfolio demo — not client work".
   - Halaman indeks (reportlab): dari `carto.place_index` (`is_primary`), format `Name, ST ..... page  cell`, 2–3 kolom, font Noto Sans yang sama (di-embed), header "City Index", dan bisa lebih dari satu halaman.
   - Halaman atribusi/legenda: dari layout `legend` + teks lisensi dari `DATA_SOURCES.md`.
   - Gabungkan semua halaman sesuai `page_no` (pypdf), bookmark/outline per negara bagian, metadata PDF (judul, penulis, subjek "Portfolio demo").
   - Nomor halaman di indeks harus mengikuti penomoran final. Kalau halaman indeks lebih dari satu, pastikan `page_no` halaman sesudahnya tetap benar (indeks & atribusi ditaruh **setelah** semua halaman peta supaya nomor halaman peta tidak bergeser).
2. `make atlas` end-to-end untuk RI. Ukur waktunya.
3. **Aktifkan CT**, lalu `make atlas`. Periksa: orientasi & skala yang dipilih algoritma, label di area padat (Hartford, New Haven), dan GEOID/populasi CT (PRD §8.2, isu planning regions). Tambahkan must-have places CT (Hartford, New Haven, Bridgeport, Stamford, Waterbury).
4. **Aktifkan MA**, lalu `make atlas`. Periksa: apakah algoritma membagi jadi 2 halaman, overlap antarhalaman, Cape Cod & pulau (Nantucket, Martha's Vineyard) masuk footprint, dan halaman utama kota di area overlap. Must-have MA: Boston, Worcester, Springfield, Cambridge, Lowell.
5. Tambahkan tes output dasar (jumlah halaman, ukuran/orientasi) supaya regresi cepat terlihat. Tes lengkap di Fase 4.
6. Preview PNG: ikhtisar, 1 halaman CT, 1 halaman MA, 1 halaman indeks.

### Selesai bila
- `make atlas` menghasilkan `output/atlas.pdf` lengkap untuk RI + CT + MA tanpa langkah manual.
- Nomor halaman & sel di indeks cocok dengan peta untuk sampel 10 kota (dicek otomatis, lihat Fase 4 butir 1, boleh dimulai di sini).
- Laporan: jumlah halaman, ukuran file PDF, waktu build per tahap (nyata), dan daftar masalah visual yang terlihat untuk dibahas di Fase 4.

---

## FASE 4 — QA, perbaikan label, bukti Vermont, README

### Tugas
1. **`tests/test_output.py`**: semua butir PRD §10.3, termasuk sampel kota acak (seed tetap) yang namanya harus ditemukan di teks halaman yang disebut indeks, deteksi halaman ter-raster, font ter-embed, dan atribusi OSM di setiap halaman peta. `make qa` menulis `output/qa_report.json`.
2. **Perbaikan label minimal 3 putaran**. Tiap putaran:
   - kamu render PNG area terpadat (Boston, Providence, Hartford) dan daftar masalah yang terlihat,
   - usulkan perubahan (parameter config atau setting labeling yang saya ubah di GUI),
   - simpan before/after di `docs/label_iterations/` dan catat di `docs/LABEL_ITERATIONS.md` (masalah → perubahan → hasil).
   Jangan menyatakan sebuah masalah "sudah beres" tanpa gambar after.
3. **Bukti Vermont**: ubah **hanya** `config/regions.yaml` (tambah/aktifkan VT). Jalankan `make atlas`, simpan log + preview halaman VT di `docs/proof_add_region/`. Laporkan apakah ada perubahan selain config yang **terpaksa** dibutuhkan. Kalau ada, itu bug yang harus diperbaiki dulu, lalu ulangi bukti. Setelah itu tanyakan saya apakah VT dibiarkan aktif atau dinonaktifkan.
4. **Ukur waktu build nyata**: `make clean` (tanpa `data/raw`) lalu `make atlas`, dua skenario:
   - (a) data mentah sudah ada,
   - (b) cold start termasuk unduhan (hanya bila saya izinkan menghapus `data/raw`).
   Catat spesifikasi PC + tanggal.
5. **README.md** final (bahasa Inggris), berisi:
   - Label **"Portfolio demo — not client work"** di atas.
   - Apa ini & kenapa (1 paragraf: jawaban atas pertanyaan "bisakah gaya peta seragam untuk banyak wilayah secara otomatis?").
   - Diagram arsitektur (mermaid) + penjelasan `atlas_pages` sebagai single source of truth.
   - Quick start (`.env`, `make build`, `make atlas`).
   - Cara menambah wilayah (contoh diff 1 baris config VT).
   - 3–4 screenshot dari `output/preview/`.
   - Waktu build nyata (tabel, dengan spesifikasi PC & tanggal).
   - QA: apa yang dites dan hasil terakhir.
   - Keterbatasan (PRD §14 + temuan nyata).
   - Data sources & licenses + atribusi OSM.
   - Klaim mengikuti PRD §15. Hindari kata "print-ready", "production", dan "professional cartography".
6. Final check: `make clean && make atlas && make test` lulus, secret scan bersih, `git status` bersih.

### Selesai bila
Semua kriteria PRD §12 tercentang, dengan bukti (path file/log) untuk setiap butir di laporan akhir.

---

## Laporan akhir tiap sesi (Bahasa Indonesia)
1. File yang dibuat/diubah.
2. Versi yang dipin + sumber dokumentasi ([dicek] vs [asumsi]).
3. Hasil verifikasi & tes (angka nyata).
4. Konsep GIS baru yang muncul di sesi ini (1–3 kalimat + analogi tiap konsep).
5. Keputusan yang butuh persetujuan saya, risiko, dan hal yang belum selesai.
6. Usulan koreksi PRD bila ada asumsi yang terbukti salah.
7. Perintah `git` untuk saya jalankan.
