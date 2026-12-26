"""The buttons that no other browser test presses, each with its effect. python3 test/buttons.py <out dir>"""

import json, re, sys, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from fake_photo import photo

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
URL = f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html"
bad, errs = [], []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n).replace("\n", " ")[:200])
    bad.append(w) if not c else None


CLOCK = "window.skip = 0; const real = Date.now.bind(Date), off = Date.parse('2026-12-28T00:00:00Z') - real(); Date.now = () => real() + off + window.skip * 1000; Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (t) => { window.copied = t; } } });"
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])

    def phone():
        c = b.new_context(
            viewport=dict(width=390, height=844),
            device_scale_factor=2,
            has_touch=True,
            offline=True,
            accept_downloads=True,
            timezone_id="Asia/Manila",
        )
        c.add_init_script(CLOCK)
        p = c.new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(URL)
        p.wait_for_selector("text=squares of", timeout=30000)
        return p

    p = phone()
    tab = lambda n, q=None: ((q or p).click(f"role=tab[name=/^{n}/]"), (q or p).wait_for_timeout(250))
    card = lambda i: p.locator(".card:not(.call)").nth(i)
    op = lambda what, q=None: (q or p).evaluate(
        f"(() => {{ const l = window.lupadMap.look, o = l.log.op; return {what}; }})()"
    )
    count = lambda: op("l.planner.count")
    ahead = lambda s: (p.evaluate(f"window.skip += {s}"), p.wait_for_timeout(700))

    def saved(click):
        with p.expect_download() as d:
            click()
        f = out / d.value.suggested_filename
        d.value.save_as(f)
        return f

    # ---- plan: barangays, clearance, wind direction, night, first take-off
    n0 = count()
    p.click("summary:has-text('Barangays')")
    p.fill("input[aria-label='Find a barangay']", "catarman")
    p.wait_for_timeout(200)
    row = p.locator(".list label").first
    row.locator("input").check()
    p.wait_for_timeout(500)
    n1 = count()
    row.locator("button").click()
    p.wait_for_timeout(500)
    w = op("[o.setup.only.length, o.setup.first.length]")
    ok("one barangay ticked, and put first", 5 < n1 < n0 / 5 and w == [1, 1], f"{n0} then {n1} squares")
    p.click("text=Clear the list")
    p.wait_for_timeout(500)
    ok("clear the list", count() == n0 and op("[o.setup.only.length, o.setup.first.length]") == [0, 0])
    shut = lambda: op("l.planner.why.reduce((n, w) => n + (w === 1 ? 1 : 0), 0)")
    s0 = shut()
    p.locator("label:has-text('written clearance') input").click()
    p.wait_for_timeout(200)
    ok(
        "clearance is asked twice",
        op("o.setup.clear") is False and p.get_by_text("Rescue helicopters use this airspace").count() == 1,
    )
    p.click("text=We have it")
    p.wait_for_timeout(500)
    ok(
        "clearance opens the airport circle",
        op("o.setup.clear") is True and s0 > 50 and shut() == 0,
        f"{s0} squares were shut",
    )
    p.locator("label:has-text('written clearance') input").click()
    p.wait_for_timeout(500)
    ok("and closes it again", shut() == s0)
    p.click("text=Mactan")
    p.wait_for_function("() => window.lupadMap.look.log.op.setup.area === 'mactan'")
    p.wait_for_timeout(1200)
    ok(
        "on Mactan every square lies inside the circle, and the page says why nothing flies",
        shut() == count() and p.get_by_text("nobody may fly there without written clearance").count() == 1,
        f"{count()} squares",
    )
    p.click("text=Plan the first flights")
    p.wait_for_timeout(500)
    ok(
        "and so does the button",
        p.get_by_text("Without written clearance from CAAP and the tower, Lupad plans nothing here").count() == 1
        and p.locator(".card").count() == 0,
    )
    p.click("text=North")
    p.wait_for_function("() => window.lupadMap.look.log.op.setup.area === 'north'")
    p.wait_for_timeout(1200)
    ok("back to the north", count() == n0)
    p.select_option("label:has-text('Coming from') select", "270")
    p.wait_for_timeout(400)
    ok("wind direction", op("o.setup.from") == 270)
    size = op("o.setup.size")
    p.locator("label:has-text('use the heat camera') input").check()
    p.wait_for_timeout(500)
    ok("night: smaller squares for the heat camera", op("o.setup.size") < size, f"{size} m then {op('o.setup.size')} m")
    p.locator("label:has-text('use the heat camera') input").uncheck()
    p.wait_for_timeout(500)
    p.locator(".unit details summary").first.click()
    sel = p.locator("label:has-text('First take-off') select").first
    v = sel.locator("option").nth(5).get_attribute("value")
    sel.select_option(v)
    p.wait_for_timeout(300)
    ok("first take-off picked by hand", op("o.units[0].base") == int(v), v)
    z = op("window.lupadMap.s")
    p.click("button[aria-label='Zoom in']")
    p.wait_for_timeout(500)
    z1 = op("window.lupadMap.s")
    p.click("button[aria-label='Zoom out']")
    p.wait_for_timeout(500)
    ok("zoom", z1 > z * 1.3 and abs(op("window.lupadMap.s") / z - 1) < 0.05, f"{z:.3f} {z1:.3f}")
    h = p.locator("canvas").first.bounding_box()["height"]
    p.click("button[aria-label='Bigger map']")
    p.wait_for_timeout(400)
    h1 = p.locator("canvas").first.bounding_box()["height"]
    p.click("button[aria-label='Smaller map']")
    p.wait_for_timeout(300)
    ok("bigger map", h1 > h * 1.2, f"{h:.0f} then {h1:.0f} px")

    # ---- fly
    p.click("text=2 km")
    p.click("text=Plan the first flights")
    p.wait_for_timeout(700)
    ok("the first flight starts there", op("l.legs.find((x) => x.leg.unit === 0).leg.spot") == int(v))
    card(0).locator("summary:has-text('How to load it')").click()
    f = saved(lambda: card(0).get_by_text("Map files (KML, GPX)").click())
    x = zipfile.ZipFile(f)
    k = x.read([n for n in x.namelist() if n.endswith(".kml")][0]).decode()
    g = x.read([n for n in x.namelist() if n.endswith(".gpx")][0]).decode()
    alt = [float(a) for a in re.findall(r"[\d.]+,[\d.]+,([\d.]+)", k)][1:]
    ele = [float(a) for a in re.findall(r"<ele>([\d.]+)", g)]
    ground = op("l.legs.find((x) => x.leg.unit === 0).plan.flight.spot.ground")
    up = op("l.legs.find((x) => x.leg.unit === 0).plan.flight.points.map((q) => q.up)")
    ok(
        "map files: heights above the sea",
        "absolute" in k
        and all(abs(a - u - ground) < 0.11 for a, u in zip(alt, up))
        and ele[: len(up)] == alt[: len(up)],
        f"ground {ground}, first {alt[0]}",
    )
    card(0).locator("summary:has-text('somewhere else')").click()
    card(0).get_by_text("Tap my own spot").click()
    p.wait_for_timeout(200)
    p.click("text=Never mind")
    p.wait_for_timeout(200)
    ok("own spot: never mind", p.locator(".banner").count() == 0 and "ready to go" in card(0).inner_text())
    card(0).get_by_text("It took off").click()
    ahead(400)
    sq = lambda: int(re.search(r"square (\d+) of", p.inner_text(".live"))[1])
    sec = lambda: op("l.legs.find((x) => x.leg.unit === 0).clock")
    p.wait_for_timeout(1100)  # the map looks at the clock every second
    i0, s0 = sq(), sec()
    [p.click("text=Not there yet") for _ in range(6)]
    p.wait_for_timeout(1100)
    i1, s1 = sq(), sec()
    # a straight stretch without streets can last longer than that, so the seconds count and not the squares
    ok(
        "not there yet: the phone goes back half a minute",
        22 <= s0 - s1 <= 31 and i1 <= i0,
        f"{s0 - s1:.0f} s, square {i0} then {i1}",
    )
    card(1).get_by_text("It took off").click()
    p.wait_for_timeout(200)
    card(1).get_by_text("Drone lost").click()
    p.wait_for_timeout(400)
    tab("Plan")
    out_ = p.locator("label:has-text('Untick when it is back') input")
    had = out_.count()
    out_.click()
    p.wait_for_timeout(500)
    tab("Fly")
    ok(
        "a drone that was out comes back",
        had == 1 and op("!!o.units[1].out") is False and card(1).get_by_text("Plan its next flight").count() == 1,
    )
    ahead(1100)
    card(0).get_by_text("It landed").click()
    p.wait_for_timeout(200)
    p.click("text=Not sure, check the film")
    p.wait_for_timeout(300)

    # ---- mark: skip, by street, next photo
    tab("Mark")
    sel_ = lambda: op("l.sel")
    a0 = sel_()
    p.get_by_role("button", name="Skip", exact=True).click()
    p.wait_for_timeout(300)
    a1 = sel_()
    ok("skip goes to the next square and keeps this one", a0 != a1 and a0 in op("[...l.waiting]"), f"{a0} then {a1}")
    p.locator(".levels button:has-text('By street')").click()
    p.wait_for_timeout(200)
    asks = "Tap a street on the map" in p.inner_text(".judge")
    piece = op(
        "(() => { const f = l.planner, q = f.index.get(l.sel), i = [...f.pieces(q)].sort((a, b) => f.area.road[a] - f.area.road[b])[0], a = f.area.a, m = window.lupadMap; m.x = (a[i*4]+a[i*4+2])/2; m.y = (a[i*4+1]+a[i*4+3])/2; m.s = 1.2; m.redraw(); return [i, m.w / 2, m.h / 2]; })()"
    )
    bx = p.locator("canvas").first.bounding_box()
    p.touchscreen.tap(bx["x"] + piece[1], bx["y"] + piece[2])
    p.wait_for_timeout(400)
    st = op("l.street")
    p.locator(".levels button").nth(2).click()
    p.wait_for_timeout(300)
    ok("one street marked by itself", asks and st is not None and op(f"l.log.streets.get({st})?.v") == 2, st)
    p.locator(".levels button:has-text('Whole square')").click()
    p.wait_for_timeout(200)
    tab("Report")
    j = json.loads(saved(lambda: p.click("text=GIS map")).read_text())
    ok("the map file holds the street", any(q["properties"]["level"] == 2 for q in j["features"]), len(j["features"]))

    # ---- share: a file from one phone to another
    tab("Share")
    f = saved(lambda: p.click("text=Save as a file"))
    q = phone()
    q.evaluate(f"window.skip = {p.evaluate('window.skip')}")
    q.click("role=tab[name=/^Share/]")
    q.set_input_files("label:has-text('Open a file') input", str(f))
    q.wait_for_timeout(1200)
    ok(
        "a whole operation as a file",
        "Joined operation" in q.inner_text("body")
        and op("[l.log.legs.size, l.log.streets.size]") == op("[l.log.legs.size, l.log.streets.size]", q),
        f.name,
    )
    p.click("text=Send as text")
    p.click("text=Copy the text")
    p.wait_for_timeout(200)
    ok("copy the text", p.evaluate("window.copied").startswith("LPD1/"))

    # ---- photos: two of one square, one after the other
    p2 = phone()
    p2.click("text=Stop for photos")
    p2.click("text=2 km")
    p2.click("text=Plan the first flights")
    p2.wait_for_timeout(700)
    at = p2.evaluate(
        "(() => { const f = window.lupadMap.look.legs[0].plan.flight.points.filter((q) => q.photo)[4]; return [f.lon, f.lat]; })()"
    )
    p2.locator(".card:not(.call)").nth(0).get_by_text("It took off").click()
    p2.wait_for_timeout(150)
    p2.locator(".card:not(.call)").nth(0).get_by_text("It landed").click()
    p2.locator(".card:not(.call)").nth(0).get_by_text("Save", exact=True).click()
    names = [photo(out / f"P{i}.jpg", at[0], at[1], i) for i in (1, 2)]
    p2.click("role=tab[name=/^Mark/]")
    p2.wait_for_timeout(300)
    p2.set_input_files("input[multiple]", [str(n) for n in names])
    p2.wait_for_timeout(900)
    first = p2.locator("img.photo").get_attribute("alt")
    p2.click("text=Next photo of this square")
    p2.wait_for_timeout(200)
    ok("two photos of one square", p2.locator("img.photo").get_attribute("alt") != first, first)

    # ---- the end of an operation
    tab("Plan")
    p.click("text=Finish this operation")
    p.wait_for_timeout(200)
    p.click("text=Start a new operation")
    p.wait_for_timeout(150)
    asked = "This clears the flights and marks" in p.inner_text(".panel")
    p.click("text=Tap again to clear this operation")
    p.wait_for_timeout(600)
    ok(
        "a new operation, after asking twice",
        asked and op("l.log.legs.size + l.log.squares.size + l.log.streets.size") == 0,
    )
    p.wait_for_timeout(700)
    p.reload()
    p.wait_for_timeout(1500)
    ok("and it stays empty after a reload", op("l.log.legs.size") == 0)
    ok("no errors on the page", not errs, errs[:3])
    b.close()
print("\n" + (f"{len(bad)} FAILED: {bad}" if bad else "all passed"))
sys.exit(bool(bad))
