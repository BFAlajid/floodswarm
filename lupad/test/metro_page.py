"""The page of all Metro Cebu in a browser without a graphics card: does it load, count and answer, on a computer and on a phone? python3 test/metro_page.py [folder for pictures]
NPM=<folder with node_modules> takes three.js from there and not from the web, as in sim/page/serve.py."""

import json, sys
from pathlib import Path
from playwright.sync_api import TimeoutError, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim/page"))
import serve

serve.HERE = ROOT / "sim/metro/site"
serve.KIND |= {".webp": "image/webp", ".json": "application/json"}
out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/metro_page")
out.mkdir(parents=True, exist_ok=True)
bad = 0
want = json.loads((ROOT / "sim/metro/results.json").read_text())
PHONE = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36"


def check(what, ok, got=""):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", what, got, flush=True)


def until(p, js):
    """Waits until something on the page is so, and not for a number of seconds: without a graphics card one picture can take several."""
    try:
        p.wait_for_function(js, timeout=240000)
    except TimeoutError:
        return False
    return True


with sync_playwright() as pw:
    b = pw.chromium.launch(args=serve.DRAW)
    for name, w, h, touch in (("computer", 1200, 760, False), ("phone", 390, 844, True)):
        c = b.new_context(
            viewport=dict(width=w, height=h), has_touch=touch, is_mobile=touch, user_agent=PHONE if touch else None
        )
        p = c.new_page()
        # a click or a picture waits for the drawing, and that is slow without a graphics card
        p.set_default_timeout(240000)
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)[:300]))
        p.on("console", lambda m: errs.append(m.text[:300]) if m.type == "error" else None)
        p.goto(serve.serve())
        p.wait_for_function("window.METRO", timeout=300000)
        p.evaluate("window.LATER")  # houses and trees
        p.wait_for_timeout(1500)
        state = lambda: p.evaluate(
            "() => { const { S } = METRO; return { t: S.t, view: S.view, crew: S.crew, drones: S.drones, bases: S.bases }; }"
        )
        check(f"{name}: starts with 24 drones from one place", (state()["drones"], state()["bases"]) == (24, 1))
        said = p.inner_text("header")
        check(f"{name}: says where the cars start", "the Provincial Capitol" in said, said.replace("\n", " ")[:120])
        for n in (48, 12, 24):
            p.click(f"#fleet button[data-n='{n}']")
            p.wait_for_function(f"METRO.S.drones === {n} && METRO.O()?.crews.length === {n}", timeout=120000)
        p.click("#bases button[data-n='4']")
        p.wait_for_function("METRO.S.bases === 4 && METRO.O()?.D.bases.length === 4", timeout=120000)
        check(f"{name}: changes the drones and the places", state()["drones"] == 24 and state()["bases"] == 4)
        # the number at 5 p.m. of the second day lies among the eight replays of the table
        p.evaluate("() => { METRO.S.play = false; METRO.S.t = 27 * 3600; }")
        v = [x[1] for x in want["tino 24 4"].values()]
        ok = until(
            p,
            f"() => {{ const n = parseInt(document.querySelector('#known').innerText); return n >= {min(v) - 1.5} && n <= {max(v) + 1.5}; }}",
        )
        check(f"{name}: counts like the table", ok, p.inner_text("#known")[:4])
        p.evaluate("() => { METRO.S.t = 9000; }")
        p.click("nav button[data-v='follow']")
        first = until(p, "() => /Crew \\d/.test(document.querySelector('#crew').innerText)")
        one = p.inner_text("#crew")
        number = "() => document.querySelector('#crew').innerText.match(/Crew (\\d+)/)?.[1]"
        was = p.evaluate(number)
        p.click("#next")
        ok = until(p, f"() => {{ const n = ({number})(); return n && n !== '{was}'; }}")
        check(f"{name}: follows one crew, then the next", first and ok, one.replace("\n", " ")[:80])
        p.screenshot(path=out / f"{name}-follow.png")
        p.click("nav button[data-v='above']")
        p.wait_for_timeout(1500)
        over = p.evaluate(
            "() => [...document.querySelectorAll('footer *, nav *, header *')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1); }).length"
        )
        check(f"{name}: nothing hangs over the edge", over == 0, over)
        p.screenshot(path=out / f"{name}-above.png")
        p.click("nav button[data-v='about']")
        told = p.inner_text("#about")
        check(f"{name}: tells what is real and what is made up", "No crew drove and no drone flew" in told)
        check(
            f"{name}: no place left open in the words",
            "<!--" not in told and "undefined" not in told and "NaN" not in told,
        )
        p.click("#shut")
        check(f"{name}: no errors", not errs, errs[:3])
        c.close()
    b.close()
print("all passed" if not bad else f"{bad} FAILED")
sys.exit(bad > 0)
