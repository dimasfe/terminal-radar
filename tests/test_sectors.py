"""Sektor hasil harus salah satu sektor yang dipilih user. Jalankan: .venv\Scripts\python tests\test_sectors.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.sectors import classify  # noqa: E402

tags = {"craft": "confectionery", "shop": "confectionery", "man_made": "works"}
name = "Werksverkauf und Besucherzentrum Dr. Quendt"
assert classify(name, None, tags, "hospitality")[0] == "Manufaktur & Industri"  # tanpa batas: sektor lain bisa menang
assert classify(name, None, tags, "hospitality", allowed=["hospitality", "teknologi"])[0] == "Hotel & F&B"
assert classify("Zeche X", None, {}, "teknologi", allowed=["teknologi"])[0] == "IT & Teknologi"  # skor 0 → kembali ke hint
print("ok test_sectors")
