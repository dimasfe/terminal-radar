"""Integrasi Google Sheets via Service Account (gspread).

- Satu worksheet per sektor (mis. "Hotel & F&B", "IT & Teknologi").
- Header dibuat otomatis (bold) bila belum ada; isi data tidak bold.
- Data yang sudah ada TIDAK ditulis ulang / diubah.
- Cabang perusahaan yang sama (nama sama, domain website sama, LinkedIn sama, atau halaman
  karir sama) disisipkan sebagai baris baru tepat di bawah baris perusahaan tersebut.

Google Sheets API gratis (tanpa biaya), hanya dibatasi kuota per menit.
"""
import json
import math
import re
import urllib.parse
from collections import defaultdict

import gspread

from .config import credentials_file
from .utils import norm_name

HEADERS = [
    "Nama Perusahaan", "Grup / Cabang", "Kategori", "Cakupan", "Terima Pekerja Asing",
    "Telepon", "Email Utama", "Email HRD", "Email Direksi", "Email Lain (relevan)",
    "Alamat", "Google Maps", "Website", "LinkedIn", "Halaman Karir", "Catatan Grup",
    "Rating", "Jumlah Review", "Skala", "Estimasi Karyawan", "Skor Legitimasi", "Jarak (km)",
    "Sumber", "Bukti Cakupan", "Latitude", "Longitude", "Tanggal Scan", "Status Lamaran", "ID Sumber",
]
ID_COL = "ID Sumber"
FONT = "Book Antiqua"
SIZE_RANGE = {"Mikro": "1–10 karyawan", "Kecil": "11–50 karyawan",
              "Menengah": "51–250 karyawan", "Besar": "250+ karyawan"}
APPLY_STATUS = ["Belum dilamar", "Lamaran terkirim", "Dibalas", "Interview", "Ditolak", "Diterima", "Tidak dilamar"]
# kolom yang dijadikan dropdown (data validation) di Google Sheets
DROPDOWNS = {
    "Skala": list(SIZE_RANGE.keys()),
    "Estimasi Karyawan": list(SIZE_RANGE.values()),
    "Status Lamaran": APPLY_STATUS,
}
SOCIAL = ("facebook.com", "instagram.com", "linktr.ee", "wa.me", "tokopedia.com", "shopee.co.id",
          "bit.ly", "google.com", "business.site", "blogspot.com", "wixsite.com", "wordpress.com", "webnode.com")
SECOND_LEVEL = {"co", "ac", "or", "go", "web", "my", "sch", "com", "net", "org", "gov", "edu"}


def _sheet_id(value: str) -> str:
    m = re.search(r"/d/([A-Za-z0-9_\-]+)", value or "")
    return m.group(1) if m else (value or "").strip()


def _tab_name(sector: str) -> str:
    name = re.sub(r"[\[\]:*?/\\]", "-", sector or "Lainnya").strip()
    return name[:90] or "Lainnya"


def _v(x):
    return "" if x is None else x


def to_record(c: dict) -> dict:
    return {
        "Nama Perusahaan": c["name"], "Grup / Cabang": c.get("_branch_of", ""),
        "Kategori": c.get("category", ""), "Cakupan": c.get("scope", ""),
        "Terima Pekerja Asing": {True: "Ya", False: "Tidak/Belum terbukti"}.get(c.get("accepts_foreign"), ""),
        "Telepon": c.get("phone", ""), "Email Utama": c.get("email", ""), "Email HRD": c.get("email_hr", ""),
        "Email Direksi": c.get("email_mgmt", ""), "Email Lain (relevan)": ", ".join(c.get("emails") or []),
        "Alamat": c.get("address", ""), "Google Maps": c.get("maps_url", ""), "Website": c.get("website", ""),
        "LinkedIn": c.get("linkedin", ""), "Halaman Karir": c.get("careers_url", ""),
        "Catatan Grup": c.get("group_note", ""), "Rating": _v(c.get("rating")),
        "Jumlah Review": _v(c.get("reviews")), "Skala": c.get("size_label", ""),
        "Estimasi Karyawan": SIZE_RANGE.get(c.get("size_label"), ""), "Skor Legitimasi": _v(c.get("legit_score")),
        "Jarak (km)": _v(c.get("distance_km")), "Sumber": c.get("source", ""),
        "Bukti Cakupan": "; ".join(c.get("scope_signals") or []), "Latitude": _v(c.get("lat")),
        "Longitude": _v(c.get("lon")), "Tanggal Scan": c.get("scanned_at", ""),
        "Status Lamaran": c.get("apply_status") or APPLY_STATUS[0], ID_COL: c["id"],
    }


