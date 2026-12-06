"""Penelusuran website perusahaan: email (prioritas HRD), LinkedIn, halaman karir,
cek website hidup/parkir, dan validasi domain email via DNS MX."""
import asyncio
import html as htmllib
import re
import urllib.parse

import dns.asyncresolver
import dns.exception
import dns.resolver
import httpx

from .utils import norm_phone

EMAIL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+\-]{0,63}@[A-Za-z0-9.\-]+\.[A-Za-z]{2,24}")
OBFUSCATED_RE = re.compile(
    # lookbehind: mulai hanya di awal kata, jika tidak regex mundur-maju di setiap string JS/base64 panjang (sangat lambat)
    r"(?<![A-Za-z0-9._%+\-])([A-Za-z0-9._%+\-]{1,64})\s*[\[\(\{]\s*(?:at|@)\s*[\]\)\}]\s*([A-Za-z0-9\-]+(?:\s*[\[\(\{]\s*(?:dot|\.)\s*[\]\)\}]\s*[A-Za-z0-9\-]+)+)",
    re.I)

JUNK_DOMAINS = {
    "example.com", "example.org", "domain.com", "email.com", "yourdomain.com", "sentry.io",
    "wixpress.com", "godaddy.com", "mysite.com", "company.com", "yoursite.com", "test.com",
    "website.com", "yourcompany.com", "mail.com", "sentry-next.wixpress.com", "w3.org",
}
JUNK_LOCAL = {"name", "nama", "email", "user", "your", "yourname", "username", "someone", "john", "johndoe"}
ASSET_EXT = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js", ".ico", ".pdf", ".woff", ".woff2")
FREE_MAIL = {"gmail.com", "yahoo.com", "yahoo.co.id", "hotmail.com", "outlook.com", "live.com",
             "icloud.com", "ymail.com", "rocketmail.com", "aol.com", "proton.me", "protonmail.com"}
SOCIAL_HOSTS = ("facebook.com", "instagram.com", "linktr.ee", "wa.me", "whatsapp.com", "tokopedia.com",
                "shopee.co.id", "bit.ly", "twitter.com", "x.com", "tiktok.com", "youtube.com",
                "linkedin.com", "google.com", "goo.gl", "blogspot.com", "business.site")

HR_LOCAL_RE = re.compile(
    r"(^|[._\-])(hr|hrd|hrga|hrm|sdm)([._\-0-9]|$)|recruit|rekrut|career|karir|karier|jobs?([._\-]|$)|"
    r"loker|lowongan|hiring|talent|people|personalia|vacanc|apply|human|hcm|hc([._\-]|$)|"
    r"karriere|bewerbung|(^|[._\-])stellen", re.I)  # bukan be-stellen@ (pesanan)
CONTACT_LINK_RE = re.compile(r"contact|kontak|hubungi|about|tentang|profil|profile|company", re.I)
CAREER_LINK_RE = re.compile(r"karir|karier|career|jobs?\b|loker|lowongan|recruit|rekrut|vacanc|join|bergabung|hiring", re.I)
PARKED_RE = re.compile(
    r"domain (is|may be) for sale|buy this domain|this domain is parked|hugedomains|sedoparking|"
    r"domain parkir|parked free|domain name is available|account suspended|website is under construction|"
    r"this site can.t be reached|default web site page|apache2 (ubuntu|debian) default page|index of /", re.I)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")


def make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        follow_redirects=True, timeout=httpx.Timeout(10.0, connect=6.0), verify=False,
        headers={"User-Agent": UA, "Accept-Language": "id,en;q=0.8"},
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=30),
    )


def domain_of(url_or_email: str) -> str:
    s = url_or_email.split("@")[-1] if "@" in url_or_email else urllib.parse.urlparse(
        url_or_email if "://" in url_or_email else "http://" + url_or_email).netloc
    s = s.lower().split(":")[0]
    return s[4:] if s.startswith("www.") else s


def is_social(url: str) -> bool:
    host = domain_of(url)
    return any(host == h or host.endswith("." + h) for h in SOCIAL_HOSTS)


