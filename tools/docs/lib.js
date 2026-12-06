// Pembangun dokumen terminal-radar — helper bersama (docx-js)
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Header, Footer,
  AlignmentType, LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, PageNumber,
  PageBreak, TableOfContents, TabStopType, VerticalAlign,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const SHOTS = path.join(__dirname, "shots");
const DIAG = path.join(__dirname, "diagrams");
const OUT = path.join(ROOT, "docs");

// identitas & catatan perubahan dibaca langsung dari backend/version.py (satu sumber kebenaran)
function readVersion() {
  const py = fs.existsSync(path.join(ROOT, ".venv", "Scripts", "python.exe"))
    ? path.join(ROOT, ".venv", "Scripts", "python.exe") : "python";
  const code = "import json,runpy;v=runpy.run_path('backend/version.py');print(json.dumps(v['info']()))";
  return JSON.parse(require("child_process").execFileSync(py, ["-c", code], { cwd: ROOT, encoding: "utf-8" }));
}
const INFO = readVersion();
const BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"];
const tglIndo = (iso) => { const [y, m, d] = iso.split("-").map(Number); return `${d} ${BULAN[m - 1]} ${y}`; };

const FONT = "Book Antiqua";
const MONO = "Consolas";
const INK = "1F2328";
const MUTED = "6B6F76";
const ACCENT = "0A7A55";      // hijau sonar, versi cetak
const RULE = "C9CED6";
const CONTENT_W = 9638;       // A4, margin 2 cm
const META = {
  app: INFO.name, tagline: INFO.tagline, version: INFO.version, date: tglIndo(INFO.released), author: INFO.author,
  copyright: INFO.copyright, copyrightUrl: (INFO.copyright_url || "").replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, ""),
};

// ---------- teks ----------
// markup mini: **tebal**, `kode`, _miring_
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|`[^`]+`|(?<![\w])_[^_]+_(?![\w]))/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith("`")) out.push(new TextRun({ text: t.slice(1, -1), font: MONO, size: 18, color: "3B3F45", ...base }));
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}
const P = (text, opts = {}) => new Paragraph({ children: runs(text, opts.run || {}), ...opts.para });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const brk = () => new Paragraph({ children: [new PageBreak()] });
const gap = (pt = 6) => new Paragraph({ spacing: { before: 0, after: pt * 20 }, children: [] });

let listInstance = 0;
const bullets = (items, level = 0) => items.map((t) => new Paragraph({
  numbering: { reference: "dash", level }, children: runs(t), spacing: { after: 60 } }));
function steps(items) {
  const inst = ++listInstance;
  return items.map((t) => new Paragraph({
    numbering: { reference: "steps", level: 0, instance: inst }, children: runs(t), spacing: { after: 60 } }));
}

// ---------- tabel ----------
const thin = { style: BorderStyle.SINGLE, size: 4, color: RULE };
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
function cellParas(v, opts) {
  const arr = Array.isArray(v) ? v : [v];
  return arr.map((t) => new Paragraph({ spacing: { before: 0, after: 20 },
    children: runs(String(t), opts) }));
}
function table(headers, rows, widths) {
  const total = widths.reduce((a, b) => a + b, 0);
  const mk = (v, w, head) => new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders: { top: head ? { style: BorderStyle.SINGLE, size: 10, color: INK } : none,
      bottom: head ? { style: BorderStyle.SINGLE, size: 6, color: INK } : thin, left: none, right: none },
    shading: head ? { fill: "F1F3F5", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 90, right: 90 },
    children: cellParas(v, head ? { bold: true, size: 19 } : { size: 19 }),
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: headers.map((h, i) => mk(h, widths[i], true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((v, i) => mk(v, widths[i], false)) }))],
  });
}

// kotak "catatan lapangan": garis hijau tebal di kiri, tanpa kotak penuh
function note(label, text) {
  const paras = (Array.isArray(text) ? text : [text]);
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [CONTENT_W],
    rows: [new TableRow({ children: [new TableCell({
      width: { size: CONTENT_W, type: WidthType.DXA },
      borders: { left: { style: BorderStyle.SINGLE, size: 24, color: ACCENT }, top: none, bottom: none, right: none },
      shading: { fill: "F4F8F6", type: ShadingType.CLEAR, color: "auto" },
      margins: { top: 100, bottom: 100, left: 200, right: 160 },
      children: [new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: label.toUpperCase(), bold: true,
        size: 16, color: ACCENT, characterSpacing: 40 })] }),
      ...paras.map((t) => new Paragraph({ spacing: { after: 40 }, children: runs(t) }))],
    })] })],
  });
}

