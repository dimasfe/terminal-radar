"""Sumber data Google Maps resmi: Places API (New) – Text Search dengan pembagian grid.

Satu permintaan Text Search maksimal 60 hasil (3 halaman), jadi area radar dipecah
menjadi beberapa petak persegi agar cakupan radius besar tetap rapat.
"""
import math

import httpx

from ..sectors import resolve
from ..utils import haversine, offset

URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = ",".join("places." + f for f in [
    "id", "displayName", "formattedAddress", "location", "nationalPhoneNumber",
    "internationalPhoneNumber", "websiteUri", "googleMapsUri", "rating", "userRatingCount",
    "businessStatus", "types", "primaryType", "primaryTypeDisplayName",
]) + ",nextPageToken"


def grid_tiles(lat, lon, radius_m):
    """Bagi lingkaran radar menjadi petak persegi (maks 5x5)."""
    n = max(1, min(5, math.ceil(2 * radius_m / 4000)))
    side = 2 * radius_m / n
    tiles = []
    for i in range(n):
        for j in range(n):
            x0 = -radius_m + j * side
            y0 = -radius_m + i * side
            # titik terdekat petak ke pusat — buang petak di luar lingkaran
            nx = min(max(0, x0), x0 + side)
            ny = min(max(0, y0), y0 + side)
            if math.hypot(nx, ny) > radius_m:
                continue
            low = offset(lat, lon, x0, y0)
            high = offset(lat, lon, x0 + side, y0 + side)
            tiles.append((low, high))
    return tiles


def _map(p: dict, hint: str) -> dict:
    loc = p.get("location", {})
    return {
        "id": "g:" + p["id"],
        "source": "Google Maps",
        "name": p.get("displayName", {}).get("text", ""),
        "address": p.get("formattedAddress", ""),
        "phone": p.get("internationalPhoneNumber") or p.get("nationalPhoneNumber", ""),
        "website": p.get("websiteUri", ""),
        "maps_url": p.get("googleMapsUri", ""),
        "lat": loc.get("latitude"), "lon": loc.get("longitude"),
        "rating": p.get("rating"), "reviews": p.get("userRatingCount", 0),
        "status": p.get("businessStatus", "OPERATIONAL"),
        "status_reason": "",
        "types": p.get("types", []),
        "type_label": p.get("primaryTypeDisplayName", {}).get("text", ""),
        "emails": [], "employees": None, "osm_tags": {}, "linkedin": "",
        "sector_hint": hint,
    }


async def search(client: httpx.AsyncClient, api_key, lat, lon, radius_m, specs,
                 extra_keywords, max_calls, log, should_stop):
    jobs = []  # (keyword, sector_hint)
    for spec in specs:
        for kw in spec["keywords"]:
            if (kw, spec["sector"]) not in jobs:
                jobs.append((kw, spec["sector"]))
    for kw in extra_keywords:
        jobs.append((kw, ""))
    if not jobs:
        jobs = [(kw, "umum") for kw in resolve(["umum"])[0]["keywords"]]

    tiles = grid_tiles(lat, lon, radius_m)
    await log(f"Google Places: {len(jobs)} kata kunci × {len(tiles)} petak grid (batas {max_calls} panggilan API)")
    headers = {"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": FIELDS, "Content-Type": "application/json"}
    results, calls = {}, 0

    for kw, hint in jobs:
        for low, high in tiles:
            token = None
            for _page in range(3):
                if calls >= max_calls or should_stop():
                    await log(f"Batas panggilan Google tercapai ({calls}).", "warn")
                    return list(results.values())
                body = {
                    "textQuery": kw, "pageSize": 20, "languageCode": "id",
                    "locationRestriction": {"rectangle": {
                        "low": {"latitude": low[0], "longitude": low[1]},
                        "high": {"latitude": high[0], "longitude": high[1]},
                    }},
                }
                if token:
                    body["pageToken"] = token
                calls += 1
                try:
                    r = await client.post(URL, json=body, headers=headers, timeout=30)
                except Exception as e:  # noqa: BLE001
                    await log(f"Google Places error: {type(e).__name__}", "warn")
                    break
                if r.status_code != 200:
                    msg = r.json().get("error", {}).get("message", r.text[:200]) if r.headers.get(
                        "content-type", "").startswith("application/json") else r.text[:200]
                    await log(f"Google Places HTTP {r.status_code}: {msg}", "error")
                    if r.status_code in (400, 401, 403):
                        return list(results.values())
                    break
                data = r.json()
                new = 0
                for p in data.get("places", []):
                    item = _map(p, hint)
                    if item["lat"] is None or haversine(lat, lon, item["lat"], item["lon"]) > radius_m:
                        continue
                    if item["id"] not in results:
                        results[item["id"]] = item
                        new += 1
                await log(f"  “{kw}” petak → +{new} (total {len(results)})", "dim")
                token = data.get("nextPageToken")
                if not token:
                    break
    await log(f"Google Places selesai: {len(results)} tempat, {calls} panggilan API.")
    return list(results.values())


async def find_place_link(client: httpx.AsyncClient, api_key, name, address, lat, lon):
    """Cari tautan tempat Google Maps untuk hasil OSM.

    Hanya meminta field `places.id` (SKU Text Search Essentials *IDs Only*, tanpa biaya),
    lalu membentuk tautan resmi place_id yang membuka tempat persis di Google Maps.
    """
    body = {"textQuery": f"{name}, {address}" if address else name, "pageSize": 1,
            "locationBias": {"circle": {"center": {"latitude": lat, "longitude": lon}, "radius": 300.0}}}
    headers = {"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": "places.id", "Content-Type": "application/json"}
    try:
        r = await client.post(URL, json=body, headers=headers, timeout=15)
        places = r.json().get("places", []) if r.status_code == 200 else []
    except Exception:  # noqa: BLE001
        return ""
    return f"https://www.google.com/maps/place/?q=place_id:{places[0]['id']}" if places else ""
