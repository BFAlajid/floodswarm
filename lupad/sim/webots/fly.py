"""Flies Lupad's exported files in Webots: the simulator moves the bodies, ArduPilot's own flight code flies them, one autopilot for every drone, all in one sky.

python3 fly.py <flights folder> <out folder> [names, comma separated] [key=value parameters ...]
The files go over the same radio messages that a ground station would use. Nothing in them is changed on the way."""

import json, math, os, shutil, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path

os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil, mavwp

HERE = Path(__file__).resolve().parent
ARDU = Path(os.environ.get("ARDUPILOT", HERE.parents[1] / "sources/ardupilot"))
WEBOTS = os.environ.get("WEBOTS_HOME", "/usr/local/webots")
K = 111318.84502145034
FULL = 263.2  # Wh in the two batteries
src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
want = sys.argv[3].split(",") if len(sys.argv) > 3 and "=" not in sys.argv[3] else []
extra = dict(a.split("=") for a in sys.argv[3:] if "=" in a)
STEP = int(extra.pop("step", 2))
LIMIT = float(extra.pop("limit", 1e9))
ORIGIN = extra.pop("origin", "123.8382,10.2385")  # of the 3D town. origin=mid: the middle of these take-off spots
flights = [f for f in json.load(open(src / "flights.json")) if not want or f["name"] in want]
ORIGIN = (
    tuple(sum(f["spot"][k] for f in flights) / len(flights) for k in ("lon", "lat"))
    if ORIGIN == "mid"
    else tuple(float(v) for v in ORIGIN.split(","))
)
BASE = int(os.environ.get("SLOT", 0))
COLOURS = ("0.95 0.55 0.1", "0.2 0.65 0.95", "0.9 0.25 0.5", "0.35 0.8 0.35")


def world():
    """One sky with every drone on its real take-off spot."""
    w = [
        "#VRML_SIM R2027a utf8",
        'EXTERNPROTO "../protos/LupadQuad.proto"',
        f'WorldInfo {{ basicTimeStep {STEP} coordinateSystem "ENU" gravity 9.81 optimalThreadCount 1 randomSeed 1 }}',
        "Viewpoint { position 0 0 30 }",
    ]
    for i, f in enumerate(flights):
        s = f["spot"]
        x, y = (s["lon"] - ORIGIN[0]) * K * math.cos(math.radians(ORIGIN[1])), (s["lat"] - ORIGIN[1]) * K
        w.append(
            f'Solid {{ translation {x:.3f} {y:.3f} {s["ground"] - 0.1:.3f} name "pad{i}" children [ Shape {{ geometry DEF P{i} Box {{ size 6 6 0.2 }} }} ] boundingObject USE P{i} }}'
        )
        w.append(
            f'LupadQuad {{ translation {x:.3f} {y:.3f} {s["ground"] + 0.125:.3f} rotation 0 0 1 {math.pi / 2} name "{f["name"]}" colour {COLOURS[i % 4]} '
            f'controllerArgs [ "{BASE + i}" "{f["wind"]}" "{f["from"]}" "{FULL}" "{out / (f["name"] + ".bin")}" ] }}'
        )
    d = Path(tempfile.mkdtemp(prefix="webots"))
    for n in ("protos", "controllers"):
        shutil.copytree(HERE / n, d / n)
    (d / "worlds").mkdir()
    (d / "worlds/fly.wbt").write_text("\n".join(w) + "\n")
    return d / "worlds/fly.wbt"


