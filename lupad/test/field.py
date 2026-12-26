"""What goes wrong around the drones: one breaks on the ground, a phone shows the wrong time or cannot play the film, a crew stands in the wrong place, the work goes on the next day.
python3 test/field.py <out dir>    needs ffmpeg"""

import csv, datetime as dt, io, re, shutil, subprocess, sys, tempfile, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
DIST = Path(__file__).resolve().parent.parent / "dist"
FILE = f"file://{DIST}/lupad.html"
# an address of the kind that Android gives a downloaded file: such a page may not ask the phone where it is
LOCKED = "http://phone.test/lupad.html"
HEADER = {"Content-Security-Policy": "sandbox allow-scripts allow-downloads allow-forms allow-modals"}
START = dt.datetime(2026, 12, 28, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=8)))
bad = []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n)[:200])
    bad.append(w) if not c else None


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


web = Path(tempfile.mkdtemp()) / "web"
shutil.copytree(DIST, web)
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(web)))
threading.Thread(target=server.serve_forever, daemon=True).start()
SITE = f"http://127.0.0.1:{server.server_address[1]}/"

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    errs = []
    tab = lambda p, n: p.click(f"role=tab[name=/^{n}/]")
    look = lambda p, js: p.evaluate(f"(()=>{{const l=lupadMap.look,o=l.log.op;return {js}}})()")

    def new(url=FILE, clock=0, **more):
        """clock: hours that this phone is wrong"""
        c = b.new_context(
            viewport=dict(width=390, height=844),
            has_touch=True,
            accept_downloads=True,
            **{"timezone_id": "Asia/Manila", **more},
        )
        if url == LOCKED:
            c.route(
                LOCKED,
                lambda r: r.fulfill(body=(DIST / "lupad.html").read_bytes(), content_type="text/html", headers=HEADER),
            )
        c.clock.install(time=START + dt.timedelta(hours=clock))
        p = c.new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("dialog", lambda d: d.accept())
        p.goto(url)
        p.wait_for_selector("text=squares of", timeout=30000)
        return p

    def code(p):
        """The code on its screen, as a picture."""
        tab(p, "Share")
        p.click("text=Show a code")
        p.wait_for_timeout(300)
        f = out / f"code{len(list(out.glob('code*.png')))}.png"
        p.locator("canvas.qr").screenshot(path=f)
        return str(f)

    def photograph(p, f):
        tab(p, "Share")
        p.locator("label:has-text('Photograph a code') input").set_input_files(f)
        p.wait_for_function("document.querySelector('.note')", timeout=20000)
        p.wait_for_function(
            "document.querySelector('.panel') && !document.body.innerText.includes('Loading the map')", timeout=30000
        )
        p.wait_for_timeout(400)

    # ---------- a drone goes home after the crews have joined
    post = new()
    post.click("text=South")
    post.wait_for_selector("text=Naga.", timeout=20000)
    post.click("text=Add a drone")
    post.select_option("select[aria-label='Model of drone 3']", "m3e")
    post.wait_for_timeout(300)
    ok(
        "before anybody has joined, a drone is simply taken off the list",
        post.locator("[aria-label='Remove drone 1']").count() == 1,
    )
    f = code(post)
    crews = []
    for i in range(3):
        p = new()
        photograph(p, f)
        tab(p, "Share")
        p.select_option("label:has-text('This phone is with') select", str(i))
        crews.append(p)
    tab(post, "Plan")
    post.click("[aria-label='Drone 1 is out of action']")
    post.wait_for_timeout(400)
    ok(
        "afterwards it stays on the list, out of action",
        len(look(post, "o.units")) == 3 and look(post, "o.units[0].out===true"),
        post.inner_text(".note"),
    )
    f = code(post)
    for i, p in enumerate(crews):
        photograph(p, f)
        tab(p, "Share")
        s = p.locator("label:has-text('This phone is with') select")
        has = s.evaluate("e=>e.options[e.selectedIndex].text")
        want = ["Matrice 30T", "Mini 4 Pro", "Mavic 3 Enterprise"][i]
        ok(
            f"crew {i + 1} still has its own drone",
            has.startswith(f"The crew of drone {i + 1}, ")
            and look(p, f"o.units[{i}].model") == ["m30t", "mini4", "m3e"][i],
            has,
        )
    tab(crews[0], "Fly")
    ok(
        "and the first one reads that its drone is out",
        "Out of action" in crews[0].locator(".card").nth(0).inner_text(),
    )
    ok("no clock is called wrong", not any(p.locator(".loose").count() for p in [post, *crews]))

    tab(post, "Report")
    s = post.inner_text(".panel")
    ok(
        "in the south no street is closed by the airport, and the real reason is given",
        "airport circle" not in s
        and re.search(r"[\d.]+ km lie beside power lines and towers or on ground too steep", s) is not None,
        re.search(r"judged\..*", s)[0],
    )

    tab(post, "Plan")
    s = post.inner_text(".panel")
    ok(
        "the forecast says which streets it leaves out",
        re.search(r"Not counted: \d+ of every 100 squares", s) is not None,
        re.search(r"Not counted.*|$", s)[0],
    )

    # ---------- a drone breaks on the ground
    p = new()
    p.click("text=Plan the first flights")
    p.wait_for_timeout(700)
    c = p.locator(".card").nth(0)
    c.get_by_text("It took off").click()
    ok("in the air it cannot go home: it lands or it is lost", not c.get_by_text("This drone is out for today").count())
    tab(p, "Plan")
    ok("not on the Plan tab either", p.locator("[aria-label='Drone 1 is out of action']").is_disabled())
    tab(p, "Fly")
    c.get_by_text("It landed").click()
    c.get_by_text("looked dry").click()
    p.wait_for_timeout(300)
    c.get_by_text("Plan its next flight").click()
    p.wait_for_timeout(600)
    c.get_by_text("This drone is out for today").click()
    p.wait_for_timeout(500)
    ok(
        "a drone that broke after the landing is out",
        "Out of action" in c.inner_text() and "others take over" in p.inner_text(".note"),
        p.inner_text(".note"),
    )
    ok("its planned flight is off", look(p, "[...l.log.legs.values()].filter(g=>g.unit===0).at(-1).state") == 3)
    c.get_by_text("It is back, use it again").click()
    p.wait_for_timeout(500)
    ok("and it can come back", "Plan its next flight" in c.inner_text())

    # ---------- a phone that was empty and has had no signal since
    host = new()
    f = code(host)
    for h, want in (
        (-2, "2 hours ahead of this one"),
        (2, "code was made 2 hours ago"),
        (-26, "26 hours ahead"),
        (0, ""),
    ):
        p = new(clock=h)
        photograph(p, f)
        said = p.locator(".loose").inner_text() if p.locator(".loose").count() else ""
        ok(
            f"a phone {h:+d} h off is told before the first flight",
            want in said if want else said == "",
            said or p.inner_text(".note"),
        )
    q = new(clock=-2)
    photograph(q, f)
    q.click("text=Both are right now")
    q.wait_for_timeout(200)
    ok("the line goes away with one tap", not q.locator(".loose").count())

    # ---------- the clock is set right in the middle of a flight, as Lupad asked
    boss = new()
    boss.click("text=Plan the first flights")
    boss.wait_for_timeout(900)
    p = new(clock=2, permissions=["clipboard-read", "clipboard-write"])
    photograph(p, code(boss))
    tab(p, "Share")
    p.select_option("label:has-text('This phone is with') select", "0")
    tab(p, "Fly")
    flying = lambda: p.evaluate("lupadMap.look.legs.find(l=>l.leg.state===5).clock")
    news = lambda: p.locator(".card.call h3").inner_text() if p.locator(".card.call").count() else ""
    p.locator(".card:not(.call)").nth(0).get_by_text("It took off").click()
    p.clock.run_for(200 * 1000)
    p.locator(".live .levels button").nth(1).click()
    p.wait_for_timeout(300)
    ok("two hours ahead: the first water waits to be called in", "1 square with water" in news(), news())
    p.clock.run_for(5000)
    p.click("text=Copy the message")
    p.click("text=They have it")
    p.wait_for_timeout(300)
    ok("and is gone from the list once they have it", news() == "", news())
    was = flying()
    p.clock.set_system_time(START + dt.timedelta(seconds=240))
    p.clock.run_for(20 * 1000)
    p.wait_for_timeout(300)
    ok("the clock is right again, and the drone is where it was", 0 < flying() - was < 40, (was, flying()))
    p.clock.run_for(40 * 1000)
    p.locator(".live .levels button").nth(2).click()
    p.wait_for_timeout(300)
    ok("water marked from now on still goes out", "with water" in news(), news())
    p.click("text=Copy the message")
    text = p.evaluate("navigator.clipboard.readText()")
    tab(boss, "Share")
    boss.fill("textarea[placeholder]", text)
    boss.click("text=Take it in")
    boss.wait_for_timeout(600)
    ok("and reaches the command post", look(boss, "l.log.squares.size") == 2, look(boss, "l.log.squares.size"))

    # ---------- a phone that is set to another time zone
    times = lambda p: re.findall(r"\d\d?:\d\d(?: [AP]M)?", p.locator(".card").nth(0).inner_text())
    tab(host, "Plan")
    host.click("text=Plan the first flights")
    host.wait_for_timeout(900)
    host.locator(".card").nth(0).get_by_text("It took off").click()
    host.wait_for_timeout(400)
    f = code(host)
    tab(host, "Fly")
    for zone, odd in (("Asia/Tokyo", True), ("America/Los_Angeles", True), ("Asia/Singapore", False)):
        p = new(timezone_id=zone)
        photograph(p, f)
        tab(p, "Fly")
        t, other = times(p), p.locator("p.warn:has-text('another time zone')").count() == 1
        ok(
            f"a phone set to {zone} shows the same times as the others" + (" and says so" if odd else ""),
            t and t == times(host) and other == odd,
            (t, times(host)),
        )
    ok("the phone of the command post says nothing about zones", "time zone" not in host.inner_text("main"))

    # ---------- where the crew stands
    p = new(SITE, geolocation=dict(latitude=10.40, longitude=123.95), permissions=["geolocation"])
    p.click("text=2 km")
    p.click("text=Plan the first flights")
    p.wait_for_timeout(900)
    c = p.locator(".card").nth(0)
    spot = lambda x=p: x.evaluate(
        "(()=>{const l=lupadMap.look.legs.find(l=>l.leg.unit===0&&l.leg.state===1),f=l.plan.flight;return {lat:f.spot.lat,lon:f.spot.lon,ground:f.spot.ground,n:l.leg.n}})()"
    )
    s0 = spot()
    p.context.set_geolocation(dict(latitude=s0["lat"], longitude=s0["lon"], accuracy=6))
    c.get_by_text("How far am I from the pin?").click()
    p.wait_for_timeout(1500)
    ok("a crew on the pin reads so", "This phone is on the pin" in c.inner_text())
    p.clock.run_for(90 * 1000)
    p.wait_for_timeout(600)
    ok("still so a minute and a half later, without a step", "This phone is on the pin" in c.inner_text())
    ok(
        "and sees itself on the map",
        p.evaluate("!!lupadMap.look.here") and p.locator("[aria-label='Hide where I am']").count() == 1,
    )
    p.context.set_geolocation(dict(latitude=s0["lat"] + 0.0002, longitude=s0["lon"], accuracy=6))
    p.wait_for_timeout(1500)
    ok(
        "22 m off is fine",
        "20 m from the pin" in c.inner_text() and not c.locator("p.warn:has-text('from the pin')").count(),
    )
    p.context.set_geolocation(dict(latitude=s0["lat"] + 0.0011, longitude=s0["lon"] + 0.0006, accuracy=8))
    p.wait_for_timeout(1500)
    warn = c.locator("p.warn:has-text('from the pin')")
    ok(
        "140 m off is not",
        warn.count() == 1 and "140 m from the pin" in warn.inner_text(),
        warn.inner_text() if warn.count() else c.inner_text(),
    )
    p.screenshot(path=str(out / "where.png"))
    warn.get_by_role("button").click()
    p.wait_for_timeout(1200)
    s1 = spot()
    ok(
        "one tap plans it from there",
        abs(s1["lat"] - s0["lat"] - 0.0011) < 2e-5
        and abs(s1["lon"] - s0["lon"] - 0.0006) < 2e-5
        and s1["n"] == s0["n"] + 1,
        (s0, s1),
    )
    ok("and the phone is on the new pin", "This phone is on the pin" in c.inner_text())
    ok(
        "the place itself is not in the news for others",
        "lat" not in p.evaluate("JSON.stringify(lupadMap.look.log.op)"),
    )
    p.click("[aria-label='Hide where I am']")
    p.wait_for_timeout(300)
    ok(
        "the receiver goes off again",
        p.evaluate("!lupadMap.look.here") and "How far am I from the pin?" in c.inner_text(),
    )
    q = new(SITE, geolocation=dict(latitude=14.6, longitude=121.0, accuracy=8), permissions=["geolocation"])
    q.click("[aria-label='Where am I']")
    q.wait_for_selector(".note", timeout=20000)
    ok(
        "a phone in Manila is told that it is off the map",
        "outside the map" in q.inner_text(".note"),
        q.inner_text(".note"),
    )
    q = new(SITE)
    q.click("[aria-label='Where am I']")
    q.wait_for_timeout(800)
    ok(
        "a phone that says no gets a reason",
        q.locator(".note").count() == 1 and "browser's settings" in q.inner_text(".note"),
        q.inner_text(".note") if q.locator(".note").count() else "nothing",
    )
    q = new(LOCKED)
    q.click("[aria-label='Where am I']")
    q.wait_for_timeout(500)
    ok("so does a downloaded file", "on a website may" in q.inner_text(".note"), q.inner_text(".note"))

    # ---------- the next day
    p = new()
    p.click("text=Plan the first flights")
    p.wait_for_timeout(700)
    c = p.locator(".card").nth(0)
    c.get_by_text("It took off").click()
    p.clock.fast_forward(20 * 60 * 1000)
    c.get_by_text("It landed").click()
    c.get_by_text("Not sure, check the film").click()
    p.wait_for_timeout(300)
    # a film that this browser cannot play. Chrome for tests knows no H.265, like many a laptop
    f = out / "DJI_0001.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=d=2:s=320x180:r=5"]
        + ["-c:v", "libx265", "-x265-params", "log-level=none", "-tag:v", "hvc1", str(f)],
        check=True,
    )
    tab(p, "Mark")
    p.click("text=Play back drone 1, flight 1")
    p.set_input_files("input[accept^='video']", str(f))
    p.wait_for_selector(".note", timeout=20000)
    ok(
        "a film that it cannot play is called so",
        "cannot play DJI_0001.mp4" in p.inner_text(".note"),
        p.inner_text(".note"),
    )
    ok("and the way to open another one stays", p.locator("input[accept^='video']").count() == 1)
    # water at 09:20 in one barangay, then dry streets of the same one at 11:20. Times count from 26 hours before the operation, see HEAD
    p.evaluate(
        """(()=>{const l=lupadMap.look,g=[...l.log.legs.values()].find(g=>g.unit===0),p=l.planner,b=q=>p.area.bgy[[...p.pieces(q)][0]];
        const c=g.cells.filter(c=>b(p.index.get(c))===b(p.index.get(g.cells[3])));
        const h=93600;l.log.squares.set(c[0],{v:2,t:h+1200,by:255});l.log.squares.set(c[1],{v:1,t:h+3000,by:255});for(const x of c.slice(2))l.log.squares.set(x,{v:0,t:h+8400,by:255})})()"""
    )
    tab(p, "Report")
    p.wait_for_timeout(300)
    with p.expect_download() as d:
        p.get_by_text("Incident table for the situation report").click()
    rows = list(csv.DictReader(io.StringIO(Path(d.value.path()).read_text("utf-8-sig"))))
    ok(
        "the report gives the time of the water, not of the last dry street",
        len(rows) == 1 and "09:20" in rows[0]["TIME OF OCCURRENCE"],
        rows[0]["TIME OF OCCURRENCE"],
    )
    ok("and when it was seen last", "last at 09:50" in rows[0]["REMARKS"], rows[0]["REMARKS"])
    with p.expect_download() as d:
        p.get_by_text("Street list").click()
    rows = list(csv.DictReader(io.StringIO(Path(d.value.path()).read_text("utf-8-sig"))))
    what = [r["Flood depth"] for r in rows]
    kinds = list(dict.fromkeys(w.split(",")[0] for w in what))
    ok(
        "the street list names the water first, then what nobody has seen, then the dry streets",
        len(kinds) >= 4
        and kinds[0].startswith("0.5")
        and kinds[1].startswith("Under")
        and kinds[-1] == "Dry"
        and set(kinds[2:-1]) <= {"Not seen yet", "Not seen"},
        {k: sum(w.startswith(k) for w in what) for k in kinds},
    )
    ok(
        "with a reason where no drone may go",
        any("airport circle" in w for w in what) and any("power line" in w for w in what),
        sorted(set(what))[:9],
    )
    tab(p, "Share")
    p.select_option("select[aria-label='Who gets my news']", "1")
    p.get_by_text("The crew of drone 2 has it").click()
    p.wait_for_timeout(300)
    ok("today a time is enough", re.search(r"new since \d\d:\d\d", p.inner_text(".panel")) is not None)
    p.clock.fast_forward(22 * 3600 * 1000)
    p.wait_for_timeout(300)
    tab(p, "Plan")
    ok("the next day it says how to look a second time", "For a second look" in p.inner_text(".panel"))
    tab(p, "Share")
    p.select_option("select[aria-label='Who gets my news']", "1")
    p.wait_for_timeout(300)
    t = re.search(r"new since (.*?)\.", p.inner_text(".panel"))
    ok("the next day the weekday is there too", t is not None and t[1].startswith("Mon "), t and t[1])

    # one part of the screen breaks
    tab(p, "Plan")
    p.evaluate(
        "window.right=Date.prototype.toLocaleTimeString;Date.prototype.toLocaleTimeString=()=>{throw new Error('made up for this test')};0"
    )
    tab(p, "Share")
    broke = p.locator(".broke")
    if not broke.count():
        p.select_option("select[aria-label='Who gets my news']", "1")
    p.wait_for_timeout(300)
    ok("a fault in one tab leaves the others alone", broke.count() == 1 and p.locator("role=tab").count() == 5)
    with p.expect_download() as d:
        broke.get_by_text("Save the work as a file").click()
    ok("and the work can still be saved", len(Path(d.value.path()).read_text()) > 200, d.value.suggested_filename)
    p.evaluate("Date.prototype.toLocaleTimeString=right;0")
    broke.get_by_text("Try again").click()
    p.wait_for_timeout(300)
    ok("and the tab comes back", broke.count() == 0)
    ok("no errors", not errs, errs[:3])
    b.close()
print(f"{len(bad)} FAILED {bad}" if bad else "all passed")
sys.exit(bool(bad))
