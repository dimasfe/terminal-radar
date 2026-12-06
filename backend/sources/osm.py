"""Sumber data gratis: OpenStreetMap via Overpass API."""
import asyncio
import math
import urllib.parse

import httpx

import re

from ..sectors import resolve
from ..utils import haversine

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

# Overpass menolak User-Agent browser palsu; pakai identitas aplikasi yang jujur.
OVERPASS_HEADERS = {"User-Agent": "terminal-radar/2.0 (local desktop tool)", "Accept": "application/json"}

INACTIVE_PREFIXES = ("disused:", "abandoned:", "was:", "demolished:", "removed:")


def build_query(lat, lon, radius_m, specs):
    filters = []
    for spec in specs:
        for tag, rx in spec["osm"]:
            if (tag, rx) not in filters:
                filters.append((tag, rx))
    # bbox jauh lebih ringan bagi Overpass daripada around:R; titik di luar lingkaran dibuang di search()
    dlat = radius_m / 111320
    dlon = radius_m / (111320 * max(math.cos(math.radians(lat)), 0.01))
    bbox = f"{lat - dlat:.5f},{lon - dlon:.5f},{lat + dlat:.5f},{lon + dlon:.5f}"
    lines = []
    for tag, rx in filters:
        cond = f'["{tag}"~"{rx}"]' if rx else f'["{tag}"]'
        lines.append(f'  nwr{cond}["name"];')
    return f"[out:json][timeout:180][bbox:{bbox}];\n(\n" + "\n".join(lines) + "\n);\nout center tags;"


def _address(t: dict) -> str:
    if t.get("addr:full"):
        return t["addr:full"]
    street = " ".join(x for x in [t.get("addr:street", ""), t.get("addr:housenumber", "")] if x)
    parts = [street, t.get("addr:subdistrict") or t.get("addr:village"), t.get("addr:district"),
             t.get("addr:city"), t.get("addr:province") or t.get("addr:state"), t.get("addr:postcode")]
    return ", ".join(p for p in parts if p)


def _first(t: dict, *keys) -> str:
    for k in keys:
        if t.get(k):
            return t[k]
    return ""


def is_inactive(t: dict) -> str:
    """Kembalikan alasan jika tag OSM menunjukkan tempat sudah tutup."""
    if any(k.startswith(INACTIVE_PREFIXES) for k in t):
        return "Ditandai tidak aktif/ditinggalkan di OSM"
    if t.get("end_date") or t.get("opening_hours", "").lower() in ("closed", "off"):
        return "Ditandai sudah tutup di OSM"
    if t.get("disused") == "yes" or t.get("abandoned") == "yes":
        return "Ditandai tidak aktif di OSM"
    return ""


def _hint(tags: dict, specs) -> str:
    """Sektor mana yang membuat elemen ini ikut terambil."""
    for spec in specs:
        for tag, rx in spec["osm"]:
            v = tags.get(tag)
            if v and (rx is None or re.search(rx, v)):
                return spec["sector"]
    return ""


async def _post_with_heartbeat(client, url, query, host, log):
    """POST ke Overpass sambil mengirim log tiap 10 detik agar UI tahu proses masih berjalan."""
    task = asyncio.create_task(client.post(url, data={"data": query}, timeout=200, headers=OVERPASS_HEADERS))
    waited = 0
    try:
        while True:
            done, _ = await asyncio.wait({task}, timeout=10)
            if done:
                return task.result()
            waited += 10
            await log(f"  …masih menunggu respons {host} ({waited} dtk)", "dim")
    finally:
        if not task.done():
            task.cancel()


async def _fetch(client, query, log):
    """Kirim query ke mirror Overpass bergantian. None = semua mirror gagal/sibuk."""
    data = None
    for attempt in range(2):
        for url in ENDPOINTS:
            host = urllib.parse.urlparse(url).netloc
            try:
                await log(f"Menghubungi server {host}…", "dim")
                r = await _post_with_heartbeat(client, url, query, host, log)
                if r.status_code == 200 and "json" in r.headers.get("content-type", ""):
                    data = r.json()
                    break
                why = "server sibuk" if r.status_code in (429, 502, 503, 504) or r.status_code == 200 else f"HTTP {r.status_code}"
                await log(f"Overpass {host}: {why}, coba mirror lain…", "warn")
            except Exception as e:  # noqa: BLE001
                await log(f"Overpass {host} gagal ({type(e).__name__}), coba mirror lain…", "warn")
        if data is not None:
            break
        if attempt == 0:
            await log("Semua mirror sibuk — menunggu 5 detik lalu mencoba lagi…", "warn")
            await asyncio.sleep(5)
    return data


async def search(client: httpx.AsyncClient, lat, lon, radius_m, specs, log, need=None):
    """Mulai dari radius kecil, diperluas sampai dapat `need` kontak (yang dipakai hanya yang terdekat).

    Galat Overpass (timeout / kehabisan memori) dilempar sebagai exception, bukan dianggap "0 hasil".
    """
    specs = specs or resolve(["umum"])
    r = min(radius_m, 3000) if need else radius_m
    best, best_r = None, 0
    while True:
        data = await _fetch(client, build_query(lat, lon, r, specs), log)
        remark = (data or {}).get("remark") or ""
        if data is None or "runtime error" in remark:
            why = ("server Overpass sedang penuh" if data is None
                   else f"query terlalu berat untuk radius {r / 1000:.0f} km ({remark[:120]})")
            if best is not None:
                await log(f"Radius {r / 1000:.0f} km gagal: {why}. Memakai hasil radius {best_r / 1000:.0f} km.", "warn")
                return best
            raise RuntimeError(f"OpenStreetMap gagal: {why}. Coba lagi sebentar lagi, perkecil radius, atau kurangi sektor.")
        if remark:
            await log(f"Overpass: {remark[:160]}", "warn")
        best = [c for c in _parse(data, specs) if haversine(lat, lon, c["lat"], c["lon"]) <= r]
        best_r = r
        if r >= radius_m or len(best) >= need:
            return best
        await log(f"Radius {r / 1000:.1f} km: {len(best)} kontak, belum cukup — diperluas…", "dim")
        r = min(radius_m, r * 2.5)


def _parse(data: dict, specs) -> list:
    out = []
    for el in data.get("elements", []):
        t = el.get("tags", {})
        name = t.get("name")
        if not name:
            continue
        la = el.get("lat") or el.get("center", {}).get("lat")
        lo = el.get("lon") or el.get("center", {}).get("lon")
        if la is None or lo is None:
            continue
        addr = _address(t)
        q = f"{name}, {addr}" if addr else f"{la},{lo}"
        emails = [e.strip() for e in _first(t, "email", "contact:email").split(";") if e.strip()]
        employees = None
        try:
            employees = int(str(t.get("employees", "")).replace(".", "").replace(",", "")) if t.get("employees") else None
        except ValueError:
            pass
        out.append({
            "id": f"osm:{el['type'][0]}{el['id']}",
            "source": "OpenStreetMap",
            "name": name,
            "address": addr,
            "phone": _first(t, "phone", "contact:phone", "contact:mobile", "mobile"),
            "website": _first(t, "website", "contact:website", "url"),
            "maps_url": "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q),
            "lat": la, "lon": lo,
            "rating": None, "reviews": None,
            "status": "INACTIVE" if is_inactive(t) else "OPERATIONAL",
            "status_reason": is_inactive(t),
            "types": [], "type_label": "",
            "emails": emails,
            "employees": employees,
            "osm_tags": t,
            "linkedin": t.get("contact:linkedin", ""),
            "sector_hint": _hint(t, specs),
        })
    return out
