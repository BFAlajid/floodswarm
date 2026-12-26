"""An operation with film and live marks: two crews and a command post, no network. python3 test/film.py <out dir>"""

import re, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
bad = []
URL = f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html"


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n)[:200])
    bad.append(w) if not c else None


film, short = (
    out / "film.webm",
    out / "short.webm",
)  # 26 minutes with the seconds written into the picture as brightness, so that a jump can be checked
for f, d in ((film, 1560), (short, 1140)):
    if not f.exists():
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"color=c=gray:s=160x90:r=1:d={d}",
                "-c:v",
                "libvpx",
                "-b:v",
                "40k",
                "-g",
                "5",
                str(f),
            ],
            check=True,
        )
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    errs = []
    tab = lambda p, n: p.click(f"role=tab[name=/^{n}/]")

    def phone():
        c = b.new_context(
            viewport=dict(width=390, height=844),
            device_scale_factor=2,
            has_touch=True,
            accept_downloads=True,
            offline=True,
        )
        c.add_init_script(
            "window.skip = 0; const real = Date.now.bind(Date); Date.now = () => real() + window.skip * 1000; navigator.clipboard.writeText = async (t) => { window.copied = t; };"
        )
        p = c.new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(URL)
        p.wait_for_selector("text=squares of", timeout=30000)
        return p

    def ahead(s, *ps):
        [p.evaluate(f"window.skip += {s}") for p in ps]
        [p.wait_for_timeout(650) for p in ps]

    news = lambda a, z: (
        tab(a, "Share"),
        a.click("text=Send as text"),
        a.wait_for_timeout(200),
        a.evaluate("document.querySelector('textarea[readonly]').value"),
        tab(z, "Share"),
    )

    def give(a, z):
        t = news(a, z)[3]
        z.fill("textarea[placeholder]", t)
        z.click("text=Take it in")
        z.wait_for_timeout(500)

    A = phone()
    A.click("text=South")
    A.wait_for_selector("text=Naga.", timeout=20000)
    A.select_option("label:has-text('Town') select", "Talisay City")
    A.click("text=Add a drone")
    A.click("text=Add a drone")
    A.click("text=2 km")
    A.wait_for_function("() => document.querySelector('.when')?.getAttribute('aria-busy') === 'false'", timeout=120000)
    w = A.inner_text(".when").replace("\n", " ").replace("\t", " ")
    ok("one town, forecast in hours", "Half of the flooded streets" in w and "99 of every 100" in w, w)
    ok(
        "film squares are wider",
        "squares of 120" in A.inner_text(".panel"),
        re.search(r"[\d,]+ squares of \d+", A.inner_text(".panel"))[0],
    )
    A.click("text=Plan the first flights")
    A.wait_for_timeout(700)
    card = lambda p, i: p.locator(".card:not(.call)").nth(i)
    n = int(re.search(r"(\d+)\s*squares", card(A, 0).inner_text())[1])
    ok(
        "four flights planned",
        A.locator(".card").count() == 4,
        card(A, 0).locator(".facts").inner_text().replace("\n", " "),
    )
    B = phone()
    give(A, B)
    tab(B, "Share")
    B.select_option("select", "0")
    tab(B, "Fly")
    C = phone()
    give(A, C)
    tab(C, "Share")
    C.select_option("select", "1")
    tab(C, "Fly")  # B: crew of drone 1, C: crew of drone 2, A: command post
    card(B, 0).get_by_text("It took off").click()
    B.wait_for_timeout(300)
    ok("on its way", "first street comes up" in B.inner_text(".live"), B.inner_text(".live"))
    ahead(300, B)
    t = B.inner_text(".live")
    i0 = int(re.search(r"square (\d+) of", t)[1])
    ok("the square under the drone", i0 > 5 and "Under the drone now" in t, t.replace("\n", " "))
    B.screenshot(path=out / "f1-live.png")
    B.locator(".live .levels button").nth(1).click()
    B.wait_for_timeout(200)
    ok("water marked in the air", "1 marked so far" in B.inner_text(".live"))
    ahead(60, B)
    i1 = int(re.search(r"square (\d+) of", B.inner_text(".live"))[1])
    ok("the drone moves on", 3 <= i1 - i0 <= 8, f"{i0} then {i1}")
    B.locator(".live .levels button").nth(0).click()
    [B.click("text=Farther on") for _ in range(6)]
    B.wait_for_timeout(300)
    i2 = int(re.search(r"square (\d+) of", B.inner_text(".live"))[1])
    ok("the crew can correct it", 1 <= i2 - i1 <= 5, f"{i1} then {i2}")
    ok(
        "call-in card",
        "2 squares with water the command post has not heard of" in B.inner_text(".call"),
        B.inner_text(".call ul").replace("\n", " | "),
    )
    B.click("text=Copy the message")
    B.wait_for_timeout(200)
    m = B.evaluate("window.copied")
    ok("message for people and for the phone", m.startswith("Lupad ") and "LPD" in m, m[:150])
    tab(A, "Share")
    A.fill("textarea[placeholder]", m)
    A.click("text=Take it in")
    A.wait_for_timeout(500)
    tab(A, "Report")
    A.wait_for_timeout(300)
    ok("command post has it while the drone still flies", "under water" in A.inner_text(".lead"), A.inner_text(".lead"))
    B.click("text=They have it")
    for _ in range(30):  # at once on a phone, later on a computer that is busy with other tests
        if not B.locator(".call").count():
            break
        B.wait_for_timeout(100)
    ok("card goes away", B.locator(".call").count() == 0)
    ahead(120, B)
    B.locator(".live .levels button").nth(2).click()
    ahead(1000, B)
    B.wait_for_timeout(5200)
    ok(
        "told to find a signal",
        "Drive to where the phone last had a signal" in B.inner_text(".call"),
        B.inner_text(".call .warn"),
    )
    card(B, 0).get_by_text("It landed").click()
    B.wait_for_timeout(200)
    t = card(B, 0).inner_text()
    ok("landing asks about the rest", f"The other {n - 3} looked dry" in t, t[-160:].replace("\n", " "))
    B.click(f"text=The other {n - 3} looked dry")
    B.wait_for_timeout(400)
    tab(B, "Report")
    B.wait_for_timeout(300)
    ok(
        "all squares judged",
        re.search(r"(\d+) squares flown, 0 still to judge", B.inner_text(".panel")),
        B.inner_text(".lead"),
    )
    # played back at four times the speed, one square that was missed in the air
    tab(B, "Mark")
    B.wait_for_timeout(300)
    ok(
        "offers to play the film back",
        "1 film to play back" in B.inner_text(".panel"),
        B.locator(".card").first.inner_text().replace("\n", " "),
    )
    B.click("text=Play back drone 1, flight 1")
    B.wait_for_timeout(200)
    B.set_input_files("input[accept^='video']", str(film))
    B.wait_for_function(
        "() => { const v = document.querySelector('video'); return v && v.currentTime > 3; }", timeout=20000
    )
    rate = B.evaluate("document.querySelector('video').playbackRate")
    B.evaluate("document.querySelector('video').currentTime = 700")
    B.wait_for_timeout(900)
    t = B.inner_text(".live")
    i3 = int(re.search(r"square (\d+) of", t)[1])
    B.screenshot(path=out / "f4-playback.png")
    ok(
        "four times as fast, and it knows the square",
        rate == 4 and 0.3 * n < i3 < 0.65 * n,
        f"at 700 s of 1560: square {i3} of {n}",
    )
    B.locator(".live .levels button").nth(0).click()
    B.wait_for_timeout(200)
    ok(
        "missed water marked",
        "4 marked on this flight" in B.inner_text(".live"),
        B.inner_text(".live").split("\n")[-3:],
    )
    B.click("text=Seen to the end")
    B.wait_for_timeout(400)
    ok("film is off the list", "to play back" not in B.inner_text(".panel"))
    tab(B, "Report")
    B.wait_for_timeout(300)
    print("     ", B.inner_text(".lead"))
    # the other crew is not sure and opens the film
    mins = int(re.search(r"(\d+) min\s*in the air", card(C, 1).inner_text())[1])
    card(C, 1).get_by_text("It took off").click()
    ahead(1500, C)
    card(C, 1).get_by_text("It landed").click()
    C.wait_for_timeout(200)
    C.click("text=Not sure, check the film")
    C.wait_for_timeout(300)
    tab(C, "Mark")
    C.wait_for_timeout(400)
    t = C.inner_text(".panel")
    s = re.search(r"flight 1, about (\d+) min (\d+) s after", t)
    ok("says where in the film", s, t[:200].replace("\n", " "))
    C.set_input_files("input[accept^='video']", str(short))
    C.wait_for_function(
        "() => { const v = document.querySelector('video'); return v && v.readyState > 1 && v.currentTime > 1; }",
        timeout=20000,
    )
    T = int(s[1]) * 60 + int(s[2])
    want = T * 1140 / (mins * 60) - 4
    got = C.evaluate("(() => { const v = document.querySelector('video'); v.pause(); return v.currentTime; })()")
    ok(
        "the film jumps there, at the pace of the film",
        abs(got - want) < 5 + T * 0.05,
        f"planned {T} s of about {mins} min, film 19 min: wanted {want:.0f}, at {got:.0f} s",
    )
    C.click("text=30 s later")
    C.wait_for_timeout(600)
    g2 = C.evaluate("(() => { const v = document.querySelector('video'); v.pause(); return v.currentTime; })()")
    ok("and moves along when corrected", 24 < g2 - got < 38, f"{got:.0f} then {g2:.0f}")
    C.screenshot(path=out / "f2-film.png")
    C.locator(".levels button").nth(1).click()
    C.wait_for_timeout(700)
    t2 = C.evaluate("document.querySelector('video').currentTime")
    ok("next square, next moment", abs(t2 - g2) > 3, f"{t2:.0f} s")
    # the drone cut the film in two files: a square late in the flight lies in the second one
    for k, d in (("a", 400), ("b", 700)):
        if not (out / f"DJI_000{'ab'.index(k) + 1}.webm").exists():
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c=gray:s=160x90:r=1:d={d}",
                    "-c:v",
                    "libvpx",
                    "-b:v",
                    "40k",
                    "-g",
                    "5",
                    str(out / f"DJI_000{'ab'.index(k) + 1}.webm"),
                ],
                check=True,
            )
    srt = out / "DJI_0001.SRT"
    srt.write_text(
        "\n\n".join(
            f"{i + 1}\n00:00:{i:02d},000 --> 00:00:{i + 1:02d},000\n[latitude: 0.000000] [longitude: 0.000000]"
            for i in range(30)
        )
    )
    C.click("text=Open another film")
    C.wait_for_timeout(300)
    C.set_input_files("input[accept^='video']", [str(out / "DJI_0002.webm"), str(srt), str(out / "DJI_0001.webm")])
    C.wait_for_selector("video", timeout=20000)
    seen = set()
    for _ in range(90):
        if C.locator("video").count() == 0:
            break
        C.wait_for_timeout(120)
        seen.add(C.locator("video").get_attribute("aria-label"))
        if len(seen) > 1:
            break
        C.locator(".levels button").nth(0).click()
    C.wait_for_timeout(900)
    v = C.evaluate(
        "(() => { const v = document.querySelector('video'); v.pause(); return [v.currentTime, v.duration]; })()"
    )
    ok(
        "a film in two files",
        seen == {"Film DJI_0001.webm", "Film DJI_0002.webm"} and v[1] > 650 and v[0] < 60,
        f"{sorted(seen)}, second file at {v[0]:.0f} s of {v[1]:.0f}",
    )
    # the next flight learns from the water
    tab(B, "Fly")
    B.click("text=Plan its next flight >> nth=0")
    B.wait_for_timeout(600)
    ok("next flight planned", "Flight 2, ready to go" in card(B, 0).inner_text())
    B.screenshot(path=out / "f3-next.png")
    ok("no errors", not errs, errs[:3])
    b.close()
print(f"{len(bad)} FAILED {bad}" if bad else "all passed")
sys.exit(bool(bad))
