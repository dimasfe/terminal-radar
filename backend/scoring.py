"""Deteksi perusahaan palsu/nonaktif (skor legitimasi) dan estimasi skala perusahaan."""
import re

SIZE_LEVELS = [
    # (skor minimum, label, estimasi karyawan, rank)
    (6, "Besar", "250+ karyawan", 4),
    (4, "Menengah", "51–250 karyawan", 3),
    (2, "Kecil", "11–50 karyawan", 2),
    (-99, "Mikro", "1–10 karyawan", 1),
]
SIZE_RANK = {"all": 0, "Mikro": 1, "Kecil": 2, "Menengah": 3, "Besar": 4}

BIG_TYPES = {"hospital", "university", "shopping_mall", "airport", "factory", "manufacturer"}
BIG_OSM = {("amenity", "hospital"), ("amenity", "university"), ("man_made", "works"),
           ("industrial", "factory"), ("power", "plant")}


def estimate_size(c: dict, site: dict):
    pts, signals = 0, []
    reviews = c.get("reviews") or 0
    if c.get("employees"):
        n = c["employees"]
        signals.append(f"Jumlah karyawan tercatat: {n}")
        label = "Besar" if n > 250 else "Menengah" if n > 50 else "Kecil" if n > 10 else "Mikro"
        est = f"±{n} karyawan (data OSM)"
        return label, est, 9 if label == "Besar" else 5, signals, SIZE_RANK[label]

    if reviews:
        rp = 0 if reviews < 1 else 1 if reviews < 10 else 2 if reviews < 50 else 3 if reviews < 200 else 4 if reviews < 1000 else 5
        pts += rp
        signals.append(f"{reviews} ulasan Google (+{rp})")
    name = c.get("name", "")
    if re.search(r"\btbk\b", name, re.I):
        pts += 4
        signals.append("Perusahaan terbuka / Tbk (+4)")
    elif re.search(r"\b(persero)\b", name, re.I):
        pts += 3
        signals.append("BUMN / Persero (+3)")
    elif re.search(r"^(pt|p\.t\.)\b|\bpt\.?\s", name, re.I):
        pts += 1
        signals.append("Badan hukum PT (+1)")
    elif re.search(r"^(cv|ud)\b", name, re.I):
        pts -= 1
        signals.append("Badan usaha CV/UD (−1)")
    if set(c.get("types") or []) & BIG_TYPES or any((k, v) in BIG_OSM for k, v in (c.get("osm_tags") or {}).items()):
        pts += 2
        signals.append("Jenis usaha berskala besar (+2)")
    if site.get("_multinational"):
        pts += 2
        signals.append("Berciri perusahaan multinasional / jaringan internasional (+2)")
    if site.get("careers_url"):
        pts += 1
        signals.append("Punya halaman karir (+1)")
    if c.get("linkedin") or site.get("linkedin"):
        pts += 1
        signals.append("Punya LinkedIn perusahaan (+1)")
    if len(site.get("emails") or {}) >= 3:
        pts += 1
        signals.append("Banyak alamat email departemen (+1)")
    if c.get("website") and site.get("alive"):
        pts += 1
        signals.append("Website aktif (+1)")

    for min_pts, label, est, rank in SIZE_LEVELS:
        if pts >= min_pts:
            return label, est, pts, signals, rank
    return "Mikro", "1–10 karyawan", pts, signals, 1


def legitimacy(c: dict, site: dict, has_email: bool):
    """Kembalikan (skor 0-100, sinyal, alasan_tolak_keras)."""
    if c.get("status") and c["status"] != "OPERATIONAL":
        reason = c.get("status_reason") or {
            "CLOSED_PERMANENTLY": "Tutup permanen (Google)",
            "CLOSED_TEMPORARILY": "Tutup sementara (Google)",
        }.get(c["status"], f"Status: {c['status']}")
        return 0, [], reason

    name = (c.get("name") or "").strip()
    if len(name) < 3 or re.fullmatch(r"[\d\W_]+", name):
        return 0, [], "Nama tidak valid"

    phone, website = bool(c.get("phone")), bool(c.get("website"))
    if not (phone or website or has_email):
        return 0, [], "Tidak ada kontak sama sekali (telepon/website/email)"

    score, sig = 40, []
    if phone:
        score += 15
        sig.append("Ada nomor telepon (+15)")
    if website:
        if site.get("social"):
            score += 5
            sig.append("Hanya media sosial (+5)")
        elif site.get("alive"):
            score += 15
            sig.append("Website aktif (+15)")
        elif site.get("checked") and site.get("alive") is False:
            score -= 20
            sig.append(f"Website mati: {site.get('error') or 'tidak bisa diakses'} (−20)")
    if has_email:
        score += 10
        sig.append("Email terverifikasi DNS (+10)")
    reviews = c.get("reviews")
    if reviews is not None:
        if reviews >= 5:
            score += 10
            sig.append(f"{reviews} ulasan (+10)")
        elif reviews == 0:
            score -= 10
            sig.append("Belum ada ulasan (−10)")
        if c.get("rating") and c["rating"] < 2.0 and reviews >= 10:
            score -= 10
            sig.append(f"Rating sangat rendah {c['rating']} (−10)")
    if (c.get("source") or "").startswith("Google Maps"):
        score += 5
        sig.append("Status operasional Google (+5)")
    if c.get("address") and re.search(r"\d", c["address"]):
        score += 5
        sig.append("Alamat lengkap (+5)")
    if website and not site.get("alive") and not phone and not has_email:
        return max(0, score), sig, "Website mati dan tidak ada kontak lain"
    return max(0, min(100, score)), sig, ""


def evaluate(c: dict, site: dict, req, email_primary: str, email_hr: str):
    has_email = bool(email_primary or email_hr)
    legit, legit_sig, hard = legitimacy(c, site, has_email)
    size_label, est, size_pts, size_sig, rank = estimate_size(c, site)
    reason = hard
    if not reason and legit < req.min_score:
        reason = f"Skor legitimasi {legit} < {req.min_score} (kemungkinan palsu/nonaktif)"
    if not reason and getattr(req, "sizes", None) and size_label not in req.sizes:
        reason = f"Filter skala: {size_label} tidak dipilih"
    if not reason and req.min_size != "all" and rank < SIZE_RANK.get(req.min_size, 0):
        reason = f"Filter skala: {size_label} (< {req.min_size})"
    if not reason and req.require_email and not has_email:
        reason = "Filter: tidak ada email"
    if not reason and req.hr_only and not email_hr:
        reason = "Filter: tidak ada email HRD"
    return {
        "ok": not reason, "reason": reason,
        "legit_score": legit, "legit_signals": legit_sig,
        "size_label": size_label, "employee_estimate": est, "size_score": size_pts,
        "size_signals": size_sig,
    }
