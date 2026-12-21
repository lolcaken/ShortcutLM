"""Capture the actual project hero for social metadata. Serve docs on port 8018 first."""

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    page = browser.new_page(
        viewport={"width": 1200, "height": 630}, reduced_motion="reduce"
    )
    page.goto("http://127.0.0.1:8018/", wait_until="networkidle")
    page.add_style_tag(
        content="nav,.tools,.hero .links,figcaption{display:none} .hero{padding-top:36px} .hero small{margin-top:30px}"
    )
    page.screenshot(path="docs/assets/social-51.png")
    browser.close()
