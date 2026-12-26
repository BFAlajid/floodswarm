"""A whole operation with photos, clicked through like a person would, on two phones with no network. test/film.py does the same with film. python3 test/journey.py <out dir>"""

import csv, io, json, re, sys, zipfile
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from fake_photo import photo

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
URL = f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html"
bad = []


def ok(what, cond, note=""):
    print(("ok   " if cond else "FAIL ") + what, note)
    bad.append(what) if not cond else None


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    errs = []

    def phone():
        c = b.new_context(
            viewport=dict(width=390, height=844),
            device_scale_factor=2,
            has_touch=True,
            accept_downloads=True,
            offline=True,
        )
        p = c.new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.goto(URL)
        p.wait_for_selector("text=squares of", timeout=30000)
        return p

    def shot(p, n):
        p.screenshot(path=out / f"{n}.png")

    tab = lambda p, n: p.click(f"role=tab[name=/^{n}/]")

    def get(p, click):
        with p.expect_download() as d:
            p.click(click)
        f = out / d.value.suggested_filename
        d.value.save_as(f)
        return f

    A = phone()
    A.wait_for_function("() => document.querySelector('.bars b')?.textContent.includes('%')", timeout=60000)
    ok("forecast shows", True, A.inner_text(".bars").replace("\n", " "))
    A.click("text=2 km")
    A.click("text=Stop for photos")
    A.click("text=Plan the first flights")
    A.wait_for_timeout(500)
    cards = A.locator(".card:not(.call)")
    ok("two flights planned", cards.count() == 2 and "ready to go" in cards.nth(0).inner_text())
    f = get(A, ".card:nth-of-type(1) >> text=Save the flight file") if False else None
    with A.expect_download() as d:
        cards.nth(0).locator("button:has-text('Save the flight file')").click()
    k = out / d.value.suggested_filename
    d.value.save_as(k)
    z = zipfile.ZipFile(k)
    w = z.read("wpmz/waylines.wpml").decode()
    ok(
        "DJI file holds both parts",
        set(z.namelist()) == {"wpmz/template.kml", "wpmz/waylines.wpml"},
        f"{k.name}, {w.count('<Placemark>')} points, {w.count('takePhoto')} photos",
    )
    with A.expect_download() as d:
        cards.nth(0).get_by_text("Pilot's sheet").click()
    d.value.save_as(out / "sheet.html")
    ok("pilot's sheet saved", "turn by turn" in (out / "sheet.html").read_text())
    cards.nth(0).get_by_text("It took off").click()
    A.wait_for_timeout(200)
    ok("drone 1 in the air", "back at" in cards.nth(0).inner_text())
    shot(A, "a1-air")
    # second phone joins by photographing the code from the first one's screen
    tab(A, "Share")
    A.wait_for_timeout(400)
    parts = int((re.search(r"Part \d+ of (\d+)", A.inner_text(".panel")) or [0, 1])[1])
    B = phone()
    shot(A, "a2-share")
    tab(B, "Share")
    for i in range(parts * 3):
        A.locator("canvas.qr").screenshot(path=out / "qr.png")
        im = Image.open(out / "qr.png").convert("RGB")
        im = im.rotate(4, expand=True, fillcolor=(90, 90, 90)).resize((int(im.width * 0.8), int(im.height * 0.8)))
        bg = Image.new("RGB", (im.width + 200, im.height + 260), (90, 90, 90))
        bg.paste(im, (90, 120))
        bg.save(out / "qr_photo.jpg", quality=80)
        B.set_input_files("input[capture]", str(out / "qr_photo.jpg"))
        B.wait_for_timeout(700)
        if "Joined" in B.inner_text("body"):
            break
        A.wait_for_timeout(900)
    ok("second phone joined by code", "Joined operation" in B.inner_text("body"), f"{parts} part(s)")
    tab(B, "Fly")
    B.wait_for_timeout(300)
    ok(
        "second phone sees both flights",
        "back at" in B.locator(".card:not(.call)").nth(0).inner_text()
        and "ready to go" in B.locator(".card:not(.call)").nth(1).inner_text(),
    )
    shot(B, "b1-fly")
    ok(
        "same routes on both",
        B.locator(".card:not(.call) .facts").all_inner_texts()
        == (tab(A, "Fly") or A.wait_for_timeout(200) or A.locator(".card:not(.call) .facts").all_inner_texts()),
    )
    # phone B flies drone 2, phone A lands drone 1 early; both judge squares, then swap news as text
    tab(B, "Share")
    B.select_option("select", "1")
    tab(B, "Fly")
    B.locator(".card:not(.call)").nth(1).get_by_text("It took off").click()
    B.wait_for_timeout(150)
    B.locator(".card:not(.call)").nth(1).get_by_text("It landed").click()
    B.locator(".card:not(.call)").nth(1).get_by_text("Save", exact=True).click()
    B.wait_for_timeout(300)
    A.locator(".card:not(.call)").nth(0).get_by_text("It landed").click()
    A.locator("input[type=range]").fill("40")
    A.locator(".card:not(.call)").nth(0).get_by_text("Save", exact=True).click()
    A.wait_for_timeout(300)
    # photos with a position land on the right square
    pts = [tuple(map(float, m)) for m in re.findall(r"<coordinates>([\d.]+),([\d.]+)</coordinates>", w)][1:4]
    names = [photo(out / f"DJI_{i}.jpg", lon, lat, i) for i, (lon, lat) in enumerate(pts)]
    tab(A, "Mark")
    A.wait_for_timeout(300)
    A.set_input_files("input[multiple]", [str(n) for n in names])
    A.wait_for_timeout(900)
    ok("photos placed", "3 photos placed" in A.inner_text("body"))
    ok("photo shown for judging", A.locator("img.photo").count() == 1)
    shot(A, "a3-mark")
    n = 0
    for i in range(12):
        A.locator(".levels button").nth([0, 1, 2, 3, 4, 0][i % 6]).click()
        A.wait_for_timeout(60)
        n += 1
    left = int(re.search(r"(\d+) left to judge", A.inner_text(".panel"))[1])
    ok("queue counts down", left == 40 - n, f"{left} left")
    A.click("text=Undo")
    A.wait_for_timeout(100)
    ok("undo works", int(re.search(r"(\d+) left to judge", A.inner_text(".panel"))[1]) == left + 1)
    A.locator(".levels button").nth(2).click()
    tab(B, "Mark")
    B.wait_for_timeout(200)
    [(B.locator(".levels button").nth(i % 3).click(), B.wait_for_timeout(50)) for i in range(9)]
    shot(B, "b2-mark")
    for X, Y in ((A, B), (B, A)):
        tab(X, "Share")
        X.click("text=Send as text")
        X.wait_for_timeout(200)
        t = X.input_value("textarea[readonly]")
        tab(Y, "Share")
        Y.fill("textarea[placeholder]", "\n".join(reversed(t.split("\n"))))
        Y.click("text=Take it in")
        Y.wait_for_timeout(500)
        ok(
            "news taken in",
            "new facts" in Y.inner_text("body"),
            f"{len(t.split(chr(10)))} messages, {len(t)} characters",
        )
    tab(A, "Report")
    tab(B, "Report")
    A.wait_for_timeout(300)
    B.wait_for_timeout(300)
    ra, rb = (p.inner_text(".panel").split("Take it with you")[0] for p in (A, B))
    ok("both phones report the same", ra == rb, ra.split("\n")[0])
    shot(A, "a4-report")
    f = get(A, "text=Incident table")
    rows = list(csv.reader(io.StringIO(f.read_text("utf-8-sig"))))
    ok(
        "incident table",
        rows[0][:4] == ["REGION", "PROVINCE", "CITY / MUNICIPALITY", "BARANGAY"] and len(rows) > 1,
        " | ".join(rows[1]),
    )
    f = get(A, "text=GIS map")
    g = json.loads(f.read_text())
    ok("GeoJSON", len(g["features"]) > 20, f"{len(g['features'])} pieces")
    get(A, "text=Google Earth")
    get(A, "text=Street list")
    # next flights avoid what is done; the page survives a reload
    tab(A, "Fly")
    A.locator(".card:not(.call)").nth(0).get_by_text("Plan its next flight").click()
    A.wait_for_timeout(500)
    ok("next flights planned", A.locator(".card:not(.call)").nth(0).inner_text().count("Flight 2") == 1)
    before = A.locator(".card:not(.call) .facts").all_inner_texts()
    A.wait_for_timeout(900)
    A.reload()
    A.wait_for_timeout(1500)
    tab(A, "Fly")
    A.wait_for_timeout(400)
    ok("work survives a reload", A.locator(".card:not(.call) .facts").all_inner_texts() == before)
    # a crew that stands somewhere else: another listed spot, then its own spot tapped on the map; the other phone must follow from the "only new" text
    card = lambda p, i: p.locator(".card:not(.call)").nth(i)
    spot0 = card(A, 0).locator("a").get_attribute("href")
    card(A, 0).locator("summary:has-text('somewhere else')").click()
    card(A, 0).locator("details button.link").first.click()
    A.wait_for_timeout(400)
    spot1 = card(A, 0).locator("a").get_attribute("href")
    ok(
        "another listed spot",
        spot1 != spot0 and "ready to go" in card(A, 0).inner_text(),
        f"{spot0[-20:]} -> {spot1[-20:]}",
    )
    card(A, 0).get_by_text("Tap my own spot").click()
    A.wait_for_timeout(200)
    bx = A.locator("canvas").first.bounding_box()
    A.touchscreen.tap(bx["x"] + 150, bx["y"] + 150)
    A.wait_for_timeout(600)
    spot2 = card(A, 0).locator("a").inner_text()
    ok("own spot from a tap", "Own spot" in spot2, spot2)
    shot(A, "a5-own")
    tab(A, "Share")
    A.click("text=Send as text")
    A.locator("input[type=checkbox]").first.check() if A.locator("input[type=checkbox]").count() else None
    A.wait_for_timeout(300)
    t = A.input_value("textarea[readonly]")
    tab(B, "Share")
    B.fill("textarea[placeholder]", t)
    B.click("text=Take it in")
    B.wait_for_timeout(700)
    tab(B, "Fly")
    B.wait_for_timeout(500)
    tab(A, "Fly")
    A.wait_for_timeout(300)
    ok(
        "other phone follows",
        card(B, 0).locator("a").inner_text() == spot2
        and card(B, 0).locator(".facts").inner_text() == card(A, 0).locator(".facts").inner_text(),
        f"{len(t)} characters",
    )
    ok("no errors on the page", not errs, str(errs[:3]))
    b.close()
print("\n" + (f"{len(bad)} FAILED: {bad}" if bad else "all passed"))
sys.exit(bool(bad))
