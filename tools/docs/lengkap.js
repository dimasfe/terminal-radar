const L = require("./lib");
const { P, H1, H2, bullets, steps, table, note, shot, diag, cover, tocBlock, changelogSection, refsSection, CONTENT_W } = L;

const body = [
  ...cover("Dokumentasi Lengkap", "Apa yang dikerjakan terminal-radar, bagaimana ia menilai perusahaan, dan aturan datanya.",
    "Pengguna, rekan, dan pembaca yang ingin memahami aplikasi secara utuh"),
  ...tocBlock(),

  H1("1  Latar Belakang"),
  P("Mencari lowongan sering kali berarti membuka puluhan website satu per satu: cari halaman kontak, cari halaman karir, catat emailnya, lalu ulangi. terminal-radar dibuat untuk memindahkan pekerjaan berulang itu ke mesin. Cukup tentukan satu area di peta, dan aplikasi mengumpulkan perusahaan di sana, memeriksa apakah perusahaan itu nyata dan masih aktif, mencari email HRD-nya, lalu menyusunnya di Google Sheets."),
  P("Tujuan berikutnya sudah ditentukan sejak awal: daftar ini akan menjadi bahan modul pengirim CV otomatis. Karena itu beberapa keputusan desain (kolom Status Lamaran, pemisahan email HRD dan direksi, penanda rekrutmen grup) sudah mengarah ke sana."),
  H2("Identitas"),
  table(["Butir", "Isi"], [
    ["Nama aplikasi", L.META.app], ["Tagline", L.META.tagline], ["Versi", `${L.META.version} (${L.META.date})`],
    ["Penyusun", L.META.author], ["Hak cipta", `${L.META.copyright} (${L.META.copyrightUrl})`],
    ["Jenis", "Aplikasi web lokal: server Python di komputer sendiri, dibuka lewat browser"],
  ], [2600, CONTENT_W - 2600]),

  H1("2  Ringkasan Fitur"),
  table(["Kelompok", "Fitur"], [
    ["Radar", ["Pilih lokasi lewat pencarian, klik, seret, atau GPS.", "Radius 0,5–50 km, dengan sapuan radar animasi dan cincin jarak."]],
    ["Pengumpulan", ["Data tempat dari OpenStreetMap (Overpass API), tanpa API key.", "Sumber Google Places tersedia di kode, sedang disembunyikan."]],
    ["Analisis", ["Menelusuri website: beranda, halaman kontak, halaman karir.", "Penyaring email: HRD, direksi, umum. Cek DNS MX.",
      "Skor legitimasi 0–100, estimasi skala, klasifikasi internasional/nasional."]],
    ["Filter", ["Skor minimum, skala multi-pilih, cakupan, wajib email, wajib email HRD, batas kontak."]],
    ["Output", ["Kirim otomatis ke Google Sheets (satu tab per sektor).", "Ekspor .csv, .xls, .xlsx, .pdf.", "Riwayat lokal SQLite."]],
    ["Peta", ["Bayangan area yang sudah dipindai.", "Status Sheets per titik (✓, kosong, denyut).", "Panel Arti Penanda."]],
    ["Kenyamanan", ["Pengaturan tersimpan otomatis, panel bisa diubah ukurannya, mode terang/gelap, padding dasar 10 px.",
      "Nomor versi dan catatan perubahan di web."]],
  ], [2000, CONTENT_W - 2000]),
  ...shot("06-hasil", "terminal-radar setelah satu pindaian di Mitte, Berlin."),

  H1("3  Cara Kerja"),
  P("Aplikasi terdiri dari dua bagian yang berjalan di komputer yang sama. Server FastAPI mengerjakan semua tugas berat: mengambil data, membuka website, menilai, dan menulis ke database maupun Google Sheets. Browser hanya menampilkan hasilnya. Selama pindaian berjalan, server mengirim kabar terus-menerus ke browser lewat Server-Sent Events, sehingga titik di peta muncul satu per satu tanpa perlu menunggu semuanya selesai."),
  ...diag("arch", "Peta komponen terminal-radar.", { width: 6.4 }),
  H2("Tahapan satu pindaian"),
  ...steps([
    "**Pancar sinyal.** Sektor yang dipilih diterjemahkan menjadi tag OpenStreetMap, lalu dikirim ke Overpass API dalam kotak seluas radius. Pencarian mulai dari 3 km dan diperluas bertahap sampai kontak cukup.",
    "**Bersihkan.** Kontak di luar radius dibuang. Nama yang mirip dan berjarak kurang dari 150 m digabung menjadi satu. Hasilnya diurutkan dari yang terdekat, lalu dipotong sesuai batas kontak.",
    "**Telusuri.** Sepuluh website dibuka bersamaan. Dari setiap website diambil beranda dan sampai empat halaman lain (kontak, karir, tentang).",
    "**Nilai.** Email diberi peran, cakupan dibaca dari teks website, lalu skor legitimasi dan skala dihitung. Filter diterapkan.",
    "**Simpan.** Yang lolos ditulis ke database lokal, lalu ke Google Sheets kalau sudah diatur. Area pindai dicatat untuk lapisan peta.",
  ]),

  H1("4  Sumber Data"),
  table(["Sumber", "Status", "Catatan"], [
    ["OpenStreetMap (Overpass API)", "Aktif", "Gratis dan terbuka. Kelengkapannya tergantung kontributor; di banyak kota Indonesia, sebagian tempat belum punya telepon atau website. Empat server mirror dicoba bergantian, dengan dua putaran percobaan."],
    ["Website perusahaan", "Aktif", "Hanya halaman publik, maksimal lima halaman per website, dengan batas waktu 25 detik."],
    ["DNS", "Aktif", "Memastikan domain email bisa menerima surat (MX record)."],
    ["Nominatim", "Aktif", "Mengubah nama tempat menjadi koordinat untuk kolom pencarian lokasi."],
    ["Google Places API (New)", "Disembunyikan", "Lebih lengkap (rating, ulasan, status buka), tapi berbayar per panggilan. Kode tetap dipertahankan."],
  ], [2600, 1300, CONTENT_W - 3900]),
  note("Tentang ID Sumber", "Setiap perusahaan punya ID unik dari sumbernya. Contoh: osm:n123456 berarti node OpenStreetMap nomor 123456 (w untuk way, r untuk relation). ID inilah yang mencegah data ganda di Google Sheets, jadi kolomnya sebaiknya tidak diubah."),

  H1("5  Aturan Penilaian"),
  H2("Penolakan langsung"),
  P("Sebelum skor dihitung, perusahaan langsung ditolak kalau salah satu kondisi ini terpenuhi:"),
  ...bullets([
    "Ditandai tutup atau tidak aktif oleh sumber data (misalnya tag `disused:` atau `abandoned:` di OSM).",
    "Nama kurang dari tiga huruf, atau hanya berisi angka dan simbol.",
    "Tidak ada kontak sama sekali: tanpa telepon, website, maupun email.",
    "Website mati atau berupa domain parkir, dan tidak ada kontak lain.",
  ]),
  H2("Skor legitimasi"),
  P("Skor dimulai dari 40, lalu ditambah atau dikurangi sesuai tanda yang ditemukan. Hasil akhirnya dibatasi di rentang 0–100."),
  table(["Tanda", "Nilai"], [
    ["Ada nomor telepon", "+15"], ["Website aktif", "+15"], ["Website hanya media sosial", "+5"], ["Website mati", "−20"],
    ["Email terverifikasi DNS", "+10"], ["Lima ulasan atau lebih", "+10"], ["Belum ada ulasan", "−10"],
    ["Rating di bawah 2,0 dengan 10+ ulasan", "−10"], ["Status operasional dari Google", "+5"], ["Alamat lengkap dengan nomor", "+5"],
  ], [CONTENT_W - 1600, 1600]),
  P("Ambang default **45**. Contoh: tempat dengan telepon, website aktif, dan email valid mendapat 40 + 15 + 15 + 10 = 80."),
  H2("Estimasi skala"),
  P("Kalau OSM mencantumkan jumlah karyawan, angka itu langsung dipakai. Kalau tidak, skala dihitung dari poin berikut:"),
  table(["Tanda", "Poin"], [
    ["Jumlah ulasan (1–9 / 10–49 / 50–199 / 200–999 / 1000+)", "+1 sampai +5"], ["Perusahaan terbuka (Tbk)", "+4"], ["BUMN / Persero", "+3"],
    ["Badan hukum PT", "+1"], ["CV atau UD", "−1"], ["Jenis usaha besar (rumah sakit, universitas, pabrik, bandara)", "+2"],
    ["Ciri multinasional", "+2"], ["Punya halaman karir", "+1"], ["Punya LinkedIn perusahaan", "+1"], ["Tiga email departemen atau lebih", "+1"],
    ["Website aktif", "+1"],
  ], [CONTENT_W - 1600, 1600]),
  table(["Total poin", "Skala", "Perkiraan karyawan"], [["6 ke atas", "Besar", "250+"], ["4–5", "Menengah", "51–250"], ["2–3", "Kecil", "11–50"],
    ["di bawah 2", "Mikro", "1–10"]], [2400, 2400, CONTENT_W - 4800]),
  note("Batas yang perlu diingat", "Tanpa data ulasan dari Google, perusahaan besar yang websitenya memblokir crawler bisa terbaca lebih kecil dari aslinya. Skala adalah perkiraan, bukan data resmi."),
  H2("Cakupan: internasional atau nasional"),
  P("Acuannya satu: **apakah perusahaan menerima pekerja asing**. Teks dari beranda, halaman karir, dan halaman kontak dibaca dalam tiga bahasa: Inggris, Jerman, dan Indonesia."),
  table(["Label", "Bukti yang dicari"], [
    ["Internasional", "Sponsor visa, bantuan relokasi, EU Blue Card, bahasa kerja Inggris, “no German required”, tenaga kerja asing/ekspatriat."],
    ["Internasional (indikasi)", "Kantor di banyak negara, tim multinasional, situs multibahasa, status PMA, atau nama jaringan internasional."],
    ["Nasional", "Wajib WNI, wajib bahasa Jerman C1/fasih, “cannot sponsor visa”, wajib izin kerja EU."],
    ["Nasional (indikasi)", "Website dianalisis, tetapi tidak ditemukan tanda menerima pekerja asing."],
    ["Tidak diketahui", "Tidak ada website."],
  ], [2800, CONTENT_W - 2800]),
  P("Kalimat yang menyangkal (misalnya _we do not offer visa sponsorship_) dikenali, sehingga tidak dihitung sebagai bukti positif."),
  H2("Penyaring email"),
  table(["Peran", "Contoh", "Disimpan?"], [
    ["HRD / rekrutmen", "hr@, hrd@, career@, jobs@, recruitment@, karriere@, bewerbung@, stellen@, atau email yang tercantum di halaman karir", "Ya, kolom Email HRD"],
    ["Direksi / manajemen", "ceo@, direktur@, management@, vorstand@", "Ya, kolom Email Direksi"],
    ["Kontak umum", "info@, kontak@, office@, hello@", "Ya, kolom Email Utama"],
    ["Departemen lain", "sales@, marketing@, reservasi@, event@, booking@", "Tidak"],
    ["Alamat sistem", "*.onmicrosoft.com, noreply@, alamat contoh", "Tidak"],
    ["Email pribadi", "nama.belakang@ yang tidak tercantum di halaman karir", "Tidak"],
    ["Domain lain", "Email dari domain lain", "Hanya kalau alamat HRD eksplisit"],
  ], [2300, CONTENT_W - 4500, 2200]),

  H1("6  Sektor"),
  P("Sektor yang tersedia di grup COMPANY. Setiap sektor diterjemahkan menjadi kumpulan tag OpenStreetMap, dan perusahaan yang lolos diklasifikasikan ulang berdasarkan nama serta tag-nya."),
  table(["Sektor", "Keterangan"], [
    ["Perusahaan Umum", "Kantor perusahaan yang tidak masuk sektor khusus."], ["IT & Teknologi", "Perusahaan IT, software, telekomunikasi."],
    ["Manufaktur & Industri", "Pabrik, kawasan industri."], ["Keuangan & Perbankan", "Bank, asuransi, keuangan."],
    ["Konstruksi & Properti", "Kontraktor, arsitek, properti."], ["Logistik & Transportasi", "Kurir, ekspedisi, pergudangan."],
    ["Kesehatan & Farmasi", "Rumah sakit, klinik, farmasi."], ["Pendidikan", "Sekolah, kampus, lembaga kursus."],
    ["Perdagangan & Distribusi", "Grosir, distributor, retail besar."], ["Jasa Profesional", "Konsultan, hukum, akuntan, agensi."],
    ["Hotel & F&B", "Sub-kategori: Hotel & Penginapan, Resort & Villa, Restoran, Kafe & Coffee Shop, Fast Food & Waralaba, Catering & Bakery, Bar, Pub & Lounge."],
    ["Energi & Pertambangan", "Energi, migas, tambang."], ["Pemerintahan & BUMN", "Instansi dan badan usaha milik negara."],
  ], [2800, CONTENT_W - 2800]),

  H1("7  Google Sheets"),
  H2("Struktur tab"),
  P("Setiap sektor ditulis ke tab tersendiri dengan nama yang sama seperti sektornya. Kolom-kolomnya berurutan seperti berikut:"),
  table(["No", "Kolom", "No", "Kolom"], (() => {
    const h = ["Nama Perusahaan", "Grup / Cabang", "Kategori", "Cakupan", "Terima Pekerja Asing", "Telepon", "Email Utama", "Email HRD",
      "Email Direksi", "Email Lain (relevan)", "Alamat", "Google Maps", "Website", "LinkedIn", "Halaman Karir", "Catatan Grup", "Rating",
      "Jumlah Review", "Skala ▾", "Estimasi Karyawan ▾", "Skor Legitimasi", "Jarak (km)", "Sumber", "Bukti Cakupan", "Latitude", "Longitude",
      "Tanggal Scan", "Status Lamaran ▾", "ID Sumber"];
    const half = Math.ceil(h.length / 2), rows = [];
    for (let i = 0; i < half; i++) rows.push([String(i + 1), h[i], h[i + half] ? String(i + half + 1) : "", h[i + half] || ""]);
    return rows;
  })(), [700, CONTENT_W / 2 - 700, 700, CONTENT_W / 2 - 700]),
  P("Tanda ▾ menandai kolom dropdown (data validation)."),
  H2("Aturan penulisan"),
  ...bullets([
    "**Tidak menimpa.** Baris yang sudah ada tidak pernah diubah. Tambahan selalu berupa baris baru.",
    "**Tidak ganda.** Perusahaan dianggap sudah ada kalau ID Sumber-nya sama, atau namanya sama dan jaraknya kurang dari 150 m.",
    "**Cabang di bawah induk.** Kalau nama, domain website, LinkedIn, atau halaman karir cocok dengan baris lama, perusahaan baru disisipkan tepat di bawah baris itu dengan keterangan “Cabang dari: …”.",
    "**Format.** Header tebal, isi tidak tebal, font Book Antiqua, baris 1 di-freeze. Format ini diterapkan ulang setiap kali ada penulisan.",
    "**Kuota.** Google Sheets API gratis, dengan batas permintaan per menit. Kalau batas tercapai, aplikasi menunggu lalu mencoba lagi sendiri.",
  ]),
  H2("Status di peta"),
  P("Status ✓ di peta dibaca langsung dari isi spreadsheet, bukan hanya dari catatan lokal. Jadi baris yang dihapus manual di Sheets akan kembali tampil sebagai “belum di Sheets”. Data ini disimpan sementara selama 60 detik supaya tidak boros kuota."),

  H1("8  Ekspor"),
  table(["Format", "Isi", "Catatan"], [
    [".csv", "27 kolom lengkap", "UTF-8 dengan BOM, aman dibuka di Excel. Teks berawalan = + - @ diberi ' supaya tidak jadi rumus."],
    [".xls", "27 kolom lengkap", "Excel 97–2003. Maksimal 65.000 baris."],
    [".xlsx", "27 kolom lengkap", "Book Antiqua 10 pt, header tebal dan di-freeze, filter otomatis, lebar kolom diatur."],
    [".pdf", "9 kolom inti", "A4 mendatar, Book Antiqua, header tabel diulang di setiap halaman, footer versi dan hak cipta."],
  ], [1200, 2400, CONTENT_W - 3600]),

  H1("9  Data Lokal dan Privasi"),
  table(["Lokasi", "Isi"], [
    ["data/companies.db", "Riwayat perusahaan dan area pindai (SQLite)."],
    ["data/settings.json", "ID spreadsheet dan pengaturan lain."],
    ["credentials/service_account.json", "Kunci service account Google. **Rahasia.**"],
    ["localStorage browser", "Preferensi tampilan, pilihan sektor, filter, posisi radar terakhir."],
  ], [3400, CONTENT_W - 3400]),
  P("Tidak ada data yang dikirim ke server pihak ketiga selain layanan yang memang dipakai: server Overpass, Nominatim, website perusahaan yang ditelusuri, DNS, dan Google Sheets milik pengguna sendiri. Spreadsheet sebaiknya tetap Restricted dan hanya dibagikan ke email service account."),
  P("Aturan hukum yang relevan dirangkum di halaman Disclaimer (link di pojok kiri bawah aplikasi, tersedia dalam English, Bahasa Indonesia, dan Deutsch). Intinya: pengguna adalah pengendali data atas kontak yang dikumpulkan. Di Eropa berlaku GDPR/DSGVO dan BDSG, termasuk kewajiban menyebutkan sumber data saat kontak pertama (Pasal 14). Di Indonesia berlaku UU PDP No. 27 Tahun 2022. Data OpenStreetMap berlisensi ODbL 1.0. Aplikasi belum membaca robots.txt, jadi menaatinya menjadi tanggung jawab pengguna."),
  P("Server hanya menerima akses dari komputer sendiri (127.0.0.1 atau localhost). Link yang berasal dari website perusahaan hanya ditampilkan kalau berawalan http/https, supaya link berbahaya seperti javascript: tidak bisa dijalankan."),

  H1("10  Batasan yang Diketahui"),
  ...bullets([
    "Kelengkapan data mengikuti OpenStreetMap. Di daerah yang jarang dipetakan, hasilnya sedikit.",
    "Website yang memblokir crawler atau dirender penuh dengan JavaScript bisa terbaca tanpa email.",
    "Skala dan cakupan adalah perkiraan dari teks publik. Perusahaan yang tidak menulis kebijakan rekrutmennya akan terbaca “Nasional (indikasi)”.",
    "Server Overpass publik kadang penuh pada jam sibuk. Kalau gagal, aplikasi menampilkan galat, bukan \"0 hasil\".",
    "Link Google Maps untuk hasil OSM berupa pencarian nama + alamat. Link resmi berbasis place ID hanya tersedia kalau API key Google diisi.",
  ]),
  H1("11  Rencana Berikutnya"),
  ...bullets([
    "Modul pengirim CV: membaca Email HRD dan Status Lamaran, mengirim email yang dipersonalisasi dengan jeda wajar, lalu memperbarui status di Sheets.",
    "Template lamaran per sektor dan per bahasa.",
    "Opsi mengaktifkan kembali Google Places untuk area yang data OSM-nya tipis.",
  ]),

  ...changelogSection("12  Catatan Perubahan"),
  ...refsSection("13  Referensi"),
];

L.build("Dokumentasi Lengkap", "Dokumentasi Lengkap", body, "terminal-radar_Dokumentasi-Lengkap.docx");
