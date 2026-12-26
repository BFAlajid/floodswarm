"""How long a slow phone waits. python3 test/speed.py [a lupad.html] [how many times slower than this computer]

Opens the one-file version at phone size with Chrome's own brake on, puts four drones over the town and plans their first flights.
Nothing else should run on the computer meanwhile."""

import sys
from pathlib import Path
from statistics import median
from playwright.sync_api import sync_playwright

page = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "dist/lupad.html").resolve()
slow = float(sys.argv[2]) if len(sys.argv) > 2 else 4
WATCH = "window.frozen = []; new PerformanceObserver((l) => l.getEntries().forEach((e) => window.frozen.push(e.duration))).observe({ entryTypes: ['longtask'] });"
rows = []
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    for _ in range(5):
        c = b.new_context(viewport=dict(width=390, height=844), device_scale_factor=2, has_touch=True, offline=True)
        c.add_init_script(WATCH)
        p = c.new_page()
        c.new_cdp_session(p).send("Emulation.setCPUThrottlingRate", {"rate": slow})
        p.goto(page.as_uri(), wait_until="commit")
        p.wait_for_selector("text=squares of", timeout=120000)
        opened = p.evaluate("performance.now()")
        p.wait_for_timeout(1500)
        for _ in range(2):
            p.click("text=Add a drone")
        p.wait_for_timeout(1500)
        p.evaluate(
            """window.done = 0;
            [...document.querySelectorAll('button')].find((b) => b.textContent.includes('Plan the first flights')).addEventListener('click', () => {
              const from = performance.now();
              const look = () => (document.querySelectorAll('.card:not(.call)').length >= 4 ? (window.done = performance.now() - from) : requestAnimationFrame(look));
              requestAnimationFrame(look);
            }, true);"""
        )
        p.click("text=Plan the first flights")
        p.wait_for_function("window.done > 0", timeout=120000)
        rows.append((opened, p.evaluate("window.done"), p.evaluate("Math.max(0, ...window.frozen)")))
        c.close()
    b.close()
o, f, z = (median(r[k] for r in rows) / 1000 for k in range(3))
print(
    f"{page}, {slow:g} times slower: opens in {o:.1f} s, plans the first four flights in {f:.1f} s, frozen for {z:.1f} s at most (middle of {len(rows)} tries)"
)
