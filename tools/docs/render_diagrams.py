"""Render diagram Mermaid di diagrams/diagrams.html menjadi PNG (butuh internet untuk CDN Mermaid)."""
from pathlib import Path

from playwright.sync_api import sync_playwright

D = Path(__file__).resolve().parent / "diagrams"
IDS = ("arch", "flow1", "flow2", "erd", "sheet")


def render():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        pg = b.new_page(viewport={"width": 1800, "height": 1200}, device_scale_factor=2)
        pg.goto((D / "diagrams.html").as_uri())
        pg.wait_for_function(f"document.querySelectorAll('.mermaid svg').length === {len(IDS)}", timeout=30000)
        pg.wait_for_timeout(800)
        for i in IDS:
            pg.locator(f"#{i} svg").screenshot(path=str(D / f"{i}.png"))
            print("ok", i, flush=True)
        b.close()


if __name__ == "__main__":
    render()
