"""Klasifikasi Internasional / Nasional.

Parameter utama: apakah perusahaan MENERIMA PEKERJA ASING. Dibaca dari teks website
(beranda, halaman karir, kontak) dalam bahasa Inggris, Jerman, dan Indonesia.

Tingkatan hasil:
  Internasional            – ada bukti eksplisit menerima pekerja asing
                             (sponsor visa, bantuan relokasi, Blue Card, bahasa kerja Inggris, …)
  Internasional (indikasi) – tidak eksplisit, tapi kuat berciri multinasional
                             (kantor di banyak negara, tim multinasional, situs multibahasa, …)
  Nasional                 – ada syarat yang menutup pekerja asing
                             (wajib WNI, bahasa lokal tingkat native/C1, tidak sponsor visa, …)
  Nasional (indikasi)      – website ditelusuri, tidak ada tanda menerima pekerja asing
  Tidak diketahui          – tidak ada website untuk dianalisis
"""
import re

# (pola regex, poin, keterangan) — bukti eksplisit menerima pekerja asing
FOREIGN_OK = [
    (r"visa[\s-]?sponsor|sponsor(ing|ship)?\s+(of\s+)?(your\s+)?(work\s+)?visa|visa\s+(support|assistance)", 4, "Menyediakan sponsor/bantuan visa"),
    (r"relocation\s+(support|package|assistance|bonus|allowance)|relocation\s+is\s+(provided|supported)|we\s+(support|help)\s+(with\s+)?(your\s+)?relocation", 4, "Bantuan relokasi"),
    (r"umzugs(unterstützung|hilfe|kosten|pauschale)|relocation[\s-]?service", 3, "Bantuan relokasi (DE)"),
    (r"blue\s+card|blaue\s+karte", 4, "Menyebut EU Blue Card"),
    (r"work\s+permit\s+(support|assistance|sponsorship)|(help|support|assist)\s+(you\s+)?(with|in\s+obtaining)\s+(a\s+|your\s+)?(work|residence)\s+permit|arbeitserlaubnis|aufenthaltstitel", 3, "Membantu izin kerja/tinggal"),
    (r"international\s+(applicants|candidates|talents?)\s+(are\s+)?welcome|applicants\s+from\s+(abroad|all\s+over\s+the\s+world|other\s+countries)|candidates\s+from\s+(abroad|all\s+over)", 4, "Menerima pelamar internasional"),
    (r"(all|any)\s+nationalit(y|ies)|regardless\s+of\s+(nationality|origin)|unabhängig\s+von\s+(herkunft|nationalität)", 2, "Terbuka untuk semua kewarganegaraan"),
    (r"(our|company|official|working|corporate)\s+language\s+is\s+english|english\s+is\s+(our|the)\s+(working|company|official|corporate)\s+language|unternehmenssprache\s+(ist\s+)?englisch|arbeitssprache\s+(ist\s+)?englisch", 4, "Bahasa kerja: Inggris"),
    (r"no\s+german\s+(skills?\s+)?(is\s+)?(required|needed|necessary)|german\s+(is\s+)?not\s+(required|necessary|a\s+must)|deutschkenntnisse\s+(sind\s+)?(nicht\s+erforderlich|kein\s+muss|nicht\s+notwendig)|keine\s+deutschkenntnisse", 4, "Tidak wajib bahasa Jerman"),
    (r"tenaga\s+kerja\s+asing|\btka\b|ekspatriat|expat(s|riates?)?\b|rptka|kitas", 3, "Mempekerjakan tenaga kerja asing / ekspatriat"),
    (r"remote\s+(from\s+)?anywhere|work\s+from\s+anywhere|fully\s+remote.{0,40}(worldwide|global)", 2, "Remote global"),
]

# ciri multinasional (bukan bukti eksplisit, tapi indikasi kuat)
MULTINATIONAL = [
    (r"(offices?|locations?|presence|operations|subsidiaries|standorte|niederlassungen)\s+(in|across|auf)\s+(over\s+|more\s+than\s+|über\s+|mehr\s+als\s+)?\d{1,3}\s+(countries|ländern|negara)", 2, "Kantor di banyak negara"),
    (r"\b\d{2,3}\+?\s+(countries|ländern|negara)\b", 1, "Beroperasi di puluhan negara"),
    (r"\b\d{1,3}\+?\s+(nationalities|nationalitäten|kewarganegaraan)\b|multinational\s+team|international\s+team|internationale[sn]?\s+team", 2, "Tim multinasional"),
    (r"\bmultinational\b|\bmultinasional\b|global\s+(company|leader|player|group)|weltweit\s+(tätig|führend)|international\s+tätig", 1, "Perusahaan global/multinasional"),
    (r"penanaman\s+modal\s+asing|\bpt\s*\.?\s*pma\b|perusahaan\s+pma", 2, "Perusahaan PMA (modal asing)"),
    (r"(subsidiary|tochtergesellschaft|anak\s+perusahaan)\s+of|part\s+of\s+the\s+\w+\s+group|teil\s+der\s+\w+[\s-]gruppe", 1, "Bagian dari grup perusahaan"),
]

