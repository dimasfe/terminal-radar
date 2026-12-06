"""Alur pemindaian radar: kumpulkan → gabung duplikat → telusuri website → validasi → simpan."""
import asyncio
from typing import Dict, List

from pydantic import BaseModel, Field

from . import config, db, enrich, intl, scoring, sheets
from .sectors import classify, resolve
from .sources import google_places, osm
from .utils import haversine, norm_name, norm_phone, now_str, phone_cc


class ScanRequest(BaseModel):
    lat: float
    lon: float
    radius_m: float = Field(5000, ge=100, le=50000)
    sources: List[str] = ["osm"]
    sectors: List[str] = ["umum"]
    keywords: List[str] = []
    min_score: int = 45
    min_size: str = "all"            # lama, tetap didukung
    sizes: List[str] = []            # kosong = semua skala; mis. ["Menengah", "Besar"]
    subsectors: Dict[str, List[str]] = {}  # mis. {"hospitality": ["hotel", "restoran"]}
    require_email: bool = False
    hr_only: bool = False
    scope: str = "all"  # all | intl | intl_any | national
    crawl_websites: bool = True
    auto_sheet: bool = False
    max_results: int = Field(300, ge=1, le=2000)


def merge(cands: list) -> list:
    """Gabungkan duplikat (nama mirip & jarak < 150 m). Data Google diutamakan."""
    cands.sort(key=lambda c: 0 if c["source"] == "Google Maps" else 1)
    merged: list = []
    for c in cands:
        key = norm_name(c["name"])
        dup = None
        for m in merged:
            mk = m["_key"]
            if (key == mk or (len(key) > 5 and (key in mk or mk in key))) and \
                    haversine(c["lat"], c["lon"], m["lat"], m["lon"]) < 150:
                dup = m
                break
        if dup:
            for f in ("phone", "website", "address", "linkedin"):
                if not dup.get(f) and c.get(f):
                    dup[f] = c[f]
            dup["emails"] = list(dict.fromkeys(dup["emails"] + c["emails"]))
            dup["employees"] = dup.get("employees") or c.get("employees")
            dup["osm_tags"] = dup.get("osm_tags") or c.get("osm_tags")
            if c["status"] != "OPERATIONAL":
                dup["status"], dup["status_reason"] = c["status"], c["status_reason"]
            dup["source"] = "Google Maps + OSM" if dup["source"] != c["source"] else dup["source"]
        else:
            c["_key"] = key
            merged.append(c)
    return merged


async def run_scan(req: ScanRequest):
    """Async generator event untuk streaming (SSE) ke UI."""
    queue: asyncio.Queue = asyncio.Queue()
    stop = {"flag": False}

    async def emit(ev):
        await queue.put(ev)

    task = asyncio.create_task(_scan(req, emit, lambda: stop["flag"]))
    task.add_done_callback(lambda t: queue.put_nowait(None))
    try:
        while True:
            ev = await queue.get()
            if ev is None:
                break
            yield ev
        if not task.cancelled() and task.exception():
            yield {"type": "log", "level": "error", "msg": f"Error: {task.exception()}"}
            yield {"type": "done", "stats": {}}
    finally:
        stop["flag"] = True
        if not task.done():
            task.cancel()


