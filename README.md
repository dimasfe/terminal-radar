# terminal-radar

**Sonar Scrapper** — v2.1.0
Dibuat oleh **Dimas Febrian Elvianto** · © 2026 [fors.cube](https://www.instagram.com/fors.cube/)

Pilih satu titik di peta, tentukan radius, lalu tekan **MULAI PINDAI**. terminal-radar menyapu area itu seperti
sonar kapal selam dan mengumpulkan perusahaan yang ada di sana: nama, telepon, email (yang dicari pertama adalah
**email HRD**), alamat, link Google Maps, sektor, dan perkiraan jumlah karyawan. Perusahaan yang terlihat palsu atau
sudah tidak aktif dibuang, sisanya dikirim otomatis ke **Google Sheets**, satu tab per sektor.

Tujuan jangka panjangnya adalah daftar HRD yang rapi untuk modul kirim CV otomatis.

---

## Menjalankan

```bat
run.bat
```

Saat pertama dijalankan, `run.bat` membuat virtualenv, memasang dependensi, lalu membuka `http://127.0.0.1:8000`.
Setelah memperbarui file, tutup jendela server, jalankan `run.bat` lagi, lalu tekan **Ctrl+F5** di browser.

Kalau mau manual:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn backend.app:app --port 8000
```

Tes: jalankan setiap file di `tests\` dengan `.venv\Scripts\python`, misalnya `.venv\Scripts\python tests\test_enrich.py`.

Bahasa tampilan: English (bawaan), Bahasa Indonesia, atau Deutsch, dipilih di pojok kiri bawah. Nama tab dan kolom di Google Sheets
tidak ikut berubah.

Butuh Python 3.11 atau lebih baru. Variabel `TR_DATA_DIR` (opsional) memindahkan folder data ke lokasi lain.

## Alur singkat

1. **Lokasi**: cari nama tempat, klik peta, atau seret titik pusat. Radius 0,5–50 km.
2. **Sektor**: pilih chip di grup **COMPANY**. Hotel & F&B punya dropdown sub-kategori.
3. **Filter**: skor legitimasi minimum (default 45), skala, cakupan (internasional/nasional), wajib email/HRD.
4. **Pindai**: log sinyal menampilkan setiap tahap. Hasil langsung masuk tabel, peta, riwayat lokal, dan Google Sheets.
5. **Ekspor**: tombol **Ekspor ▾** → `.csv`, `.xls`, `.xlsx`, atau `.pdf`.

## Arti penanda di peta

Penjelasan lengkap ada di tombol **ⓘ Arti penanda** pada legenda peta.

| Penanda | Arti |
|---|---|
| Titik abu / biru / hijau / oranye | Skala Mikro / Kecil / Menengah / Besar |
| Cincin berdenyut | Hasil baru dari pindaian ini |
| Titik dengan tanda ✓ | Sudah tercatat di Google Sheets |
| Lingkaran kosong | Pernah ditemukan, belum ada di Sheets |
| Bayangan ungu | Area yang sudah pernah dipindai |
| Outline putih | Email HRD ditemukan |

## Sumber data

| Sumber | Status | Catatan |
|---|---|---|
| **OpenStreetMap** (Overpass API) | Aktif | Gratis, tanpa key. Banyak tempat di OSM tidak punya kontak, jadi sebagian akan ditolak. Kalau server sibuk, aplikasi pindah ke mirror lain. |
| **Google Places API (New)** | Disembunyikan | Kodenya masih ada (`sources/google_places.py`). Berbayar per panggilan. |

## Google Sheets

Panduan 10 langkah ada di **⚙ Pengaturan → Panduan setup Google Sheets**. Ringkasnya:

1. Google Cloud Console → aktifkan **Google Sheets API** dan **Google Drive API**.
2. Buat **Service Account** → Keys → *Add key* → JSON → simpan sebagai `credentials/service_account.json`.
   File ini rahasia: jangan dibagikan atau di-commit.
3. Share spreadsheet ke email service account sebagai **Editor**. *General access* biarkan **Restricted**.
4. Tempel URL spreadsheet di Pengaturan → **Tes koneksi**.

Aturan penulisan:

- Satu tab per sektor; tab dibuat otomatis, lengkap dengan header bold, font Book Antiqua, dan baris header yang di-freeze.
- Data lama **tidak ditulis ulang**. Duplikat dikenali dari `ID Sumber`, atau dari nama yang sama dalam jarak < 150 m.
- **Cabang** (nama, domain, LinkedIn, atau halaman karir yang sama) disisipkan sebagai baris baru tepat di bawah induknya.
- Kolom **Skala**, **Estimasi Karyawan**, dan **Status Lamaran** berupa dropdown.
- Sheets API gratis; kalau kena kuota per menit, aplikasi menunggu lalu mencoba lagi.

`ID Sumber`: `osm:n123` = node OSM 123 (`w` = way, `r` = relation). Kolom ini dipakai untuk mencegah duplikat, jadi jangan diubah.

## Penilaian

**Skor legitimasi 0–100.** Perusahaan langsung ditolak kalau ditandai tutup/nonaktif, tidak punya kontak sama sekali,
atau websitenya mati/domain parkir tanpa kontak lain. Sisanya dinilai dari telepon, website aktif, email valid (cek DNS MX),
ulasan, dan kelengkapan alamat.
Arti warna: hijau 70+ (meyakinkan), kuning 50–69 (cukup, sebaiknya dicek), merah < 50 (meragukan).

**Skala** (perkiraan, bukan data resmi): Mikro 1–10, Kecil 11–50, Menengah 51–250, Besar 250+.

**Cakupan** dihitung dari teks website (Inggris, Jerman, Indonesia), dengan acuan: apakah perusahaan menerima pekerja asing.

| Label | Bukti |
|---|---|
| Internasional | sponsor visa, relokasi, EU Blue Card, bahasa kerja Inggris |
| Internasional (indikasi) | kantor di banyak negara, situs multibahasa, PMA |
| Nasional | wajib WNI, wajib bahasa Jerman C1, "cannot sponsor visa" |
| Nasional (indikasi) | website dianalisis, tidak ada tanda menerima pekerja asing |
| Tidak diketahui | tidak ada website |

**Email** yang disimpan hanya HRD/rekrutmen, direksi/manajemen, dan kontak umum. Email sales, reservasi, marketing,
alamat sistem, dan email pribadi dibuang.

## Struktur

```
backend/
  app.py            FastAPI: endpoint API + menyajikan UI
  pipeline.py       alur pemindaian, streaming SSE ke browser
  sources/osm.py    OpenStreetMap / Overpass (mirror + retry)
  sources/google_places.py   Google Places (disembunyikan)
  enrich.py         crawler website, penyaring email, cek MX
  intl.py           klasifikasi internasional / nasional
  scoring.py        skor legitimasi & estimasi skala
  sectors.py        definisi sektor & klasifikasi
  sheets.py         penulisan ke Google Sheets
  export.py         ekspor CSV / XLS / XLSX / PDF
  db.py             SQLite: companies + scans
  version.py        versi, catatan perubahan
  config.py, utils.py
frontend/           index.html, style.css, app.js (Leaflet), i18n.js + i18n-html.js (EN/ID/DE), disclaimer.html
data/               companies.db, settings.json
credentials/        service_account.json (rahasia)
docs/               panduan & dokumentasi versi terbaru; versi lama di docs/history/
tools/docs/         pembuat dokumentasi (build.bat)
```

## Dokumentasi

Di folder `docs/`:

- `terminal-radar_Panduan-Penggunaan-v<versi>` — untuk pengguna, dilengkapi screenshot.
- `terminal-radar_Dokumentasi-Lengkap-v<versi>` — fitur, aturan data, catatan perubahan, referensi.
- `terminal-radar_Dokumentasi-Teknis-v<versi>` — catatan teknis pribadi: dibahas per script, dilengkapi flowchart dan ERD.

Folder `docs/` hanya berisi dokumen versi terbaru. Setiap kali ada versi baru, dokumen lama dipindahkan ke `docs/history/`.
Untuk membuat ulang semua dokumen, jalankan `tools/docs/build.bat` (lihat [tools/docs/README.md](tools/docs/README.md)).

## Catatan perubahan

| Versi | Isi |
|---|---|
| 2.1.0 | Tiga bahasa (EN bawaan, ID, DE), halaman Disclaimer, telepon lokal non-Indonesia tidak lagi +62 |
| 2.0.8 | Pop-up ringkasan selesai pindai tampil 9 detik |
| 2.0.7 | Sektor akhir hanya dari sektor yang dipilih (tidak ada lagi tab Manufaktur/Energi yang tak dicentang) |
| 2.0.6 | Analisis kontak ±4x lebih cepat (regex email tersamar diperbaiki, BeautifulSoup diganti regex tag `<a>`, 30 paralel), hitungan progres di HUD |
| 2.0.5 | Radius besar/semua sektor tidak lagi 0 hasil: query bbox, radius diperluas bertahap, galat Overpass ditampilkan jelas |
| 2.0.4 | Riwayat tanpa batas 2.000, radius besar tidak membekukan server, hosting bersama bukan grup cabang, endpoint push manual dihapus |
| 2.0.3 | Hasil tersimpan walau pindai dihentikan, link crawl hanya http/https, ekspor aman dari rumus Excel, server hanya untuk localhost |
| 2.0.2 | bestellen@ bukan email HRD, menu Ekspor terbuka ke atas bila panel pendek, tes penyaring email |
| 2.0.1 | Hak cipta fors.cube (link Instagram), tagline Sonar Scrapper, menu Ekspor terbuka ke bawah, email HRD Jerman (karriere/bewerbung/stellen) |
| 2.0.0 | Rebrand jadi terminal-radar, panel Arti Penanda, ekspor 4 format, hapus tombol Sheets manual, hapus riwayat, nomor versi |
| 1.5.0 | Bayangan area yang sudah dipindai, penanda status Sheets di peta |
| 1.4.0 | Dropdown Sheets, Book Antiqua, header di-freeze, panduan setup, Google Maps disembunyikan |
| 1.3.0 | Grup sektor COMPANY, penyaring email, satu tab per sektor, cabang di bawah induk |
| 1.2.0 | Klasifikasi internasional / nasional |
| 1.1.0 | Peta OSM tanpa key, timer, filter skor |
| 1.0.0 | Rilis pertama |

## Etika

Gunakan data ini hanya untuk melamar kerja secara wajar. Nanti saat modul kirim CV dibuat, kirim email yang personal
dengan jeda yang wajar. Email massal yang isinya sama persis mudah masuk spam dan bisa melanggar UU PDP. Crawler hanya membuka
beberapa halaman publik di setiap website, tapi belum membaca robots.txt.

Rincian dasar hukumnya (GDPR/DSGVO, BDSG, UWG, UU PDP, UU ITE, ePrivacy, ODbL) ada di halaman **Disclaimer**
(`frontend/disclaimer.html`, link di pojok kiri bawah aplikasi).

---

terminal-radar v2.1.0 · Dimas Febrian Elvianto · © 2026 [fors.cube](https://www.instagram.com/fors.cube/)