def clean_email(e: str):
    e = urllib.parse.unquote(e).split("?")[0].strip().strip(".").lower()
    if "@" not in e or e.endswith(ASSET_EXT) or not EMAIL_RE.fullmatch(e):
        return None
    local, dom = e.rsplit("@", 1)
    if dom in JUNK_DOMAINS or "sentry" in dom or local in JUNK_LOCAL or len(local) > 40:
        return None
    if re.search(r"\d+x\d*$", local) or dom.count(".") > 4:
        return None
    return e


def is_hr_email(e: str) -> bool:
    return bool(HR_LOCAL_RE.search(e.split("@")[0]))


def _cf_decode(hexstr: str) -> str:
    try:
        key = int(hexstr[:2], 16)
        return "".join(chr(int(hexstr[i:i + 2], 16) ^ key) for i in range(2, len(hexstr), 2))
    except ValueError:
        return ""


_A_RE = re.compile(r"""<a\s[^>]*?(?<![\w-])href\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))[^>]*>""", re.I)


def extract(html: str, base_url: str):
    """Ambil email, telepon, link LinkedIn, dan link internal dari satu halaman."""
    emails, phones, links = set(), set(), []
    linkedin = ""
    text = html
    for m in re.finditer(r'data-cfemail="([0-9a-fA-F]+)"', html):
        emails.add(_cf_decode(m.group(1)))
    for m in re.finditer(r"email-protection#([0-9a-fA-F]+)", html):
        emails.add(_cf_decode(m.group(1)))
    for m in EMAIL_RE.finditer(text):
        emails.add(m.group(0))
    for m in OBFUSCATED_RE.finditer(text):
        dom = re.sub(r"\s*[\[\(\{]\s*(?:dot|\.)\s*[\]\)\}]\s*", ".", m.group(2), flags=re.I)
        emails.add(f"{m.group(1)}@{dom}")

    # regex tag <a>, bukan BeautifulSoup: hasil sama, ~20x lebih cepat (parsing HTML dulu memakan CPU terbanyak)
    base_host = domain_of(base_url)
    for m in _A_RE.finditer(html):
        href = htmllib.unescape(m.group(1) or m.group(2) or m.group(3) or "").strip()
        if href.lower().startswith("mailto:"):
            emails.add(href[7:].split("?")[0])
            continue
        if href.lower().startswith("tel:"):
            ph = norm_phone(href[4:])
            if ph:
                phones.add(ph)
            continue
        full = urllib.parse.urljoin(base_url, href)
        if full.startswith("http") and "linkedin.com/company" in full and not linkedin:
            linkedin = full.split("?")[0]
        if full.startswith("http") and domain_of(full) == base_host:
            end = html.find("</a", m.end(), m.end() + 2000)
            inner = html[m.end():end] if end != -1 else ""
            label = " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", inner)).split())[:60]
            links.append((full.split("#")[0], label))

    clean = {c for c in (clean_email(e) for e in emails if e) if c}
    return clean, phones, linkedin, links


_LANG_RE = re.compile(r'<html[^>]*\blang=["\']?([a-zA-Z]{2})|hreflang=["\']?([a-zA-Z]{2})', re.I)


def page_text(html: str, limit: int = 60000) -> str:
    """Teks terlihat (huruf kecil) untuk analisis kata kunci."""
    s = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", html)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = re.sub(r"&nbsp;|&#160;", " ", s)
    return re.sub(r"\s+", " ", s).lower()[:limit]


def page_langs(html: str) -> set:
    return {(a or b).lower() for a, b in _LANG_RE.findall(html[:200000])}


async def _get(client, url):
    try:
        r = await client.get(url)
        ctype = r.headers.get("content-type", "")
        if "html" not in ctype and "text" not in ctype:
            return r, ""
        return r, r.text[:800_000]
    except Exception as e:  # noqa: BLE001
        return e, ""


