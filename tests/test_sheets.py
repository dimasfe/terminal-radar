"""Tes kunci grup Sheets (cabang vs perusahaan lain). Jalankan: .venv\Scripts\python tests\test_sheets.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.sheets import group_keys  # noqa: E402


def web(url):
    return {k for k in group_keys("x", url, "", "") if k.startswith("w:")}


# satu jaringan = satu domain → cabang
assert web("https://www.bestwestern.de/hotel-a") == web("https://bestwestern.de/hotel-b") == {"w:bestwestern.de"}
assert web("http://example.co.id") == web("https://shop.example.co.id/") == {"w:example.co.id"}
# hosting bersama / sosial → bukan kunci grup
for u in ("https://a.wixsite.com/a", "https://b.wordpress.com", "https://c.webnode.com", "https://sites.google.com/view/d",
          "https://kopi.business.site", "https://x.blogspot.com", "https://instagram.com/cafe"):
    assert web(u) == set(), u
# LinkedIn / halaman karir yang sama → cabang
a = group_keys("Hotel A", "", "https://www.linkedin.com/company/acme/", "https://acme.com/careers")
b = group_keys("Hotel B", "", "https://linkedin.com/company/acme", "http://www.acme.com/careers/")
assert {"l:linkedin.com/company/acme", "c:acme.com/careers"} <= (a & b), (a, b)
print("ok: kunci grup Sheets")