// ---------- gambar ----------
let figNo = 0;
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}
function figure(file, caption, { width = 6.4, maxH = 8.6 } = {}) {
  const { w, h, data } = pngSize(file);
  let wi = width, hi = width * h / w;
  if (hi > maxH) { hi = maxH; wi = maxH * w / h; }
  figNo += 1;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40 }, keepNext: true,
      children: [new ImageRun({ type: "png", data, transformation: { width: Math.round(wi * 96), height: Math.round(hi * 96) },
        altText: { title: caption, description: caption, name: path.basename(file) } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
      children: [new TextRun({ text: `Gambar ${figNo}  `, bold: true, size: 17, color: MUTED }),
        new TextRun({ text: caption, italics: true, size: 17, color: MUTED })] }),
  ];
}
const shot = (name, caption, o) => figure(path.join(SHOTS, name + ".png"), caption, o);
const diag = (name, caption, o) => figure(path.join(DIAG, name + ".png"), caption, o);

// ---------- halaman depan ----------
function cover(docTitle, subtitle, audience) {
  const line = (t, o = {}) => new Paragraph({ spacing: { after: o.after ?? 80 }, alignment: o.align,
    children: [new TextRun({ text: t, font: o.font || FONT, size: o.size || 20, bold: o.bold, color: o.color || INK,
      characterSpacing: o.cs })] });
  return [
    gap(60),
    line("> terminal-radar_", { font: MONO, size: 22, color: ACCENT, after: 360 }),
    line(docTitle, { size: 52, bold: true, after: 120 }),
    line(subtitle, { size: 24, color: MUTED, after: 480 }),
    new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: INK, space: 1 } }, spacing: { after: 240 }, children: [] }),
    metaTable([
      ["Aplikasi", `${META.app} — ${META.tagline}`],
      ["Versi aplikasi", `v${META.version}`],
      ["Penyusun", META.author],
      ["Hak cipta", `${META.copyright} (${META.copyrightUrl})`],
      ["Tanggal", META.date],
      ["Untuk", audience],
    ]),
    gap(200),
    line(META.copyright, { size: 18, color: MUTED }),
    brk(),
  ];
}
function metaTable(rows) {
  const w = [2200, CONTENT_W - 2200];
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: w,
    rows: rows.map(([k, v]) => new TableRow({ children: [
      new TableCell({ width: { size: w[0], type: WidthType.DXA }, borders: { top: none, bottom: none, left: none, right: none },
        margins: { top: 50, bottom: 50, left: 0, right: 100 },
        children: [new Paragraph({ children: [new TextRun({ text: k.toUpperCase(), size: 16, color: MUTED, characterSpacing: 30 })] })] }),
      new TableCell({ width: { size: w[1], type: WidthType.DXA }, borders: { top: none, bottom: none, left: none, right: none },
        margins: { top: 50, bottom: 50, left: 0, right: 0 },
        children: [new Paragraph({ children: [new TextRun({ text: v, size: 20 })] })] }),
    ] })),
  });
}
function tocBlock() {
  return [
    new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Daftar Isi", font: FONT, size: 40, bold: true })] }),
    new TableOfContents("Daftar Isi", { hyperlink: true, headingStyleRange: "1-2" }),
    brk(),
  ];
}

