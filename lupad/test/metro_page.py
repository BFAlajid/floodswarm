"""The page of all Metro Cebu in a browser without a graphics card: does it load, count and answer, on a computer and on a phone? python3 test/metro_page.py [folder for pictures]
NPM=<folder with node_modules> takes three.js from there and not from the web, as in sim/page/serve.py."""

import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim/page"))
import serve

serve.HERE = ROOT / "sim/metro/site"
serve.KIND |= {".webp": "image/webp", ".json": "application/json"}
out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/metro_page")
out.mkdir(parents=True, exist_ok=True)
bad = 0
want = json.loads((ROOT / "sim/metro/results.json").read_text())
brains = json.loads((ROOT / "sim/brain/extra.json").read_text())
PHONE = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36"


def check(what, ok, got=""):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", what, got, flush=True)


mb = sum((serve.HERE / n).stat().st_size for n in ("land.json", "mind-24-1.json", "ground-small.webp")) / 1e6
check("says how much it loads", f'data-mb="{mb:.1f}"' in (serve.HERE / "index.html").read_text(), f"{mb:.2f} MB")
OVER = """() => { const box = (s) => { const e = document.querySelector(s); if (!e || e.hidden) return null; const r = e.getBoundingClientRect(); return [s, r.left, r.top, r.right, r.bottom]; };
  const L = ["header h1", "header p", "nav", "#mind", "#key", "#crew", "#facts", "#line", "#play", "#opts"].map(box).filter(Boolean), hit = [];
  for (const a of L) for (const b of L) if (a[0] < b[0] && a[1] < b[3] - 1 && b[1] < a[3] - 1 && a[2] < b[4] - 1 && b[2] < a[4] - 1) hit.push(a[0] + " and " + b[0]);
  for (const e of document.querySelectorAll("footer *, nav *, header *, #mind *, #crew *")) { const r = e.getBoundingClientRect(); if (r.width && (r.right > innerWidth + 1 || r.left < -1)) hit.push(e.tagName + " over the edge"); }
  return hit; }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(args=serve.DRAW + (["--no-proxy-server"] if serve.NPM else []))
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
        p.add_init_script("window.HOLD = true")  # the test turns the pages of time itself
        p.goto(serve.serve())
        p.wait_for_function("window.METRO", timeout=300000)
        p.evaluate("window.LATER")  # houses and trees
        # two pictures, a second apart by the page's own clock, however fast this computer is
        draw = lambda: p.evaluate(
            "() => { METRO.press(); for (let i = 0; i < 2; i++) METRO.frame((window.T = (window.T ?? performance.now()) + 1000)); }"
        )
        draw()
        state = lambda: p.evaluate(
            "() => { const { S } = METRO; return { t: S.t, view: S.view, crew: S.crew, drones: S.drones, bases: S.bases, mind: S.mind }; }"
        )
        s = state()
        check(f"{name}: starts with 24 brains from one place", (s["drones"], s["bases"], s["mind"]) == (24, 1, True))
        said = p.inner_text("header")
        check(f"{name}: says where the cars start", "the Provincial Capitol" in said, said.replace("\n", " ")[:120])
        # every line of the table: the shares at 5 p.m. of both days lie among its eight replays
        p.evaluate("() => { METRO.S.play = false; METRO.S.t = 27 * 3600; }")
        for mind in (0, 1):
            p.click(f"#mind button[data-m='{mind}']")
            for n in (48, 12, 24):
                for m in (1, 4):
                    p.click(f"#fleet button[data-n='{n}']")
                    p.click(f"#bases button[data-n='{m}']")
                    p.wait_for_function(
                        f"METRO.O().name === '{'mind' if mind else 'story'}-{n}-{m}' && METRO.O().crews.length === {n} && METRO.O().D.bases.length === {m}",
                        timeout=120000,
                    )
                    v = brains[f"metro long {'' if n == 24 else f'{n} '}{m}"] if mind else want[f"tino {n} {m}"]
                    got = [100 * p.evaluate(f"METRO.known(METRO.O(), {h} * 3600)") for h in (3, 27)]
                    span = [(min(x[i] for x in v.values()) - 1, max(x[i] for x in v.values()) + 1) for i in (0, 1)]
                    check(
                        f"{name}: {n} drones, {m} places, {'brains' if mind else 'files'}: counts like the table",
                        all(a <= g <= b_ for g, (a, b_) in zip(got, span)),
                        [round(g) for g in got],
                    )
        draw()
        told = f"{100 * p.evaluate('METRO.known(METRO.O(), 27 * 3600)'):.0f}%"
        check(f"{name}: writes that number", p.inner_text("#known").startswith(told), told)
        # the next square of the route in mind is the next one that the drone looks at
        ok = p.evaluate("""() => { const h = METRO.O().think; let good = 0, all = 0;
          h.me.forEach((m) => m.lt.forEach((t, i) => { let r = -1; while (r + 1 < m.rt.length && m.rt[r + 1] < t) r++;
            const since = m.lt.filter((x, j) => j < i && x > m.rt[r]).length; all++; if (r >= 0 && h.way[m.at[r] + since] === m.lq[i]) good++; }));
          return [good, all]; }""")
        check(f"{name}: the drones fly the routes that they have in mind", ok[1] > 9000 and ok[0] >= ok[1] - 5, ok)
        p.evaluate("() => { METRO.S.t = 5400; }")
        p.click("nav button[data-v='follow']")
        draw()
        one = p.inner_text("#crew").replace("\n", " ")
        p.click("#next")
        draw()
        two = p.inner_text("#crew").replace("\n", " ")
        check(f"{name}: follows one crew, then the next", "Crew " in one and one[:9] != two[:9], one[:140])
        p.screenshot(path=out / f"{name}-follow.png")
        for v in ("follow", "above"):
            p.click(f"nav button[data-v='{v}']")
            for mind in (0, 1):
                p.click(f"#mind button[data-m='{mind}']")
                p.wait_for_function(f"METRO.O().name.startsWith('{'mind' if mind else 'story'}')")
                draw()
                over = p.evaluate(OVER)
                check(
                    f"{name}, {v}, {'brains' if mind else 'files'}: nothing covers anything or hangs over the edge",
                    not over,
                    over,
                )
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
