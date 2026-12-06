"""Ambil 15 screenshot terminal-radar untuk panduan. Butuh server demo di port 8766 (build.py --shots menyalakannya)."""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "shots"
OUT.mkdir(parents=True, exist_ok=True)
URL = "http://127.0.0.1:8766/"


def shot(page, name, **kw):
    page.wait_for_timeout(700)
    page.screenshot(path=str(OUT / f"{name}.png"), **kw)
    print("ok", name, flush=True)


def wait_done(page, timeout=420):
    page.wait_for_function("state.scanning === true", timeout=15000)
    t = time.time()
    while time.time() - t < timeout:
        if not page.evaluate("state.scanning"):
            return True
        page.wait_for_timeout(1500)
    return False


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    ctx = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1.25)
    ctx.add_init_script("localStorage.setItem('radar-lang', 'id')")  # dokumentasi berbahasa Indonesia
    page = ctx.new_page()
    page.goto(URL)
    page.wait_for_timeout(3500)
    shot(page, "01-tampilan-awal")

    # cari lokasi
    page.fill("#locQuery", "Mitte, Berlin")
    page.click("#btnLocSearch")
    page.wait_for_selector("#locResults li[data-i]", timeout=20000)
    shot(page, "02-cari-lokasi", clip={"x": 0, "y": 0, "width": 420, "height": 330})
    page.click("#locResults li[data-i='0']")
    page.wait_for_timeout(1500)

    # radius 1.5 km
    page.evaluate("""() => { const r = document.querySelector('#radius'); r.value = 1.5;
        r.dispatchEvent(new Event('input')); r.dispatchEvent(new Event('change')); }""")
    page.wait_for_timeout(1200)

    # sektor: IT & Teknologi + buka dropdown Hotel & F&B
    page.click("#sectorChips button[data-k='teknologi']")
    page.evaluate("document.querySelector('#sectorChips').scrollIntoView({block:'center'})")
    page.click("#sectorChips .dchip .dchip-btn")
    page.wait_for_timeout(500)
    box = page.locator(".sidebar").bounding_box()
    shot(page, "03-sektor", clip={"x": box["x"], "y": 0, "width": box["width"] + 40, "height": 900})
    page.click("#app", position={"x": 900, "y": 450}, force=True) if False else page.keyboard.press("Escape")
    page.evaluate("document.querySelectorAll('.dchip.open').forEach(d => d.classList.remove('open'))")

    # skala dropdown
    page.evaluate("document.querySelector('#sizeDropdown').scrollIntoView({block:'center'})")
    page.click("#sizeDropdown .dchip-btn")
    page.wait_for_timeout(400)
    shot(page, "04-skala", clip={"x": box["x"], "y": 0, "width": box["width"] + 40, "height": 900})
    page.evaluate("document.querySelectorAll('.dchip.open').forEach(d => d.classList.remove('open'))")
    page.fill("#maxResults", "70")
    page.dispatch_event("#maxResults", "change")

    # pindai
    page.click("#btnScan")
    page.wait_for_function("document.querySelector('#hudPhase').textContent.match(/MENGANALISIS \d/)", timeout=300000)
    page.wait_for_timeout(2500)
    shot(page, "05-memindai")
    wait_done(page)
    page.wait_for_timeout(2500)
    shot(page, "06-hasil")

    # detail perusahaan (baris dengan email HRD bila ada)
    row = page.locator("#tbody tr:has(.badge.hr)").first
    if row.count() == 0:
        row = page.locator("#tbody tr").first
    row.click()
    page.wait_for_timeout(1800)
    shot(page, "07-detail")
    page.evaluate("closeDetail()")
    page.evaluate("map.fitBounds(circle.getBounds(), {padding:[30,30]})")
    page.wait_for_timeout(1200)

    # filter skor 70+
    page.click("#scoreFilter button[data-band='hi']")
    page.wait_for_timeout(800)
    shot(page, "08-filter-skor")
    page.click("#scoreFilter button[data-band='all']")

    # modal
    page.click("#btnLegend")
    page.wait_for_timeout(600)
    shot(page, "09-arti-penanda")
    page.keyboard.press("Escape")
    page.click("#btnScoreInfo")
    page.wait_for_timeout(600)
    shot(page, "10-arti-skor")
    page.keyboard.press("Escape")

    # ekspor
    page.click("#btnExport")
    page.wait_for_timeout(500)
    shot(page, "11-ekspor")
    page.evaluate("document.querySelector('#exportMenu').classList.remove('open')")

    # pengaturan
    page.click("#btnSettings")
    page.wait_for_timeout(1200)
    shot(page, "12-pengaturan")
    page.keyboard.press("Escape")

    # pindaian kedua di sebelahnya → area dipindai + riwayat (lingkaran kosong)
    page.evaluate("setCenter({lat: state.center.lat + 0.012, lng: state.center.lng + 0.022}, {fit: false})")
    page.wait_for_timeout(800)
    page.click("#btnScan")
    wait_done(page)
    page.wait_for_timeout(2500)
    page.evaluate("""() => { const b = scanLayer.getLayers().reduce((acc, l) => acc ? acc.extend(l.getBounds()) : l.getBounds(), null);
        if (b) map.fitBounds(b, {padding: [40, 40]}); }""")
    page.wait_for_timeout(2000)
    page.evaluate("setCenter({lat: state.center.lat, lng: state.center.lng}, {})")
    page.wait_for_timeout(1500)
    shot(page, "13-area-dipindai")

    # riwayat
    page.click("#tabs button[data-tab='history']")
    page.wait_for_timeout(1500)
    shot(page, "14-riwayat")

    # catatan perubahan
    page.click("#btnVersion")
    page.wait_for_timeout(600)
    shot(page, "15-catatan-perubahan")
    browser.close()
