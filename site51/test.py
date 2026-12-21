"""Local and live browser tests, no attempt to open the iOS URL on Linux."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import json
import sys

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8018/"
preview = json.loads(Path("docs/preview56.json").read_text())
out = Path(".cache/51")
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    for w in (320, 390, 768, 960, 1280):
        page = browser.new_page(
            viewport={"width": w, "height": 850},
            reduced_motion="reduce",
            permissions=["clipboard-read", "clipboard-write"],
        )
        page.set_default_timeout(3500)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.goto(url, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=out / f"lab{w}.png")
        assert page.locator('a[href^="#"]').evaluate_all(
            "els=>els.every(e=>document.querySelector(e.hash))"
        )
        assert page.locator("h1").is_visible()
        page.keyboard.press("Tab")
        assert page.locator(":focus").get_attribute("href") == "#main"
        page.locator("#suggestions button").first.click()
        assert page.input_value("#question") == "Why is the sky blue?"
        for model in [
            "ShortcutLM56",
            "Nano",
            "Micro",
            "Experimental",
            "Nano56",
            "Micro56",
            "Experimental56",
        ]:
            page.select_option("#model", model)
            page.click(".send")
            assert (
                page.get_attribute("#launch", "href")
                == "shortcuts://run-shortcut?name=" + model
            )
            assert (
                page.evaluate("navigator.clipboard.readText()")
                == "Why is the sky blue?"
            )
            page.click("#closeDialog")
        page.click(".guideLink")
        page.wait_for_selector("#guide", state="visible")
        if w == 390:
            page.set_input_files(
                "#verifyFile",
                {"name": "wrong.json", "mimeType": "application/json", "buffer": b"{}"},
            )
            assert "Different size" in page.inner_text("#fileResult")
            page.set_input_files("#verifyFile", "shortcuts/packages/Micro51.json")
            page.wait_for_function(
                'document.getElementById("fileResult").textContent.startsWith("Match.")'
            )
        page.keyboard.press("Control+k")
        page.fill("#query", "weights")
        assert page.locator("#results a").count() > 0
        page.fill("#query", "dsqzxyz")
        assert "No matching" in page.inner_text("#results")
        if w < 960:
            page.click("#expand")
            assert page.is_visible("nav")
            page.keyboard.press("Escape")
            assert not page.is_visible("nav")
            page.click("#expand")
        page.click("#theme")
        assert page.locator("html").get_attribute("data-theme") == "dark"
        for section in [
            "preview",
            "benchmarks",
            "models",
            "architecture",
            "downloads",
            "research",
            "guide",
            "home",
        ]:
            if not page.is_visible("nav"):
                page.click("#expand")
            page.click(
                "#rail .brand" if section == "home" else f'#nav a[href="#{section}"]'
            )
            page.wait_for_selector("#" + section, state="visible")
            if section == "preview":
                assert (
                    page.locator('#preview a[href$="ShortcutLM56.shortcut"]').count()
                    == 1
                )
                url_expected = preview["files"]["ShortcutLM56.shortcut"]["url"]
                assert page.get_attribute(
                    '#preview a[href$="ShortcutLM56.shortcut"]', "href"
                ) == url_expected
                assert f"/v{preview['version']}/" in url_expected
                assert f"{preview['sessions']} sessions" in page.inner_text("#preview")
                assert "SLM-501" in page.inner_text("#preview")
                assert "SLM-601" in page.inner_text("#preview")
                if w in (390, 1280):
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=out / f"shared{w}.png")
                for index in range(5):
                    page.select_option("#menu56", str(index))
                    assert page.locator("#menu56-" + str(index)).is_visible()
                if w in (390, 1280):
                    page.locator(".tour56").screenshot(path=out / f"tour{w}.png")
                for variant in ["Direct", "Compact"]:
                    page.select_option("#student56", variant)
                    assert (
                        page.locator("#cards" + variant + " .student:visible").count()
                        == 3
                    )
                    assert (
                        page.locator(
                            "#cards" + variant + ' a[href$=".weights.txt"]'
                        ).count()
                        == 3
                    )
                    assert page.evaluate("document.body.scrollWidth<=window.innerWidth")
            if section == "benchmarks":
                for metric in [
                    "probes",
                    "steps",
                    "actions",
                    "bytes",
                    "positions",
                    "correct",
                ]:
                    page.select_option("#metric", metric)
                    assert page.locator(".bar").count() == (
                        7 if metric == "correct" else 3
                    )
            if section == "models":
                page.locator("summary").first.focus()
                page.keyboard.press("Enter")
                assert page.locator("details[open]").count() == 1
                page.evaluate(
                    "document.querySelectorAll('details').forEach(e=>e.open=true)"
                )
            assert page.evaluate("document.body.scrollWidth<=window.innerWidth"), (
                section,
                w,
            )
        assert not errors, errors
        print(w, "passed", flush=True)
        page.close()
    browser.close()
