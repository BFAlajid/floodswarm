"""From an ordinary website: does the app open with no signal, keep the work, and take a new version only when nobody is using the old one? python3 test/install.py"""

import re, shutil, sys, tempfile, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

bad = []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n)[:170])
    bad.append(w) if not c else None


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


web = Path(tempfile.mkdtemp()) / "floodswarm"
shutil.copytree(Path(__file__).resolve().parent.parent / "dist", web)


def serve(port=0):
    s = ThreadingHTTPServer(("127.0.0.1", port), partial(Quiet, directory=str(web.parent)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


ANDROID = "Mozilla/5.0 (Linux; Android 13; SM-A135F Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) "
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    c = b.new_context(viewport=dict(width=390, height=844), has_touch=True)
    errs = []
    s = serve()
    port = s.server_address[1]
    home = f"http://127.0.0.1:{port}/floodswarm/"

    def new(url=home):
        p = c.new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(url)
        p.wait_for_function(
            "document.querySelector('.panel') && !document.body.innerText.includes('Loading the map')", timeout=60000
        )
        p.wait_for_timeout(700)
        return p

    p = new()
    p.evaluate("navigator.serviceWorker.ready.then(() => 1)")
    ok("Chrome finds what it needs to install it", p.locator("link[rel=manifest]").count() == 1)
    apple = b.new_context()
    apple.add_init_script("Object.defineProperty(navigator, 'standalone', { value: false })")
    q = apple.new_page()
    q.goto(home)
    q.wait_for_selector("text=squares of")
    ok(
        "an iPhone is told to put it on the home screen, other phones are not",
        q.locator("text=Add to Home Screen").count() == 1 and p.locator("text=Add to Home Screen").count() == 0,
    )
    apple.close()
    for name, ua, want in (
        (
            "Messenger on Android",
            ANDROID + "Version/4.0 Chrome/119.0.6045.163 Mobile Safari/537.36 [FB_IAB/Orca-Android;FBAV/434.0;]",
            "Open Lupad in Chrome",
        ),
        (
            "Messenger on an iPhone",
            IPHONE + "Mobile/15E148 [FBAN/MessengerForiOS;FBAV/434.0]",
            "Open the page in Safari",
        ),
        ("Safari on an iPhone", IPHONE + "Version/17.0 Mobile/15E148 Safari/604.1", ""),
        ("Chrome on Android", ANDROID.replace("; wv", "") + "Chrome/119.0.0.0 Mobile Safari/537.36", ""),
    ):
        inside = b.new_context(user_agent=ua)
        q = inside.new_page()
        q.goto(home)
        q.wait_for_selector("text=squares of")
        said = q.locator(".loose").inner_text() if q.locator(".loose").count() else ""
        ok(
            f"{name}: " + ("says that no file gets saved there" if want else "no word"),
            want in said if want else said == "",
            said,
        )
        inside.close()
    p.click("text=Plan the first flights")
    p.wait_for_selector(".card")
    p.wait_for_timeout(900)
    op = re.search(r"Operation (\w+)", p.inner_text(".top"))[1]
    q = c.new_page()
    q.goto(home + "lupad.html")
    ok("the one-file copy beside it is still itself", q.evaluate("!!document.getElementById('area-north')"))
    q.close()
    p.close()

    s.shutdown()
    s.server_close()
    p = new()
    ok("opens with the network gone, and the work is there", op in p.inner_text(".top"), p.inner_text(".top"))
    ok("and on the Fly tab", p.locator(".card").count() == 2)
    p.click("role=tab[name=/^Report/]")
    with p.expect_download(timeout=30000) as d:
        p.click("text=Save Lupad as a file for another phone")
    copy = Path(d.value.path()).read_bytes()
    ok(
        "with the network gone it hands itself on as one file, the same as ours",
        d.value.suggested_filename == "lupad.html" and copy == (web / "lupad.html").read_bytes(),
        f"{len(copy)} bytes",
    )
    p.click("text=Start a new operation")
    p.click("text=Tap again to clear")
    p.wait_for_timeout(500)
    p.click("role=tab[name=/^Plan/]")
    p.click("text=South")
    p.wait_for_selector("text=Naga.", timeout=30000)
    ok("the other maps are there too", "South" in p.inner_text(".top"), p.inner_text(".top"))
    p.close()

    # a new version on the website
    for f, a, x in (
        ("index.html", "<title>Lupad</title>", "<title>Lupad new</title>"),
        ("sw.js", '"lupad-', '"lupad-new'),
    ):
        t = (web / f).read_text()
        assert a in t
        (web / f).write_text(t.replace(a, x, 1))
    s = serve(port)
    p = new()
    p.evaluate("navigator.serviceWorker.getRegistration().then((r) => r.update())")
    p.wait_for_function("navigator.serviceWorker.getRegistration().then((r) => !!r.waiting)", timeout=30000)
    p.reload()
    p.wait_for_timeout(1500)
    ok("a crew at work keeps the version it has", p.title() == "Lupad", p.title())
    p.close()
    p = c.new_page()
    p.goto("about:blank")
    p.wait_for_timeout(1500)
    p.goto(home)
    p.wait_for_timeout(1500)
    old = p.evaluate("caches.keys()")
    ok("once it is closed the new one opens", p.title() == "Lupad new" and len(old) == 1, (p.title(), old))
    ok("no errors", not errs, errs[:3])
    b.close()
shutil.rmtree(web.parent)
print(f"{len(bad)} FAILED {bad}" if bad else "all passed")
sys.exit(bool(bad))
