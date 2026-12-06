"""Tes pencarian OSM: radius diperluas bertahap, galat Overpass bukan "0 hasil". Tanpa jaringan.
Jalankan: .venv\Scripts\python tests\test_osm.py"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.sources import osm  # noqa: E402

LAT, LON = 51.2254, 6.7763


def el(i, dlat):  # dlat 0.01 ≈ 1,1 km ke utara
    return {"type": "node", "id": i, "lat": LAT + dlat, "lon": LON, "tags": {"name": f"Firma {i}", "office": "company"}}


async def run(responses, radius=25000, need=5):
    calls = []

    async def fake_fetch(client, query, log):
        calls.append(query)
        return responses[len(calls) - 1]

    async def log(*a):
        pass

    osm._fetch = fake_fetch
    try:
        return await osm.search(None, LAT, LON, radius, None, log, need=need), calls
    except RuntimeError as e:
        return e, calls

near = {"elements": [el(1, 0.005), el(2, 0.01), el(3, 0.05)]}            # 0,6 km, 1,1 km, 5,6 km
timeout = {"elements": [], "remark": "runtime error: Query timed out in \"query\" at line 8 after 81 seconds."}

# cukup di langkah pertama (3 km): 1 query, titik 5,6 km dibuang karena di luar lingkaran
res, calls = asyncio.run(run([near], need=2))
assert len(calls) == 1 and [c["name"] for c in res] == ["Firma 1", "Firma 2"], res

# belum cukup → diperluas; langkah kedua timeout → pakai hasil langkah pertama, bukan 0
res, calls = asyncio.run(run([near, timeout], need=5))
assert len(calls) == 2 and len(res) == 2, res

# timeout di langkah pertama → error jelas, bukan daftar kosong
res, calls = asyncio.run(run([timeout]))
assert isinstance(res, RuntimeError) and "terlalu berat" in str(res), res

# semua mirror sibuk → error jelas
res, calls = asyncio.run(run([None]))
assert isinstance(res, RuntimeError) and "penuh" in str(res), res

# query memakai bbox, bukan around
assert "[bbox:" in calls[0] and "around" not in calls[0]
print("ok: pencarian OSM")
