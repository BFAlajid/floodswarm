"""Drive the offline page in a real browser. python3 test/look.py <out dir> [phone|wide] [dark]"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
wide = "wide" in sys.argv
dark = "dark" in sys.argv
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    c = b.new_context(
        viewport=dict(width=1280, height=800) if wide else dict(width=390, height=844),
        device_scale_factor=2 if not wide else 1,
        has_touch=not wide,
        color_scheme="dark" if dark else "light",
    )
    p = c.new_page()
    errs = []
    p.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
    p.on("pageerror", lambda e: errs.append("UNCAUGHT " + str(e)))
    p.goto(f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html")
    p.wait_for_function("() => document.querySelector('.bars b')?.textContent.includes('%')", timeout=30000)
    tag = ("wide" if wide else "phone") + ("-dark" if dark else "")
    p.screenshot(path=out / f"{tag}-1-plan.png")
    p.evaluate("document.querySelector('.panel').scrollTo(0, 700)")
    p.wait_for_timeout(300)
    p.screenshot(path=out / f"{tag}-2-plan2.png")
    p.click("text=Plan the first flights")
    p.wait_for_timeout(700)
    p.screenshot(path=out / f"{tag}-3-fly.png")
    p.click("button[aria-label='Show all flights']")
    p.wait_for_timeout(400)
    p.screenshot(path=out / f"{tag}-4-fly.png")
    p.click("role=tab[name=/Share/]")
    p.wait_for_timeout(500)
    p.screenshot(path=out / f"{tag}-5-share.png")
    print("errors:", errs)
    b.close()
