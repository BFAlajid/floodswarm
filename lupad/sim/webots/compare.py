"""What came out of the flights in Webots, next to Lupad's plan. python3 compare.py <flights folder> <flown folder> [<other physics folder>] [only=<start of the names>] [save=<name>]

Everything is measured on the simulator's own record of where the body was, not on what the autopilot believed."""

import json, math, sys
from pathlib import Path
import numpy as np
from pyproj import Transformer

K = 111318.84502145034
opt = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
src, out, *more = [Path(a) for a in sys.argv[1:] if "=" not in a]
other = more[0] if more else None
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from core import L, load

TO = Transformer.from_crs(32651, 4326, always_xy=True).transform
tall = {}


def nearest(f, a, o):
    """How close the body came to a building or tower on the map, in metres to its wall or roof. The map has them a little wider and higher than they are."""
    if f["area"] not in tall:
        h = load(f["area"])
        b = np.array([q[:4] for q in h["obstacles"]], float)
        b[:, 3] += [L.ground(*q[:2]) for q in b]
        tall[f["area"]] = b
    b = tall[f["area"]]
    lon, lat = TO(b[:, 0] + f["box"][0], b[:, 1] + f["box"][1])
    x, y = (lon - o[0]) * K * math.cos(math.radians(o[1])), (lat - o[1]) * K
    beside = np.maximum(np.hypot(a[::5, 1, None] - x, a[::5, 2, None] - y) - b[:, 2], 0)
    above = np.maximum(a[::5, 3, None] - b[:, 3], 0)
    return float(np.hypot(beside, above).min())


rows, ground = [], set()
for f in json.load(open(src / "flights.json")):
    if not (out / f"{f['name']}.json").exists() or not f["name"].startswith(opt.get("only", "")):
        continue
    ground.add(f["wind"])
    r = json.load(open(out / f"{f['name']}.json"))
    if not r["ok"]:
        print(f["name"], "did not finish:", r.get("error"))
        rows.append(dict(name=f["name"], ok=False))
        continue
    b = np.fromfile(out / f"{f['name']}.bin", "f4").reshape(-1, 13).astype(float)
    air = np.flatnonzero(b[:, 3] > b[0, 3] + 0.3)
    end = b[min(air[-1] + 100, len(b) - 1)]
    a = b[air[0] : air[-1]]
    q = np.array(f["squares"]) + f["box"][:2]
    lon, lat = TO(*q.T)
    o = r.get("origin", (123.8382, 10.2385))
    x, y = (lon - o[0]) * K * math.cos(math.radians(o[1])), (lat - o[1]) * K
    miss = np.sqrt((x[:, None] - a[None, ::3, 1]) ** 2 + (y[:, None] - a[None, ::3, 2]) ** 2).min(1)
    v = np.gradient(a[:, 1:3], 0.04, axis=0)
    speed = np.hypot(*v.T)
    lean = np.degrees(np.arccos(np.clip(1 - 2 * (a[:, 4] ** 2 + a[:, 5] ** 2), -1, 1)))
    way = (a[:, 3] > b[0, 3] + 60) & (speed > 3)
    into = way & (-(a[:, 10:12] * v).sum(1) / np.maximum(speed, 0.1) > 8)  # 8 m/s or more straight against it
    rows.append(
        dict(
            name=f["name"],
            ok=True,
            wind=round(float(np.hypot(a[:, 10], a[:, 11]).mean()), 1),
            gust=round(float(np.hypot(a[:, 10], a[:, 11]).max()), 1),
            minutes=round(r["secs"] / 60, 1),
            plan=round(f["secs"] / 60, 1),
            km=round(f["metres"] / 1000, 1),
            battery=r["used"],
            squares=len(q),
            miss=round(float(miss.max()), 1),
            building=round(nearest(f, a, o)),
            landed_cm=round(float(np.hypot(end[1] - b[0, 1], end[2] - b[0, 2])) * 100),
            lean=round(float(lean.max())),
            lean_middle=round(float(np.median(lean[way]))),
            into_wind=dict(
                share=round(100 * float(into.sum() / way.sum())),
                lean=round(float(np.median(lean[into]))),
                speed=round(float(np.median(speed[into])), 1),
            )
            if into.sum() > 250
            else None,
            fastest_air=round(float(np.hypot(*(v - a[:, 10:12]).T).max()), 1),
        )
    )
    if other and (other / f"{f['name']}.json").exists():
        o = json.load(open(other / f"{f['name']}.json"))
        rows[-1] |= dict(other_minutes=round(o["secs"] / 60, 1), other_battery=o["used"])
ok = [r for r in rows if r["ok"]]
print(
    f"{len(ok)} of {len(rows)} flights came home. {sum(r['squares'] for r in ok)} squares, {sum(r['km'] for r in ok):.0f} km, {sum(r['minutes'] for r in ok):.0f} minutes in the air"
)
for r in ok:
    print(
        f"{r['name']:18s} wind {r['wind']:4.1f} up to {r['gust']:4.1f} m/s | {r['minutes']:4.1f} min, plan {r['plan']:4.1f} | battery {r['battery']:4.1f}% | at most {r['miss']:.1f} m beside a square | {r['building']} m from a building | landed {r['landed_cm']} cm from the start | leant {r['lean_middle']} degrees, {r['lean']} at most"
        + (
            f" | against the wind {r['into_wind']['lean']} degrees and {r['into_wind']['speed']} m/s"
            if r["into_wind"]
            else ""
        )
        + (
            f" | ArduPilot's own physics {r['other_minutes']} min, {r['other_battery']}%"
            if "other_minutes" in r
            else ""
        )
    )
if "save" in opt:
    p = Path(__file__).resolve().parent / f"results/{opt['save']}.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(dict(ground=ground.pop() if len(ground) == 1 else sorted(ground), flights=rows), indent=1))