// ---------- catatan perubahan & referensi ----------
const CHANGELOG = INFO.changelog.map((c) => [c.version, c.title, c.items]);
function changelogSection(h1) {
  return [
    H1(h1),
    P("Daftar ini diambil langsung dari `backend/version.py`, sama persis dengan yang tampil di web. Nomor versi yang sedang berjalan selalu terlihat di pojok kiri bawah aplikasi. Klik nomor itu untuk membuka catatan ini langsung di web."),
    P("Dokumen ini selalu mengikuti versi aplikasi. Nama filenya memuat nomor versi, misalnya `-v2.0.1`. Dokumen versi sebelumnya disimpan di folder `docs/history`."),
    table(["Versi", "Tema", "Perubahan"], CHANGELOG.map(([v, t, items]) => [`**${v}**`, t, items.map((x) => "– " + x)]),
      [1000, 2100, CONTENT_W - 3100]),
  ];
}
const REFS = [
  ["FastAPI", "Dokumentasi resmi FastAPI.", "https://fastapi.tiangolo.com/"],
  ["Uvicorn", "ASGI server untuk Python.", "https://www.uvicorn.org/"],
  ["Pydantic", "Validasi data dan model request.", "https://docs.pydantic.dev/"],
  ["HTTPX", "Klien HTTP async untuk Python.", "https://www.python-httpx.org/"],
  ["dnspython", "Resolver DNS, dipakai untuk cek MX.", "https://dnspython.readthedocs.io/"],
  ["gspread", "Klien Python untuk Google Sheets.", "https://docs.gspread.org/"],
  ["Google Sheets API v4", "Referensi REST: batchUpdate, data validation, gridProperties.", "https://developers.google.com/sheets/api/reference/rest"],
  ["Google Cloud IAM", "Ikhtisar service account.", "https://cloud.google.com/iam/docs/service-account-overview"],
  ["Overpass API", "Wiki OpenStreetMap: Overpass API dan Overpass QL.", "https://wiki.openstreetmap.org/wiki/Overpass_API"],
  ["OSM Map Features", "Daftar tag OpenStreetMap (office, amenity, tourism, dll.).", "https://wiki.openstreetmap.org/wiki/Map_features"],
  ["Nominatim Usage Policy", "Aturan pemakaian geocoding OSM.", "https://operations.osmfoundation.org/policies/nominatim/"],
  ["OSM Tile Usage Policy", "Aturan pemakaian tile peta OSM.", "https://operations.osmfoundation.org/policies/tiles/"],
  ["Leaflet 1.9", "Referensi API peta interaktif.", "https://leafletjs.com/reference.html"],
  ["Google Places API (New)", "Text Search dan field mask.", "https://developers.google.com/maps/documentation/places/web-service/text-search"],
  ["SQLite UPSERT", "Sintaks INSERT … ON CONFLICT.", "https://www.sqlite.org/lang_upsert.html"],
  ["MDN: Server-sent events", "Dasar streaming event satu arah ke browser.", "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events"],
  ["Movable Type Scripts", "Rumus haversine untuk jarak dua koordinat.", "https://www.movable-type.co.uk/scripts/latlong.html"],
  ["openpyxl", "Penulisan file .xlsx.", "https://openpyxl.readthedocs.io/"],
  ["xlwt", "Penulisan file .xls (Excel 97–2003).", "https://xlwt.readthedocs.io/"],
  ["ReportLab", "Pembuatan PDF dari Python.", "https://docs.reportlab.com/"],
  ["Mermaid", "Penggambar flowchart dan ERD di dokumen ini.", "https://mermaid.js.org/"],
  ["UU No. 27 Tahun 2022", "Pelindungan Data Pribadi (Republik Indonesia).", "https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022"],
];
function refsSection(h1, filter) {
  const list = filter ? REFS.filter((r) => filter.includes(r[0])) : REFS;
  return [
    H1(h1),
    P("Sumber yang dibaca selama aplikasi ini dibuat. Semua tautan diakses pada Desember 2026."),
    ...list.map(([n, d, u], i) => new Paragraph({ spacing: { after: 80 }, indent: { left: 440, hanging: 440 },
      children: [new TextRun({ text: `[${String(i + 1).padStart(2, "0")}]\t`, color: MUTED }), new TextRun({ text: n, bold: true }),
        new TextRun({ text: `. ${d} ` }), new TextRun({ text: u, font: MONO, size: 17, color: ACCENT })],
      tabStops: [{ type: TabStopType.LEFT, position: 440 }] })),
  ];
}

// ---------- dokumen ----------
function build(docTitle, shortTitle, children, file) {
  const doc = new Document({
    creator: META.author, title: `${META.app} — ${docTitle}`, description: `${docTitle} v${META.version}`,
    styles: {
      default: { document: { run: { font: FONT, size: 20, color: INK }, paragraph: { spacing: { after: 120, line: 276 } } } },
      paragraphStyles: [
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: FONT, size: 40, bold: true, color: INK },
          paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0,
            border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: RULE, space: 4 } } } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: FONT, size: 32, bold: true, color: INK },
          paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 1 } },
        { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: FONT, size: 22, bold: true, color: ACCENT },
          paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 2 } },
      ],
    },
    numbering: { config: [
      { reference: "dash", levels: [
        { level: 0, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 400, hanging: 260 } } } },
        { level: 1, format: LevelFormat.BULLET, text: "·", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 800, hanging: 260 } } } }] },
      { reference: "steps", levels: [
        { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 440, hanging: 340 } } } }] },
    ] },
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1200, left: 1134, right: 1134 } },
        titlePage: true },
      headers: {
        default: new Header({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: CONTENT_W }],
          border: { bottom: { style: BorderStyle.SINGLE, size: 2, color: RULE, space: 4 } },
          children: [new TextRun({ text: `${META.app}  /  ${shortTitle}`, size: 16, color: MUTED }),
            new TextRun({ text: `\tv${META.version}`, size: 16, color: MUTED, font: MONO })] })] }),
        first: new Header({ children: [new Paragraph({ children: [] })] }),
      },
      footers: {
        default: new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: CONTENT_W }],
          children: [new TextRun({ text: `${META.author}  ·  ${META.copyright}`, size: 16, color: MUTED }),
            new TextRun({ children: ["\thal. ", PageNumber.CURRENT], size: 16, color: MUTED })] })] }),
        first: new Footer({ children: [new Paragraph({ children: [] })] }),
      },
      children,
    }],
  });
  file = file.replace(/\.docx$/, `-v${META.version}.docx`);
  return Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(path.join(OUT, file), buf); console.log("ok", file); });
}

module.exports = { P, H1, H2, H3, brk, gap, bullets, steps, table, note, shot, diag, cover, tocBlock, changelogSection,
  refsSection, build, META, CONTENT_W, runs, Paragraph, TextRun, resetFig: () => { figNo = 0; } };
