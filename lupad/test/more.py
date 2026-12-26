"""The less travelled paths of the app. python3 test/more.py <out dir>"""

import io, re, sys, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
bad = []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n)[:170])
    bad.append(w) if not c else None


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    errs = []
    tab = lambda p, n: p.click(f"role=tab[name=/^{n}/]")

    def new():
        p = b.new_context(
            viewport=dict(width=390, height=844), has_touch=True, accept_downloads=True, offline=True
        ).new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html")
        p.wait_for_selector("text=squares of", timeout=30000)
        return p

    def got(p, loc):
        with p.expect_download() as d:
            loc.click()
        f = out / d.value.suggested_filename
        d.value.save_as(f)
        return f

    p = new()
    p.select_option("select[aria-label='Model of drone 1']", "litchi")
    p.select_option("select[aria-label='Model of drone 2']", "ardu")
    p.click("text=Add a drone")
    p.select_option("select[aria-label='Model of drone 3']", "hand")
    p.click("text=Add a drone")
    p.select_option("select[aria-label='Model of drone 4']", "mini4")
    p.wait_for_timeout(300)
    p.click("text=Plan the first flights")
    p.wait_for_timeout(700)
    c = lambda i: p.locator(".card").nth(i)
    f = got(p, c(0).locator("button:has-text('Save the flight file')"))
    ok("Litchi csv", f.suffix == ".csv" and f.read_text().startswith("latitude,longitude"), f.name)
    f = got(p, c(1).locator("button:has-text('Save the flight file')"))
    n = zipfile.ZipFile(f).namelist()
    ok("ArduPilot files", sorted(x.split(".")[-1] for x in n) == ["plan", "plan", "waypoints"], n)
    f = got(p, c(2).get_by_text("Save the flight sheet"))
    ok("hand-flown sheet", "turn by turn" in f.read_text(), f.name)
    head = f.read_text().split("<thead>")[1].split("</thead>")[0]
    ok(
        "every printed page of it names the drone and the columns",
        "Drone 3 flight 1" in head and "<th>Leg</th>" in head,
    )
    # the practice mission of DJI Fly carries the drone's codes; the new file must take them and its name
    z = io.BytesIO()
    w = zipfile.ZipFile(z, "w")
    info = "<kml xmlns:wpml='x'><Document><wpml:missionConfig><wpml:droneInfo>\n<wpml:droneEnumValue>77777</wpml:droneEnumValue><wpml:droneSubEnumValue>5</wpml:droneSubEnumValue></wpml:droneInfo></wpml:missionConfig></Document></kml>"
    w.writestr("wpmz/template.kml", info)
    w.writestr("wpmz/waylines.wpml", info)
    w.close()
    d = out / "0A1B2C3D-1111-2222-3333-444455556666.kmz"
    d.write_bytes(z.getvalue())
    c(3).locator("summary:has-text('How to load')").click()
    c(3).locator("input[type=file]").set_input_files(str(d))
    p.wait_for_timeout(300)
    f = got(p, c(3).locator("button:has-text('Save the flight file')"))
    x = zipfile.ZipFile(f).read("wpmz/waylines.wpml").decode()
    ok(
        "DJI Fly file takes over codes and name",
        f.name == d.name and "77777" in x and x.count("<Placemark>") > 10,
        f.name,
    )
    c(3).locator("input[type=file]").set_input_files(
        files=[dict(name="x.kmz", mimeType="application/zip", buffer=b"PK\x05\x06" + b"\0" * 18)]
    )
    p.wait_for_timeout(300)
    ok(
        "a wrong file is refused in plain words",
        "not a DJI waypoint file" in p.inner_text(".note"),
        p.inner_text(".note"),
    )
    # a drone is lost: its squares go back, the drone is out until someone ticks it back
    c(1).get_by_text("It took off").click()
    c(1).get_by_text("Drone lost").click()
    p.wait_for_timeout(400)
    ok("lost drone is out", "Out of action" in c(1).inner_text(), c(1).inner_text().replace("\n", " "))
    tab(p, "Plan")
    p.wait_for_timeout(200)
    ok("it shows in the plan", "Out of action" in p.inner_text(".panel"))
    p.locator("label:has-text('Out of action') input").click()
    tab(p, "Fly")
    p.wait_for_timeout(300)
    ok("and comes back", "Plan its next flight" in c(1).inner_text())
    c(0).get_by_text("Cancel this flight").click()
    p.wait_for_timeout(200)
    ok("cancel frees the drone", "Plan its next flight" in c(0).inner_text())
    # another operation's code is refused while this one runs, and taken after a fresh start
    q = new()
    q.click("text=South")
    q.wait_for_selector("text=Naga.", timeout=20000)
    q.click("text=Plan the first flights")
    q.wait_for_timeout(500)
    tab(q, "Share")
    q.click("text=Send as text")
    q.wait_for_timeout(200)
    t = q.input_value("textarea[readonly]")
    tab(p, "Share")
    p.fill("textarea[placeholder]", t)
    p.click("text=Take it in")
    p.wait_for_timeout(400)
    ok("other operation refused while busy", "another operation" in p.inner_text(".note"), p.inner_text(".note"))
    tab(p, "Report")
    p.click("text=Start a new operation")
    p.click("text=Tap again to clear")
    p.wait_for_timeout(500)
    tab(p, "Share")
    p.fill("textarea[placeholder]", t)
    p.click("text=Take it in")
    p.wait_for_timeout(1500)
    ok("joined after a fresh start, other map loaded", "South" in p.inner_text(".top"), p.inner_text(".top"))
    tab(p, "Share")
    p.fill("textarea[placeholder]", t.replace(t[60:63], "xyz", 1))
    p.click("text=Take it in")
    p.wait_for_timeout(300)
    ok(
        "damaged code refused",
        "missing or wrong" in p.inner_text(".note") or "parts" in p.inner_text(".panel"),
        p.inner_text(".note"),
    )
    # damage job on a chosen barangay, night camera, search job report
    r = new()
    r.click("text=Stop for photos")
    r.click("text=Damage check")
    r.click("label:has-text('heat camera') input")
    r.wait_for_timeout(500)
    ok(
        "heat camera makes smaller squares",
        "squares of 65 m" in r.inner_text(".panel") or "squares of 6" in r.inner_text(".panel"),
        re.search(r"[\d,]+ squares of \d+\sm", r.inner_text(".panel"))[0],
    )
    r.click("text=Plan the first flights")
    r.wait_for_timeout(600)
    r.locator(".card").nth(0).get_by_text("It took off").click()
    r.locator(".card").nth(0).get_by_text("It landed").click()
    r.locator(".card").nth(0).get_by_text("Save", exact=True).click()
    tab(r, "Mark")
    r.wait_for_timeout(300)
    for i in range(6):
        r.locator(".levels button").nth(i % 3).click()
        r.wait_for_timeout(60)
    r.click(".levels button:has-text('By street')")
    r.wait_for_timeout(200)
    ok("street mode asks for a tap", "Tap a street" in r.inner_text(".judge"))
    tab(r, "Report")
    r.wait_for_timeout(300)
    ok("damage report", "damaged houses" in r.inner_text(".lead"), r.inner_text(".lead"))
    f = got(r, r.locator('button:has-text("Incident table")'))
    ok("damage table", "Damaged Houses" in f.read_text("utf-8-sig"))
    # the signal was gone behind a hill, and a spot where nobody can take off
    s = new()
    s.click('role=button[name="2 km permit"]')
    s.wait_for_timeout(400)
    s.click("text=Plan the first flights")
    s.wait_for_timeout(700)
    k = s.locator(".card").nth(0)
    legs = lambda: s.evaluate(
        "[...lupadMap.look.log.legs.values()].filter(g=>g.unit===0).map(g=>({n:g.n,state:g.state,spot:g.spot,got:g.got,mute:!!g.mute,cells:g.cells}))"
    )
    k.get_by_text("It took off").click()
    k.get_by_text("It landed").click()
    ok("nothing about the signal when it filmed everything", not k.get_by_text("the signal was gone").count())
    k.locator("input[type=range]").fill("12")
    k.locator("label:has-text('the signal was gone') input").check()
    k.locator("button.go").click()
    s.wait_for_timeout(300)
    one = legs()[-1]
    ok("the log says that the signal was gone", one["mute"] and one["got"] == 12, one["got"])
    k.get_by_text("Plan its next flight").click()
    s.wait_for_timeout(700)
    two = legs()[-1]
    lost = one["cells"][12]
    ok("not sent there from that spot again", two["spot"] != one["spot"] or lost not in two["cells"], two["spot"])
    k.locator("summary:has-text('Take off somewhere else')").click()
    k.get_by_text("Nobody can take off here").click()
    s.wait_for_timeout(700)
    three = legs()[-1]
    ok(
        "another spot after one of no use",
        three["n"] > two["n"] and three["spot"] != two["spot"],
        (two["spot"], three["spot"]),
    )
    ask = lambda i: s.locator(".card").nth(i).get_by_text("Is it dry there?").count()
    ok("asks whether the first spot is dry, and only the first", not ask(0) and ask(1) == 1, (ask(0), ask(1)))
    first = lambda: s.evaluate(
        "[...lupadMap.look.log.legs.values()].filter(g=>g.unit===1).map(g=>({n:g.n,state:g.state,spot:g.spot}))"
    )
    was, wet = first()[-1], s.evaluate("lupadMap.look.log.streets.size")
    s.locator(".card").nth(1).get_by_text("No, there is water").click()
    s.wait_for_timeout(700)
    now = first()[-1]
    ok(
        "a first spot under water: another one, and its street on the map",
        now["spot"] != was["spot"] and now["state"] == 1 and s.evaluate("lupadMap.look.log.streets.size") == wet + 1,
        (was["spot"], now["spot"]),
    )
    ok("and the new one is asked about too", ask(1) == 1)
    tab(s, "Plan")
    s.wait_for_timeout(200)
    ok("the Plan tab counts it", "2 take-off spots marked as of no use" in s.inner_text(".panel"))
    s.click("text=Use them again")
    s.wait_for_timeout(300)
    ok("and gives it back", "of no use" not in s.inner_text(".panel"))
    ok("no errors", not errs, errs[:3])
    b.close()
print(f"{len(bad)} FAILED {bad}" if bad else "all passed")
sys.exit(bool(bad))