# ---------------- kunci pengelompokan cabang ----------------
def _root_domain(url: str) -> str:
    if not url:
        return ""
    host = urllib.parse.urlparse(url if "://" in url else "http://" + url).netloc.lower().split(":")[0]
    host = host[4:] if host.startswith("www.") else host
    if not host or any(host == s or host.endswith("." + s) for s in SOCIAL):
        return ""
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in SECOND_LEVEL and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _norm_url(u: str) -> str:
    u = (u or "").lower().split("?")[0].rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", u)


def group_keys(name, website, linkedin, careers) -> set:
    keys = set()
    n = norm_name(name)
    if len(n) >= 3:
        keys.add("n:" + n)
    d = _root_domain(website)
    if d:
        keys.add("w:" + d)
    if linkedin and "linkedin.com/company" in linkedin.lower():
        keys.add("l:" + _norm_url(linkedin))
    if careers:
        keys.add("c:" + _norm_url(careers))
    return keys


def _float(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _near(lat1, lon1, lat2, lon2, meters=150):
    if None in (lat1, lon1, lat2, lon2):
        return False
    dy = (lat1 - lat2) * 111320
    dx = (lon1 - lon2) * 111320 * math.cos(math.radians(lat1))
    return math.hypot(dx, dy) < meters


# ---------------- koneksi ----------------
def _client(settings: dict):
    path = credentials_file(settings)
    if not path.exists():
        raise RuntimeError(f"File kredensial service account tidak ditemukan: {path}")
    if not settings.get("sheet_id"):
        raise RuntimeError("Spreadsheet ID / URL belum diisi di Pengaturan.")
    # BackOffHTTPClient: otomatis menunggu & mencoba ulang jika kena batas kuota per menit (HTTP 429)
    gc = gspread.service_account(filename=str(path), http_client=gspread.BackOffHTTPClient)
    return gc.open_by_key(_sheet_id(settings["sheet_id"]))


def service_email(settings: dict) -> str:
    try:
        return json.loads(credentials_file(settings).read_text(encoding="utf-8")).get("client_email", "")
    except Exception:  # noqa: BLE001
        return ""


def test(settings: dict) -> dict:
    sh = _client(settings)
    return {"title": sh.title, "worksheet": ", ".join(ws.title for ws in sh.worksheets()), "url": sh.url}


def _ensure_header(ws, values):
    """Pastikan baris 1 berisi header (bold). Kembalikan list header yang berlaku."""
    header = values[0] if values and any(c.strip() for c in values[0]) else []
    if not header:
        header = list(HEADERS)
        if ws.col_count < len(header):
            ws.add_cols(len(header) - ws.col_count)
        ws.update(range_name="A1", values=[header], value_input_option="RAW")
    else:
        missing = [h for h in HEADERS if h not in header]
        if missing:  # sheet lama: kolom baru ditambahkan di kanan, data lama tidak bergeser
            header = header + missing
            if ws.col_count < len(header):
                ws.add_cols(len(header) - ws.col_count)
            ws.update(range_name="A1", values=[header], value_input_option="RAW")
    return header


def _style(sh, ws, header):
    """Satu permintaan batchUpdate: font Book Antiqua, header bold + freeze, isi tidak bold, dropdown."""
    sid = ws.id
    whole = {"sheetId": sid}
    head = {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1}
    body = {"sheetId": sid, "startRowIndex": 1}

    def text_fmt(rng, fmt, fields):
        return {"repeatCell": {"range": rng, "cell": {"userEnteredFormat": {"textFormat": fmt}},
                               "fields": ",".join("userEnteredFormat.textFormat." + f for f in fields)}}

    reqs = [
        text_fmt(whole, {"fontFamily": FONT}, ["fontFamily"]),
        text_fmt(head, {"bold": True}, ["bold"]),
        text_fmt(body, {"bold": False}, ["bold"]),
        {"updateSheetProperties": {"properties": {"sheetId": sid, "gridProperties": {"frozenRowCount": 1}},
                                   "fields": "gridProperties.frozenRowCount"}},
    ]
    for name, options in DROPDOWNS.items():
        if name not in header:
            continue
        ci = header.index(name)
        reqs.append({"setDataValidation": {
            "range": {"sheetId": sid, "startRowIndex": 1, "startColumnIndex": ci, "endColumnIndex": ci + 1},
            "rule": {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in options]},
                     "showCustomUi": True, "strict": False},
        }})
    sh.batch_update({"requests": reqs})


