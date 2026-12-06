/* Blok HTML panjang per bahasa [EN, ID, DE]. Id elemen (credsPath, saEmail, data-copy) wajib sama di semua versi. */
const GUIDE_LINKS = {
  console: '<a href="https://console.cloud.google.com/" target="_blank" rel="noopener">console.cloud.google.com</a>',
  apis: '• <a href="https://console.cloud.google.com/apis/library/sheets.googleapis.com" target="_blank" rel="noopener">Google Sheets API</a><br>• <a href="https://console.cloud.google.com/apis/library/drive.googleapis.com" target="_blank" rel="noopener">Google Drive API</a>',
  sa: '<a href="https://console.cloud.google.com/iam-admin/serviceaccounts" target="_blank" rel="noopener">IAM &amp; Admin → Service Accounts</a>',
  sheets: '<a href="https://sheets.new" target="_blank" rel="noopener">sheets.new</a>',
  creds: '<code class="copyable" id="credsPath">…</code> <button type="button" class="btn ghost tiny" data-copy="credsPath">{copy}</button>',
  email: '<code class="copyable" id="saEmail">…</code> <button type="button" class="btn ghost tiny" data-copy="saEmail">{copy}</button>',
};
const g = (s, copy) => s.replace(/\{(\w+)\}/g, (m, k) => (GUIDE_LINKS[k] || m).replace("{copy}", copy));

