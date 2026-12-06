# tools/docs — pembuat dokumentasi terminal-radar

Script ini menghasilkan tiga dokumen di `docs/` dalam format .docx dan .pdf:

| Script | Dokumen |
|---|---|
| `panduan.js` | `terminal-radar_Panduan-Penggunaan-v<versi>` |
| `lengkap.js` | `terminal-radar_Dokumentasi-Lengkap-v<versi>` |
| `teknis.js` | `terminal-radar_Dokumentasi-Teknis-v<versi>` (internal) |

Nomor versi, tanggal, penulis, hak cipta, dan catatan perubahan dibaca langsung dari `backend/version.py`.

## Alur setiap ada perubahan aplikasi

1. Naikkan `VERSION` di `backend/version.py` dan tambahkan entri baru di urutan paling atas `CHANGELOG`.
2. Perbarui isi `panduan.js`, `lengkap.js`, dan `teknis.js` sesuai perubahan.
3. Jalankan `build.bat` (tambahkan `--shots` kalau tampilan berubah, `--diagrams` kalau alur atau skema berubah).

`build.bat` otomatis:
- memindahkan dokumen versi lama dari `docs/` ke `docs/history/`,
- membuat dokumen baru dengan akhiran `-v<versi>`,
- memperbarui daftar isi lewat Word, lalu mengekspornya ke PDF.

```bat
build.bat                      :: dokumen saja
build.bat --shots              :: + ambil ulang 15 screenshot (server demo dinyalakan sendiri)
build.bat --diagrams           :: + render ulang diagram Mermaid
build.bat --shots --diagrams   :: semuanya
```

## Kebutuhan

- Windows dengan **Microsoft Word** (untuk daftar isi dan PDF) dan **Microsoft Edge** (untuk screenshot dan diagram).
- **Node.js** untuk paket `docx`.
- Python 3.11+. `.venv` dan `node_modules` milik folder ini dibuat otomatis saat `build.bat` pertama kali dijalankan.
- `.venv` aplikasi utama (dari `run.bat`) harus sudah ada, karena dipakai untuk membaca versi dan menyalakan server demo.
- Internet, kalau memakai `--shots` (data peta) atau `--diagrams` (Mermaid dari CDN).

## Isi folder

| Path | Isi |
|---|---|
| `lib.js` | Gaya bersama: Book Antiqua, H1 20 pt, H2 16 pt, teks 10 pt, sampul, tabel, catatan, gambar, referensi |
| `shots/` | 15 screenshot yang dipakai panduan |
| `diagrams/diagrams.html` | Sumber Mermaid: arsitektur, flowchart (2 tahap), ERD, alur Sheets |
| `shots.py`, `render_diagrams.py` | Pengambil screenshot dan perender diagram (Playwright + Edge) |
| `topdf.py` | Word COM: update daftar isi, simpan, ekspor PDF |
| `build.py`, `build.bat` | Orkestrator |

Server demo memakai `TR_DATA_DIR=tools/docs/.demo-data` dengan Sheets kosong, jadi riwayat dan spreadsheet asli tidak tersentuh. Folder demo itu dihapus lagi setelah screenshot selesai.