def _push_sector(sh, sector: str, companies: list) -> dict:
    title = _tab_name(sector)
    try:
        ws = sh.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=200, cols=len(HEADERS))
    values = ws.get_all_values()
    header = _ensure_header(ws, values)
    col = {h: i for i, h in enumerate(header)}

    def cell(row, name):
        i = col.get(name)
        return row[i] if i is not None and i < len(row) else ""

    # indeks data yang sudah ada
    existing_ids, existing_pos = set(), []      # posisi: (norm_name, lat, lon)
    key_last_row: dict = {}                     # kunci grup → nomor baris terakhir grup itu
    key_first_name: dict = {}
    for r_idx, row in enumerate(values[1:], start=2):
        if not any(row):
            continue
        existing_ids.add(cell(row, ID_COL) or cell(row, "ID"))
        name = cell(row, "Nama Perusahaan")
        existing_pos.append((norm_name(name), _float(cell(row, "Latitude")), _float(cell(row, "Longitude"))))
        for k in group_keys(name, cell(row, "Website"), cell(row, "LinkedIn"), cell(row, "Halaman Karir")):
            key_last_row[k] = max(key_last_row.get(k, 0), r_idx)
            key_first_name.setdefault(k, name)

    inserts = defaultdict(list)   # nomor baris induk → baris cabang baru
    new_groups: list = []         # [(keys, first_name, [companies])]
    skipped = branches = 0
    for c in companies:
        nn = norm_name(c["name"])
        if c["id"] in existing_ids or any(
                nn == n and _near(c.get("lat"), c.get("lon"), la, lo) for n, la, lo in existing_pos):
            skipped += 1
            continue
        keys = group_keys(c["name"], c.get("website"), c.get("linkedin"), c.get("careers_url"))
        rows_hit = [key_last_row[k] for k in keys if k in key_last_row]
        if rows_hit:
            target = max(rows_hit)
            parent = next(key_first_name[k] for k in keys if k in key_first_name)
            c["_branch_of"] = f"Cabang dari: {parent}"
            inserts[target].append(c)
            branches += 1
        else:
            grp = next((g for g in new_groups if g[0] & keys), None)
            if grp:
                c["_branch_of"] = f"Cabang dari: {grp[1]}"
                grp[0].update(keys)
                grp[2].append(c)
                branches += 1
            else:
                new_groups.append((set(keys), c["name"], [c]))
        existing_ids.add(c["id"])
        existing_pos.append((nn, c.get("lat"), c.get("lon")))

    def rows_of(items):
        return [[to_record(x).get(h, "") for h in header] for x in items]

    # sisipkan cabang dari bawah ke atas agar nomor baris di atasnya tidak bergeser
    for target in sorted(inserts, reverse=True):
        ws.insert_rows(rows_of(inserts[target]), row=target + 1, value_input_option="RAW",
                       inherit_from_before=False)
    new_rows = [c for g in new_groups for c in g[2]]
    if new_rows:
        ws.append_rows(rows_of(new_rows), value_input_option="RAW",
                       insert_data_option="INSERT_ROWS", table_range="A1")
    added = len(new_rows) + sum(len(v) for v in inserts.values())
    _style(sh, ws, header)
    for c in companies:
        c.pop("_branch_of", None)
    return {"sheet": title, "added": added, "branches": branches, "skipped": skipped}


_ids_cache = {"t": 0.0, "ids": None}


def list_ids(settings: dict, refresh: bool = False, ttl: int = 60):
    """Semua ID perusahaan yang saat ini ada di spreadsheet (semua tab). Cache 60 detik.

    Hanya 2 permintaan baca: daftar tab + satu batch-get isi semua tab.
    """
    import time
    if not refresh and _ids_cache["ids"] is not None and time.time() - _ids_cache["t"] < ttl:
        return _ids_cache["ids"]
    sh = _client(settings)
    tabs = sh.worksheets()
    ids = set()
    if tabs:
        ranges = ["'" + ws.title.replace("'", "''") + "'" for ws in tabs]
        res = sh.values_batch_get(ranges)
        for vr in res.get("valueRanges", []):
            vals = vr.get("values", [])
            if not vals:
                continue
            hdr = vals[0]
            col = hdr.index(ID_COL) if ID_COL in hdr else (hdr.index("ID") if "ID" in hdr else None)
            if col is None:
                continue
            ids |= {r[col] for r in vals[1:] if len(r) > col and r[col]}
    _ids_cache.update(t=time.time(), ids=ids)
    return ids


def push(companies: list, settings: dict) -> dict:
    _ids_cache["ids"] = None  # data sheet berubah → baca ulang lain kali
    sh = _client(settings)
    by_sector = defaultdict(list)
    for c in companies:
        by_sector[c.get("sector") or "Lainnya"].append(c)
    results = [_push_sector(sh, sector, items) for sector, items in sorted(by_sector.items())]
    return {
        "added": sum(r["added"] for r in results),
        "branches": sum(r["branches"] for r in results),
        "skipped": sum(r["skipped"] for r in results),
        "sheets": results, "url": sh.url,
    }
