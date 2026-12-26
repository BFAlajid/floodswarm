"""The 3D page in a browser without a graphics card: does it load, draw and count, on a computer and on a phone? python3 test/page3d.py [folder for pictures]"""

import io, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim/page"))
from serve import DRAW, serve

out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/page3d")
out.mkdir(parents=True, exist_ok=True)
bad = 0
PHONE = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36"


def check(what, ok, got=""):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", what, got, flush=True)


def look(g):
    a = np.asarray(Image.open(io.BytesIO(g.screenshot(timeout=120000))).convert("RGB")).astype(float)
    h = a.shape[0]
    return a, a[h // 4 : h // 2].std(), len(np.unique((a[h // 4 : h // 2 : 4, ::4] // 16).reshape(-1, 3), axis=0))


with sync_playwright() as p:
    b = p.chromium.launch(args=DRAW + (["--no-proxy-server"] if os.environ.get("NPM") else []))
    url = serve()
    for name, w, h, phone in (("computer", 1280, 720, False), ("phone", 390, 800, True)):
        c = b.new_context(
            viewport=dict(width=w, height=h),
            **(dict(is_mobile=True, has_touch=True, user_agent=PHONE) if phone else {}),
        )
        g = c.new_page()
        err = []
        g.on("pageerror", lambda e: err.append(str(e)[:300]))
        g.add_init_script("window.HOLD = true")  # the test turns the pages of time itself
        g.goto(url)
        g.wait_for_function("window.LUPAD", timeout=300000)
        check(f"{name}: loads", g.evaluate("document.querySelector('#load').hidden"))
        for what, js in (
            ("follows a drone", "S.t = 655; S.view = 'follow'"),
            ("looks through its camera", "S.t = 700; S.view = 'camera'"),
            ("looks from above", "S.t = 956; S.view = 'map'"),
        ):
            g.evaluate(
                "() => { const L = window.LUPAD, S = L.S; S.play = false; "
                + js
                + "; L.press(); L.frame(performance.now()); L.frame(performance.now() + 300); }"
            )
            a, spread, colours = look(g)
            Image.fromarray(a.astype("u1")).save(out / f"{name}-{what.split()[0]}.png")
            check(f"{name}: {what}", spread > 12 and colours > 30, f"{spread:.0f} spread, {colours} colours")
        f = g.inner_text("#facts")
        check(f"{name}: counts 294 squares at the end", "294 of 294" in f and "125" in f, f.replace("\n", " "))
        r = lambda s: g.evaluate(
            "s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom] }",
            s,
        )
        n, k = r("nav"), r("#facts")
        check(
            f"{name}: buttons and numbers keep apart", n[3] <= k[1] + 1 or n[1] >= k[3] - 1, (round(n[3]), round(k[1]))
        )
        check(
            f"{name}: nothing hangs over the edge",
            all(r(s)[0] >= 0 and r(s)[2] <= w + 0.5 for s in ("nav", "#facts", "#bar", "#cam")),
        )
        g.click("nav button[data-v=about]")
        check(
            f"{name}: tells what is real",
            "made up" in g.inner_text("#about").lower() and "98%" in g.inner_text("#about"),
        )
        g.click("#shut")
        g.click("#who button[data-i='2']")
        g.click("nav button[data-v=follow]")
        check(
            f"{name}: buttons change the drone and the view",
            g.evaluate("LUPAD.S.who === 2 && LUPAD.S.view === 'follow'"),
        )
        check(f"{name}: no errors", not err, err[:2])
        c.close()
    # the same page as one file, opened from the disk with no internet
    c = b.new_context(viewport=dict(width=1280, height=720), offline=True)
    g = c.new_page()
    err = []
    g.on("pageerror", lambda e: err.append(str(e)[:300]))
    g.on("requestfailed", lambda r: err.append("wants " + r.url[:80]))
    g.add_init_script("window.HOLD = true")
    g.goto((ROOT / "sim/page/talisay.html").as_uri())
    g.wait_for_function("window.LUPAD", timeout=300000)
    g.evaluate(
        "() => { const L = window.LUPAD; L.S.play = false; L.S.t = 655; L.press(); L.frame(performance.now()); }"
    )
    a, spread, colours = look(g)
    Image.fromarray(a.astype("u1")).save(out / "one-file.png")
    check("one file: draws with no internet", spread > 12 and colours > 30, f"{spread:.0f} spread, {colours} colours")
    check("one file: has its own letters", g.evaluate("document.fonts.check('600 20px \"Barlow Semi Condensed\"')"))
    check("one file: no errors, asks for nothing", not err, err[:2])
    c.close()
    b.close()
sys.exit(bad > 0)
