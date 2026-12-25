"""Wind, dusk and water on the roads, clicked through on one phone. python3 test/roads.py <out dir>"""

import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
bad = []
errs = []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n).replace("\n", " ")[:210])
    bad.append(w) if not c else None


CLOCK = "window.skip = 0; const real = Date.now.bind(Date), off = Date.parse('2026-12-28T06:00:00Z') - real(); Date.now = () => real() + off + window.skip * 1000;"  # two in the afternoon in Cebu
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    c = b.new_context(
        viewport=dict(width=390, height=844),
        device_scale_factor=2,
        has_touch=True,
        offline=True,
        timezone_id="Asia/Manila",
    )
    c.add_init_script(CLOCK)
    p = c.new_page()
    p.on("pageerror", lambda e: errs.append(str(e)))
    tab = lambda n: p.click(f"role=tab[name=/^{n}/]")
    ahead = lambda s: (p.evaluate(f"window.skip += {s}"), p.wait_for_timeout(700))
    card = lambda i: p.locator(".card:not(.call)").nth(i)
    wind = lambda v: (p.locator("label:has-text('Wind at the ground') input").fill(str(v)), p.wait_for_timeout(500))
    done = lambda: (
        p.wait_for_timeout(600),
        p.wait_for_function(
            "() => document.querySelector('.when')?.getAttribute('aria-busy') === 'false'", timeout=180000
        ),
    )
    p.goto(f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html")
    p.wait_for_selector("text=squares of", timeout=30000)
    p.click("text=South")
    p.wait_for_selector("text=Naga.", timeout=20000)
    p.select_option("label:has-text('Town') select", "Talisay City")
    p.click("text=Add a drone")
    p.click("text=Add a drone")
    done()
    t = p.inner_text(".panel")
    m = re.search(r"(\d+) of every 100 stay unseen, because the water also cuts the roads", t)
    ok("in sight: says how much stays out of reach", m and 10 < int(m[1]) < 60, m and m[0])
    p.click("text=2 km")
    done()
    t = p.inner_text(".panel")
    m = re.search(r"Start now, and (\d+) of every 100 are known by sunset at ([\d:]+)", t)
    ok(
        "what is known by sunset",
        m and int(m[1]) > 80 and m[2].lstrip("0") in ("5:31", "5:32", "5:33", "5:34"),
        m and m[0],
    )
    ok("with 2 km nothing stays out of reach", "stay unseen" not in t)
    wind(7)
    t = p.inner_text(".panel")
    ok("wind up there", "makes about 9.8 m/s" in t)
    ok(
        "small drones stay down",
        "Drone 2, Drone 3, Drone 4: too much wind today" in t and "up to 5.7 m/s" in t,
        re.search(r"Drone 2, Drone 3[^\n]*", t)[0],
    )
    ok("rain", "Only drone 1 may fly in light rain" in t)
    p.click("text=Plan the first flights")
    p.wait_for_timeout(700)
    ok(
        "only the Matrice gets a flight",
        "ready to go" in card(0).inner_text()
        and all(
            "Too much wind up there" in card(i).inner_text() and "Plan its next flight" not in card(i).inner_text()
            for i in (1, 2, 3)
        ),
        card(1).inner_text(),
    )
    tab("Plan")
    wind(3)
    tab("Fly")
    p.click("text=Plan flights for everyone on the ground")
    p.wait_for_timeout(700)
    ok("the wind drops, the others get flights", all("ready to go" in card(i).inner_text() for i in range(4)))
    for r in range(8):  # fly until the next flight leaves from another spot
        card(0).get_by_text("It took off").click()
        ahead(500)
        p.locator(".live .levels button").nth(1).click()
        ahead(800)
        card(0).get_by_text("It landed").click()
        p.wait_for_timeout(200)
        p.click("text=looked dry")
        p.wait_for_timeout(300)
        card(0).get_by_text("Plan its next flight").click()
        p.wait_for_timeout(700)
        if "pack up, drive" in card(0).inner_text():
            break
    t = card(0).inner_text()
    ok("the drive to another spot", "pack up, drive" in t, re.search(r"From [^.]*\.|$", t)[0])
    p.click("button[aria-label='Show all flights']")
    p.wait_for_timeout(600)
    p.screenshot(path=out / "r1-way.png")
    way = lambda: p.evaluate(
        "(() => { const m = window.lupadMap, l = m.look.legs.find((x) => x.way.length), a = m.area.a; return l ? l.way.map((i) => [i, m.w / 2 + ((a[i * 4] + a[i * 4 + 2]) / 2 - m.x) * m.s, m.h / 2 - ((a[i * 4 + 1] + a[i * 4 + 3]) / 2 - m.y) * m.s]) : []; })()"
    )
    w = way()
    shut = w[len(w) // 2]
    card(0).get_by_text("Water on the road").click()
    p.wait_for_timeout(400)
    w = way()
    shut = w[len(w) // 2]
    bx = p.locator("canvas").first.bounding_box()
    ok("asks for the street", "Tap the street that is under water" in p.inner_text(".banner"))
    p.touchscreen.tap(bx["x"] + shut[1], bx["y"] + shut[2])
    p.wait_for_timeout(900)
    note = p.locator(".note").inner_text()
    ok(
        "street marked, new way or new spot",
        note.startswith("Marked as under water") and "ready to go" in card(0).inner_text(),
        note,
    )
    hit = p.evaluate("(() => { const s = window.lupadMap.look.log.streets; return [...s.keys()]; })()")
    ok("one street closed", len(hit) == 1, hit)
    ok("the new way does not use it", hit[0] not in [x[0] for x in way()], f"{len(way())} pieces")
    p.screenshot(path=out / "r2-closed.png")
    tab("Report")
    p.wait_for_timeout(300)
    ok("and it counts as flooded", "under water" in p.inner_text(".lead"), p.inner_text(".lead"))
    tab("Fly")
    left = p.evaluate("(Date.parse('2026-12-28T09:25:00Z') - Date.now()) / 1000")
    ahead(left)
    card(1).get_by_text("Cancel this flight").click()
    p.wait_for_timeout(200)
    card(1).get_by_text("Plan its next flight").click()
    p.wait_for_timeout(600)
    ok(
        "warns before sunset",
        "The sun sets at" in card(1).inner_text(),
        re.search(r"The sun sets[^.]*\.|$", card(1).inner_text())[0],
    )
    ahead(3 * 3600)
    for _ in range(16):  # the page looks at the clock every five seconds
        if "It is dark" in card(1).inner_text():
            break
        p.wait_for_timeout(500)
    ok(
        "warns at night",
        "It is dark. The sun is up at" in card(1).inner_text(),
        re.search(r"It is dark[^.]*\.[^.]*\.|$", card(1).inner_text())[0],
    )
    # ---- one battery: the crew drives while it charges, and hears what came in since
    c2 = b.new_context(viewport=dict(width=390, height=844), offline=True, timezone_id="Asia/Manila")
    c2.add_init_script(CLOCK)
    q = c2.new_page()
    q.on("pageerror", lambda e: errs.append(str(e)))
    tab, card = lambda n: q.click(f"role=tab[name=/^{n}/]"), lambda i: q.locator(".card:not(.call)").nth(i)
    ahead = lambda s: (q.evaluate(f"window.skip += {s}"), q.wait_for_timeout(700))
    q.goto(f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html")
    q.wait_for_selector("text=squares of", timeout=30000)
    q.click("text=South")
    q.wait_for_timeout(1500)
    q.select_option("label:has-text('Town') select", "Talisay City")
    q.wait_for_timeout(1500)
    q.click("text=2 km")
    q.wait_for_timeout(500)
    q.locator("summary:has-text('min a flight')").first.click()
    q.locator("label:has-text('atteries') input").first.fill("1")
    q.wait_for_timeout(500)
    q.click("text=Plan the first flights")
    q.wait_for_timeout(700)
    card(0).get_by_text("It took off").click()
    ahead(500)
    q.locator(".live .levels button").nth(1).click()
    ahead(900)
    card(0).get_by_text("It landed").click()
    q.wait_for_timeout(200)
    q.click("text=looked dry")
    q.wait_for_timeout(400)
    t = card(0).inner_text()
    m = re.search(r"next full battery is ready at about ([\d:]+)", t)
    now = q.evaluate("new Date(Date.now()).toTimeString().slice(0, 5)")
    mins = lambda s: int(s.split(":")[0]) % 12 * 60 + int(s.split(":")[1])
    ok("one battery: says when it is full", m and 40 <= (mins(m[1]) - mins(now)) % 720 <= 43, (now, m and m[0]))
    card(0).get_by_text("Plan its next flight").click()
    q.wait_for_timeout(700)
    t = card(0).inner_text()
    ok("the next plan shows it too", "next full battery" in t, re.search(r"The next full battery.*", t)[0])
    ahead(400)
    card(1).get_by_text("It took off").click()
    ahead(500)
    q.locator(".card:not(.call)").nth(1).locator(".live .levels button").nth(1).click()
    ahead(60)
    t = card(0).inner_text()
    m = re.search(r"\d+ more squares? with news since this plan\. Plan it again\.", t)
    ok("news from the other crew: offers a new plan", m, m and m[0])
    card(0).get_by_text("Plan it again", exact=True).click()
    q.wait_for_timeout(700)
    ok("planned again", "ready to go" in card(0).inner_text() and "with news since" not in card(0).inner_text())
    q.screenshot(path=out / "r3-battery.png")
    ok("no errors", not errs, errs[:3])
    b.close()
print(f"{len(bad)} FAILED {bad}" if bad else "all passed")
sys.exit(bool(bad))