async def crawl_site(client: httpx.AsyncClient, url: str, max_pages: int = 5) -> dict:
    res = {"checked": False, "alive": None, "parked": False, "social": False, "final_url": "",
           "emails": {}, "phones": set(), "linkedin": "", "careers_url": "", "error": "", "pages": 0,
           "text": "", "langs": set()}
    if not url:
        return res
    if not url.startswith("http"):
        url = "http://" + url
    if is_social(url):
        res["social"] = True
        return res

    res["checked"] = True
    r, html = await _get(client, url)
    if isinstance(r, Exception):
        res["alive"] = False
        res["error"] = type(r).__name__
        return res
    res["final_url"] = str(r.url)
    if r.status_code >= 400 and r.status_code not in (401, 403, 406, 429, 503):
        res["alive"] = False
        res["error"] = f"HTTP {r.status_code}"
        return res
    res["alive"] = True
    if html and (PARKED_RE.search(html[:30000]) or len(re.sub(r"<[^>]+>", "", html).strip()) < 40):
        if PARKED_RE.search(html[:30000]):
            res["parked"] = True
            res["alive"] = False
            res["error"] = "Domain parkir / tidak aktif"
            return res

    def add(emails, ctx):
        for e in emails:
            res["emails"].setdefault(e, set()).add(ctx)

    emails, phones, linkedin, links = extract(html, res["final_url"])
    texts = [page_text(html)]
    res["langs"] |= page_langs(html)
    add(emails, "home")
    res["phones"] |= phones
    res["linkedin"] = linkedin
    res["pages"] = 1

    # pilih halaman kontak/karir untuk ditelusuri
    seen, picks = {res["final_url"].rstrip("/")}, []
    for full, label in links:
        key = full.rstrip("/")
        if key in seen or full.lower().endswith(ASSET_EXT):
            continue
        hay = full.lower() + " " + label.lower()
        kind = "career" if CAREER_LINK_RE.search(hay) else ("contact" if CONTACT_LINK_RE.search(hay) else None)
        if kind:
            seen.add(key)
            picks.append((0 if kind == "career" else 1, full, kind))
    picks.sort()
    picks = picks[: max_pages - 1]
    for _, full, kind in picks:
        if kind == "career" and not res["careers_url"]:
            res["careers_url"] = full

    pages = await asyncio.gather(*[_get(client, u) for _, u, _ in picks])
    for (_, u, kind), (pr, phtml) in zip(picks, pages):
        if phtml:
            res["pages"] += 1
            e2, p2, l2, _ = extract(phtml, u)
            texts.append(page_text(phtml))
            res["langs"] |= page_langs(phtml)
            add(e2, kind)
            res["phones"] |= p2
            res["linkedin"] = res["linkedin"] or l2
    res["text"] = " ".join(texts)
    return res


# ---------------- validasi domain email ----------------
_mx_cache: dict = {}


async def domain_accepts_mail(domain: str):
    """True = punya MX/A, False = domain tidak ada, None = tidak bisa dicek."""
    if domain in FREE_MAIL:
        return True
    if domain in _mx_cache:
        return _mx_cache[domain]
    ok = None
    try:
        ans = await dns.asyncresolver.resolve(domain, "MX", lifetime=5)
        ok = len(ans) > 0
    except dns.resolver.NXDOMAIN:
        ok = False
    except dns.resolver.NoAnswer:
        try:
            await dns.asyncresolver.resolve(domain, "A", lifetime=4)
            ok = True
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            ok = False
        except Exception:  # noqa: BLE001
            ok = None
    except (dns.exception.DNSException, Exception):  # noqa: BLE001
        ok = None
    _mx_cache[domain] = ok
    return ok


# ---------------- relevansi email ----------------
JUNK_HOST_RE = re.compile(r"onmicrosoft\.com$|outlook\.com$|protection\.outlook|sharepoint\.com$|"
                          r"mailchimp|sendgrid|hubspot|zendesk|freshdesk|bounce|wix\.com$", re.I)
MGMT_RE = re.compile(r"^(ceo|cfo|coo|cto|direktur|director|direksi|direction|dirut|presdir|president|board|"
                     r"management|manajemen|geschaeftsfuehrung|geschäftsführung|gf|gl|owner|pemilik|"
                     r"managing|md|corsec|corporate\.?secretary|sekretaris|secretary|sekretariat|vorstand)([._\-0-9]|$)", re.I)
GENERAL_RE = re.compile(r"^(info|contact|kontak|hello|halo|hallo|hi|office|mail|post|admin|enquir|inquir|"
                        r"general|corporate|kantor|cs|customer\.?service|service|kontakt|zentrale|headoffice|"
                        r"reception|rezeption|front\.?office)([._\-0-9]|$)", re.I)
