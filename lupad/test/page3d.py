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


page = ROOT / "sim/page"
first = ("town.json", "minds.json", "ground.webp", "core.webp", "far.webp", "wall.jpg", "sheet.jpg")
mb = sum((page / n).stat().st_size for n in first) / 1e6
check("the page says how much it loads", f'data-mb="{mb:.1f}"' in (page / "index.html").read_text(), f"{mb:.2f} MB")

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
        g.evaluate("window.LATER")  # the sharper ground
        r = lambda s: g.evaluate(
            "s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom] }",
            s,
        )
        for who, times in (("brains", (420, 700, 1140)), ("files", (655, 700, 956))):
            g.click(f"#mind button[data-m='{int(who == 'brains')}']")
            for what, t, v in zip(
                ("follows a drone", "looks through its camera", "looks from above"), times, ("follow", "camera", "map")
            ):
                g.evaluate(
                    f"() => {{ const L = LUPAD, S = L.S; S.play = false; S.t = {t}; S.view = '{v}'; S.who = 0; S.all = true; L.press(); for (let i = 0; i < 2; i++) L.frame((window.T = (window.T ?? performance.now()) + 1000)); }}"
                )
                a, spread, colours = look(g)
                Image.fromarray(a.astype("u1")).save(out / f"{name}-{who}-{v}.png")
                check(f"{name}, {who}: {what}", spread > 12 and colours > 30, f"{spread:.0f} spread, {colours} colours")
                boxes = {s: r(s) for s in ("nav", "#facts", "#bar", "#cam", "#mind", "header h1") if r(s)[2] > 0}
                hit = [
                    (p_, q)
                    for p_ in boxes
                    for q in boxes
                    if p_ < q
                    and boxes[p_][0] < boxes[q][2] - 1
                    and boxes[q][0] < boxes[p_][2] - 1
                    and boxes[p_][1] < boxes[q][3] - 1
                    and boxes[q][1] < boxes[p_][3] - 1
                ]
                check(f"{name}, {who}, {v}: nothing covers anything", not hit, hit)
                check(
                    f"{name}, {who}, {v}: nothing hangs over the edge",
                    all(b_[0] >= 0 and b_[2] <= w + 0.5 for b_ in boxes.values())
                    and not g.evaluate(
                        "[...document.querySelectorAll('#facts *, nav *, #bar *, #mind *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length"
                    ),
                )
            f = g.inner_text("#facts").replace("\n", " ")
            check(
                f"{name}, {who}: counts right at the end",
                ("324" in f and "104" in f and "29" in f) if who == "brains" else ("294 of 294" in f and "125" in f),
                f,
            )
        c_ = "LUPAD.F.mind.M.count(LUPAD.F.mind.end, {})".format
        knows = [g.evaluate(c_(k)) for k in range(4)]
        check(
            f"{name}: in the end each brain knows of every look",
            all(k["own"] + k["heard"] == 324 for k in knows) and sum(k["own"] for k in knows) == 324,
            [(k["own"], k["heard"]) for k in knows],
        )
        g.click("nav button[data-v=about]")
        check(
            f"{name}: tells what is real",
            "made up" in g.inner_text("#about").lower()
            and "98%" in g.inner_text("#about")
            and all(x not in g.inner_text("#about") for x in ("NaN", "undefined")),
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
