# terminal-radar

**Sonar Scrapper** — v2.1.0
Made by **Dimas Febrian Elvianto** · © 2026 [fors.cube](https://www.instagram.com/fors.cube/)

Pick a point on the map, set a radius, and press **START SCAN**. terminal-radar sweeps the area like a submarine's
sonar and collects the companies located there: name, phone, email (an **HR email** is searched for first), address,
Google Maps link, sector, and an estimated number of employees. Companies that look fake or are no longer active are
dropped; the rest are sent automatically to **Google Sheets**, one tab per sector.

The long-term goal is a clean list of HR contacts for an automatic CV-sending module.

---

## Running

```bat
run.bat
```

On first start, `run.bat` creates a virtualenv, installs the dependencies, and opens `http://127.0.0.1:8000`.
After updating files, close the server window, run `run.bat` again, and press **Ctrl+F5** in the browser.

Manual setup:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn backend.app:app --port 8000
```

Tests: run each file in `tests\` with `.venv\Scripts\python`, for example `.venv\Scripts\python tests\test_enrich.py`.

Interface language: English (default), Bahasa Indonesia, or Deutsch, selected in the bottom-left corner. Google Sheets
tab and column names do not change with the language.

Requires Python 3.11 or newer. The optional `TR_DATA_DIR` variable moves the data folder elsewhere.

## Quick workflow

1. **Location**: search for a place, click the map, or drag the center point. Radius 0.5–50 km.
2. **Sector**: pick chips in the **COMPANY** group. Hotel & F&B has a sub-category dropdown.
3. **Filters**: minimum legitimacy score (default 45), company size, scope (international/national), email/HR email required.
4. **Scan**: the Signal Log shows every step. Results appear right away in the table, on the map, in the local history, and in Google Sheets.
5. **Export**: the **Export ▾** button → `.csv`, `.xls`, `.xlsx`, or `.pdf`.

## Map markers

The full explanation is behind the **ⓘ Marker legend** button on the map legend.

| Marker | Meaning |
|---|---|
| Grey / blue / green / orange dot | Size Micro / Small / Medium / Large |
| Pulsing ring | New result from this scan |
| Dot with ✓ | Already recorded in Google Sheets |
| Hollow ring | Found before, not yet in Sheets |
| Purple shade | Area that has already been scanned |
| White outline | HR email found |

## Data sources

| Source | Status | Notes |
|---|---|---|
| **OpenStreetMap** (Overpass API) | Active | Free, no key. Many places in OSM have no contact details, so some will be rejected. If a server is busy, the app switches to another mirror. |
| **Google Places API (New)** | Hidden | The code is still there (`sources/google_places.py`). Paid per call. |

## Google Sheets

A 10-step guide is in **⚙ Settings → setup guide**. In short:

1. Google Cloud Console → enable the **Google Sheets API** and **Google Drive API**.
2. Create a **Service Account** → Keys → *Add key* → JSON → save it as `credentials/service_account.json`.
   This file is secret: never share or commit it.
3. Share the spreadsheet with the service account email as **Editor**. Leave *General access* on **Restricted**.
4. Paste the spreadsheet URL in Settings → **Test connection**.

Writing rules:

- One tab per sector; tabs are created automatically with a bold header, Book Antiqua font, and a frozen header row.
- Existing data is **never overwritten**. Duplicates are recognised by `ID Sumber` (source ID), or by the same name within 150 m.
- **Branches** (same name, domain, LinkedIn, or careers page) are inserted as a new row directly below their parent.
- The **Skala**, **Estimasi Karyawan** and **Status Lamaran** columns are dropdowns.
- The Sheets API is free; if the per-minute quota is hit, the app waits and retries.

Tab and column names stay in Indonesian (for example `Nama Perusahaan`, `ID Sumber`) whatever the interface language,
so existing sheets keep working.

`ID Sumber`: `osm:n123` = OSM node 123 (`w` = way, `r` = relation). This column prevents duplicates, so do not edit it.

## Scoring

**Legitimacy score 0–100.** A company is rejected outright if it is marked closed/inactive, has no contact at all,
or its website is down/a parked domain with no other contact. The rest are scored on phone, a working website,
a valid email (DNS MX check), reviews, and address completeness.
Colors: green 70+ (credible), yellow 50–69 (fair, worth checking), red < 50 (doubtful).

**Size** (an estimate, not official data): Micro 1–10, Small 11–50, Medium 51–250, Large 250+.

**Scope** is derived from the website text (English, German, Indonesian), based on one question: does the company
hire foreign workers?

| Label | Evidence |
|---|---|
| International | visa sponsorship, relocation, EU Blue Card, English as working language |
| International (indication) | offices in many countries, multilingual site, foreign-owned (PMA) |
| National | Indonesian citizenship required, German C1 required, "cannot sponsor visa" |
| National (indication) | website analysed, no sign of hiring foreign workers |
| Unknown | no website |

**Emails** kept are only HR/recruiting, management, and general contact addresses. Sales, reservation, marketing,
system and personal addresses are dropped.

## Structure

```
backend/
  app.py            FastAPI: API endpoints + serves the UI
  pipeline.py       scan flow, SSE streaming to the browser
  sources/osm.py    OpenStreetMap / Overpass (mirrors + retry)
  sources/google_places.py   Google Places (hidden)
  enrich.py         website crawler, email filter, MX check
  intl.py           international / national classification
  scoring.py        legitimacy score & size estimate
  sectors.py        sector definitions & classification
  sheets.py         writing to Google Sheets
  export.py         CSV / XLS / XLSX / PDF export
  db.py             SQLite: companies + scans
  version.py        version, changelog
  config.py, utils.py
frontend/           index.html, style.css, app.js (Leaflet), i18n.js + i18n-html.js (EN/ID/DE), disclaimer.html
tests/              assert-based tests, no network needed
tools/docs/         documentation generator (build.bat), diagrams, screenshots
data/               companies.db, settings.json            (local only, not in the repository)
credentials/        service_account.json (secret)          (local only, not in the repository)
docs/               generated DOCX/PDF documentation       (local only, not in the repository)
```

## Documentation

Generated into the `docs/` folder (in Indonesian):

- `terminal-radar_Panduan-Penggunaan-v<version>` — user guide with screenshots.
- `terminal-radar_Dokumentasi-Lengkap-v<version>` — features, data rules, changelog, references.
- `terminal-radar_Dokumentasi-Teknis-v<version>` — technical notes per script, with flowcharts and an ERD.

`docs/` holds only the latest version; older versions are moved to `docs/history/`. The documents are not committed
to this repository. To build them, run `tools/docs/build.bat` (see [tools/docs/README.md](tools/docs/README.md)).

## Changelog

| Version | Changes |
|---|---|
| 2.1.0 | Three languages (EN default, ID, DE), Disclaimer page, local phone numbers outside Indonesia no longer get +62 |
| 2.0.8 | Scan summary pop-up stays for 9 seconds |
| 2.0.7 | Final sector is always one of the selected sectors (no more unselected Manufacturing/Energy tabs) |
| 2.0.6 | Contact analysis ~4× faster (obfuscated-email regex fixed, BeautifulSoup replaced by an `<a>` tag regex, 30 in parallel), progress count in the HUD |
| 2.0.5 | Large radius / all sectors no longer returns 0 results: bbox query, radius expanded step by step, Overpass errors shown clearly |
| 2.0.4 | History no longer capped at 2,000, large radius no longer freezes the server, shared hosting is not a branch group, manual push endpoint removed |
| 2.0.3 | Results saved even when a scan is stopped, crawled links http/https only, exports safe from Excel formulas, server accepts localhost only |
| 2.0.2 | bestellen@ is not an HR email, Export menu opens upwards when the panel is short, email filter tests |
| 2.0.1 | fors.cube copyright (Instagram link), Sonar Scrapper tagline, Export menu opens downwards, German HR emails (karriere/bewerbung/stellen) |
| 2.0.0 | Rebrand to terminal-radar, Marker legend panel, 4 export formats, manual Sheets button removed, clear history, version number |
| 1.5.0 | Scanned-area shading, Sheets status markers on the map |
| 1.4.0 | Sheets dropdowns, Book Antiqua, frozen header, setup guide, Google Maps hidden |
| 1.3.0 | COMPANY sector group, email filter, one tab per sector, branches below their parent |
| 1.2.0 | International / national classification |
| 1.1.0 | Key-free OSM map, timer, score filter |
| 1.0.0 | First release |

## Ethics

Use this data only for reasonable job applications. When the CV-sending module is built, send personal emails at a
reasonable pace. Mass emails with identical content easily end up as spam and can breach data protection law
(GDPR in the EU, UU PDP in Indonesia). The crawler only opens a few public pages per website, but it does not read
robots.txt yet.

The legal details (GDPR/DSGVO, BDSG, UWG, UU PDP, UU ITE, ePrivacy, ODbL) are on the **Disclaimer** page
(`frontend/disclaimer.html`, linked in the bottom-left corner of the app).

## License

[MIT](LICENSE) © 2026 Dimas Febrian Elvianto (fors.cube)

---

terminal-radar v2.1.0 · Dimas Febrian Elvianto · © 2026 [fors.cube](https://www.instagram.com/fors.cube/)
