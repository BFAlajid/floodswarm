"""Drones that think for themselves, in Webots. Every drone is three programs: a body in the simulator, ArduPilot's own flight code, and a brain (core/brain.c) that is a program of its own with a memory of its own. The brains know about each other only what comes in by radio, and the radio loses messages: the farther, the more. Nobody is in charge.

python3 brain.py <out folder> [town=talisay] [drones=4] [seed=1] [wind=7.5] [from=350] [radio=5000] [hit=.8] [false=.08] [limit=<seconds>]
Writes one file per drone: where it was, what it saw, every route it had in mind, every message that reached it, how much it knew when."""

import ctypes as C, json, math, os, select, shutil, signal, socket, struct, subprocess, sys, tempfile, threading, time
from pathlib import Path

os.environ["MAVLINK20"] = "1"
import numpy as np
from pyproj import Transformer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARDU = Path(os.environ.get("ARDUPILOT", ROOT / "sources/ardupilot"))
WEBOTS = os.environ.get("WEBOTS_HOME", "/usr/local/webots")
SLOT = int(os.environ.get("SLOT", 0))
AIR = 18700 + SLOT  # the port of the ether; drone k listens on the k-th port after it
FULL, CAPACITY = 263.2, 11760  # Wh and mAh in the two batteries
COMPUTER, LOAD = 40, 0.24  # W and kg for a computer, its radio and the mount
COLOURS = ("0.95 0.55 0.1", "0.2 0.65 0.95", "0.9 0.25 0.5", "0.35 0.8 0.35")
o = dict(town="talisay", drones=4, seed=1, wind=7.5, radio=5000, hit=0.8, limit=1e9, me=-1) | {
    "from": 350,
    "false": 0.08,
}
for a in sys.argv[2:]:
    k, v = a.split("=")
    o[k] = type(o[k])(float(v)) if not isinstance(o[k], str) else v
out = Path(sys.argv[1]).resolve()
ND = o["drones"]
SO = ROOT / "build/libbrain.so"


def library():
    if o["me"] < 0 and (
        not SO.exists() or SO.stat().st_mtime < max((ROOT / f"core/{n}.c").stat().st_mtime for n in ("brain", "lupad"))
    ):
        flags = "-O3 -march=native -fno-math-errno -ffp-contract=off -DALONE -shared -fPIC -Wno-unused-function".split()
        subprocess.check_call(["gcc", *flags, "-o", str(SO), str(ROOT / "core/brain.c"), "-lm"])
    L = C.CDLL(str(SO))
    d, i = C.c_double, C.c_int
    for n, r, a in (
        ("my_town", i, [C.c_char_p, C.c_char_p, d]),
        ("my_start", None, [i] * 4 + [d] * 6),
        ("my_pick", i, []),
        ("my_plan", d, [d]),
        ("my_over", i, [i, d, d, d]),
        ("my_home", d, []),
        ("my_reach", d, [d] * 6),
        ("my_hear", None, [C.c_char_p, d]),
        ("my_say", i, [C.c_char_p, i, i]),
        ("my_place", None, [i, C.POINTER(d)]),
        ("my_route", i, [C.POINTER(C.c_float)]),
    ):
        f = getattr(L, n)
        f.restype, f.argtypes = r, a
    sys.path.insert(0, str(ROOT / "sim/century"))
    from replay import TOWNS, ready

    raw, flood = ready(o["town"], "tino")
    n = L.my_town(str(raw).encode(), str(flood).encode(), 1)
    assert n > 0, n
    import gzip

    b = gzip.decompress((ROOT / f"data/areas/{TOWNS[o['town']][0]}.bin").read_bytes())
    h = json.loads(b[4 : 4 + struct.unpack("<I", b[:4])[0]])
    return L, h["box"], Transformer.from_crs(4326, 32600 + h["zone"], always_xy=True)


def high_wind():
    """What a drone feels 105 m up, as x and y, for this wind on the ground."""
    w, a = o["wind"] * 10.5 ** (1 / 7), math.radians(o["from"])
    return -w * math.sin(a), -w * math.cos(a)


