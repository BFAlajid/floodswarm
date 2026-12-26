"""Is the work still there after the page was closed, loaded again, or opened twice on one phone? python3 test/keep.py <out dir>"""

import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
FILE = Path(__file__).resolve().parent.parent / "dist/lupad.html"
PAGE = f"file://{FILE}"
# Android's Chrome opens a downloaded file under an address of its own kind (content://), which may store nothing.
# A page with this header gets such an address too.
LOCKED = "http://phone.test/lupad.html"
HEADER = {"Content-Security-Policy": "sandbox allow-scripts allow-downloads allow-forms allow-modals"}
FULL = "Storage.prototype.setItem=function(){throw new DOMException('no space','QuotaExceededError')}"
COUNT = "window.writes=0;const w=Storage.prototype.setItem;Storage.prototype.setItem=function(...a){window.writes++;return w.apply(this,a)}"
bad = []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n)[:170])
    bad.append(w) if not c else None


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    errs = []
    tab = lambda p, n: p.click(f"role=tab[name=/^{n}/]")

    def phone(script=None, locked=False):
        c = b.new_context(viewport=dict(width=390, height=844), has_touch=True, accept_downloads=True, offline=True)
        if script:
            c.add_init_script(script)
        if locked:
            c.route(LOCKED, lambda r: r.fulfill(body=FILE.read_bytes(), content_type="text/html", headers=HEADER))
        c.home = LOCKED if locked else PAGE
        return c

    def new(c):
        p = c.new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("dialog", lambda d: d.accept())
        p.goto(c.home)
        ready(p)
        return p

    def ready(p):
        p.wait_for_function(
            "document.querySelector('.panel') && !document.body.innerText.includes('Loading the map')", timeout=60000
        )
        p.wait_for_timeout(700)

    def fly(p):
        """Drone 1 flies, lands, and its photos wait."""
        tab(p, "Plan")
        p.click("text=Stop for photos")
        p.click("text=Plan the first flights")
        p.wait_for_selector(".card")
        c = p.locator(".card").nth(0)
        c.get_by_text("It took off").click()
        c.get_by_text("It landed").click()
        c.get_by_text("Save", exact=True).click()

    def mark(p, n):
        tab(p, "Mark")
        p.wait_for_timeout(300)
        for _ in range(n):
            p.locator(".levels button").nth(1).click()
            p.wait_for_timeout(60)

    def state(p):
        """Which operation, and how many squares were judged."""
        tab(p, "Report")
        p.wait_for_timeout(300)
        op = re.search(r"Operation (\w+)", p.inner_text(".top"))
        m = re.search(r"([\d,]+) squares flown, (\d+) still to judge", p.inner_text(".panel"))
        return (op[1] if op else None), int(m[1].replace(",", "")) - int(m[2])

    bar = lambda p: p.inner_text(".loose") if p.locator(".loose").count() else ""

    # an ordinary phone
    c = phone()
    p = new(c)
    fly(p)
    mark(p, 5)
    a = state(p)
    ok("nothing to warn about when the work is kept", a[1] == 5 and not bar(p), a)
    mark(p, 1)
    p.close()  # at once: the last tap must not get lost
    p = new(c)
    ok("closed right after a tap, opened again", state(p) == (a[0], 6), state(p))
    kept = "Object.values(localStorage).join()"
    p.wait_for_timeout(700)
    was = p.evaluate(kept)
    tab(p, "Mark")
    p.wait_for_timeout(300)
    t0, n = p.evaluate("performance.now()"), 0
    while p.evaluate("performance.now()") - t0 < 1500:  # a crew that taps all the time, never half a second of quiet
        p.locator(".levels button").nth(n % 2).click()
        n += 1
    ok("the work is stored while a crew goes on tapping", p.evaluate(kept) != was, f"{n} taps in 1.5 s")

    # a browser that keeps nothing, and one that is full
    for name, how in (("refused", dict(locked=True)), ("full", dict(script=FULL))):
        c = phone(**how)
        p = new(c)
        p.wait_for_timeout(600)
        if name == "refused":
            ok("the page has no storage, as on Android", p.evaluate("self.origin") == "null")
        ok(f"storage {name}: the app says so before the first flight", "forgets your work" in bar(p), bar(p))
        fly(p)
        mark(p, 5)
        p.wait_for_timeout(700)
        a = state(p)
        ok(f"storage {name}: and offers a file", "Save it as a file" in bar(p), bar(p))
        p.reload()
        ready(p)
        ok(f"storage {name}: loaded again in the same tab, all there", state(p) == a, state(p))
        for i in range(3):
            mark(p, 1)
            p.wait_for_timeout(100)
            p.reload()  # hardly a moment after the tap
            ready(p)
        ok(f"storage {name}: loaded again right after a tap, three times", state(p) == (a[0], a[1] + 3), state(p))
        a = state(p)
        p.wait_for_timeout(700)
        with p.expect_download() as d:
            p.click(".loose button")
        f = out / d.value.suggested_filename
        d.value.save_as(f)
        p.wait_for_timeout(900)
        ok(f"storage {name}: no warning once it is in a file", not bar(p), bar(p))
        mark(p, 1)
        p.wait_for_timeout(900)
        ok(f"storage {name}: the warning is back with the next mark", "forgets your work" in bar(p), bar(p))
        p.close()
        p = new(c)
        gone = state(p)
        tab(p, "Share")
        p.set_input_files("input[accept*='text/plain']", str(f))
        p.wait_for_timeout(1500)
        ok(f"storage {name}: a new tab starts empty, the file brings it back", not gone[1] and state(p) == a, state(p))

    # the file opened twice on one phone
    c = phone(COUNT)
    p = new(c)
    fly(p)
    mark(p, 5)
    p.wait_for_timeout(800)
    a = state(p)
    q = new(c)
    ok("a second tab goes on with the same operation", state(q) == a, state(q))
    mark(q, 3)
    q.wait_for_timeout(1500)
    ok("what one tab marks is in the other", state(p) == (a[0], 8), state(p))
    mark(p, 2)
    p.wait_for_timeout(1500)
    ok("and the other way round", state(q) == (a[0], 10), state(q))
    mark(q, 1)
    q.wait_for_timeout(1500)
    had = state(p)[1]
    tab(q, "Mark")
    q.get_by_text("Undo").first.click()
    q.wait_for_timeout(2500)
    ok("a mark that was taken back stays away in both", (had, state(q)[1], state(p)[1]) == (11, 10, 10), state(p))
    p.wait_for_timeout(1500)
    w = [x.evaluate("window.writes") for x in (p, q)]
    p.wait_for_timeout(5000)
    ok("two tabs do not answer each other for ever", w == [x.evaluate("window.writes") for x in (p, q)], w)
    r = new(c)
    ok("a third tab has everything", state(r) == (a[0], 10), state(r))
    r.close()

    # another operation in the second tab
    tab(q, "Report")
    q.click("text=Start a new operation")
    q.click("text=Tap again to clear")
    q.wait_for_timeout(900)
    tab(q, "Plan")
    q.click("text=Plan the first flights")
    q.wait_for_timeout(1500)
    n = state(q)
    ok("the second tab starts another operation", n[0] and n[0] != a[0], n)
    mark(p, 1)
    p.wait_for_timeout(1200)
    ok(
        "the first tab keeps its own, and says that it is not stored",
        state(p) == (a[0], 11) and "nother tab" in bar(p),
        (state(p), bar(p)),
    )
    r = new(c)
    ok("nothing was written over", state(r)[0] == n[0], state(r))

    # Back, on Android also a swipe from the edge of the map
    for name, locked, says in (
        ("stored", False, "stays on this phone"),
        ("in this tab only", True, "Save it as a file"),
    ):
        k = phone(locked=locked)
        z = k.new_page()
        z.on("dialog", lambda d: d.accept())
        z.goto("about:blank")
        z.goto(k.home)
        ready(z)
        z.go_back()
        ok(f"work {name}: with nothing begun, Back leaves", z.url == "about:blank")
        z.goto(k.home)
        ready(z)
        fly(z)
        z.wait_for_timeout(700)
        z.go_back()
        z.wait_for_timeout(300)
        ok(f"work {name}: in the middle of it the first Back stays and says so", says in z.inner_text(".note"))
        z.locator(".card").nth(0).click()
        z.go_back()
        z.wait_for_timeout(300)
        ok("after another tap it takes two again", z.url == k.home and says in z.inner_text(".note"))
        z.go_back()
        z.wait_for_timeout(500)
        ok("the second one leaves", z.url == "about:blank", z.url)
        k.close()

    # a file app that shows the page and runs no scripts
    v = b.new_context(java_script_enabled=False).new_page()
    v.goto(f"file://{FILE}")
    ok("a viewer without scripts says where to open it", "Open the file in Chrome" in v.locator("body").inner_text())
    ok("no errors", not errs, errs[:3])
    b.close()
print(f"{len(bad)} FAILED {bad}" if bad else "all passed")
sys.exit(bool(bad))