def autopilot(i, f):
    slot, tmp, s = BASE + i, tempfile.mkdtemp(prefix="sitl"), f["spot"]
    parm = {
        **dict(
            l.replace(",", " ").split()[:2] for l in open(HERE / "m30t.parm") if l.strip() and not l.startswith("#")
        ),
        "RTL_ALT": round(max(f["home"], 20) * 100),
        "WPNAV_SPEED": f["speed"] * 100,
        "BATT_CAPACITY": 11760,
        "BATT_LOW_MAH": round(11760 * f.get("back", 18) / 100),
        "BATT_CRT_MAH": round(11760 * 0.08),
        **extra,
    }
    Path(tmp, "x.parm").write_text("".join(f"{k} {v}\n" for k, v in parm.items()))
    a = [
        str(ARDU / "build/sitl/bin/arducopter"),
        "-S",
        f"-I{slot}",
        "--home",
        f"{s['lat']},{s['lon']},{s['ground']},0",
        "--model",
        "JSON:127.0.0.1",
        "--speedup",
        "100",
        "--defaults",
        f"{ARDU / 'Tools/autotest/default_params/copter.parm'},{tmp}/x.parm",
    ]
    return subprocess.Popen(a, cwd=tmp, stdout=open(out / f"{f['name']}.sitl.log", "w"), stderr=subprocess.STDOUT), tmp


def pilot(i, f, r):
    """What the person at the controls does: load the file, arm, press start, watch."""
    c = None
    for _ in range(400):
        try:
            c = mavutil.mavlink_connection(f"tcp:127.0.0.1:{5760 + 10 * (BASE + i)}", source_system=250, retries=1)
            break
        except OSError:
            time.sleep(0.1)
    if c is None:
        raise RuntimeError("the autopilot did not start")
    c.wait_heartbeat(timeout=60)
    say = c.mav
    for m, hz in ((33, 4), (147, 1), (1, 1), (30, 4)):
        say.command_long_send(1, 1, 511, 0, m, 1e6 / hz, 0, 0, 0, 0, 0, 0)
    w = mavwp.MAVWPLoader(1, 1)
    w.load(str(src / f"{f['name']}.waypoints"))
    for _ in range(12):
        say.mission_count_send(1, 1, w.count())
        asked = (-1, 0)
        ack = None
        while ack is None:
            g = c.recv_match(type=["MISSION_REQUEST", "MISSION_REQUEST_INT", "MISSION_ACK"], blocking=True, timeout=20)
            if g is None:
                raise RuntimeError("the file did not go over")
            if g.get_type() == "MISSION_ACK":
                ack = g.type
            elif not (asked[0] == g.seq and time.time() - asked[1] < 0.05):
                asked = (g.seq, time.time())
                p = w.wp(g.seq)
                say.mission_item_int_send(
                    1,
                    1,
                    g.seq,
                    p.frame,
                    p.command,
                    p.current,
                    p.autocontinue,
                    p.param1,
                    p.param2,
                    p.param3,
                    p.param4,
                    int(round(p.x * 1e7)),
                    int(round(p.y * 1e7)),
                    p.z,
                    0,
                )
        if ack == 0:
            break
        time.sleep(0.5)
    r["accepted"] = ack == 0
    if ack:
        raise RuntimeError(f"the autopilot refused the file: {ack}")
    track, texts, start, last, batt, used, lean, pushed, armed = [], [], None, None, 100, 0, [], 0.0, False
    beat = 0
    while True:
        if time.time() - beat > 0.3:
            say.heartbeat_send(6, 8, 0, 0, 0)
            beat = time.time()
        if start is None and time.time() - pushed > 2.5:
            pushed = time.time()
            if not armed:
                c.set_mode("GUIDED")
                say.command_long_send(1, 1, 400, 0, 1, 0, 0, 0, 0, 0, 0)
            else:
                c.set_mode("AUTO")
                say.command_long_send(1, 1, 300, 0, 0, 0, 0, 0, 0, 0, 0)
        g = c.recv_match(blocking=True, timeout=40)
        if g is None:
            raise RuntimeError("no more data")
        k = g.get_type()
        if k == "HEARTBEAT" and g.get_srcComponent() == 1:
            was, armed = armed, bool(g.base_mode & 128)
            if armed and not was and start is None:
                pushed = 0
            if start is not None and last[0] > 20 and not armed:
                break
        elif k == "GLOBAL_POSITION_INT":
            if g.relative_alt < -50000:
                raise RuntimeError("it fell")
            if start is None and g.relative_alt > 1000:
                start = g.time_boot_ms
                r["boot"] = start / 1000
            if start is not None:
                last = (
                    round((g.time_boot_ms - start) / 1000, 2),
                    g.lat / 1e7,
                    g.lon / 1e7,
                    g.relative_alt / 1000,
                    round(math.hypot(g.vx, g.vy) / 100, 2),
                )
                track.append(last)
                if last[0] > LIMIT:
                    break
        elif k == "ATTITUDE" and start is not None:
            lean.append(math.degrees(math.hypot(g.roll, g.pitch)))
        elif k == "BATTERY_STATUS":
            batt, used = g.battery_remaining, g.current_consumed
        elif k == "STATUSTEXT":
            texts.append(g.text)
            if os.environ.get("SAY"):
                print(f["name"], g.text, flush=True)
    r.update(
        ok=True,
        secs=last[0],
        battery=batt,
        used=round(used / 117.6, 1),
        track=track,
        landed=last[1:4],
        lean=round(max(lean), 1),
        texts=[
            t
            for t in texts
            if any(s in t.lower() for s in ("fail", "low", "crash", "error", "rtl", "land", "unhealthy"))
        ][:12],
    )