# ---------------------------------------------------------------- one drone
def brain(me):
    from pymavlink import mavutil

    L, box, to = library()
    ear = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ear.bind(("127.0.0.1", AIR + 1 + me))
    ear.setblocking(False)
    buf, place = C.create_string_buffer(256), (C.c_double * 3)()
    r = dict(me=me, said=0, bytes=0, heard=0, track=[], looks=[], routes=[], texts=[], ways=[], mail=[], news=[])
    where = [0.0, 0.0, 0.0]
    zero = [None]  # the clock of the autopilot at take-off

    def say(kind, j):
        n = L.my_say(buf, kind, j)
        if n:
            ear.sendto(struct.pack("<3f", *where) + buf.raw[:n], ("127.0.0.1", AIR))
            r["said"] += 1
            r["bytes"] += n

    def hear(now):
        while select.select([ear], [], [], 0)[0]:
            b = ear.recv(300)
            L.my_hear(b, now)
            r["heard"] += 1
            if zero[0] is not None:
                r["mail"].append((round(now - zero[0], 1), b[0]))  # from whom

    def keep(t, p):
        """The whole route in mind from now on: x, y, z, and 1 for a square."""
        r["ways"].append((round(t, 1), [[round(float(v), 1) for v in q] for q in p]))

    def news(t):
        """How many looks of every drone, my own among them, I know of."""
        n = [L.my_count(j) for j in range(ND)]
        if not r["news"] or r["news"][-1][1:] != n:
            r["news"].append([round(t, 1), *n])

    wx, wy = high_wind()
    L.my_start(me, ND, o["seed"], 0, wx, wy, 9000, o["radio"], o["hit"], o["false"])
    # the crews are still together: one after the other they pick a place and tell the rest
    print("ready", flush=True)
    for line in sys.stdin:
        w = line.split()
        if w[0] == "pick":
            hear(0)
            s = L.my_pick()
            L.my_place(s, place)
            where[:] = place[0], place[1], place[2] + 3
            secs = L.my_plan(0)
            say(1, me)
            print("spot", s, *place, L.my_home(), secs, flush=True)
        if w[0] == "fly":
            break
    hear(0)
    pts = np.zeros((2600, 4), np.float32)

    def route():
        n = L.my_route(pts.ctypes.data_as(C.POINTER(C.c_float)))
        p = pts[:n].astype(float).copy()
        d = np.hypot(*np.diff(p[:, :2], axis=0).T)
        s = np.r_[0, np.cumsum(d)]
        top = np.full(n, 12.0)  # fastest at each point: a bend may be cut by 3 m at 3 m/s² sideways
        for i in range(1, n - 1):
            a, b = p[i, :2] - p[i - 1, :2], p[i + 1, :2] - p[i, :2]
            la, lb = np.hypot(*a), np.hypot(*b)
            if la > 0.5 and lb > 0.5:
                c = max(-1.0, min(1.0, float(a @ b) / (la * lb)))
                half = math.sqrt((1 + c) / 2)
                top[i] = max(1.5, min(12, math.sqrt(3 * 3 / max(1e-6, 1 / max(half, 0.05) - 1))))
        top[-1] = 1
        climb = np.diff(p[:, 2])
        leg = np.array([min(12, l / max(1e-6, (z / 4 if z > 0 else -z / 3))) for l, z in zip(d, climb)])
        for i, l in enumerate(d):  # against the wind: 19 m/s through the air at most, the maker says 23
            if l > 1:
                along = float((p[i + 1, :2] - p[i, :2]) @ (wx, wy)) / l
                leg[i] = min(leg[i], along + math.sqrt(max(1, 19**2 - wx * wx - wy * wy + along * along)))
        return p, s, top, leg

    c = None
    for _ in range(600):
        try:
            c = mavutil.mavlink_connection(f"tcp:127.0.0.1:{5760 + 10 * (SLOT + me)}", source_system=250, retries=1)
            break
        except OSError:
            time.sleep(0.1)
    c.wait_heartbeat(timeout=90)
    m = c.mav
    for i, hz in ((33, 10), (147, 1), (1, 1)):
        m.command_long_send(1, 1, 511, 0, i, 1e6 / hz, 0, 0, 0, 0, 0, 0)
    p, s, top, leg = route()
    ground, height = place[2], p[0, 2] - place[2]
    state, pushed, beat, talk, boot, at, v, nxt, last, used, armed = (
        "wait",
        0,
        0,
        0,
        None,
        0.0,
        0.0,
        1,
        None,
        0.0,
        False,
    )
    turn_talk, box0, box1 = 0, *box[:2]
    while True:
        if time.time() - beat > 0.3:
            m.heartbeat_send(6, 8, 0, 0, 0)
            beat = time.time()
        g = c.recv_match(blocking=True, timeout=60)
        if g is None:
            raise RuntimeError("no more data")
        kind = g.get_type()
        if kind == "HEARTBEAT" and g.get_srcComponent() == 1:
            armed = bool(g.base_mode & 128)
            if state == "land" and not armed:
                break
        elif kind == "STATUSTEXT":
            r["texts"].append(g.text)
        elif kind == "BATTERY_STATUS":
            used = g.current_consumed / CAPACITY
        if state == "wait" and time.time() - pushed > 2.5:
            pushed = time.time()
            c.set_mode("GUIDED")
            if not armed:
                m.command_long_send(1, 1, 400, 0, 1, 0, 0, 0, 0, 0, 0)
            else:
                m.command_long_send(1, 1, 22, 0, 0, 0, 0, 0, 0, 0, height)
        if kind != "GLOBAL_POSITION_INT":
            continue
        now = g.time_boot_ms / 1000
        e, n = to.transform(g.lon / 1e7, g.lat / 1e7)
        x, y, z = e - box0, n - box1, g.relative_alt / 1000 + ground
        where[:] = x, y, max(z, ground + 2.5)
        speed = math.hypot(g.vx, g.vy) / 100
        if state == "wait" and g.relative_alt > 1000:
            boot, state = now, "up"
            r["boot"] = zero[0] = now
            keep(0, p)
        if boot is not None:
            r["track"].append(
                (round(now - boot, 1), round(x, 1), round(y, 1), round(z, 1), round(speed, 1), round(used, 4))
            )
        hear(now)
        if boot is not None:
            news(now - boot)
        if (
            now - talk > 5
        ):  # every five seconds: where I am going, and what I have seen. Every third time news about another
            talk = now
            turn_talk += 1
            say(1, me if turn_talk % 3 else turn_talk // 3 % ND)
            say(2, me if turn_talk % 2 else turn_talk // 2 % ND)
        if state == "up" and z > p[0, 2] - 2:
            state, last = "fly", now
        if state == "fly":
            dt, last = min(0.5, now - last), now
            k = min(len(s) - 2, int(np.searchsorted(s, at, "right")) - 1)
            want = leg[k]
            for j in range(k + 1, len(s)):
                if s[j] - at > 60:
                    break
                want = min(want, math.sqrt(top[j] ** 2 + 2 * 2.5 * max(0, s[j] - at)))
            v += max(-3 * dt, min(2.5 * dt, want - v))
            f = (at - s[k]) / max(1e-6, s[k + 1] - s[k])
            tx, ty, tz = p[k, :3] + (p[k + 1, :3] - p[k, :3]) * min(1, f)
            dx, dy = (p[k + 1, :2] - p[k, :2]) / max(1e-6, s[k + 1] - s[k])
            if (tx - x) * dx + (ty - y) * dy > 12:  # the body is late: wait for it
                v = max(1.0, v - 5 * dt)
            at += v * dt
            while nxt < len(s) and at >= s[nxt] - 0.01:
                if p[nxt, 3] == 1:  # over a square
                    q = now - boot + 12 + (p[0, 2] - ground) / 5 * 0
                    cell = q / used if used > 0.12 else 2098 * 0.85 * (1 - 0.012 * math.hypot(wx, wy))
                    got = L.my_over(nxt, q, now, cell)
                    sq = L.my_look(me, L.my_count(me) - 1) >> 1
                    r["looks"].append((round(now - boot, 1), sq, got & 1, L.my_wet(sq)))
                    if got & 2:
                        p2, s2, top2, leg2 = route()
                        a, b = p[min(nxt, len(p) - 1), :2] - p[nxt - 1, :2], p2[1, :2] - p2[0, :2]
                        c0 = float(a @ b) / max(1e-6, np.hypot(*a) * np.hypot(*b))
                        p, s, top, leg = p2, s2, top2, leg2
                        at, nxt = 0.0, 1
                        v = min(v, max(3.0, 12 * (1 + c0) / 2))
                        r["routes"].append((round(now - boot, 1), L.my_left(), bool(got & 4)))
                        keep(now - boot, p)
                        break
                nxt += 1
            k = min(len(s) - 2, int(np.searchsorted(s, at, "right")) - 1)
            f = (at - s[k]) / max(1e-6, s[k + 1] - s[k])
            a, b = p[k, :3], p[k + 1, :3]
            tx, ty, tz = a + (b - a) * min(1, f)
            l = max(1e-6, np.hypot(*(b - a)[:2]))
            ux, uy, uz = (b - a) / l * v
            lon, lat = to.transform(tx + box0, ty + box1, direction="INVERSE")
            m.set_position_target_global_int_send(
                0,
                1,
                1,
                6,
                0xDC0,
                int(round(lat * 1e7)),
                int(round(lon * 1e7)),
                tz - ground,
                uy,
                ux,
                -max(-3, min(4, uz)),
                0,
                0,
                0,
                0,
                0,
            )
            if at >= s[-1] - 1.5 and math.hypot(p[-1, 0] - x, p[-1, 1] - y) < 8:
                c.set_mode("RTL")  # the autopilot finds the pad by itself
                state = "land"
        if boot is not None and now - boot > o["limit"]:
            break
    r.update(
        secs=r["track"][-1][0],
        used=used,
        end=(x, y),
        spot=list(place),
        route=[[round(v, 1) for v in q] for q in p.tolist()],
    )
    r["texts"] = [t for t in r["texts"] if any(w in t.lower() for w in ("fail", "low", "crash", "error", "unhealthy"))][
        :12
    ]
    r["knows"] = [[(v >> 1, v & 1) for v in (L.my_look(j, i) for i in range(L.my_count(j)))] for j in range(ND)]
    json.dump(r, open(out / f"drone{me}.json", "w"))
    print("done", flush=True)


# ---------------------------------------------------------------- the ether, the bodies, the autopilots
def ether(L, stop, count):
    """Takes every message to every drone that it reaches. Knows distances and hills, not what a message says."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
    s.bind(("127.0.0.1", AIR))
    s.settimeout(0.5)
    dice, at = np.random.default_rng(o["seed"]), {}
    while not stop.is_set():
        try:
            b = s.recv(400)
        except socket.timeout:
            continue
        x, me = struct.unpack("<3f", b[:12]), b[12]
        at[me] = x
        for j in range(ND):
            if j == me:
                continue
            sure = not count["up"] or j not in at  # on the ground, before the start, the crews stand together
            count["sent"] += 1
            if sure or dice.random() < L.my_reach(*x, *at[j]):
                s.sendto(b[12:], ("127.0.0.1", AIR + 1 + j))
                count["got"] += 1


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # so that a stopped run takes its simulator along
    out.mkdir(parents=True, exist_ok=True)
    L, box, to = library()
    wx, wy = high_wind()
    L.my_start(0, ND, o["seed"], 0, wx, wy, 9000, o["radio"], o["hit"], o["false"])
    stop, count = threading.Event(), dict(sent=0, got=0, up=False)
    threading.Thread(target=ether, args=(L, stop, count), daemon=True).start()
    args = [f"{k}={v}" for k, v in o.items() if k != "me"]
    ds = [
        subprocess.Popen(
            [sys.executable, __file__, str(out), *args, f"me={k}"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            stderr=open(out / f"drone{k}.log", "w"),
        )
        for k in range(ND)
    ]
    spots, procs, tmps, sim, t0 = [], [], [], None, time.time()
    for d in ds:
        assert d.stdout.readline().strip() == "ready"
    for k, d in enumerate(ds):
        d.stdin.write("pick\n")
        d.stdin.flush()
        w = d.stdout.readline().split()
        spots.append([float(v) for v in w[1:]])
        print(f"drone {k}: takes off at spot {int(spots[k][0])}, plans {spots[k][5] / 60:.1f} minutes", flush=True)
        time.sleep(0.3)
    mid = [sum(s[i] for s in spots) / ND for i in (1, 2)]
    w = [
        "#VRML_SIM R2027a utf8",
        'EXTERNPROTO "../protos/LupadQuad.proto"',
        'WorldInfo { basicTimeStep 2 coordinateSystem "ENU" gravity 9.81 optimalThreadCount 1 randomSeed 1 }',
        "Viewpoint { position 0 0 30 }",
    ]
    for k, s in enumerate(spots):
        x, y, g = s[1] - mid[0], s[2] - mid[1], s[3]
        w.append(
            f'Solid {{ translation {x:.3f} {y:.3f} {g - 0.1:.3f} name "pad{k}" children [ Shape {{ geometry DEF P{k} Box {{ size 6 6 0.2 }} }} ] boundingObject USE P{k} }}'
        )
        w.append(
            f'LupadQuad {{ translation {x:.3f} {y:.3f} {g + 0.125:.3f} rotation 0 0 1 {math.pi / 2} name "drone {k}" colour {COLOURS[k % 4]} mass {3.77 + LOAD} '
            f'controllerArgs [ "{SLOT + k}" "{o["wind"]}" "{o["from"]}" "{FULL}" "{out / f"drone{k}.bin"}" "{COMPUTER}" ] }}'
        )
    tmp = Path(tempfile.mkdtemp(prefix="webots"))
    for n in ("protos", "controllers"):
        shutil.copytree(HERE / n, tmp / n)
    (tmp / "worlds").mkdir()
    (tmp / "worlds/fly.wbt").write_text("\n".join(w) + "\n")
    env = {
        "USER": "webots",
        **os.environ,
        "LC_ALL": "C.UTF-8",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        "QTWEBENGINE_DISABLE_SANDBOX": "1",
    }
    cmd = [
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
        str(tmp / "worlds/fly.wbt"),
    ]
    sim = subprocess.Popen(
        cmd, env=env, stdout=open(out / "webots.log", "w"), stderr=subprocess.STDOUT, start_new_session=True
    )
    try:
        for k, s in enumerate(spots):
            lon, lat = to.transform(s[1] + box[0], s[2] + box[1], direction="INVERSE")
            parm = {
                **dict(
                    l.replace(",", " ").split()[:2]
                    for l in open(HERE / "m30t.parm")
                    if l.strip() and not l.startswith("#")
                ),
                "RTL_ALT": round(max(s[4], 20) * 100),
                "WPNAV_SPEED": 1200,
                "BATT_CAPACITY": CAPACITY,
                "BATT_LOW_MAH": round(CAPACITY * 0.18),
                "BATT_CRT_MAH": round(CAPACITY * 0.08),
                "GUID_TIMEOUT": 3,
            }
            t = tempfile.mkdtemp(prefix="sitl")
            tmps.append(t)
            Path(t, "x.parm").write_text("".join(f"{a} {b}\n" for a, b in parm.items()))
            a = [
                str(ARDU / "build/sitl/bin/arducopter"),
                "-S",
                f"-I{SLOT + k}",
                "--home",
                f"{lat},{lon},{s[3]},0",
                "--model",
                "JSON:127.0.0.1",
                "--speedup",
                "100",
            ]
            a += ["--defaults", f"{ARDU / 'Tools/autotest/default_params/copter.parm'},{t}/x.parm"]
            procs.append(
                subprocess.Popen(a, cwd=t, stdout=open(out / f"drone{k}.sitl.log", "w"), stderr=subprocess.STDOUT)
            )
        count["up"] = True
        for d in ds:
            d.stdin.write("fly\n")
            d.stdin.flush()
        ok = [d.stdout.readline().strip() == "done" for d in ds]
    finally:
        stop.set()
        for p in (*procs, *ds):
            p.terminate()
        os.killpg(sim.pid, signal.SIGTERM)
        for p in (*procs, *ds, sim):
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
        [shutil.rmtree(t, ignore_errors=True) for t in (*tmps, tmp)]
    json.dump(
        dict(o, sent=count["sent"], got=count["got"], wall=round(time.time() - t0), mid=mid, box=box[:2]),
        open(out / "all.json", "w"),
    )
    print(f"{sum(ok)} of {ND} came home. {time.time() - t0:.0f} s. Of {count['sent']} messages {count['got']} arrived")


brain(o["me"]) if o["me"] >= 0 else main()
