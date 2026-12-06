"""Definisi sektor: kata kunci pencarian Google, filter tag OSM, dan aturan klasifikasi."""
import re

SECTORS = {
    "umum": {
        "label": "Perusahaan Umum",
        "keywords": ["perusahaan", "PT", "kantor perusahaan"],
        "osm": [("office", "^(company|corporate|yes|headquarters)$"), ("company", None)],
        "types": ["corporate_office"],
        "match": [],
    },
    "teknologi": {
        "label": "IT & Teknologi",
        "keywords": ["software house", "perusahaan IT", "digital agency"],
        "osm": [("office", "^(it|telecommunication|software|technology)$")],
        "types": ["software_company", "telecommunications_service_provider"],
        "match": ["software", "teknologi", "technology", "digital", "solusi", "solution", "system",
                  "sistem", "telekomunikasi", "telecom", "data", "cyber", "cloud", "aplikasi"],
    },
    "manufaktur": {
        "label": "Manufaktur & Industri",
        "keywords": ["pabrik", "manufaktur", "kawasan industri"],
        "osm": [("man_made", "^works$"), ("industrial", None), ("building", "^(industrial|factory)$")],
        "types": ["manufacturer", "factory"],
        "match": ["pabrik", "industri", "industry", "manufacturing", "factory", "manufaktur", "plastik",
                  "tekstil", "textile", "garment", "steel", "baja", "chemical", "kimia", "packaging"],
    },
    "keuangan": {
        "label": "Keuangan & Perbankan",
        "keywords": ["bank", "asuransi", "perusahaan pembiayaan"],
        "osm": [("office", "^(financial|insurance|accountant|tax_advisor|financial_advisor)$"),
                ("amenity", "^bank$")],
        "types": ["bank", "insurance_agency", "accounting", "finance"],
        "match": ["bank", "asuransi", "insurance", "finance", "finansial", "capital", "sekuritas",
                  "leasing", "akuntan", "pembiayaan", "multifinance", "koperasi"],
    },
    "konstruksi": {
        "label": "Konstruksi & Properti",
        "keywords": ["kontraktor", "developer properti", "konsultan arsitek"],
        "osm": [("office", "^(construction_company|estate_agent|architect|property_management|engineer)$"),
                ("craft", "^(builder|construction)$")],
        "types": ["real_estate_agency", "general_contractor", "roofing_contractor"],
        "match": ["konstruksi", "kontraktor", "construction", "properti", "property", "realty",
                  "developer", "arsitek", "architect", "engineering", "beton", "karya"],
    },
    "logistik": {
        "label": "Logistik & Transportasi",
        "keywords": ["ekspedisi", "logistik", "freight forwarder"],
        "osm": [("office", "^(logistics|courier|moving_company|transport|shipping_agent|freight_forwarder)$")],
        "types": ["moving_company", "storage", "courier_service", "trucking_company"],
        "match": ["logistik", "logistics", "ekspedisi", "cargo", "kargo", "express", "transport",
                  "shipping", "freight", "forwarding", "kurir", "pergudangan", "warehouse"],
    },
    "kesehatan": {
        "label": "Kesehatan & Farmasi",
        "keywords": ["rumah sakit", "klinik", "perusahaan farmasi"],
        "osm": [("amenity", "^(hospital|clinic)$"), ("healthcare", "^(hospital|clinic|laboratory)$")],
        "types": ["hospital", "doctor", "dental_clinic", "pharmacy", "medical_lab"],
        "match": ["rumah sakit", "hospital", "klinik", "clinic", "farma", "pharma", "medika",
                  "medical", "health", "kesehatan", "laboratorium"],
    },
    "pendidikan": {
        "label": "Pendidikan",
        "keywords": ["universitas", "sekolah", "lembaga pelatihan"],
        "osm": [("amenity", "^(school|university|college|training)$")],
        "types": ["school", "university", "primary_school", "secondary_school"],
        "match": ["sekolah", "school", "universitas", "university", "akademi", "institut",
                  "kursus", "edukasi", "education", "politeknik", "college"],
    },
    "perdagangan": {
        "label": "Perdagangan & Distribusi",
        "keywords": ["distributor", "supplier", "grosir"],
        "osm": [("shop", "^(wholesale|trade)$"), ("office", "^(distributor|trade|import_export)$")],
        "types": ["wholesaler"],
        "match": ["distributor", "supplier", "trading", "dagang", "grosir", "wholesale", "niaga",
                  "import", "export", "ekspor", "impor"],
    },
    "jasa": {
        "label": "Jasa Profesional",
        "keywords": ["konsultan", "law firm", "agensi periklanan"],
        "osm": [("office", "^(lawyer|consulting|advertising_agency|employment_agency|notary|marketing|research)$")],
        "types": ["lawyer", "consultant", "advertising_agency", "employment_agency"],
        "match": ["konsultan", "consulting", "consultant", "law", "hukum", "notaris", "advertising",
                  "agency", "agensi", "marketing", "outsourcing", "recruitment", "manpower"],
    },
    "hospitality": {
        "label": "Hotel & F&B",
        "keywords": ["hotel", "restoran", "catering"],
        "osm": [("tourism", "^(hotel|resort)$")],
        "types": ["hotel", "lodging", "restaurant", "cafe", "catering_service"],
        "match": ["hotel", "resort", "restoran", "restaurant", "cafe", "kopi", "catering", "food",
                  "makanan", "bakery", "resto"],
        # sub-kategori (dropdown chip di UI). Tanpa pilihan sub → pakai "default_subs".
        "default_subs": ["hotel", "resort"],
        "subs": {
            "hotel": {"label": "Hotel & Penginapan", "keywords": ["hotel"],
                      "osm": [("tourism", "^(hotel|motel|guest_house|hostel|apartment)$")]},
            "resort": {"label": "Resort & Villa", "keywords": ["resort", "villa"],
                       "osm": [("tourism", "^(resort|chalet)$"), ("leisure", "^resort$")]},
            "restoran": {"label": "Restoran", "keywords": ["restoran", "restaurant"],
                         "osm": [("amenity", "^restaurant$")]},
            "kafe": {"label": "Kafe & Coffee Shop", "keywords": ["coffee shop", "kafe"],
                     "osm": [("amenity", "^cafe$")]},
            "fastfood": {"label": "Fast Food & Waralaba", "keywords": ["fast food", "waralaba makanan"],
                         "osm": [("amenity", "^(fast_food|food_court)$")]},
            "catering": {"label": "Catering & Bakery", "keywords": ["catering", "bakery"],
                         "osm": [("craft", "^catering$"), ("shop", "^(bakery|pastry|confectionery)$")]},
            "bar": {"label": "Bar, Pub & Lounge", "keywords": ["bar", "lounge"],
                    "osm": [("amenity", "^(bar|pub|biergarten)$")]},
        },
    },
    "energi": {
        "label": "Energi & Pertambangan",
        "keywords": ["pertambangan", "perusahaan migas", "perusahaan energi"],
        "osm": [("office", "^(energy_supplier|petroleum|mining)$"), ("power", "^plant$"),
                ("industrial", "^(mine|oil|gas|refinery)$")],
        "types": ["electric_utility"],
        "match": ["energi", "energy", "tambang", "mining", "minyak", "oil", "gas", "petro",
                  "power", "listrik", "batubara", "coal", "solar"],
    },
    "pemerintahan": {
        "label": "Pemerintahan & BUMN",
        "keywords": ["BUMN", "kantor pemerintahan"],
        "osm": [("office", "^(government|ngo|association|foundation)$")],
        "types": ["local_government_office", "city_hall"],
        "match": ["dinas", "kementerian", "badan", "pemerintah", "persero", "bumn", "yayasan"],
    },
}