def free(port, kind):
    """Waits until the last round has let go of a port."""
    for _ in range(300):
        try:
            with socket.socket(socket.AF_INET, kind) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("127.0.0.1", port))
            return
        except OSError:
            time.sleep(0.2)
    raise SystemExit(f"port {port} is in use. Is another simulation running? SLOT=4 takes other ports")


for i in range(len(flights)):
    free(5760 + 10 * (BASE + i), socket.SOCK_STREAM)
    free(9002 + 10 * (BASE + i), socket.SOCK_DGRAM)
procs, tmps, res, t0 = [], [], [dict(name=f["name"], ok=False) for f in flights], time.time()
env = {
    "USER": "webots",
    **os.environ,
    "LC_ALL": "C.UTF-8",
    "LIBGL_ALWAYS_SOFTWARE": "1",
    "QTWEBENGINE_DISABLE_SANDBOX": "1",
}
w = world()
sim = subprocess.Popen(
    [
        "xvfb-run",
        "-a",
        "-s",
        "-screen 0 640x480x24",
        f"{WEBOTS}/webots",
        "--batch",
        "--mode=fast",
        "--no-rendering",
        "--minimize",
        "--stdout",
        "--stderr",
        str(w),
    ],
    env=env,
    stdout=open(out / "webots.log", "w"),
    stderr=subprocess.STDOUT,
    start_new_session=True,
)
try:
    for i, f in enumerate(flights):
        p, t = autopilot(i, f)
        procs.append(p)
        tmps.append(t)

    def go(i):
        try:
            pilot(i, flights[i], res[i])
        except Exception as e:
            res[i]["error"] = f"{type(e).__name__}: {e}"

    th = [threading.Thread(target=go, args=(i,)) for i in range(len(flights))]
    [t.start() for t in th]
    [t.join() for t in th]
finally:
    import signal

    for p in procs:
        p.terminate()
    os.killpg(sim.pid, signal.SIGTERM)
    for p in (*procs, sim):
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
    [shutil.rmtree(t, ignore_errors=True) for t in (*tmps, w.parents[1])]
wall = time.time() - t0
for f, r in zip(flights, res):
    r["wall"], r["origin"] = round(wall, 1), ORIGIN
    json.dump(r, open(out / f"{f['name']}.json", "w"))
    print(f["name"], {k: v for k, v in r.items() if k not in ("track", "name")}, flush=True)
print(
    f"{sum(r['ok'] for r in res)} of {len(res)} flights finished in {wall:.0f} s, {max((r.get('secs', 0) for r in res)) / wall:.1f} times real time"
)
