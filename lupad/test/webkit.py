"""The app in WebKit, the engine under every browser on an iPhone: from opening the page to a reload in the middle of a flight.
python3 test/webkit.py [folder for pictures]     Ubuntu 24.04: apt-get install webkit2gtk-driver xvfb dbus-x11"""

import base64, glob, json, os, signal, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

PAGE = f"file://{Path(__file__).resolve().parent.parent}/dist/lupad.html"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if OUT:
    OUT.mkdir(parents=True, exist_ok=True)
PORT = 4777
bad = []


def ok(w, c, n=""):
    print(("ok   " if c else "FAIL ") + w, str(n).replace("\n", " ")[:200])
    bad.append(w) if not c else None


def call(method, path, body=None):
    r = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            return json.load(f)["value"]
    except urllib.error.HTTPError as e:
        raise SystemExit(e.read().decode()[:400]) from None


env = dict(
    os.environ,
    DISPLAY=":77",
    TZ="Asia/Manila",
    LIBGL_ALWAYS_SOFTWARE="1",
    WEBKIT_DISABLE_COMPOSITING_MODE="1",
    WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS="1",
)
quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
screen = subprocess.Popen(["Xvfb", ":77", "-screen", "0", "800x1200x24"], **quiet)
time.sleep(1)
driver = subprocess.Popen(
    ["dbus-run-session", "--", "WebKitWebDriver", f"--port={PORT}"], env=env, start_new_session=True, **quiet
)
time.sleep(1.5)
try:
    browser = glob.glob("/usr/lib/*/webkit2gtk-4.1/MiniBrowser")[0]
    want = {"browserName": "MiniBrowser", "webkitgtk:browserOptions": {"binary": browser, "args": ["--automation"]}}
    s = call("POST", "/session", {"capabilities": {"alwaysMatch": want}})
    S = "/session/" + s["sessionId"]
    js = lambda t: call("POST", S + "/execute/sync", {"script": f"return ({t})", "args": []})
    text = lambda: js("document.body.innerText")

    def until(t, sec=60):
        end = time.time() + sec
        while time.time() < end:
            if js(t) is True:
                return True
            time.sleep(0.3)
        return False

    def press(label):
        return js(
            f"(()=>{{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim().startsWith({json.dumps(label)})&&!x.disabled);if(b)b.click();return !!b}})()"
        )

    def tap(label):
        """A real one, as by a finger. The browser tells them apart."""
        e = call(
            "POST", S + "/element", {"using": "xpath", "value": f"//button[starts-with(normalize-space(.), '{label}')]"}
        )
        call("POST", f"{S}/element/{list(e.values())[0]}/click", {})

    def shot(name):
        if OUT:
            (OUT / f"{name}.png").write_bytes(base64.b64decode(call("GET", S + "/screenshot")))

    call("POST", S + "/window/rect", {"width": 390, "height": 844})
    call("POST", S + "/url", {"url": PAGE})
    ok(
        f"WebKit {s['capabilities']['browserVersion']}: the map loads",
        until("/squares of/.test(document.body.innerText)"),
    )
    js(
        "(window.got=[],HTMLAnchorElement.prototype.click=function(){const n=this.download;fetch(this.href).then(r=>r.arrayBuffer()).then(b=>got.push([n,b.byteLength]))},1)"
    )
    shot("plan")
    tap("Plan the first flights")
    ok("it plans the first flights", until("/It took off/.test(document.body.innerText)"))
    shot("fly")
    press("Save the flight file")
    ok("it saves a flight file", until("got.some(g=>/kmz$/.test(g[0])&&g[1]>2000)", 15), js("String(got)"))
    tap("It took off")
    ok(
        "the crew marks water on the live picture",
        until("!!document.querySelector('.live .levels button')", 90)
        and js("(document.querySelector('.live .levels button').click(),true)")
        and until("/1 marked so far/.test(document.body.innerText)", 5),
    )
    shot("live")
    call("POST", S + "/back", {})
    ok("the first Back stays", until("/Back once more closes Lupad/.test(document.body.innerText)", 5))
    press("Share")
    time.sleep(0.8)
    ok("it draws the code", js("!!document.querySelector('canvas.qr')"))
    shot("share")
    press("Report")
    time.sleep(0.5)
    r = js("document.querySelector('main').innerText.slice(0,200)")
    ok("the report has it", "of street under water" in r, r)
    shot("report")
    time.sleep(1)
    call("POST", S + "/refresh", {})
    until("!!window.lupadMap && !!lupadMap.look && !!lupadMap.look.planner")
    ok(
        "after a reload the flight and the mark are there",
        "1 in the air" in text() and js("lupadMap.look.log.squares.size") == 1,
    )
    ok("nothing broke", js("!document.querySelector('.broke')"))
    call("DELETE", S)
finally:
    os.killpg(driver.pid, signal.SIGTERM)  # with the browser that it started
    screen.terminate()
print(f"{len(bad)} FAILED {bad}" if bad else "all passed")
sys.exit(bool(bad))
