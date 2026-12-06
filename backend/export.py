"""Ekspor hasil ke CSV, XLS (Excel 97-2003), XLSX, dan PDF."""
import csv
import io
from pathlib import Path

from .version import APP_NAME, COPYRIGHT, VERSION
from .utils import now_str

SIZE_RANGE = {"Mikro": "1–10 karyawan", "Kecil": "11–50 karyawan",
              "Menengah": "51–250 karyawan", "Besar": "250+ karyawan"}

COLUMNS = [
    ("name", "Nama Perusahaan", 34), ("sector", "Sektor", 20), ("category", "Kategori", 18),
    ("scope", "Cakupan", 20), ("accepts_foreign", "Terima Pekerja Asing", 14),
    ("phone", "Telepon", 18), ("email", "Email Utama", 28), ("email_hr", "Email HRD", 28),
    ("email_mgmt", "Email Direksi", 28), ("emails", "Email Lain (relevan)", 30),
    ("address", "Alamat", 40), ("maps_url", "Google Maps", 30), ("website", "Website", 28),
    ("linkedin", "LinkedIn", 28), ("careers_url", "Halaman Karir", 28), ("group_note", "Catatan Grup", 30),
    ("rating", "Rating", 8), ("reviews", "Jumlah Review", 10), ("size_label", "Skala", 11),
    ("employee_estimate", "Estimasi Karyawan", 16), ("legit_score", "Skor Legitimasi", 10),
    ("distance_km", "Jarak (km)", 9), ("source", "Sumber", 16), ("lat", "Latitude", 11),
    ("lon", "Longitude", 11), ("scanned_at", "Tanggal Scan", 16), ("id", "ID Sumber", 22),
]
PDF_COLUMNS = [("name", "Perusahaan"), ("sector", "Sektor"), ("size_label", "Skala"), ("scope", "Cakupan"),
               ("phone", "Telepon"), ("email_hr", "Email HRD"), ("email", "Email Utama"),
               ("address", "Alamat"), ("legit_score", "Skor")]

FONT_DIR = Path("C:/Windows/Fonts")


def _val(c: dict, key: str):
    v = c.get(key)
    if key == "employee_estimate":
        return SIZE_RANGE.get(c.get("size_label"), v or "")
    if key == "accepts_foreign":
        return {True: "Ya", False: "Tidak/Belum terbukti"}.get(v, "")
    if isinstance(v, list):
        return "; ".join(str(x) for x in v)
    return "" if v is None else v


def _no_formula(v):
    """Teks dari internet yang diawali = + - @ dibaca Excel sebagai rumus; awali dengan ' agar jadi teks."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v


def to_csv(rows: list) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([h for _, h, _ in COLUMNS])
    for c in rows:
        w.writerow([_no_formula(_val(c, k)) for k, _, _ in COLUMNS])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")  # BOM agar Excel membaca UTF-8


def to_xlsx(rows: list) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    wb = Workbook()
    ws = wb.active
    ws.title = "terminal-radar"
    ws.append([h for _, h, _ in COLUMNS])
    for c in rows:
        ws.append([_val(c, k) for k, _, _ in COLUMNS])
    body_font, head_font = Font(name="Book Antiqua", size=10), Font(name="Book Antiqua", size=10, bold=True)
    for r_i, row in enumerate(ws.iter_rows(), start=1):
        for cell in row:
            cell.font = head_font if r_i == 1 else body_font
            if cell.data_type == "f":  # openpyxl menganggap teks "=..." sebagai rumus
                cell.data_type = "s"
            if r_i == 1:
                cell.alignment = Alignment(vertical="center")
    for i, (_, _, width) in enumerate(COLUMNS, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def to_xls(rows: list) -> bytes:
    import xlwt
    wb = xlwt.Workbook(encoding="utf-8")
    ws = wb.add_sheet("terminal-radar")
    head = xlwt.easyxf("font: name Book Antiqua, bold on, height 200")
    body = xlwt.easyxf("font: name Book Antiqua, height 200")
    for i, (_, h, width) in enumerate(COLUMNS):
        ws.write(0, i, h, head)
        ws.col(i).width = 256 * width
    for r, c in enumerate(rows[:65000], start=1):  # batas format .xls: 65.536 baris
        for i, (k, _, _) in enumerate(COLUMNS):
            v = _val(c, k)
            ws.write(r, i, v[:32000] if isinstance(v, str) else v, body)
    ws.set_panes_frozen(True)
    ws.set_horz_split_pos(1)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def to_pdf(rows: list) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

    regular, bold = "Times-Roman", "Times-Bold"
    try:
        pdfmetrics.registerFont(TTFont("BookAntiqua", str(FONT_DIR / "BKANT.TTF")))
        pdfmetrics.registerFont(TTFont("BookAntiqua-Bold", str(FONT_DIR / "ANTQUAB.TTF")))
        regular, bold = "BookAntiqua", "BookAntiqua-Bold"
    except Exception:  # noqa: BLE001 — font tidak ada (bukan Windows): pakai Times
        pass

    cell = ParagraphStyle("cell", fontName=regular, fontSize=7.5, leading=9)
    head = ParagraphStyle("head", fontName=bold, fontSize=8, leading=10)
    title = ParagraphStyle("title", fontName=bold, fontSize=14, leading=18)
    meta = ParagraphStyle("meta", fontName=regular, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))

    def esc(s):
        return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    data = [[Paragraph(h, head) for _, h in PDF_COLUMNS]]
    for c in rows:
        data.append([Paragraph(esc(_val(c, k)), cell) for k, _ in PDF_COLUMNS])
    widths = [m * mm for m in (46, 30, 18, 26, 26, 40, 40, 39, 12)]
    table = LongTable(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e9eef5")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#333333")),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(regular, 7.5)
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.drawString(12 * mm, 8 * mm, f"{APP_NAME} v{VERSION} · {COPYRIGHT}")
        canvas.drawRightString(landscape(A4)[0] - 12 * mm, 8 * mm, f"Halaman {doc.page}")
        canvas.restoreState()

    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=12 * mm, bottomMargin=14 * mm, title="terminal-radar export")
    story = [Paragraph("Daftar Perusahaan — terminal-radar", title),
             Paragraph(f"Diekspor {now_str()} · {len(rows)} perusahaan", meta), Spacer(1, 6), table]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()


FORMATS = {
    "csv": (to_csv, "text/csv; charset=utf-8"),
    "xls": (to_xls, "application/vnd.ms-excel"),
    "xlsx": (to_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "pdf": (to_pdf, "application/pdf"),
}