# syarat yang menutup pekerja asing
LOCAL_ONLY = [
    (r"warga\s+negara\s+indonesia|\bwni\b|khusus\s+wni", 4, "Mensyaratkan WNI"),
    (r"(no|unable\s+to|cannot|can.t|do\s+not|don.t)\s+(offer\s+|provide\s+)?(visa\s+)?sponsor", 5, "Tidak menyediakan sponsor visa"),
    (r"(must|need\s+to)\s+(have|hold)\s+(the\s+)?(right|permission|authori[sz]ation)\s+to\s+work|eligible\s+to\s+work\s+in\s+(the\s+)?(germany|eu|indonesia)|eu[\s-]?(citizen|citizenship|work\s+permit)\s+(is\s+)?required", 3, "Wajib sudah punya izin kerja lokal/EU"),
    (r"(fließend|verhandlungssicher|exzellent|perfekt)(e[nmrs]?)?\s+deutsch|deutsch\s+(auf\s+)?(muttersprach|c1|c2)|deutsch\s+als\s+muttersprache|(fluent|native|business[\s-]fluent)\s+german|german\s+(at\s+)?(c1|c2|native)", 2, "Wajib bahasa Jerman fasih"),
    (r"sehr\s+gute\s+deutschkenntnisse|gute\s+deutschkenntnisse", 1, "Mensyaratkan bahasa Jerman"),
    (r"deutsche\s+staatsangehörigkeit|deutsche\s+staatsbürgerschaft|sicherheitsüberprüfung", 3, "Wajib kewarganegaraan Jerman / security clearance"),
]

NAME_HINTS = [
    (r"\b(international|internasional|global|worldwide|asia\s*pacific|apac|emea)\b", 1, "Nama mengandung kata internasional/global"),
    (r"\b(indonesia|deutschland|germany)\s*(gmbh|ag|se|tbk)?\s*$", 1, "Nama berakhiran negara (indikasi anak usaha asing)"),
]


def _scan(patterns, text, cap_each=True):
    pts, found = 0, []
    for rx, p, label in patterns:
        if re.search(rx, text, re.I):
            pts += p
            found.append(f"{label} (+{p})" if cap_each else label)
    return pts, found


def classify(name: str, site: dict) -> dict:
    text = site.get("text", "") if site else ""
    langs = site.get("langs", set()) if site else set()
    analysed = bool(text)

    # kalimat negatif ("cannot sponsor visas") jangan ikut terhitung sebagai sponsor visa
    no_sponsor = re.search(LOCAL_ONLY[1][0], text, re.I)
    foreign_pts, foreign = _scan(FOREIGN_OK[1:] if no_sponsor else FOREIGN_OK, text)
    multi_pts, multi = _scan(MULTINATIONAL, text)
    local_pts, local = _scan(LOCAL_ONLY, text)
    name_pts, name_sig = _scan(NAME_HINTS, name or "")
    multi_pts += name_pts
    multi += name_sig
    if len(langs) >= 3 or (len(langs) >= 2 and "en" in langs):
        multi_pts += 1
        multi.append(f"Situs multibahasa: {', '.join(sorted(langs))} (+1)")

    signals = foreign + multi + [s.replace("(+", "(−") for s in local]

    if foreign_pts >= 4 and foreign_pts > local_pts:
        label, conf = "Internasional", "tinggi"
    elif foreign_pts >= 2 and foreign_pts >= local_pts:
        label, conf = "Internasional", "sedang"
    elif local_pts >= 4 or (local_pts >= 2 and foreign_pts == 0 and multi_pts < 3):
        label, conf = "Nasional", "tinggi" if local_pts >= 4 else "sedang"
    elif multi_pts >= 2:
        label, conf = "Internasional (indikasi)", "sedang" if multi_pts >= 3 else "rendah"
    elif analysed:
        label, conf = "Nasional (indikasi)", "rendah"
    else:
        label, conf = "Tidak diketahui", "-"
        signals = signals or ["Tidak ada website untuk dianalisis"]

    if analysed and not signals:
        signals = ["Tidak ditemukan tanda menerima pekerja asing di website"]
    return {"scope": label, "scope_confidence": conf, "scope_signals": signals,
            "accepts_foreign": label == "Internasional"}
