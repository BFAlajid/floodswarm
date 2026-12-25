"""Flies the exported .waypoints files on the real ArduPilot flight code, several drones at a time, and writes what happened.

usage: python3 fly.py <flights folder> <out folder> [at once=4] [speed-up=20] [name filter] [key=value parameters ...]
The files are read by MAVLink's own loader, exactly as a ground station would. Nothing is adjusted on the way.
"""

import json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil, mavwp

HERE = Path(__file__).resolve().parent
ARDU = Path(os.environ.get("ARDUPILOT", HERE.parents[1] / "sources/ardupilot"))
UP = 1.4  # wind at 100 m against wind at the ground, SHEAR in src/drones.ts
src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
once, speed, want = (
    int(sys.argv[3]) if len(sys.argv) > 3 else 4,
    float(sys.argv[4]) if len(sys.argv) > 4 else 20,
    sys.argv[5] if len(sys.argv) > 5 else "",
)
extra = dict(a.split("=") for a in sys.argv[6:])
worn = float(extra.pop("worn", 1))  # worn=0.6: a battery that holds 60% of its label
flights = [f for f in json.load(open(src / "flights.json")) if want in f["name"]]
FIRST = int(os.environ.get("SLOT", 0))  # so that several runs can go side by side


def fly(job):
    slot, f = job
    m, home, tmp = f["model"], f["spot"], tempfile.mkdtemp(prefix="sitl")
    full = (
        json.loads("".join(l for l in open(HERE / f"{m}.json") if not l.strip().startswith("#")))["battCapacityAh"]
        * 1000
        * worn
    )
    parm = {
        **dict(
            l.replace(",", " ").split()[:2] for l in open(HERE / f"{m}.parm") if l.strip() and not l.startswith("#")
        ),
        "RTL_ALT": round(max(f["home"], 20) * 100),
        "WPNAV_SPEED": f["speed"] * 100,
        "BATT_CAPACITY": full,
        "BATT_LOW_MAH": round(full * f.get("back", 18) / 100),
        "BATT_CRT_MAH": round(full * 0.08),
        "SIM_WIND_SPD": f["wind"] * UP,
        "SIM_WIND_DIR": f["from"],
        "SIM_WIND_TURB": f["wind"] * UP * 0.15,
        **extra,
    }
    Path(tmp, f"{m}.json").write_text(
        re.sub(r'"battCapacityAh" : [\d.]+', f'"battCapacityAh" : {full / 1000:.3f}', (HERE / f"{m}.json").read_text())
    )
    Path(tmp, "x.parm").write_text("".join(f"{k} {v}\n" for k, v in parm.items()))
    p = subprocess.Popen(
        [
            str(ARDU / "build/sitl/bin/arducopter"),
            "-S",
            f"-I{slot}",
            "--home",
            f"{home['lat']},{home['lon']},{home['ground']},0",
            "--model",
            f"x:{m}.json",
            "--speedup",
            str(speed),
            "--defaults",
            f"{ARDU / 'Tools/autotest/default_params/copter.parm'},{tmp}/x.parm",
        ],
        cwd=tmp,
        stdout=open(f"{tmp}/log", "w"),
        stderr=subprocess.STDOUT,
    )
    c, track, photos, r, wall = None, [], [], dict(name=f["name"], ok=False), time.time()
    try:
        for _ in range(60):
            try:
                c = mavutil.mavlink_connection(f"tcp:127.0.0.1:{5760 + 10 * slot}", source_system=250, retries=1)
                break
            except OSError:
                time.sleep(0.25)
        if c is None:
            raise RuntimeError("the autopilot did not start")
        c.wait_heartbeat(timeout=40)
        say = c.mav
        rate = lambda i, hz: say.command_long_send(1, 1, 511, 0, i, 1e6 / hz if hz else 0, 0, 0, 0, 0, 0)
        for i, hz in ((33, 4), (147, 1), (1, 1), (180, 0)):
            rate(i, hz)
        w = mavwp.MAVWPLoader(1, 1)
        w.load(str(src / f"{f['name']}.waypoints"))
        pace = lambda v: say.param_set_send(1, 1, b"SIM_SPEEDUP", v, 9)
        time.sleep(1.5)
        pace(1)
        time.sleep(0.6)  # real time while the file goes over, as on a real radio
        for attempt in range(5):
            say.mission_count_send(1, 1, w.count())
            asked = (-1, 0)
            while True:
                g = c.recv_match(
                    type=["MISSION_REQUEST", "MISSION_REQUEST_INT", "MISSION_ACK"], blocking=True, timeout=20
                )
                if g is None:
                    raise RuntimeError("mission upload stopped")
                if g.get_type() == "MISSION_ACK":
                    r["accepted"] = g.type == 0
                    r["ack"] = g.type
                    break
                if asked[0] == g.seq and time.time() - asked[1] < 0.4:
                    continue
                asked = (g.seq, time.time())
                i = w.wp(g.seq)
                say.mission_item_int_send(
                    1,
                    1,
                    g.seq,
                    i.frame,
                    i.command,
                    i.current,
                    i.autocontinue,
                    i.param1,
                    i.param2,
                    i.param3,
                    i.param4,
                    int(round(i.x * 1e7)),
                    int(round(i.y * 1e7)),
                    i.z,
                    0,
                )
            if r["accepted"] or r["ack"] != 4:
                break  # 4: still starting up
            time.sleep(2)
        if not r["accepted"]:
            raise RuntimeError("the autopilot refused the mission")
        pace(min(speed, 10))
        photo_at = {}
        n = 0
        for i in range(w.count()):
            if w.wp(i).command == 203:
                n += 1
                photo_at[i - 1] = n
        r["items"], r["photos_planned"], r["film"] = w.count(), n, bool(f.get("film"))
        armed = False
        t0 = time.time()
        while not armed and time.time() - t0 < 90:  # wait for GPS and the filters, then arm like a pilot would
            c.set_mode("GUIDED")
            say.command_long_send(1, 1, 400, 0, 1, 0, 0, 0, 0, 0, 0)
            h = c.recv_match(type="HEARTBEAT", blocking=True, timeout=5)
            armed = bool(h and h.base_mode & 128)
            if not armed:
                time.sleep(0.2)
        pace(speed)
        if not armed:
            why = []
            while (g := c.recv_match(type="STATUSTEXT", blocking=True, timeout=3)) and len(why) < 8:
                why.append(g.text)
            raise RuntimeError(f"would not arm: {why}")
        c.set_mode("AUTO")
        say.command_long_send(1, 1, 300, 0, 0, 0, 0, 0, 0, 0, 0)
        pushed = time.time()
        start = None
        last = None
        batt = 100
        texts = []
        beat = time.time()
        used = 0
        while time.time() - wall < 1500:
            if start is None and time.time() - pushed > 12:  # still on the ground: arm and start again
                pushed = time.time()
                c.set_mode("GUIDED")
                say.command_long_send(1, 1, 400, 0, 1, 0, 0, 0, 0, 0, 0)
                time.sleep(0.3)
                c.set_mode("AUTO")
                say.command_long_send(1, 1, 300, 0, 0, 0, 0, 0, 0, 0, 0)
            if time.time() - beat > 0.5:
                say.heartbeat_send(6, 8, 0, 0, 0)
                beat = time.time()
            g = c.recv_match(blocking=True, timeout=15)
            if g is None:
                raise RuntimeError("no more data")
            k = g.get_type()
            if k == "GLOBAL_POSITION_INT":
                if start is None and g.relative_alt > 1000:
                    start = g.time_boot_ms
                if start is not None:
                    last = (
                        round((g.time_boot_ms - start) / 1000, 2),
                        g.lat / 1e7,
                        g.lon / 1e7,
                        g.relative_alt / 1000,
                        round((g.vx**2 + g.vy**2) ** 0.5 / 100, 2),
                    )
                    track.append(last)
            elif k == "BATTERY_STATUS":
                batt = g.battery_remaining
                used = g.current_consumed
            elif k == "MISSION_ITEM_REACHED" and g.seq in photo_at and last:
                photos.append((photo_at[g.seq], *last[:4]))
            elif k == "CAMERA_FEEDBACK" and f.get("film") and last:
                photos.append(
                    (len(photos) + 1, last[0], g.lat / 1e7, g.lng / 1e7, g.alt_rel, round(g.yaw))
                )  # a film file has the autopilot take a photo every 25 m
            elif k == "STATUSTEXT":
                texts.append(g.text)
            elif (
                k == "HEARTBEAT"
                and g.get_srcComponent() == 1
                and start is not None
                and last[0] > 20
                and not g.base_mode & 128
            ):
                break
            if last and f.get("die") and last[0] >= f["die"]:
                r["lost"] = True
                break  # gone: nobody hears from it again
        r.update(
            ok=True,
            secs=last[0],
            battery=batt,
            used=round(used / full * 100, 1),
            photos=photos,
            track=track,
            texts=[t for t in texts if any(s in t.lower() for s in ("fail", "low", "crash", "error", "rtl", "land"))][
                :12
            ],
            landed=last[1:4],
        )
    except Exception as e:
        r["error"] = f"{type(e).__name__}: {e}"
        r["log"] = Path(tmp, "log").read_text()[-600:]
    finally:
        p.terminate()
        p.wait()
        shutil.rmtree(tmp, ignore_errors=True)
    r["wall"] = round(time.time() - wall, 1)
    json.dump(r, open(out / f"{f['name']}.json", "w"))
    print(
        f["name"],
        {k: v for k, v in r.items() if k not in ("track", "photos", "name")},
        "photos",
        len(photos),
        flush=True,
    )
    return r


with ThreadPoolExecutor(once) as ex:
    free = list(range(FIRST, FIRST + once))

    def run(f):
        s = free.pop()
        try:
            return fly((s, f))
        finally:
            free.append(s)

    done = list(ex.map(run, flights))
print(sum(d["ok"] for d in done), "of", len(done), "flights finished")
