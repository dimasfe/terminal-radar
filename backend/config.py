"""Penyimpanan pengaturan aplikasi (data/settings.json + override dari environment)."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# TR_DATA_DIR: folder data alternatif (mis. untuk demo/screenshot tanpa menyentuh data asli)
DATA_DIR = Path(os.environ["TR_DATA_DIR"]) if os.environ.get("TR_DATA_DIR") else ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
SETTINGS_FILE = DATA_DIR / "settings.json"

DEFAULTS = {
    "google_api_key": "",
    "sheet_id": "",
    "worksheet": "Companies",
    "credentials_path": "credentials/service_account.json",
    "max_google_calls": 60,
}

ENV_MAP = {
    "google_api_key": "GOOGLE_PLACES_API_KEY",
    "sheet_id": "GOOGLE_SHEET_ID",
    "credentials_path": "GOOGLE_CREDENTIALS_PATH",
}


def load() -> dict:
    data = dict(DEFAULTS)
    if SETTINGS_FILE.exists():
        try:
            data.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    for key, env in ENV_MAP.items():
        if os.environ.get(env) and not data.get(key):
            data[key] = os.environ[env]
    return data


def save(patch: dict) -> dict:
    data = load()
    for k, v in patch.items():
        if k in DEFAULTS and v is not None:
            data[k] = v
    SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def credentials_file(settings: dict) -> Path:
    p = Path(settings.get("credentials_path") or DEFAULTS["credentials_path"])
    return p if p.is_absolute() else ROOT / p


def public(settings: dict) -> dict:
    """Versi aman untuk dikirim ke UI (API key disamarkan)."""
    key = settings.get("google_api_key", "")
    out = {k: v for k, v in settings.items() if k != "google_api_key"}
    out["google_api_key_set"] = bool(key)
    out["google_api_key_hint"] = f"••••{key[-4:]}" if len(key) > 4 else ""
    out["credentials_found"] = credentials_file(settings).exists()
    out["credentials_dir"] = str(credentials_file(settings).parent)
    return out
