"""A command post and two crews, each with its own phone, clicked through in a browser with no network: who may do what, what happens
when two of them act at the same moment, a drone that is not where the phone thinks, a reload, and a practice run that must not get out.
python3 test/crews.py <out dir>"""

import re, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
URL = f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html"
bad, errs = [], []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n).replace("\n", " ")[:230])
    bad.append(w) if not c else None


CLOCK = "window.skip = 0; const real = Date.now.bind(Date), off = Date.parse('2026-12-28T00:00:00Z') - real(); Date.now = () => real() + off + window.skip * 1000; Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (t) => { window.copied = t; } } });"  # eight in the morning in Cebu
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

    tab = lambda p, n: (p.click(f"role=tab[name=/^{n}/]"), p.wait_for_timeout(250))
    card = lambda p, i: p.locator(".card:not(.call)").nth(i)
    who = lambda p, v: (
        tab(p, "Share"),
        p.select_option("label:has-text('This phone is with') select", v),
        tab(p, "Fly"),
    )

    def ahead(s, *ps):
        [p.evaluate(f"window.skip += {s}") for p in ps]
        [p.wait_for_timeout(700) for p in ps]

    def give(a, z, to="", loud=True):
        tab(a, "Share")
        a.select_option("select[aria-label='Who gets my news']", to)
        a.click("text=Send as text")
        a.wait_for_timeout(250)
        t = a.input_value("textarea[readonly]")
        tab(z, "Share")
        z.fill("textarea[placeholder]", t)
        z.click("text=Take it in")
        z.wait_for_timeout(700)
        if loud and to != "":
            a.locator("button:has-text('has it')").click()
            a.wait_for_timeout(150)
        return t

    A = phone()
    A.click("text=South")
    A.wait_for_selector("text=Naga.", timeout=20000)
    A.select_option("label:has-text('Town') select", "Talisay City")
    A.select_option("select[aria-label='Model of drone 2']", "m30t")
    A.click("text=2 km")
    A.wait_for_timeout(500)

    # a practice run stays on its phone, and says so in every file
    A.click("text=Watch a practice run")
    A.wait_for_timeout(800)
    A.click("text=480×")
    A.wait_for_timeout(9000)
    tab(A, "Share")
    t = A.inner_text(".panel")
    ok("practice: no code to give away", "practice run" in t and A.locator("canvas.qr").count() == 0, t)
    tab(A, "Report")
    A.wait_for_timeout(300)
    files = {}
    for n in ("Incident table", "Street list", "Google Earth", "GIS map"):
        with A.expect_download() as d:
            A.click(f"text={n}")
        d.value.save_as(out / d.value.suggested_filename)
        files[d.value.suggested_filename] = (out / d.value.suggested_filename).read_text("utf-8-sig")
    lines = [x for x in files[[f for f in files if "incidents" in f][0]].splitlines()[1:] if x]
    ok(
        "practice: every file says that it is made up",
        all(f.startswith("PRACTICE_") and "PRACTICE RUN, MADE UP" in x for f, x in files.items())
        and lines
        and all("PRACTICE RUN" in x for x in lines),
        f"{list(files)} {lines[0][:120] if lines else ''}",
    )
    fake = A.evaluate("(() => { const m = window.lupadMap.look.log; return m.squares.size; })()")
    A.click("text=End the practice run")
    A.wait_for_timeout(500)
    ok("practice: gone afterwards", fake > 20 and A.evaluate("window.lupadMap.look.log.squares.size") == 0, fake)

    # too much wind for everybody
    wind = lambda v: (A.locator("label:has-text('Wind at the ground') input").fill(str(v)), A.wait_for_timeout(500))
    wind(12)
    ok(
        "too much wind: no plan, and it says why",
        A.locator("button:has-text('Plan the first flights')").is_disabled()
        and "too much wind today" in A.inner_text(".panel"),
    )
    wind(3)
    A.click("text=Plan the first flights")
    A.wait_for_timeout(700)
    B, C = phone(), phone()
    give(A, B, "0")
    give(A, C, "1")
    ok(
        "both crews joined",
        all(card_n == 2 for card_n in (tab(p, "Fly") and p.locator(".card").count() for p in (B, C))),
    )
    who(B, "0")
    who(C, "1")
    ok(
        "a crew sees the other drone and cannot touch it",
        "Another crew flies this one" in card(B, 1).inner_text()
        and card(B, 1).locator("button").count() == 0
        and "ready to go" in card(B, 1).inner_text()
        and card(B, 0).get_by_text("It took off").count() == 1,
        card(B, 1).inner_text(),
    )

    # both crews put down their own take-off spot before they have talked to each other
    def own(p, i, dx, dy):
        card(p, i).locator("summary:has-text('somewhere else')").click()
        card(p, i).get_by_text("Tap my own spot").click()
        p.wait_for_timeout(200)
        s = p.evaluate(
            f"(() => {{ const m = window.lupadMap, f = m.look.legs.find((x) => x.leg.unit === {i}).plan.flight.spot; m.x = f.x; m.y = f.y; m.s = 0.5; m.redraw(); return [m.w / 2, m.h / 2]; }})()"
        )
        bx = p.locator("canvas").first.bounding_box()
        p.touchscreen.tap(bx["x"] + s[0] + dx, bx["y"] + s[1] + dy)
        p.wait_for_timeout(800)
        return card(p, i).locator("a").get_attribute("href"), card(p, i).locator(".facts").inner_text()

    b1, c1 = own(B, 0, 45, 30), own(C, 1, -40, 35)
    ok(
        "own spots",
        "Own spot" in card(B, 0).inner_text() and "Own spot" in card(C, 1).inner_text(),
        (b1[0][-22:], c1[0][-22:]),
    )
    give(B, A, "-1")
    give(C, A, "-1")
    give(A, B, "0")
    give(A, C, "1")
    [tab(p, "Fly") for p in (A, B, C)]
    same = [
        [(card(p, i).locator("a").get_attribute("href"), card(p, i).locator(".facts").inner_text()) for i in (0, 1)]
        for p in (A, B, C)
    ]
    ok("two own spots at the same moment: both stay, on every phone", all(s == [b1, c1] for s in same), same[0])

    # crew 1 flies. The command post thinks that its phone is gone, takes the drone over and plans on
    t = card(A, 0).inner_text()
    ok(
        "the command post leaves a drone to its crew",
        "from its own phone" in t and "ready to go" in t and card(A, 0).get_by_text("It took off").count() == 0,
        t,
    )
    card(B, 0).get_by_text("It took off").click()
    B.wait_for_timeout(300)
    route = lambda p: p.evaluate(
        "(() => { const l = window.lupadMap.look.legs.find((x) => x.leg.unit === 0 && x.leg.state === 5); return l ? JSON.stringify([l.leg.n, l.leg.cells, l.leg.spot]) : ''; })()"
    )
    r0 = route(B)
    ahead(60, A, B, C)
    card(A, 0).get_by_text("That phone is gone").click()
    A.wait_for_timeout(300)
    card(A, 0).get_by_text("Cancel this flight").click()
    A.wait_for_timeout(200)
    card(A, 0).get_by_text("Plan its next flight").click()
    A.wait_for_timeout(500)
    A.click("role=tab[name=/^Plan/]")
    wind(5)
    give(A, B, "0")
    tab(B, "Fly")
    ok(
        "a plan from the command post does not touch the drone in the air",
        route(B) == r0 and "back at" in card(B, 0).inner_text(),
        card(B, 0).inner_text()[:90],
    )
    give(B, A, "-1")
    tab(A, "Fly")
    ok("and the command post learns that it flies", "back at" in card(A, 0).inner_text(), card(A, 0).inner_text()[:60])

    # where is the drone really? A tap on the map says it
    tab(B, "Fly")
    ahead(400, B)
    i0 = int(re.search(r"square (\d+) of", B.inner_text(".live"))[1])
    at = lambda k: B.evaluate(
        f"(() => {{ const m = window.lupadMap, l = m.look.legs.find((x) => x.leg.unit === 0), q = l.plan.flight.over[{k}]; m.x = q[0]; m.y = q[1]; m.s = 0.2; m.redraw(); return [m.w / 2, m.h / 2]; }})()"
    )
    x, y = at(i0 + 6)
    bx = B.locator("canvas").first.bounding_box()
    B.touchscreen.tap(bx["x"] + x + 4, bx["y"] + y - 5)
    B.wait_for_timeout(400)
    ok(
        "a tap on the route stays on the Fly tab",
        B.locator("role=tab[name=/^Fly/]").get_attribute("aria-selected") == "true"
        and B.get_by_text("Is drone 1 over this square now?").count() == 1,
    )
    B.screenshot(path=out / "c1-here.png")
    B.get_by_text("Yes, put the phone right").click()
    B.wait_for_timeout(700)
    i1 = int(re.search(r"square (\d+) of", B.inner_text(".live"))[1])
    ok("and the phone follows the drone", abs(i1 - (i0 + 7)) <= 1, f"square {i0}, tapped {i0 + 7}, now {i1}")
    gap = B.evaluate(
        f"(() => {{ const m = window.lupadMap, l = m.look.legs.find((x) => x.leg.unit === 0), q = l.plan.flight.over[{i1 - 1}], p = m.droneAt(0); return Math.hypot(q[0] - p[0], q[1] - p[1]); }})()"
    )
    ok("the drone on the map is over that square", gap < 110, f"{gap:.0f} m from its centre")

    # water that is marked after the message was copied is not in it, and must stay on the list
    B.locator(".live .levels button").nth(1).click()
    ahead(5, B)
    B.click("text=Copy the message")
    ahead(45, B)
    B.locator(".live .levels button").nth(1).click()
    B.wait_for_timeout(200)
    B.click("text=They have it")
    B.wait_for_timeout(300)
    ok(
        "water after the message stays on the list",
        B.locator(".call").count() == 1 and B.inner_text(".call h3").startswith("1 square"),
        B.inner_text(".call h3") if B.locator(".call").count() else "gone",
    )

    # a crew may not wipe out by "undo" what others have heard
    tab(B, "Mark")
    B.click("text=Undo")
    B.wait_for_timeout(300)
    n = B.evaluate("[...window.lupadMap.look.log.squares.values()].filter((m) => m.v > 0 && m.v < 7).length")
    ok("undo", n == 1, n)

    # the other crew loses its drone while the command post changes the wind
    tab(C, "Fly")
    card(C, 1).get_by_text("It took off").click()
    C.wait_for_timeout(200)
    card(C, 1).get_by_text("Drone lost").click()
    C.wait_for_timeout(500)
    A.click("role=tab[name=/^Plan/]")
    wind(4)
    give(C, A, "-1")
    tab(A, "Fly")
    A.wait_for_timeout(300)
    state = A.evaluate(
        "(() => { const o = window.lupadMap.look.log.op; return [o.setup.wind, o.units.map((u) => !!u.out)]; })()"
    )
    ok("a lost drone and a new wind at the same moment: both count", state == [4, [False, True]], state)

    # landing, watching the film, and a reload in the middle of the work
    tab(B, "Fly")
    ahead(1500, B)
    card(B, 0).get_by_text("It landed").click()
    B.wait_for_timeout(200)
    B.locator("button:has-text('looked dry')").click()
    B.wait_for_timeout(300)
    tab(B, "Mark")
    film = out / "film.webm"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=160x90:r=1:d=60"]
        + ["-c:v", "libvpx", "-b:v", "40k", "-g", "5", str(film)],
        check=True,
    )
    B.click("text=Play back drone 1")
    B.set_input_files("input[accept^='video']", str(film))
    B.click("text=Seen to the end")
    B.wait_for_timeout(900)
    had = "to play back" in B.inner_text(".panel")
    skip = B.evaluate("window.skip")
    B.reload()
    B.evaluate(f"window.skip = {skip}")
    B.wait_for_timeout(1800)
    tab(B, "Mark")
    B.wait_for_timeout(300)
    ok(
        "a film that was watched stays off the list after a reload",
        not had and "to play back" not in B.inner_text(".panel"),
    )
    tab(B, "Share")
    t = B.inner_text(".panel")
    ok("and the phone still knows whose it is and who has its news", "Only what is new since" in t, t[:300])
    B.click("text=Give everything again")
    B.wait_for_timeout(200)
    ok("everything once more, on request", "Everything so far" in B.inner_text(".panel"))
    B.screenshot(path=out / "c2-share.png")

    ok("no errors on the page", not errs, errs[:3])
    b.close()
print("\n" + (f"{len(bad)} FAILED: {bad}" if bad else "all passed"))
sys.exit(bool(bad))