const HTML = {
  guide: [
    g(`<summary>📖 Step-by-step setup guide (± 10 minutes, free)</summary>
<p class="hint">The app fills the spreadsheet using a Google <b>“robot account”</b> (service account). You create it once, then invite it to the spreadsheet like inviting a friend. Everything here is <b>free</b> — no credit card needed.</p>
<ol>
<li><b>Open Google Cloud Console</b><br>Open {console} and sign in with your Google account. Accept the terms of service if asked.</li>
<li><b>Create a project</b><br>Click the project picker at the top left → <b>New Project</b> → give it a name, e.g. <i>company-radar</i> → <b>Create</b>. Make sure that project is selected.</li>
<li><b>Enable 2 APIs</b> (click the link, then the blue <b>Enable</b> button):<br>{apis}</li>
<li><b>Create the robot account (service account)</b><br>Open {sa} → <b>+ Create service account</b> → enter a name, e.g. <i>radar-bot</i> → <b>Create and continue</b> → <b>skip</b> the “role” and “access” steps → <b>Done</b>.</li>
<li><b>Download the key file</b><br>Click the new service account → <b>Keys</b> tab → <b>Add key</b> → <b>Create new key</b> → choose <b>JSON</b> → <b>Create</b>. A <code>.json</code> file downloads automatically. <span class="warn-text">Keep it safe &amp; never share it — this file works like a password.</span></li>
<li><b>Put the file in the app folder</b><br>Rename the file to <code>service_account.json</code> and move it to:<br>{creds}<br>Click <b>Save</b> below and reopen Settings — the ✓ “key file” check will light up.</li>
<li><b>Create a spreadsheet</b><br>Open {sheets} to create a new Google Sheet with any name.</li>
<li><b>Invite the robot account</b><br>In the spreadsheet click <b>Share</b> → paste this robot email:<br>{email}<br>→ choose <b>Editor</b> → untick <b>Notify people</b> → <b>Share</b>.<br><span class="warn-text">Keep “General access” on <b>Restricted</b>. Do not use “Anyone with the link”.</span></li>
<li><b>Connect</b><br>Copy the spreadsheet link from the browser address bar, paste it into <b>Spreadsheet ID or URL</b> below, click <b>Test connection</b>, then <b>Save</b>.</li>
<li><b>Done</b> 🎉 — make sure <b>Send to Google Sheets automatically</b> is on in the sidebar. Every finished scan goes straight into the spreadsheet.</li>
</ol>
<p class="hint"><b>Common problems:</b><br>• <i>“PERMISSION_DENIED” / 403</i> → the spreadsheet is not shared with the robot email (step 8), or an API is not enabled (step 3).<br>• <i>“not found” / 404</i> → wrong spreadsheet link; copy it again from the address bar.<br>• No <i>Create new key</i> button → work/school accounts sometimes block it; use a personal Gmail account.</p>`, "Copy"),
    g(`<summary>📖 Panduan setup langkah demi langkah (± 10 menit, gratis)</summary>
<p class="hint">Aplikasi mengisi spreadsheet memakai <b>“akun robot”</b> (service account) milik Google. Kamu cukup membuat akun robot itu sekali, lalu mengundangnya ke spreadsheet seperti mengundang teman. Semua langkah ini <b>gratis</b> — tidak perlu kartu kredit.</p>
<ol>
<li><b>Buka Google Cloud Console</b><br>Buka {console} dan login dengan akun Google kamu. Jika diminta, setujui syarat layanan.</li>
<li><b>Buat project</b><br>Klik kotak pilihan project di kiri atas → <b>New Project</b> → beri nama, mis. <i>company-radar</i> → <b>Create</b>. Pastikan project itu yang sedang terpilih.</li>
<li><b>Aktifkan 2 API</b> (klik link, lalu tombol biru <b>Enable</b>):<br>{apis}</li>
<li><b>Buat akun robot (service account)</b><br>Buka {sa} → <b>+ Create service account</b> → isi nama, mis. <i>radar-bot</i> → <b>Create and continue</b> → langkah “role” dan “access” <b>lewati saja</b> → <b>Done</b>.</li>
<li><b>Unduh file kuncinya</b><br>Klik nama service account yang baru dibuat → tab <b>Keys</b> → <b>Add key</b> → <b>Create new key</b> → pilih <b>JSON</b> → <b>Create</b>. Sebuah file <code>.json</code> otomatis terunduh. <span class="warn-text">Simpan baik-baik &amp; jangan dibagikan — file ini seperti kata sandi.</span></li>
<li><b>Taruh file di folder aplikasi</b><br>Ganti nama file menjadi <code>service_account.json</code>, lalu pindahkan ke folder:<br>{creds}<br>Klik <b>Simpan</b> di bawah lalu buka lagi Pengaturan — tanda ✓ “File kunci” akan menyala.</li>
<li><b>Buat spreadsheet</b><br>Buka {sheets} untuk membuat Google Sheets baru, beri nama bebas.</li>
<li><b>Undang akun robot ke spreadsheet</b><br>Di spreadsheet klik <b>Share / Bagikan</b> → tempel email robot ini:<br>{email}<br>→ pilih <b>Editor</b> → hilangkan centang <b>Notify people</b> → <b>Share</b>.<br><span class="warn-text">Biarkan “General access” tetap <b>Restricted</b>. Jangan pakai “Anyone with the link”.</span></li>
<li><b>Hubungkan</b><br>Salin link spreadsheet dari address bar browser, tempel di kolom <b>Spreadsheet ID atau URL</b> di bawah, klik <b>Tes koneksi</b>, lalu <b>Simpan</b>.</li>
<li><b>Selesai</b> 🎉 — pastikan <b>Kirim otomatis ke Google Sheets</b> di sidebar menyala. Setiap pindaian yang selesai langsung masuk ke spreadsheet.</li>
</ol>
<p class="hint"><b>Masalah umum:</b><br>• <i>“PERMISSION_DENIED” / 403</i> → spreadsheet belum di-share ke email robot (langkah 8), atau API belum di-Enable (langkah 3).<br>• <i>“not found” / 404</i> → link spreadsheet salah, salin ulang dari address bar.<br>• Tombol <i>Create new key</i> tidak ada → akun kantor/sekolah kadang memblokirnya; gunakan akun Gmail pribadi.</p>`, "Salin"),
    g(`<summary>📖 Schritt-für-Schritt-Einrichtung (± 10 Minuten, kostenlos)</summary>
<p class="hint">Die App befüllt die Tabelle über ein <b>„Roboterkonto“</b> von Google (Service Account). Du legst es einmal an und lädst es dann wie eine Person zur Tabelle ein. Alles ist <b>kostenlos</b> — keine Kreditkarte nötig.</p>
<ol>
<li><b>Google Cloud Console öffnen</b><br>{console} öffnen und mit dem Google-Konto anmelden. Falls gefragt, Nutzungsbedingungen akzeptieren.</li>
<li><b>Projekt anlegen</b><br>Oben links die Projektauswahl anklicken → <b>New Project</b> → Namen vergeben, z. B. <i>company-radar</i> → <b>Create</b>. Sicherstellen, dass dieses Projekt ausgewählt ist.</li>
<li><b>2 APIs aktivieren</b> (Link anklicken, dann den blauen Button <b>Enable</b>):<br>{apis}</li>
<li><b>Roboterkonto (Service Account) anlegen</b><br>{sa} öffnen → <b>+ Create service account</b> → Namen eingeben, z. B. <i>radar-bot</i> → <b>Create and continue</b> → die Schritte „role“ und „access“ <b>überspringen</b> → <b>Done</b>.</li>
<li><b>Schlüsseldatei herunterladen</b><br>Den neuen Service Account anklicken → Tab <b>Keys</b> → <b>Add key</b> → <b>Create new key</b> → <b>JSON</b> wählen → <b>Create</b>. Eine <code>.json</code>-Datei wird heruntergeladen. <span class="warn-text">Sicher aufbewahren &amp; niemals weitergeben — die Datei wirkt wie ein Passwort.</span></li>
<li><b>Datei in den App-Ordner legen</b><br>Datei in <code>service_account.json</code> umbenennen und verschieben nach:<br>{creds}<br>Unten auf <b>Speichern</b> klicken und die Einstellungen erneut öffnen — das ✓ „Schlüsseldatei“ leuchtet auf.</li>
<li><b>Tabelle anlegen</b><br>{sheets} öffnen und eine neue Google-Tabelle mit beliebigem Namen anlegen.</li>
<li><b>Roboterkonto einladen</b><br>In der Tabelle auf <b>Freigeben</b> klicken → diese Roboter-E-Mail einfügen:<br>{email}<br>→ <b>Bearbeiter</b> wählen → Haken bei <b>Personen benachrichtigen</b> entfernen → <b>Freigeben</b>.<br><span class="warn-text">„Allgemeiner Zugriff“ auf <b>Eingeschränkt</b> lassen. Nicht „Jeder mit dem Link“ verwenden.</span></li>
<li><b>Verbinden</b><br>Tabellenlink aus der Adresszeile kopieren, unten in <b>Tabellen-ID oder URL</b> einfügen, <b>Verbindung testen</b> klicken, dann <b>Speichern</b>.</li>
<li><b>Fertig</b> 🎉 — in der Seitenleiste <b>Automatisch an Google Sheets senden</b> einschalten. Jeder abgeschlossene Scan landet direkt in der Tabelle.</li>
</ol>
<p class="hint"><b>Häufige Probleme:</b><br>• <i>„PERMISSION_DENIED“ / 403</i> → Tabelle nicht mit der Roboter-E-Mail geteilt (Schritt 8) oder API nicht aktiviert (Schritt 3).<br>• <i>„not found“ / 404</i> → falscher Tabellenlink; erneut aus der Adresszeile kopieren.<br>• Kein Button <i>Create new key</i> → Firmen-/Schulkonten sperren das manchmal; ein privates Gmail-Konto verwenden.</p>`, "Kopieren"),
  ],

  legend_body: [
    `<p class="hint">Every symbol shown on the terminal-radar map and table, and what it means.</p>
<div class="section-label">Radar</div>
<dl class="legend-list">
<dt><span class="center-dot demo"></span></dt><dd><b>Radar center.</b> Drag it, or click the map to move it.</dd>
<dt><span class="demo-radar"></span></dt><dd><b>Radar circle.</b> The scan radius. The sweep spins fast while scanning.</dd>
<dt><span class="demo-area"></span></dt><dd><b>Scanned area</b> (purple shade, dashed line). Darker = scanned more often. No shade = never scanned.</dd>
</dl>
<div class="section-label">Company points — color = size</div>
<dl class="legend-list">
<dt><span class="blip s1 demo"></span></dt><dd><b>Micro</b> · approx. 1–10 employees</dd>
<dt><span class="blip s2 demo"></span></dt><dd><b>Small</b> · approx. 11–50 employees</dd>
<dt><span class="blip s3 demo"></span></dt><dd><b>Medium</b> · approx. 51–250 employees</dd>
<dt><span class="blip s4 demo"></span></dt><dd><b>Large</b> · approx. 250+ employees (slightly bigger point)</dd>
</dl>
<div class="section-label">Company points — status</div>
<dl class="legend-list">
<dt><span class="blip contact demo"></span></dt><dd><b>Contact detected</b> (small grey). Just picked up by the radar, being analysed.</dd>
<dt><span class="blip s3 fresh demo"></span></dt><dd><b>New.</b> Passed validation in this scan and not yet in Google Sheets (pulses when it appears).</dd>
<dt><span class="blip s3 insheet demo"></span></dt><dd><b>Already in Google Sheets</b> (white ✓).</dd>
<dt><span class="blip s3 known demo"></span></dt><dd><b>Found before, not in Sheets</b> (hollow ring). From an earlier scan.</dd>
<dt><span class="blip s3 hr demo"></span></dt><dd><b>Has an HR email</b> (white ring around the point).</dd>
<dt><span class="blip dead-demo demo"></span></dt><dd><b>Rejected</b> (red, then fades). Failed validation; the reason is in the Rejected tab.</dd>
<dt><span class="blip s3 demo" style="opacity:.15"></span></dt><dd><b>Dimmed.</b> Not in the score category selected above the table.</dd>
</dl>
<div class="section-label">Badges in the table & detail panel</div>
<dl class="legend-list">
<dt><span class="badge hr">HR</span></dt><dd>HR / recruiting email found.</dd>
<dt><span class="badge sheet" style="margin:0">✓ Sheets</span></dt><dd>Company is already recorded in Google Sheets.</dd>
<dt><span class="badge group">Group recruiting</span></dt><dd>Uses the same careers page / LinkedIn as other companies — applying to the group is enough.</dd>
<dt><span class="badge s1">Micro</span> <span class="badge s4">Large</span></dt><dd>Company size (same color as the map point).</dd>
<dt><span class="badge intl">INTL</span></dt><dd>International — written evidence of hiring foreign workers.</dd>
<dt><span class="badge intl-maybe">INTL?</span></dt><dd>Multinational traits, no written evidence of hiring foreign workers yet.</dd>
<dt><span class="badge nat">NATIONAL</span></dt><dd>Has requirements that exclude foreign workers (e.g. local citizenship / fluent local language).</dd>
<dt><span class="badge nat-maybe">NATIONAL?</span></dt><dd>No sign of hiring foreign workers on the website.</dd>
<dt><span class="badge unk">?</span></dt><dd>No website to analyse.</dd>
<dt><span class="score hi">85</span> <span class="score mid">60</span> <span class="score lo">40</span></dt><dd>Legitimacy score: green 70–100 highly credible · yellow 50–69 limited data · red &lt;50 doubtful.</dd>
</dl>`,
    `<p class="hint">Semua simbol yang muncul di peta dan tabel terminal-radar, beserta artinya.</p>
<div class="section-label">Radar</div>
<dl class="legend-list">
<dt><span class="center-dot demo"></span></dt><dd><b>Titik pusat radar.</b> Bisa diseret, atau klik peta untuk memindahkannya.</dd>
<dt><span class="demo-radar"></span></dt><dd><b>Lingkaran radar.</b> Batas radius pemindaian. Sapuan berputar cepat saat sedang memindai.</dd>
<dt><span class="demo-area"></span></dt><dd><b>Area yang sudah dipindai</b> (bayangan ungu, garis putus-putus). Makin pekat = makin sering dipindai. Area tanpa bayangan = belum pernah dipindai.</dd>
</dl>
<div class="section-label">Titik perusahaan — warna = skala</div>
<dl class="legend-list">
<dt><span class="blip s1 demo"></span></dt><dd><b>Mikro</b> · perkiraan 1–10 karyawan</dd>
<dt><span class="blip s2 demo"></span></dt><dd><b>Kecil</b> · perkiraan 11–50 karyawan</dd>
<dt><span class="blip s3 demo"></span></dt><dd><b>Menengah</b> · perkiraan 51–250 karyawan</dd>
<dt><span class="blip s4 demo"></span></dt><dd><b>Besar</b> · perkiraan 250+ karyawan (titik sedikit lebih besar)</dd>
</dl>
<div class="section-label">Titik perusahaan — status</div>
<dl class="legend-list">
<dt><span class="blip contact demo"></span></dt><dd><b>Kontak terdeteksi</b> (abu-abu kecil). Baru tertangkap radar, sedang dianalisis.</dd>
<dt><span class="blip s3 fresh demo"></span></dt><dd><b>Baru.</b> Lolos validasi di pindaian ini dan belum ada di Google Sheets (berdenyut saat muncul).</dd>
<dt><span class="blip s3 insheet demo"></span></dt><dd><b>Sudah di Google Sheets</b> (tanda ✓ putih).</dd>
<dt><span class="blip s3 known demo"></span></dt><dd><b>Pernah ditemukan, belum di Sheets</b> (lingkaran kosong). Dari pindaian sebelumnya.</dd>
<dt><span class="blip s3 hr demo"></span></dt><dd><b>Ada email HRD</b> (cincin putih di sekeliling titik).</dd>
<dt><span class="blip dead-demo demo"></span></dt><dd><b>Ditolak</b> (merah lalu menghilang). Tidak lolos validasi; alasannya ada di tab Ditolak.</dd>
<dt><span class="blip s3 demo" style="opacity:.15"></span></dt><dd><b>Diredupkan.</b> Tidak masuk kategori skor yang sedang dipilih di atas tabel.</dd>
</dl>
<div class="section-label">Badge di tabel & panel detail</div>
<dl class="legend-list">
<dt><span class="badge hr">HRD</span></dt><dd>Email HRD / rekrutmen ditemukan.</dd>
<dt><span class="badge sheet" style="margin:0">✓ Sheets</span></dt><dd>Perusahaan sudah tercatat di Google Sheets.</dd>
<dt><span class="badge group">Rekrutmen grup</span></dt><dd>Memakai halaman karir / LinkedIn yang sama dengan perusahaan lain — lamaran cukup ke grupnya.</dd>
<dt><span class="badge s1">Mikro</span> <span class="badge s4">Besar</span></dt><dd>Skala perusahaan (warna sama dengan titik di peta).</dd>
<dt><span class="badge intl">INTL</span></dt><dd>Internasional — ada bukti tertulis menerima pekerja asing.</dd>
<dt><span class="badge intl-maybe">INTL?</span></dt><dd>Berciri multinasional, belum ada bukti tertulis menerima pekerja asing.</dd>
<dt><span class="badge nat">NASIONAL</span></dt><dd>Ada syarat yang menutup pekerja asing (mis. wajib WNI / bahasa lokal fasih).</dd>
<dt><span class="badge nat-maybe">NASIONAL?</span></dt><dd>Tidak ditemukan tanda menerima pekerja asing di website.</dd>
<dt><span class="badge unk">?</span></dt><dd>Tidak ada website untuk dianalisis.</dd>
<dt><span class="score hi">85</span> <span class="score mid">60</span> <span class="score lo">40</span></dt><dd>Skor legitimasi: hijau 70–100 sangat meyakinkan · kuning 50–69 data terbatas · merah &lt;50 meragukan.</dd>
</dl>`,
    `<p class="hint">Alle Symbole auf der Karte und in der Tabelle von terminal-radar und ihre Bedeutung.</p>
<div class="section-label">Radar</div>
<dl class="legend-list">
<dt><span class="center-dot demo"></span></dt><dd><b>Radarzentrum.</b> Ziehen oder auf die Karte klicken, um es zu verschieben.</dd>
<dt><span class="demo-radar"></span></dt><dd><b>Radarkreis.</b> Der Scanradius. Der Strahl dreht sich während des Scans schnell.</dd>
<dt><span class="demo-area"></span></dt><dd><b>Gescannter Bereich</b> (lila Schatten, gestrichelte Linie). Dunkler = öfter gescannt. Kein Schatten = noch nie gescannt.</dd>
</dl>
<div class="section-label">Unternehmenspunkte — Farbe = Größe</div>
<dl class="legend-list">
<dt><span class="blip s1 demo"></span></dt><dd><b>Kleinst</b> · ca. 1–10 Mitarbeitende</dd>
<dt><span class="blip s2 demo"></span></dt><dd><b>Klein</b> · ca. 11–50 Mitarbeitende</dd>
<dt><span class="blip s3 demo"></span></dt><dd><b>Mittel</b> · ca. 51–250 Mitarbeitende</dd>
<dt><span class="blip s4 demo"></span></dt><dd><b>Groß</b> · ca. 250+ Mitarbeitende (etwas größerer Punkt)</dd>
</dl>
<div class="section-label">Unternehmenspunkte — Status</div>
<dl class="legend-list">
<dt><span class="blip contact demo"></span></dt><dd><b>Kontakt erkannt</b> (klein, grau). Gerade erfasst, wird analysiert.</dd>
<dt><span class="blip s3 fresh demo"></span></dt><dd><b>Neu.</b> In diesem Scan geprüft und noch nicht in Google Sheets (pulsiert beim Erscheinen).</dd>
<dt><span class="blip s3 insheet demo"></span></dt><dd><b>Bereits in Google Sheets</b> (weißes ✓).</dd>
<dt><span class="blip s3 known demo"></span></dt><dd><b>Früher gefunden, nicht in Sheets</b> (leerer Ring). Aus einem früheren Scan.</dd>
<dt><span class="blip s3 hr demo"></span></dt><dd><b>Hat eine HR-E-Mail</b> (weißer Ring um den Punkt).</dd>
<dt><span class="blip dead-demo demo"></span></dt><dd><b>Abgelehnt</b> (rot, verblasst dann). Prüfung nicht bestanden; der Grund steht im Tab Abgelehnt.</dd>
<dt><span class="blip s3 demo" style="opacity:.15"></span></dt><dd><b>Abgedunkelt.</b> Nicht in der über der Tabelle gewählten Wertkategorie.</dd>
</dl>
<div class="section-label">Badges in Tabelle & Detailansicht</div>
<dl class="legend-list">
<dt><span class="badge hr">HR</span></dt><dd>HR-/Recruiting-E-Mail gefunden.</dd>
<dt><span class="badge sheet" style="margin:0">✓ Sheets</span></dt><dd>Unternehmen ist bereits in Google Sheets erfasst.</dd>
<dt><span class="badge group">Gruppen-Recruiting</span></dt><dd>Nutzt dieselbe Karriereseite / dasselbe LinkedIn wie andere Unternehmen — eine Bewerbung bei der Gruppe genügt.</dd>
<dt><span class="badge s1">Kleinst</span> <span class="badge s4">Groß</span></dt><dd>Unternehmensgröße (gleiche Farbe wie der Kartenpunkt).</dd>
<dt><span class="badge intl">INTL</span></dt><dd>International — schriftlicher Nachweis, dass ausländische Fachkräfte eingestellt werden.</dd>
<dt><span class="badge intl-maybe">INTL?</span></dt><dd>Multinationale Merkmale, aber noch kein schriftlicher Nachweis.</dd>
<dt><span class="badge nat">NATIONAL</span></dt><dd>Anforderungen schließen ausländische Fachkräfte aus (z. B. Staatsangehörigkeit / fließende Landessprache).</dd>
<dt><span class="badge nat-maybe">NATIONAL?</span></dt><dd>Keine Hinweise auf ausländische Fachkräfte auf der Website.</dd>
<dt><span class="badge unk">?</span></dt><dd>Keine Website zum Analysieren.</dd>
<dt><span class="score hi">85</span> <span class="score mid">60</span> <span class="score lo">40</span></dt><dd>Seriositätswert: grün 70–100 sehr glaubwürdig · gelb 50–69 wenig Daten · rot &lt;50 zweifelhaft.</dd>
</dl>`,
  ],

  score_body: [
    `<p class="hint">The score shows how sure the radar is that a company <b>really exists, is still active, and can be contacted</b>. It does <b>not</b> measure company size or quality — that is in the <b>Size</b> column.</p>
<div class="band-card hi"><div class="band-head"><i class="dot hi"></i><b>70–100 · Highly credible</b></div>
<p>Complete, verified contacts: usually a phone number, a website that opens, and an email whose domain is active (checked via DNS). From Google, usually enough reviews too.</p>
<p class="tip">➜ Top priority for applications — the email will most likely arrive.</p></div>
<div class="band-card mid"><div class="band-head"><i class="dot mid"></i><b>50–69 · Probably real, limited data</b></div>
<p>The company looks legitimate, but only some contacts were found — e.g. only a phone number, or a website without an email. No sign of closure.</p>
<p class="tip">➜ Worth applying, but check first (call / open Maps) or look for an HR email manually.</p></div>
<div class="band-card lo"><div class="band-head"><i class="dot lo"></i><b>&lt; 50 · Doubtful</b></div>
<p>Little data or signs of inactivity: website down / parked domain, no reviews at all, very low rating, or only a social media account.</p>
<p class="tip">➜ Verify manually before sending an application. It may be closed, moved, or a fake listing.</p></div>
<div class="section-label">How it is calculated</div>
<table class="mini">
<tr><td>Base value</td><td class="mono">40</td></tr>
<tr><td>Phone number present</td><td class="mono pos">+15</td></tr>
<tr><td>Website online & opens</td><td class="mono pos">+15</td></tr>
<tr><td>Website is only social media</td><td class="mono pos">+5</td></tr>
<tr><td>Website down / error / parked domain</td><td class="mono neg">−20</td></tr>
<tr><td>Email found & domain valid (DNS)</td><td class="mono pos">+10</td></tr>
<tr><td>≥ 5 Google reviews</td><td class="mono pos">+10</td></tr>
<tr><td>No reviews yet (Google)</td><td class="mono neg">−10</td></tr>
<tr><td>Rating &lt; 2.0 with ≥ 10 reviews</td><td class="mono neg">−10</td></tr>
<tr><td>Google operational status</td><td class="mono pos">+5</td></tr>
<tr><td>Complete address (with number)</td><td class="mono pos">+5</td></tr>
</table>
<p class="hint">Rejected outright (not scored): permanently/temporarily closed, marked inactive in OSM, no contact at all, or website down with no other contact. OpenStreetMap-only data tops out at 85 because there are no reviews. Click a company row to see its point breakdown.</p>
<p class="hint"><b>Two kinds of filter:</b> the <i>Minimum legitimacy score</i> slider in the sidebar filters <b>while scanning</b> (below the threshold goes to the Rejected tab). The category buttons above the table filter the <b>view</b> of existing results — exports (CSV/XLS/XLSX/PDF) follow the filtered view.</p>`,
    `<p class="hint">Skor menunjukkan seberapa yakin radar bahwa perusahaan <b>benar-benar ada, masih aktif, dan bisa dihubungi</b>. Skor <b>tidak</b> mengukur ukuran atau kualitas perusahaan — itu ada di kolom <b>Skala</b>.</p>
<div class="band-card hi"><div class="band-head"><i class="dot hi"></i><b>70–100 · Sangat meyakinkan</b></div>
<p>Kontak lengkap dan terverifikasi: biasanya ada telepon, website yang bisa dibuka, dan email yang domainnya aktif (dicek lewat DNS). Dari Google, umumnya juga punya cukup ulasan.</p>
<p class="tip">➜ Prioritas utama untuk lamaran — email kemungkinan besar sampai.</p></div>
<div class="band-card mid"><div class="band-head"><i class="dot mid"></i><b>50–69 · Kemungkinan nyata, data terbatas</b></div>
<p>Perusahaan tampak sah, tapi hanya sebagian kontak yang ditemukan — misalnya hanya ada telepon, atau website ada tapi tidak ada email. Tidak ada tanda tutup.</p>
<p class="tip">➜ Layak dilamar, tapi cek dulu (telepon / buka Maps) atau cari email HRD secara manual.</p></div>
<div class="band-card lo"><div class="band-head"><i class="dot lo"></i><b>&lt; 50 · Meragukan</b></div>
<p>Data minim atau ada tanda tidak aktif: website mati / domain parkir, belum ada ulasan sama sekali, rating sangat rendah, atau hanya akun media sosial.</p>
<p class="tip">➜ Verifikasi manual sebelum mengirim lamaran. Bisa jadi tutup, pindah, atau listing palsu.</p></div>
<div class="section-label">Cara menghitung</div>
<table class="mini">
<tr><td>Nilai dasar</td><td class="mono">40</td></tr>
<tr><td>Ada nomor telepon</td><td class="mono pos">+15</td></tr>
<tr><td>Website aktif & bisa dibuka</td><td class="mono pos">+15</td></tr>
<tr><td>Website hanya media sosial</td><td class="mono pos">+5</td></tr>
<tr><td>Website mati / error / domain parkir</td><td class="mono neg">−20</td></tr>
<tr><td>Email ditemukan & domain valid (DNS)</td><td class="mono pos">+10</td></tr>
<tr><td>≥ 5 ulasan Google</td><td class="mono pos">+10</td></tr>
<tr><td>Belum ada ulasan (Google)</td><td class="mono neg">−10</td></tr>
<tr><td>Rating &lt; 2.0 dengan ≥ 10 ulasan</td><td class="mono neg">−10</td></tr>
<tr><td>Status operasional Google</td><td class="mono pos">+5</td></tr>
<tr><td>Alamat lengkap (ada nomor)</td><td class="mono pos">+5</td></tr>
</table>
<p class="hint">Langsung ditolak (tidak dihitung): tutup permanen/sementara, ditandai nonaktif di OSM, tanpa kontak sama sekali, atau website mati tanpa kontak lain. Data dari OpenStreetMap saja maksimal 85 karena tidak ada data ulasan. Klik baris perusahaan untuk melihat rincian poinnya.</p>
<p class="hint"><b>Dua jenis filter:</b> slider <i>Skor legitimasi minimum</i> di sidebar menyaring <b>saat memindai</b> (di bawah ambang masuk tab Ditolak). Tombol kategori di atas tabel menyaring <b>tampilan</b> hasil yang sudah ada — ekspor (CSV/XLS/XLSX/PDF) mengikuti tampilan yang difilter.</p>`,
    `<p class="hint">Der Wert zeigt, wie sicher das Radar ist, dass ein Unternehmen <b>wirklich existiert, noch aktiv und erreichbar ist</b>. Er misst <b>nicht</b> Größe oder Qualität — dafür gibt es die Spalte <b>Größe</b>.</p>
<div class="band-card hi"><div class="band-head"><i class="dot hi"></i><b>70–100 · Sehr glaubwürdig</b></div>
<p>Vollständige, geprüfte Kontakte: meist Telefon, eine erreichbare Website und eine E-Mail mit aktiver Domain (per DNS geprüft). Bei Google meist auch genug Bewertungen.</p>
<p class="tip">➜ Höchste Priorität für Bewerbungen — die E-Mail kommt sehr wahrscheinlich an.</p></div>
<div class="band-card mid"><div class="band-head"><i class="dot mid"></i><b>50–69 · Wahrscheinlich echt, wenig Daten</b></div>
<p>Das Unternehmen wirkt seriös, aber nur ein Teil der Kontakte wurde gefunden — z. B. nur Telefon oder eine Website ohne E-Mail. Keine Hinweise auf Schließung.</p>
<p class="tip">➜ Bewerbung lohnt sich, aber vorher prüfen (anrufen / Maps öffnen) oder HR-E-Mail manuell suchen.</p></div>
<div class="band-card lo"><div class="band-head"><i class="dot lo"></i><b>&lt; 50 · Zweifelhaft</b></div>
<p>Wenig Daten oder Anzeichen von Inaktivität: Website offline / geparkte Domain, gar keine Bewertungen, sehr schlechte Bewertung oder nur ein Social-Media-Konto.</p>
<p class="tip">➜ Vor dem Versand einer Bewerbung manuell prüfen. Möglicherweise geschlossen, umgezogen oder ein Fake-Eintrag.</p></div>
<div class="section-label">Berechnung</div>
<table class="mini">
<tr><td>Grundwert</td><td class="mono">40</td></tr>
<tr><td>Telefonnummer vorhanden</td><td class="mono pos">+15</td></tr>
<tr><td>Website erreichbar</td><td class="mono pos">+15</td></tr>
<tr><td>Website nur Social Media</td><td class="mono pos">+5</td></tr>
<tr><td>Website offline / Fehler / geparkte Domain</td><td class="mono neg">−20</td></tr>
<tr><td>E-Mail gefunden & Domain gültig (DNS)</td><td class="mono pos">+10</td></tr>
<tr><td>≥ 5 Google-Bewertungen</td><td class="mono pos">+10</td></tr>
<tr><td>Noch keine Bewertungen (Google)</td><td class="mono neg">−10</td></tr>
<tr><td>Bewertung &lt; 2,0 bei ≥ 10 Bewertungen</td><td class="mono neg">−10</td></tr>
<tr><td>Betriebsstatus bei Google</td><td class="mono pos">+5</td></tr>
<tr><td>Vollständige Adresse (mit Hausnummer)</td><td class="mono pos">+5</td></tr>
</table>
<p class="hint">Direkt abgelehnt (ohne Wertung): dauerhaft/vorübergehend geschlossen, in OSM als inaktiv markiert, keinerlei Kontakt oder Website offline ohne anderen Kontakt. Reine OpenStreetMap-Daten erreichen höchstens 85, da Bewertungen fehlen. Eine Unternehmenszeile anklicken, um die Punkte im Detail zu sehen.</p>
<p class="hint"><b>Zwei Arten von Filtern:</b> Der Regler <i>Mindest-Seriositätswert</i> in der Seitenleiste filtert <b>während des Scans</b> (darunter → Tab Abgelehnt). Die Kategorie-Buttons über der Tabelle filtern nur die <b>Ansicht</b> vorhandener Ergebnisse — Exporte (CSV/XLS/XLSX/PDF) folgen der gefilterten Ansicht.</p>`,
  ],
};
