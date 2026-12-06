"""Database lokal (SQLite) – riwayat semua perusahaan valid.

Kolom apply_status disiapkan untuk fitur lanjutan: kirim lamaran otomatis.
"""
import json
import sqlite3
import threading

from .config import DATA_DIR
from .utils import now_str

DB_PATH = DATA_DIR / "companies.db"
_lock = threading.Lock()


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init():
    with _lock, _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS companies (
            id TEXT PRIMARY KEY, name TEXT, sector TEXT, email TEXT, email_hr TEXT,
            data TEXT, first_seen TEXT, last_seen TEXT,
            apply_status TEXT DEFAULT '', applied_at TEXT DEFAULT '')""")
        c.execute("""CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT, lat REAL, lon REAL, radius_m REAL,
            sectors TEXT, contacts INTEGER, valid INTEGER, created_at TEXT)""")
        try:  # kolom baru untuk database lama
            c.execute("ALTER TABLE companies ADD COLUMN sheet_synced TEXT DEFAULT ''")
        except sqlite3.OperationalError:
            pass


def upsert(companies: list):
    ts = now_str()
    with _lock, _conn() as c:
        for co in companies:
            c.execute("""INSERT INTO companies (id, name, sector, email, email_hr, data, first_seen, last_seen)
                VALUES (?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET name=excluded.name, sector=excluded.sector,
                  email=excluded.email, email_hr=excluded.email_hr, data=excluded.data,
                  last_seen=excluded.last_seen""",
                      (co["id"], co["name"], co["sector"], co["email"], co["email_hr"],
                       json.dumps(co, ensure_ascii=False), ts, ts))


def list_all():
    with _lock, _conn() as c:
        rows = c.execute("SELECT data, apply_status, sheet_synced FROM companies ORDER BY last_seen DESC").fetchall()
    out = []
    for r in rows:
        d = json.loads(r["data"])
        d["apply_status"] = r["apply_status"]
        d["sheet_synced"] = r["sheet_synced"]
        out.append(d)
    return out


def mark_synced(ids):
    ts = now_str()
    with _lock, _conn() as c:
        c.executemany("UPDATE companies SET sheet_synced=? WHERE id=?", [(ts, i) for i in ids])


def add_scan(lat, lon, radius_m, sectors, contacts, valid):
    with _lock, _conn() as c:
        c.execute("INSERT INTO scans (lat, lon, radius_m, sectors, contacts, valid, created_at) VALUES (?,?,?,?,?,?,?)",
                  (lat, lon, radius_m, sectors, contacts, valid, now_str()))


def list_scans(limit: int = 500):
    with _lock, _conn() as c:
        rows = c.execute("SELECT * FROM scans ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def backfill_scans():
    """Sekali jalan: jika belum ada catatan area pindai tapi ada riwayat perusahaan,
    buat perkiraan area dari lokasi perusahaan per jam pindai."""
    import math
    with _lock, _conn() as c:
        if c.execute("SELECT COUNT(*) FROM scans").fetchone()[0]:
            return 0
        rows = c.execute("SELECT data FROM companies").fetchall()
    groups: dict = {}
    for r in rows:
        d = json.loads(r["data"])
        if d.get("lat") is None:
            continue
        groups.setdefault((d.get("scanned_at") or "")[:13], []).append(d)
    def dist(a, b):
        return math.hypot((a["lat"] - b["lat"]) * 111320,
                          (a["lon"] - b["lon"]) * 111320 * math.cos(math.radians(a["lat"])))

    clusters = []  # pecah tiap jam menjadi gugus lokasi (≤ 50 km dari anggota pertama)
    for hour, items in sorted(groups.items()):
        local: list = []
        for x in items:
            home = next((g for g in local if dist(g[0], x) <= 50000), None)
            if home:
                home.append(x)
            else:
                local.append([x])
        clusters += [(hour, g) for g in local]

    made = 0
    for hour, items in clusters:
        lat = sum(x["lat"] for x in items) / len(items)
        lon = sum(x["lon"] for x in items) / len(items)
        far = max(math.hypot((x["lat"] - lat) * 111320,
                             (x["lon"] - lon) * 111320 * math.cos(math.radians(lat))) for x in items)
        with _lock, _conn() as c:
            c.execute("INSERT INTO scans (lat, lon, radius_m, sectors, contacts, valid, created_at) VALUES (?,?,?,?,?,?,?)",
                      (lat, lon, max(500.0, far * 1.05), "(perkiraan dari riwayat)", len(items), len(items),
                       (hour + ":00") if hour else now_str()))
        made += 1
    return made


def clear_scans():
    with _lock, _conn() as c:
        c.execute("DELETE FROM scans")


def clear():
    with _lock, _conn() as c:
        c.execute("DELETE FROM companies")