# departemen yang tidak relevan untuk lamaran kerja
IRRELEVANT_RE = re.compile(r"sales|marketing|meeting|mice|event|gruppen|group\.?booking|booking|reserv|"
                           r"billing|invoice|rechnung|accounting|buchhaltung|finance|payment|order|shop|"
                           r"press|presse|media|newsletter|no\.?reply|noreply|donotreply|support|helpdesk|"
                           r"abuse|webmaster|postmaster|privacy|datenschutz|dpo|legal|complian|procure|"
                           r"einkauf|purchas|vendor|partner|ticket|tour|travel|bankett|banquet|spa|fnb|f\.b", re.I)
PERSONAL_RE = re.compile(r"^[a-zà-ÿ]{2,}[._][a-zà-ÿ]{2,}$|^[a-z]\.[a-zà-ÿ]{2,}$", re.I)


def email_role(e: str, ctx: set):
    """Kategori email: hr / mgmt / general / None (tidak relevan)."""
    local = e.split("@")[0]
    if is_hr_email(e):
        return "hr"
    if MGMT_RE.search(local):
        return "mgmt"
    if IRRELEVANT_RE.search(local):
        return None
    if PERSONAL_RE.match(local):
        # email pribadi hanya relevan jika tercantum di halaman karir (kontak rekruter)
        return "hr" if "career" in ctx else None
    if GENERAL_RE.search(local):
        return "general"
    return "hr" if "career" in ctx else None


async def rank_emails(email_ctx: dict, website: str):
    """Saring email yang relevan untuk lamaran kerja.

    Kembalikan (email_lain_relevan, email_utama, email_hr, email_direksi).
    Yang dibuang: alamat sistem (onmicrosoft dll), departemen yang tidak terkait rekrutmen
    (sales, marketing, reservasi, event, …), email pribadi di luar halaman karir, dan email
    non-HRD dari domain lain.
    """
    site_dom = domain_of(website) if website else ""

    common = {"hotel", "hotels", "group", "gruppe", "mail", "email", "online", "berlin", "dresden",
              "jakarta", "indonesia", "germany", "deutschland", "international", "service", "services"}

    def brand_tokens(dom):
        parts = re.split(r"[.\-]", dom.rsplit(".", 1)[0])
        return {t for t in parts if len(t) >= 5 and t not in common}

    site_tokens = brand_tokens(site_dom) if site_dom else set()

    def same_site(dom):
        if not site_dom:
            return False
        if dom == site_dom or dom.endswith("." + site_dom) or site_dom.endswith("." + dom):
            return True
        # merek sama, domain beda (mis. bestwestern-hotel-dresden.de vs hotel-x.bestwestern.de)
        return bool(site_tokens & brand_tokens(dom)) or any(
            t in site_dom.replace("-", "") for t in brand_tokens(dom))

    cands = {}
    for e, ctx in email_ctx.items():
        dom = domain_of(e)
        if JUNK_HOST_RE.search(dom):
            continue
        role = email_role(e, ctx)
        if not role:
            continue
        # domain lain (grup/agensi/dinas): hanya alamat HRD eksplisit (hr@, karriere@, …) yang diterima;
        # email pribadi atau umum dari domain lain diabaikan
        if site_dom and not same_site(dom) and dom not in FREE_MAIL and not (role == "hr" and is_hr_email(e)):
            continue
        cands[e] = role
    if not cands:
        return [], "", "", ""

    checks = await asyncio.gather(*[domain_accepts_mail(domain_of(e)) for e in cands])
    valid = [e for e, ok in zip(cands, checks) if ok is not False]

    def score(e):
        s = 0
        dom = domain_of(e)
        if same_site(dom):
            s += 5
        if dom in FREE_MAIL:
            s -= 1
        if is_hr_email(e):
            s += 3  # alamat HRD eksplisit di atas kontak rekruter pribadi
        if "career" in email_ctx[e]:
            s += 1
        if "contact" in email_ctx[e] or "listing" in email_ctx[e]:
            s += 1
        return -s

    valid.sort(key=score)
    hr = [e for e in valid if cands[e] == "hr"]
    mgmt = [e for e in valid if cands[e] == "mgmt"]
    general = [e for e in valid if cands[e] == "general"]
    email_hr = hr[0] if hr else ""
    email_mgmt = mgmt[0] if mgmt else ""
    primary = general[0] if general else ""
    others = [e for e in valid if e not in (email_hr, email_mgmt, primary)]
    return others, primary, email_hr, email_mgmt
