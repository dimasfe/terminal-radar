"""Tes penyaring email HRD. Jalankan: .venv\Scripts\python tests\test_enrich.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.enrich import email_role, is_hr_email  # noqa: E402

HR = ["hr@x.de", "hrd@x.co.id", "jobs@x.de", "karir@x.co.id", "recruitment@x.com",
      "karriere@x.de", "bewerbung@x.de", "stellen@x.de", "stellenangebote@x.de", "info.stellen@x.de"]
NOT_HR = ["bestellen@pizzeria.de", "vorstellen@x.de", "bestellung@x.de", "sales@x.de", "info@x.de", "ceo@x.de"]

for e in HR:
    assert is_hr_email(e), f"harus HRD: {e}"
for e in NOT_HR:
    assert not is_hr_email(e), f"bukan HRD: {e}"
assert email_role("bestellen@pizzeria.de", set()) is None
assert email_role("info@x.de", set()) == "general"
assert email_role("ceo@x.de", set()) == "mgmt"
print(f"ok: {len(HR) + len(NOT_HR) + 3} cek lolos")
