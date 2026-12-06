"""terminal-radar – server FastAPI (API + UI statis)."""
import asyncio
import json
import warnings
from typing import List, Optional

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel

from . import config, db, export, sheets, version
from .pipeline import ScanRequest, run_scan
from .sectors import sector_list

warnings.filterwarnings("ignore", message="Unverified HTTPS request")

FRONTEND = config.ROOT / "frontend"
NOMINATIM_UA = {"User-Agent": f"terminal-radar/{version.VERSION} (local desktop tool)"}


def _lang(lang: str) -> str:
    return lang if lang in ("en", "id", "de") else "en"  # nilai dari URL: batasi ke bahasa yang didukung

app = FastAPI(title="terminal-radar", version=version.VERSION)
# tolak DNS rebinding: situs lain yang mengarahkan domainnya ke 127.0.0.1
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")
db.init()
db.backfill_scans()


@app.get("/")
async def index():
    return FileResponse(FRONTEND / "index.html")


@app.get("/api/version")
async def get_version():
    return version.info()


class ExportBody(BaseModel):
    fmt: str
    companies: List[dict]


@app.post("/api/export")
async def export_file(body: ExportBody):
    fmt = body.fmt.lower().lstrip(".")
    if fmt not in export.FORMATS:
        raise HTTPException(400, f"Format tidak didukung: {fmt}")
    fn, mime = export.FORMATS[fmt]
    data = await asyncio.to_thread(fn, body.companies)
    name = f"terminal-radar-{__import__('datetime').date.today().isoformat()}.{fmt}"
    return Response(data, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/sectors")
async def sectors():
    return sector_list()


@app.get("/api/settings")
async def get_settings():
    s = config.load()
    out = config.public(s)
    out["service_account_email"] = sheets.service_email(s)
    return out


class SettingsPatch(BaseModel):
    google_api_key: Optional[str] = None
    sheet_id: Optional[str] = None
    worksheet: Optional[str] = None
    credentials_path: Optional[str] = None
    max_google_calls: Optional[int] = None


@app.post("/api/settings")
async def save_settings(patch: SettingsPatch):
    data = {k: v for k, v in patch.model_dump().items() if v is not None}
    s = config.save(data)
    return config.public(s)


@app.get("/api/geocode")
async def geocode(q: str, lang: str = "en"):
    async with httpx.AsyncClient(headers=NOMINATIM_UA, timeout=15) as c:
        r = await c.get("https://nominatim.openstreetmap.org/search",
                        params={"q": q, "format": "jsonv2", "limit": 6, "accept-language": _lang(lang)})
    if r.status_code != 200:
        raise HTTPException(502, "Geocoding gagal")
    return [{"name": x["display_name"], "lat": float(x["lat"]), "lon": float(x["lon"])} for x in r.json()]


@app.get("/api/reverse")
async def reverse(lat: float, lon: float, lang: str = "en"):
    async with httpx.AsyncClient(headers=NOMINATIM_UA, timeout=15) as c:
        r = await c.get("https://nominatim.openstreetmap.org/reverse",
                        params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 14, "accept-language": _lang(lang)})
    if r.status_code != 200:
        return {"name": ""}
    return {"name": r.json().get("display_name", "")}


@app.post("/api/scan")
async def scan(req: ScanRequest, request: Request):
    async def gen():
        async for ev in run_scan(req):
            if await request.is_disconnected():
                break
            yield f"data: {json.dumps(ev, ensure_ascii=False, default=list)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/map-state")
async def map_state(refresh: bool = False):
    """Data lapisan peta: area yang pernah dipindai, perusahaan yang pernah ditemukan,
    dan ID perusahaan yang sudah ada di Google Sheets."""
    s = config.load()
    companies = db.list_all()
    ids, source, err = None, "local", ""
    if s.get("sheet_id") and config.credentials_file(s).exists():
        try:
            ids = await asyncio.to_thread(sheets.list_ids, s, refresh)
            source = "sheets"
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
    if ids is None:  # Sheets tidak bisa dibaca → pakai catatan lokal
        ids = {c["id"] for c in companies if c.get("sheet_synced")}
    return {"scans": db.list_scans(), "companies": companies, "sheet_ids": sorted(ids),
            "sheet_source": source, "sheet_error": err}


@app.delete("/api/scans")
async def clear_scans():
    db.clear_scans()
    return {"ok": True}


@app.post("/api/sheets/test")
async def sheets_test():
    try:
        return await asyncio.to_thread(sheets.test, config.load())
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"{type(e).__name__}: {e}") from e


@app.get("/api/companies")
async def companies():
    return db.list_all()


@app.delete("/api/companies")
async def clear_companies():
    db.clear()
    return {"ok": True}
