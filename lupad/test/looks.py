"""Pictures of the less common paths. python3 test/looks.py <out dir>"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    errs = []
    tab = lambda p, n: p.click(f"role=tab[name=/^{n}/]")

    def new(dark=False, w=390, h=844):
        p = b.new_context(
            viewport=dict(width=w, height=h),
            device_scale_factor=2 if w < 500 else 1,
            has_touch=w < 500,
            color_scheme="dark" if dark else "light",
        ).new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html")
        p.wait_for_selector("text=squares of", timeout=30000)
        return p

    p = new(True)
    p.click("text=City")
    p.wait_for_selector("text=Mandaue.", timeout=20000)
    p.click("text=Road check")
    p.click("text=2 km")
    p.wait_for_timeout(300)
    p.click("text=Plan the first flights")
    p.wait_for_timeout(600)
    p.screenshot(path=out / "1.png")
    p = new()
    p.click("text=South")
    p.wait_for_selector("text=Naga.", timeout=20000)
    p.click("text=Search an area")
    p.click('button:has-text("Draw the area")')
    p.wait_for_timeout(200)
    bx = p.locator("canvas").first.bounding_box()
    p.mouse.move(bx["x"] + 130, bx["y"] + 120)
    p.mouse.down()
    p.mouse.move(bx["x"] + 200, bx["y"] + 200, steps=6)
    p.mouse.up()
    p.wait_for_timeout(400)
    p.screenshot(path=out / "2.png")
    p.click("text=Plan the first flights")
    p.wait_for_timeout(700)
    p.screenshot(path=out / "3.png")
    p = new()
    p.click("summary:has-text('Barangays')")
    p.fill("input[placeholder]", "lil")
    p.wait_for_timeout(200)
    p.locator(".list input").nth(2).check()
    p.locator(".list input").nth(4).check()
    p.locator(".list button").nth(2).click()
    p.wait_for_timeout(500)
    p.evaluate("document.querySelector('.panel').scrollTo(0, 150)")
    p.screenshot(path=out / "4.png")
    p = new(True, 1280, 800)
    p.select_option("select[aria-label='Model of drone 1']", "hand")
    p.click("text=Plan the first flights")
    p.wait_for_timeout(500)
    p.locator("summary:has-text('How to load')").nth(1).click()
    p.wait_for_timeout(200)
    p.screenshot(path=out / "5.png")
    print("errors", errs)
    b.close()