async def _scan(req: ScanRequest, emit, should_stop):
    settings = config.load()

    async def log(msg, level="info"):
        await emit({"type": "log", "level": level, "msg": msg})

    await emit({"type": "phase", "phase": "collect", "msg": "Memancarkan sinyal radar…"})
    await log(f"Pusat {req.lat:.5f}, {req.lon:.5f} · radius {req.radius_m / 1000:.1f} km · sektor: {', '.join(req.sectors) or '-'}")

    specs = resolve(req.sectors, req.subsectors)
    if not specs and not req.keywords:
        specs = resolve(["umum"])
    api_key = settings.get("google_api_key", "")
    cands, source_failed = [], False
    async with enrich.make_client() as client:
        tasks = []
        if "osm" in req.sources:
            await log("Memindai OpenStreetMap (Overpass)…")
            tasks.append(osm.search(client, req.lat, req.lon, req.radius_m, specs, log, need=req.max_results * 3))
        if "google" in req.sources:
            if not settings.get("google_api_key"):
                await log("Google Places dilewati: API key belum diisi di Pengaturan.", "warn")
            else:
                await log("Memindai Google Maps (Places API)…")
                tasks.append(google_places.search(
                    client, settings["google_api_key"], req.lat, req.lon, req.radius_m, specs,
                    [k.strip() for k in req.keywords if k.strip()],
                    int(settings.get("max_google_calls") or 60), log, should_stop))
        for res in await asyncio.gather(*tasks, return_exceptions=True):
            if isinstance(res, Exception):
                source_failed = True
                await log(f"Sumber gagal: {res}", "error")
            else:
                cands.extend(res)

        await log(f"Sinyal mentah: {len(cands)} kontak")
        for c in cands:
            c["distance_m"] = haversine(req.lat, req.lon, c["lat"], c["lon"])
        # potong dulu ke yang terdekat: merge() O(n²) membekukan server pada ribuan kontak
        cands = sorted((c for c in cands if c["distance_m"] <= req.radius_m), key=lambda c: c["distance_m"])
        cands = merge(cands[: req.max_results * 3])
        cands.sort(key=lambda c: c["distance_m"])
        if len(cands) > req.max_results:
            await log(f"Dibatasi {req.max_results} kontak terdekat (dari {len(cands)}).", "warn")
            cands = cands[: req.max_results]
        await log(f"Setelah penggabungan duplikat: {len(cands)} kontak unik")

        for c in cands:
            await emit({"type": "contact", "id": c["id"], "lat": c["lat"], "lon": c["lon"], "name": c["name"]})

        total = len(cands)
        await emit({"type": "phase", "phase": "analyze", "total": total,
                    "msg": "Menganalisis kontak (website, email, legitimasi)…"})
        accepted, rejected, done = [], 0, 0
        sem = asyncio.Semaphore(30)  # kerja jaringan: banyak paralel = jauh lebih cepat

        async def process(c):
            nonlocal done, rejected
            if should_stop():
                return
            async with sem:
                site = {}
                try:
                    if req.crawl_websites and c.get("website") and c["status"] == "OPERATIONAL":
                        site = await asyncio.wait_for(enrich.crawl_site(client, c["website"]), timeout=25)
                except Exception as e:  # noqa: BLE001
                    site = {"checked": True, "alive": False, "error": type(e).__name__, "emails": {}}
                email_ctx = {}
                for e in c.get("emails", []):
                    ce = enrich.clean_email(e)
                    if ce:
                        email_ctx.setdefault(ce, set()).add("listing")
                for e, ctx in (site.get("emails") or {}).items():
                    email_ctx.setdefault(e, set()).update(ctx)
                emails, primary, hr, mgmt = (await enrich.rank_emails(email_ctx, c.get("website", ""))
                                             if email_ctx else ([], "", "", ""))
                cc = phone_cc(c.get("lat"), c.get("lon"))
                if not c.get("phone") and site.get("phones"):
                    c["phone"] = norm_phone(sorted(site["phones"])[0], cc)
                elif c.get("phone") and c["source"] != "Google Maps":
                    c["phone"] = norm_phone(c["phone"], cc) or c["phone"]

                scope = intl.classify(c["name"], site)
                if site and scope["scope"].startswith("Internasional"):
                    site["_multinational"] = True
                ev = scoring.evaluate(c, site, req, primary or mgmt, hr)
                if ev["ok"] and req.scope != "all":
                    lab = scope["scope"]
                    keep = {"intl": lab == "Internasional",
                            "intl_any": lab.startswith("Internasional"),
                            "national": lab.startswith("Nasional")}.get(req.scope, True)
                    if not keep:
                        ev["ok"], ev["reason"] = False, f"Filter cakupan: {lab}"
                maps_url = c.get("maps_url", "")
                if ev["ok"] and api_key and c["source"] == "OpenStreetMap":
                    # tautan tempat Google Maps resmi (place_id) — panggilan IDs Only, tanpa biaya
                    maps_url = await google_places.find_place_link(
                        client, api_key, c["name"], c.get("address", ""), c["lat"], c["lon"]) or maps_url
                sector, category = classify(c["name"], c.get("types"), c.get("osm_tags"),
                                            c.get("sector_hint", ""), c.get("type_label", ""), req.sectors)
            done += 1
            if ev["ok"]:
                company = {
                    "id": c["id"], "name": c["name"], "sector": sector, "category": category,
                    "phone": c.get("phone", ""), "email": primary, "email_hr": hr, "email_mgmt": mgmt, "emails": emails,
                    "address": c.get("address", ""), "maps_url": maps_url,
                    "website": c.get("website", ""), "linkedin": c.get("linkedin") or site.get("linkedin", ""),
                    "careers_url": site.get("careers_url", ""),
                    "scope": scope["scope"], "scope_confidence": scope["scope_confidence"],
                    "scope_signals": scope["scope_signals"], "accepts_foreign": scope["accepts_foreign"],
                    "rating": c.get("rating"), "reviews": c.get("reviews"),
                    "size_label": ev["size_label"], "employee_estimate": ev["employee_estimate"],
                    "size_score": ev["size_score"], "size_signals": ev["size_signals"],
                    "legit_score": ev["legit_score"], "legit_signals": ev["legit_signals"],
                    "distance_km": round(c["distance_m"] / 1000, 2), "source": c["source"],
                    "lat": c["lat"], "lon": c["lon"], "scanned_at": now_str(),
                }
                accepted.append(company)
                db.upsert([company])  # simpan langsung: tetap ada walau pindai dihentikan
                await emit({"type": "company", "data": company})
            else:
                rejected += 1
                await emit({"type": "rejected", "id": c["id"], "name": c["name"], "reason": ev["reason"],
                            "legit_score": ev["legit_score"], "address": c.get("address", ""),
                            "maps_url": c.get("maps_url", "")})
            await emit({"type": "progress", "done": done, "total": total})

        await asyncio.gather(*[process(c) for c in cands])

    # perusahaan berbeda yang memakai halaman karir / LinkedIn yang sama → rekrutmen terpusat di grup
    for field, label in (("careers_url", "halaman karir"), ("linkedin", "LinkedIn")):
        groups: dict = {}
        for a in accepted:
            if a.get(field):
                groups.setdefault(a[field].rstrip("/").lower(), []).append(a)
        for members in groups.values():
            if len(members) < 2:
                continue
            for a in members:
                note = f"Memakai {label} grup yang sama dengan {len(members) - 1} perusahaan lain (rekrutmen terpusat)"
                a["group_note"] = (a.get("group_note", "") + "; " + note).strip("; ")
    for a in accepted:
        if a.get("group_note"):
            await emit({"type": "update", "id": a["id"], "patch": {"group_note": a["group_note"]}})

    if any(a.get("group_note") for a in accepted):
        db.upsert([a for a in accepted if a.get("group_note")])
    sheet_result = None
    sheet_ready = bool(settings.get("sheet_id")) and config.credentials_file(settings).exists()
    if req.auto_sheet and accepted and not sheet_ready:
        await log("Google Sheets belum diatur (⚙ Pengaturan) — hasil hanya disimpan di riwayat lokal.", "dim")
    if req.auto_sheet and accepted and sheet_ready:
        await log("Mengirim hasil ke Google Sheets…")
        try:
            sheet_result = await asyncio.to_thread(sheets.push, accepted, settings)
            db.mark_synced([a["id"] for a in accepted])
            await log(f"Google Sheets: +{sheet_result['added']} baris baru, {sheet_result['skipped']} sudah ada.", "ok")
        except Exception as e:  # noqa: BLE001
            await log(f"Gagal kirim ke Google Sheets: {e}", "error")

    if not should_stop():
        db.add_scan(req.lat, req.lon, req.radius_m,
                    ", ".join(req.sectors), total, len(accepted))

    stats = {
        "contacts": total, "valid": len(accepted), "rejected": rejected,
        "with_email": sum(1 for a in accepted if a["email"] or a["email_hr"]),
        "with_hr": sum(1 for a in accepted if a["email_hr"]),
        "international": sum(1 for a in accepted if a["scope"].startswith("Internasional")),
        "sheet": sheet_result, "source_failed": source_failed,
    }
    await log(f"Selesai · {stats['valid']} valid, {stats['rejected']} ditolak, {stats['with_hr']} email HRD.", "ok")
    await emit({"type": "done", "stats": stats})
