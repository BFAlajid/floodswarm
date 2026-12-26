"""Presses anything at random on two phones that swap news, moves the clock (of both, or of one), carries them around, reloads, and watches for errors, empty screens and nonsense in the text.
python3 test/monkey.py [seconds] [seed]"""

import random, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 120
rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
URL = f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html"
bad, steps, trail = [], 0, []
CLOCK = "window.skip = Number(sessionStorage.getItem('skip') || 0); const real = Date.now.bind(Date), off = Date.parse('2026-12-28T00:00:00Z') - real(); Date.now = () => real() + off + window.skip * 1000; Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (t) => { window.copied = t; } } });"
NONSENSE = re.compile(r"NaN|undefined|\bnull\b|Infinity|\[object")


def note(what):
    bad.append(what)
    print("FAIL", what, "| last steps:", trail[-8:], flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])

    def phone(n):
        c = b.new_context(
            viewport=dict(width=390, height=844),
            has_touch=True,
            offline=True,
            accept_downloads=True,
            timezone_id="Asia/Manila",
            permissions=["geolocation"],
            geolocation=dict(latitude=10.43, longitude=124.0, accuracy=9),
        )
        c.add_init_script(CLOCK)
        c.set_default_timeout(3000)
        p = c.new_page()
        p.on("pageerror", lambda e: note(f"phone {n}: {str(e)[:200]}"))
        p.on("dialog", lambda d: d.dismiss())
        p.goto(URL)
        p.wait_for_selector("text=squares of", timeout=30000)
        return p

    ps = [phone(0), phone(1)]
    end = time.time() + secs
    while time.time() < end and len(bad) < 10:
        n = rnd.randrange(2)
        p = ps[n]
        steps += 1
        what = rnd.random()
        try:
            if what < 0.5:
                l = p.locator("button:visible:enabled, summary:visible, [role=tab]:visible")
                i = rnd.randrange(max(1, l.count()))
                e = l.nth(i)
                t = (e.inner_text(timeout=1000) or e.get_attribute("aria-label") or "")[:40].replace("\n", " ")
                trail.append(f"{n}:{t}")
                e.click(timeout=1500, no_wait_after=True)
            elif what < 0.6:
                l = p.locator("select:visible")
                if l.count():
                    s = l.nth(rnd.randrange(l.count()))
                    o = s.locator("option")
                    v = o.nth(rnd.randrange(o.count())).get_attribute("value")
                    trail.append(f"{n}:select {v}")
                    s.select_option(v, timeout=1500)
            elif what < 0.66:
                l = p.locator("input[type=checkbox]:visible")
                if l.count():
                    trail.append(f"{n}:tick")
                    l.nth(rnd.randrange(l.count())).click(timeout=1500)
            elif what < 0.7:
                l = p.locator("input[type=number]:visible")
                if l.count():
                    v = str(rnd.choice([0, 1, 2, 3, 5, 8, 12, 40, 99, -4, ""]))
                    trail.append(f"{n}:number {v}")
                    l.nth(rnd.randrange(l.count())).fill(v, timeout=1500)
            elif what < 0.8:
                bx = p.locator("canvas").first.bounding_box()
                x, y = bx["x"] + rnd.random() * bx["width"] * 0.8, bx["y"] + bx["height"] * (0.15 + 0.7 * rnd.random())
                trail.append(f"{n}:map")
                p.touchscreen.tap(x, y)
            elif what < 0.9:
                s = rnd.choice([30, 120, 600, 1500, 7200])
                trail.append(f"{n}:+{s} s")
                for q in ps if rnd.random() < 0.8 else [p]:  # at times only one clock jumps, and also back
                    q.evaluate(
                        f"window.skip += {s if q is not p or rnd.random() < 0.9 else -s}; sessionStorage.setItem('skip', window.skip)"
                    )
            elif what < 0.92:
                trail.append(f"{n}:walk")
                p.context.set_geolocation(
                    dict(
                        latitude=10.36 + 0.12 * rnd.random(),
                        longitude=123.93 + 0.1 * rnd.random(),
                        accuracy=rnd.choice([4, 12, 60, 900]),
                    )
                )
            elif what < 0.97:
                a, z = ps[n], ps[1 - n]
                trail.append(f"{n}:give")
                a.click("role=tab[name=/^Share/]", timeout=1500)
                if a.locator("text=Send as text").count():
                    a.click("text=Send as text", timeout=1500)
                    a.wait_for_timeout(150)
                    t = a.input_value("textarea[readonly]", timeout=1500)
                    z.click("role=tab[name=/^Share/]", timeout=1500)
                    if z.locator("textarea[placeholder]").count():
                        z.fill("textarea[placeholder]", t, timeout=1500)
                        z.click("text=Take it in", timeout=1500)
            else:
                trail.append(f"{n}:reload")
                p.wait_for_timeout(600)
                p.reload()
                p.wait_for_selector(".panel", timeout=20000)
                p.wait_for_timeout(700)
        except Exception as e:
            if "Timeout" not in str(e) and "intercepts" not in str(e):
                trail.append("! " + str(e).split("\n")[0][:80])
        p.wait_for_timeout(rnd.choice([20, 60, 200]))
        t = p.inner_text("body")
        m = NONSENSE.search(t)
        if m:
            note(f"phone {n} shows '{m[0]}': ...{t[max(0, m.start() - 60) : m.end() + 40]}...".replace("\n", " "))
        if len(p.inner_text(".panel").strip()) < 20:
            p.wait_for_timeout(1500)
            if len(p.inner_text(".panel").strip()) < 20:
                note(f"phone {n}: empty screen")
    state = ps[0].evaluate(
        "(() => { const l = window.lupadMap.look?.log; return l ? [l.legs.size, l.squares.size, l.streets.size] : []; })()"
    )
    b.close()
print(f"{steps} random steps on two phones, last state {state}: {len(bad)} faults")
sys.exit(bool(bad))
