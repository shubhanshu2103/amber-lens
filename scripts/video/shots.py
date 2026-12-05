"""Screenshots of the real running app for the deck and the Devpost gallery (not part of the package or CI).

    python scripts/video/shots.py OUT_DIR [DASHBOARD_URL] [CAPTURE_URL]

Needs Playwright (`pip install playwright`) and the dashboard and capture page running (README, "Run").
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1])
UI = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8000/ui"
CAPTURE = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:8002/"
SHOTS = {  # name: (url, width, height)
    "overview": (UI, 1600, 900),
    "sitepr_detail": (UI + "#sitepr-0001", 1600, 900),
    "sitepr_verified": (UI + "#sitepr-0002", 1600, 900),
    "checks": (UI + "#checks", 1600, 900),
    "ledger": (UI + "#ledger", 1600, 900),
    "capture_phone": (CAPTURE, 430, 900),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        for name, (url, w, h) in SHOTS.items():
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto(url)
            page.wait_for_timeout(2500)  # the page loads its data, then draws the crops and charts
            page.screenshot(path=str(OUT / f"{name}.png"))
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
