from playwright.sync_api import sync_playwright
import sys, json

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8018/"
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    for w in (320, 390, 768, 1280):
        page = browser.new_page(
            viewport={"width": w, "height": 850}, reduced_motion="reduce"
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        assert page.locator("h1").count() == 1
        assert page.locator(".bar").count() == 7
        assert page.locator("a:not([aria-label])").evaluate_all(
            "els=>els.every(e=>e.textContent.trim().length>0)"
        )
        assert page.locator('a[href^="#"]').evaluate_all(
            "els=>els.every(e=>document.querySelector(e.hash))"
        )
        page.screenshot(path=f".cache/51/{w}.png")
        page.keyboard.press("Tab")
        assert page.locator(":focus").get_attribute("href") == "#main"
        if w < 960:
            page.click("#expand")
            assert page.is_visible("nav")
            page.keyboard.press("Escape")
            assert not page.is_visible("nav")
        page.click("#theme")
        assert page.locator("html").get_attribute("data-theme") == "dark"
        for metric in ["probes", "steps", "actions", "bytes", "positions", "correct"]:
            page.select_option("#metric", metric)
            assert page.locator(".bar").count() == (7 if metric == "correct" else 3)
        page.locator("summary").first.focus()
        page.keyboard.press("Enter")
        assert page.locator("details[open]").count() == 1
        page.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
        assert page.evaluate("document.body.scrollWidth<=window.innerWidth"), w
        assert not errors, errors
        print(w, "passed")
        page.close()
    browser.close()
