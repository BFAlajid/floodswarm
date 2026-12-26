"""Small screens and wet thumbs: every tab from 260 pixels, a phone zoomed to 150%, to a phone on its side. Nothing may stick out, and whatever can be tapped is 36 pixels high or more.
python3 test/small.py"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

PAGE = f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html"
# a box to tick counts with its label
LOOK = """() => {
  const small = [], box = e => e.getBoundingClientRect();
  for (const e of document.querySelectorAll('button, select, input, textarea, summary, a, [role=tab]')) {
    const r = box(e.type === 'checkbox' && e.closest('label') || e), c = getComputedStyle(e);
    if (!r.width || !r.height || c.visibility === 'hidden' || c.opacity === '0' || e.type === 'file') continue;
    if (r.height < 36 || r.width < 36) small.push(`${(e.innerText || e.getAttribute('aria-label') || e.type).trim().slice(0, 30)} ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  return { out: document.documentElement.scrollWidth - innerWidth, small: [...new Set(small)] };
}"""
bad = 0
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    for w, h in ((260, 560), (320, 568), (390, 844), (844, 390)):
        p = b.new_context(viewport=dict(width=w, height=h), has_touch=True, timezone_id="Asia/Manila").new_page()
        errors, faults = [], []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(PAGE)
        p.wait_for_selector("text=squares of", timeout=30000)

        def look(where):
            p.evaluate("document.querySelectorAll('main details').forEach(d => (d.open = true))")
            p.wait_for_timeout(300)
            r = p.evaluate(LOOK)
            if r["out"] > 0:
                faults.append(f"{where} sticks out by {r['out']}")
            faults.extend(f"{where}: {x}" for x in r["small"])

        look("Plan")
        p.click("text=2 km")
        p.click("text=Plan the first flights")
        p.wait_for_selector(".card", timeout=20000)
        look("Fly")
        p.locator(".card").nth(0).get_by_text("It took off").click()
        look("Fly, in the air")
        for t in ("Mark", "Share", "Report"):
            p.click(f"role=tab[name=/^{t}/]")
            look(t)
        p.click("role=tab[name=/^Share/]")
        p.click("text=Show a code")
        look("the code")
        bad += len(faults) + len(errors)
        print("FAIL" if faults or errors else "ok  ", f"{w} x {h}", *faults, *errors, sep="  ")
    b.close()
print(f"{bad} faults" if bad else "all passed")
sys.exit(bad > 0)
