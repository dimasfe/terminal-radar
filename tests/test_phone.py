"""Nomor lokal hanya diberi +62 di Indonesia. Jalankan: .venv\Scripts\python tests\test_phone.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.utils import norm_phone, phone_cc  # noqa: E402

assert phone_cc(-6.2, 106.8) == "62" and phone_cc(51.22, 6.77) is None   # Jakarta / Düsseldorf
assert norm_phone("0211 1234567", phone_cc(51.22, 6.77)) == "02111234567"  # Jerman: tetap lokal, bukan +62
assert norm_phone("021-5551234", "62") == "+62215551234"
assert norm_phone("+49 211 1234567") == "+492111234567"
assert norm_phone("0049 211 1234567") == "+492111234567"
assert norm_phone("62 21 5551234", "62") == "+62215551234"
print("ok test_phone")
