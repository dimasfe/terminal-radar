"""Identitas aplikasi, versi, dan catatan perubahan (ditampilkan di web & dokumentasi)."""

APP_NAME = "terminal-radar"
TAGLINE = "Sonar Scrapper"
VERSION = "2.1.0"
RELEASED = "2026-12-05"
AUTHOR = "Dimas Febrian Elvianto"
COPYRIGHT = "© 2026 fors.cube"
COPYRIGHT_URL = "https://www.instagram.com/fors.cube/"

CHANGELOG = [
    {"version": "2.1.0", "date": "2026-12-05", "title": "Tiga bahasa & disclaimer", "items": [
        "Bahasa aplikasi: English (bawaan), Bahasa Indonesia, dan Deutsch. Pilihan ada di pojok kiri bawah.",
        "Log Sinyal, alasan ditolak, rincian skor, dan riwayat lama ikut diterjemahkan saat tampil.",
        "Google Sheets dan file ekspor tetap memakai nama tab dan kolom yang sama, jadi data lama tetap tersambung.",
        "Halaman Disclaimer baru (EN/ID/DE) dengan dasar hukum GDPR/DSGVO, UU PDP, UU ITE, UWG, ePrivacy, dan lisensi ODbL; terbuka di tab baru.",
        "Perbaikan data: nomor telepon lokal di luar Indonesia tidak lagi diberi kode +62.",
        "Hasil pencarian lokasi mengikuti bahasa yang dipilih.",
    ]},
    {"version": "2.0.8", "date": "2026-12-05", "title": "Pop-up selesai lebih lama", "items": [
        "Pop-up ringkasan setelah pindai selesai tampil 9 detik (sebelumnya 3,5 detik), jadi sempat dibaca.",
    ]},
    {"version": "2.0.7", "date": "2026-12-05", "title": "Sektor sesuai pilihan", "items": [
        "Hasil tidak lagi masuk sektor yang tidak dipilih (mis. tab Manufaktur atau Energi muncul saat hanya memilih Hotel & IT).",
        "Penentuan sektor akhir sekarang hanya memilih di antara sektor yang dicentang.",
    ]},
    {"version": "2.0.6", "date": "2026-12-05", "title": "Analisis kontak 4x lebih cepat", "items": [
        "Tahap \"Menganalisis kontak\" untuk 300 kontak turun dari ±3 menit ke ±40 detik.",
        "Penyebabnya CPU, bukan jaringan: satu regex email tersamar dan parser HTML menahan semua proses lain.",
        "Website yang dulu kehabisan waktu karena antre sekarang terbaca, jadi hasil valid malah bertambah.",
        "HUD menampilkan hitungan langsung, mis. MENGANALISIS 120/300.",
    ]},
    {"version": "2.0.5", "date": "2026-12-05", "title": "Radius besar tidak lagi 0 hasil", "items": [
        "Perbaikan fatal: timeout server Overpass dulu dibaca sebagai \"0 hasil\". Sekarang tampil sebagai galat yang jelas.",
        "Query memakai kotak (bbox) yang jauh lebih ringan; 25 km semua sektor kini berhasil.",
        "Pencarian mulai dari 3 km dan diperluas bertahap sampai kontak cukup, jadi daerah padat lebih cepat.",
        "Kalau perluasan gagal, hasil radius sebelumnya tetap dipakai.",
    ]},
    {"version": "2.0.4", "date": "2026-12-05", "title": "Riwayat utuh & lebih ringan", "items": [
        "Riwayat menampilkan semua perusahaan (sebelumnya terpotong di 2.000).",
        "Radius besar tidak lagi membekukan server: kontak dipotong ke yang terdekat sebelum digabung.",
        "Situs di hosting bersama (wixsite, wordpress.com, webnode) tidak lagi dianggap satu grup cabang di Sheets.",
        "Endpoint kirim manual ke Google Sheets yang tidak terpakai dihapus.",
    ]},
    {"version": "2.0.3", "date": "2026-12-05", "title": "Keamanan & simpan aman", "items": [
        "Hasil yang sudah lolos langsung tersimpan, jadi tidak hilang saat pindai dihentikan.",
        "Link dari website yang di-crawl hanya boleh http/https (mencegah javascript: berbahaya).",
        "Ekspor CSV/XLSX: teks yang diawali = + - @ tidak lagi dibaca Excel sebagai rumus.",
        "Server hanya menerima akses lewat 127.0.0.1 / localhost (mencegah DNS rebinding).",
    ]},
    {"version": "2.0.2", "date": "2026-12-05", "title": "Perbaikan email & menu", "items": [
        "Email pesanan seperti bestellen@ tidak lagi dianggap email HRD.",
        "Menu Ekspor terbuka ke atas bila panel hasil terlalu pendek.",
        "Tes otomatis untuk penyaring email HRD (tests/test_enrich.py).",
    ]},
    {"version": "2.0.1", "date": "2026-12-05", "title": "Perbaikan kecil", "items": [
        "Hak cipta menjadi fors.cube, bisa diklik ke Instagram @fors.cube.",
        "Tagline disederhanakan menjadi Sonar Scrapper.",
        "Menu Ekspor sekarang terbuka ke bawah dan tidak lagi tertutup peta.",
        "Email HRD berbahasa Jerman dikenali: karriere@, bewerbung@, stellen@.",
    ]},
    {"version": "2.0.0", "date": "2026-12-05", "title": "Rebrand terminal-radar", "items": [
        "Nama aplikasi menjadi terminal-radar, tagline Sonar Scrapper, baris hak cipta di footer.",
        "Panel “Arti Penanda” di web: semua simbol peta, badge, dan warna dijelaskan.",
        "Ekspor ke CSV, XLS, XLSX, dan PDF dari satu menu dropdown.",
        "Tombol kirim manual ke Google Sheets dihapus (sudah otomatis).",
        "Tombol hapus riwayat di tab Riwayat; nomor versi & catatan perubahan di web.",
    ]},
    {"version": "1.5.0", "date": "2026-12-05", "title": "Lapisan peta", "items": [
        "Bayangan ungu untuk area yang sudah dipindai, plus peringatan bila titik radar sudah pernah dipindai.",
        "Penanda status Google Sheets: ✓ sudah tercatat, lingkaran kosong belum dikirim, denyut = baru.",
        "Status Sheets dibaca langsung dari spreadsheet (bukan hanya catatan lokal).",
    ]},
    {"version": "1.4.0", "date": "2026-12-05", "title": "Rapikan Google Sheets", "items": [
        "Dropdown di Sheets untuk Skala, Estimasi Karyawan, dan Status Lamaran.",
        "Font Book Antiqua dan header otomatis di-freeze.",
        "Panduan setup Google Sheets langkah demi langkah di Pengaturan.",
        "Input lokasi terisi setelah memilih hasil pencarian; sumber Google Maps disembunyikan sementara.",
    ]},
    {"version": "1.3.0", "date": "2026-12-05", "title": "Sektor, email, cabang", "items": [
        "Grup sektor COMPANY dan dropdown chip sub-kategori (Hotel & F&B).",
        "Filter skala multi-pilih.",
        "Penyaring email relevan: HRD, direksi, kontak umum.",
        "Satu tab Google Sheets per sektor; data lama tidak ditulis ulang; cabang disisipkan di bawah induknya.",
    ]},
    {"version": "1.2.0", "date": "2026-12-05", "title": "Internasional / Nasional", "items": [
        "Klasifikasi cakupan berdasarkan bukti menerima pekerja asing.",
        "Pengaturan sidebar tersimpan otomatis.",
    ]},
    {"version": "1.1.0", "date": "2026-12-05", "title": "Kenyamanan pakai", "items": [
        "Peta OpenStreetMap tanpa API key, penghitung waktu, log detak saat menunggu server.",
        "Pesan hasil kosong yang jelas, filter kategori skor legitimasi.",
    ]},
    {"version": "1.0.0", "date": "2026-12-05", "title": "Rilis pertama", "items": [
        "Radar lokasi + radius, sumber OpenStreetMap, penelusuran website untuk email HRD.",
        "Skor legitimasi, estimasi skala, kirim ke Google Sheets, riwayat SQLite.",
    ]},
]


def info() -> dict:
    return {"name": APP_NAME, "tagline": TAGLINE, "version": VERSION, "released": RELEASED,
            "author": AUTHOR, "copyright": COPYRIGHT, "copyright_url": COPYRIGHT_URL, "changelog": CHANGELOG}
