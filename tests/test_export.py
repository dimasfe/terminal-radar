"""Tes ekspor: teks dari internet tidak boleh jadi rumus Excel. Jalankan: .venv\Scripts\python tests\test_export.py"""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpyxl import load_workbook  # noqa: E402
from backend.export import to_csv, to_xlsx  # noqa: E402

row = {"name": '=HYPERLINK("http://evil/","klik")', "phone": "+4930123", "email": "info@x.de"}

ws = load_workbook(io.BytesIO(to_xlsx([row]))).active
assert ws["A2"].data_type == "s" and ws["A2"].value == row["name"], ws["A2"].value

csv = to_csv([row]).decode("utf-8-sig")
assert "'=HYPERLINK" in csv and "'+4930123" in csv and ",info@x.de," in csv, csv
print("ok: ekspor aman dari rumus")
