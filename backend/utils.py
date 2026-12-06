import datetime
import math
import re

EARTH_R = 6371000.0


def haversine(lat1, lon1, lat2, lon2) -> float:
    """Jarak dua titik dalam meter."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def offset(lat, lon, dx_m, dy_m):
    """Geser koordinat sejauh dx (timur) dan dy (utara) meter."""
    return lat + dy_m / 111320.0, lon + dx_m / (111320.0 * math.cos(math.radians(lat)))


_LEGAL = r"\b(pt|cv|ud|tbk|persero|perseroan|terbatas|ltd|inc|co|corp|llc|gmbh|indonesia)\b"


def norm_name(name: str) -> str:
    s = (name or "").lower()
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(_LEGAL, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def phone_cc(lat, lon):
    """Kode negara untuk nomor lokal (diawali 0). Hanya Indonesia yang ditebak; negara lain dibiarkan lokal."""
    # shortcut: kotak kasar Indonesia (ikut sebagian Malaysia/Timor Leste), ganti reverse-geocode kalau perlu negara lain
    return "62" if lat is not None and -11.5 <= lat <= 6.5 and 94.5 <= lon <= 141.5 else None


def norm_phone(p: str, cc: str = None) -> str:
    """Rapikan nomor telepon. Nomor lokal (diawali 0) diberi +cc hanya jika cc diketahui."""
    if not p:
        return ""
    p = re.split(r"[;,/|]|\s(?:atau|or|ext\.?|ext|x)\s", str(p), flags=re.I)[0].strip()
    digits = re.sub(r"[^\d+]", "", p)
    if len(digits.lstrip("+")) > 15:  # beberapa nomor tergabung → ambil kelompok pertama
        groups = re.findall(r"\+?\d[\d\s\-().]{5,}?\d(?=\s{2,}|\s*-\s+|$)", p)
        digits = re.sub(r"[^\d+]", "", groups[0]) if groups else digits[:14]
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    elif digits.startswith("0") and cc:
        digits = f"+{cc}" + digits[1:]
    elif digits.startswith("62") and cc == "62":
        digits = "+" + digits
    if digits.startswith("+620"):
        digits = "+62" + digits[4:]
    return digits if len(re.sub(r"\D", "", digits)) >= 7 else ""


def now_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
