"""Run a whole practice operation at speed and look at it. python3 test/practice.py <out dir> [drones] [dark]"""

import re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
dark = "dark" in sys.argv
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    errs = []
    for name, vp in (("wide", dict(width=1280, height=800)), ("phone", dict(width=390, height=844))):
        p = b.new_context(
            viewport=vp, device_scale_factor=1 if name == "wide" else 2, color_scheme="dark" if dark else "light"
        ).new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html")
        p.wait_for_selector("text=squares of", timeout=30000)
        for _ in range(n - 2):
            p.click("text=Add a drone")
        p.click("text=2 km")
        p.wait_for_timeout(200)
        p.click("text=Watch a practice run")
        p.wait_for_timeout(1500)
        p.click("text=480×")
        p.screenshot(path=out / f"{name}-p1.png")
        t0 = time.time()
        while time.time() - t0 < 60:
            p.wait_for_timeout(500)
            h = re.search(r"(\d+) h (\d+) min", p.inner_text(".banner"))
            m = int(h[1]) * 60 + int(h[2])
            if m >= 75:
                break
        p.screenshot(path=out / f"{name}-p2.png")
        p.click("role=tab[name=/Report/]")
        p.wait_for_timeout(500)
        p.screenshot(path=out / f"{name}-p3.png")
        print(name, m, "min simulated in", round(time.time() - t0), "s:", p.inner_text(".panel").split("\n")[0])
        p.click("role=tab[name=/Mark/]")
        p.wait_for_timeout(500)
        p.screenshot(path=out / f"{name}-p4.png")
        p.click("text=Stop")
        p.wait_for_timeout(500)
        p.screenshot(path=out / f"{name}-p5.png")
    print("errors", errs)
    b.close()