def sector_list():
    out = []
    for k, v in SECTORS.items():
        item = {"key": k, "label": v["label"], "keywords": v["keywords"], "group": "Company"}
        if v.get("subs"):
            item["subs"] = [{"key": sk, "label": sv["label"]} for sk, sv in v["subs"].items()]
            item["default_subs"] = v.get("default_subs", [])
        out.append(item)
    return out


def resolve(sector_keys, subsectors=None):
    """Ubah pilihan sektor (+ sub) menjadi daftar spesifikasi pencarian.

    Kembalikan list of {"sector": key, "keywords": [...], "osm": [...]}.
    """
    subsectors = subsectors or {}
    specs = []
    for key in sector_keys or []:
        s = SECTORS.get(key)
        if not s:
            continue
        if s.get("subs"):
            chosen = [x for x in (subsectors.get(key) or s.get("default_subs") or []) if x in s["subs"]]
            for sk in chosen:
                sub = s["subs"][sk]
                specs.append({"sector": key, "keywords": sub["keywords"], "osm": sub["osm"]})
        else:
            specs.append({"sector": key, "keywords": s["keywords"], "osm": s["osm"]})
    return specs


def _pretty(v: str) -> str:
    return (v or "").replace("_", " ").strip().title()


def classify(name: str, types=None, osm_tags=None, hint: str = "", type_label: str = "", allowed=None):
    """Kembalikan (label sektor, detail kategori). `allowed`: hanya sektor yang dipilih user yang boleh menang."""
    types = set(types or [])
    osm_tags = osm_tags or {}
    lname = (name or "").lower()
    best, best_score = None, 0
    for key, s in SECTORS.items():
        if allowed and key not in allowed:
            continue
        score = 3 * len(types.intersection(s["types"]))
        for tag, rx in s["osm"]:
            val = osm_tags.get(tag)
            if val and (rx is None or re.search(rx, val)):
                score += 3 if key != "umum" else 1
        score += sum(1 for w in s["match"] if re.search(r"\b" + re.escape(w), lname))
        if key == hint and score:
            score += 2
        if score > best_score:
            best, best_score = key, score
    if best is None:
        best = hint if hint in SECTORS else None

    detail = type_label
    if not detail:
        for tag in ("office", "industrial", "amenity", "healthcare", "shop", "craft", "tourism", "man_made"):
            if osm_tags.get(tag) and osm_tags[tag] != "yes":
                detail = _pretty(osm_tags[tag])
                break
    if not detail and types:
        generic = {"point_of_interest", "establishment"}
        rest = [t for t in types if t not in generic]
        detail = _pretty(rest[0]) if rest else ""
    return (SECTORS[best]["label"] if best else "Lainnya"), detail
