import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for width in [1280, 390]:
        page = browser.new_page(
            http_credentials=dict(
                username="reviewer", password=os.environ["BENCH_PASSWORD"]
            ),
            viewport=dict(width=width, height=980),
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(12000)
        page.goto("http://127.0.0.1:8746")
        page.get_by_text("Load burst").click()
        expect(page.locator("polyline")).to_have_count(3)
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        page.locator("select").select_option("1")
        page.locator("[type=checkbox]").first.uncheck()
        expect(page.locator("polyline")).to_have_count(2)
        page.locator("[type=range]").last.press("ArrowRight")
        expect(page.get_by_text("Cursor 1.00 s")).to_be_visible()
        page.locator("[type=file]").set_input_files(
            dict(name="invalid.csv", mimeType="text/csv", buffer=b"wrong")
        )
        expect(page.get_by_role("alert")).to_be_visible()
        expect(page.locator("svg")).to_have_count(0)
        page.locator("[type=file]").set_input_files("samples/steady.csv")
        expect(page.get_by_text("Waveforms · steady")).to_be_visible()
        page.reload()
        expect(page.locator("aside details").first).to_contain_text("steady")
        page.locator("[type=file]").set_input_files("S001R01.edf")
        expect(page.get_by_text("Waveforms · S001R01")).to_be_visible()
        expect(page.get_by_text("Cursor 0.62500 s")).to_be_visible()
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        if width == 1280:
            page.screenshot(path="docs/viewer.png", full_page=True)
        assert not errors, errors
        print("PASS Chromium", width)
        page.close()
    browser.close()
