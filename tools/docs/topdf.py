"""Word (COM): perbarui daftar isi & field, simpan, lalu ekspor PDF.  Pakai: python topdf.py <versi>"""
import os
import sys
from pathlib import Path

import win32com.client as w

NAMES = ["Panduan-Penggunaan", "Dokumentasi-Lengkap", "Dokumentasi-Teknis"]
DOCS = Path(__file__).resolve().parents[2] / "docs"


def convert(version: str):
    word = w.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        for n in NAMES:
            base = DOCS / f"terminal-radar_{n}-v{version}"
            doc = word.Documents.Open(str(base) + ".docx")
            for t in doc.TablesOfContents:
                t.Update()
            doc.Fields.Update()
            for t in doc.TablesOfContents:  # nomor halaman bisa bergeser setelah field diperbarui
                t.Update()
            doc.Save()
            doc.ExportAsFixedFormat(str(base) + ".pdf", 17, False, 0, 0, 1, 1, 0, True, True, 1)
            print("ok", n, doc.ComputeStatistics(2), "halaman", flush=True)
            doc.Close(False)
    finally:
        word.Quit()


if __name__ == "__main__":
    convert(sys.argv[1])
