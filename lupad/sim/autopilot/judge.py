"""Did the simulated drones do what the plan said?   python3 judge.py <flights folder> <results folder>

Photo flights: was there a photo at every point of the plan?
Film flights: was every street of the flight in the picture? Worked out from where the drone really was, how high above the ground, and which way it flew. Also from the photos that an
ArduPilot drone takes every 25 m, and how far the film clock is off (Lupad jumps to a square by the planned second)."""

import json, os, sys
from collections import defaultdict
from pathlib import Path
import numpy as np, rasterio
from pyproj import Transformer
from rasterio.merge import merge

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import core

T = Transformer.from_crs(4326, 32651, always_xy=True)
flights = {f["name"]: f for f in json.load(open(Path(sys.argv[1]) / "flights.json"))}
tiles = sorted(
    (Path(os.environ.get("SOURCES", Path(__file__).resolve().parents[2] / "sources")) / "dem").glob(
        "Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif"
    )
)
dem, tr = merge([rasterio.open(t) for t in tiles])
dem = dem[0]
FOV = dict(m30t=84, mini4=82)


def height(lon, lat):  # ground or roof height from the 30 m map itself, not from the planner's 100 m summary
    c, r = ~tr * (np.asarray(lon), np.asarray(lat))
    c, r = c - 0.5, r - 0.5
    i, j = np.floor(c).astype(int), np.floor(r).astype(int)
    a, b = c - i, r - j
    return (dem[j, i] * (1 - a) + dem[j, i + 1] * a) * (1 - b) + (dem[j + 1, i] * (1 - a) + dem[j + 1, i + 1] * a) * b


def streets(f, h):  # middle points of all street pieces in the flight's squares
    n, s = h["pieces"], f["size"]
    mid = np.c_[core.PC[:n, 0] + core.PC[:n, 2], core.PC[:n, 1] + core.PC[:n, 3]] / 2
    own = {(int(x // s), int(y // s)) for x, y in f["squares"]}
    return mid[[(int(x // s), int(y // s)) in own for x, y in mid]]


def in_picture(
    pts, x, y, agl, head, fov, ratio
):  # which points lie in at least one of the pictures: long side across the direction of flight
    d = 2 * agl * np.tan(np.radians(fov / 2))
    long, short = d * 0.8 / 2, d * 0.8 * ratio / 2
    seen = np.zeros(len(pts), bool)
    for X, Y, a, b, t in zip(x, y, long, short, head):
        u, v = pts[:, 0] - X, pts[:, 1] - Y
        seen |= (abs(u * np.cos(t) - v * np.sin(t)) <= a) & (abs(u * np.sin(t) + v * np.cos(t)) <= b)
    return seen


rows, tracks, heads, films = [], defaultdict(dict), {}, []
for p in sorted(Path(sys.argv[2]).glob("*.json")):
    r = json.load(open(p))
    f = flights.get(r["name"])
    if not f or not r["ok"]:
        print(r["name"], "DID NOT FINISH", r.get("error"))
        continue
    if f["area"] not in heads:
        heads[f["area"]] = None
    h = core.load(f["area"])
    x0, y0 = f["box"][0], f["box"][1]
    t = np.array(r["track"])
    x, y = T.transform(t[:, 2], t[:, 1])
    x, y = np.array(x) - x0, np.array(y) - y0
    z0 = float(height(f["spot"]["lon"], f["spot"]["lat"]))
    z = t[:, 3] + z0
    g = height(t[:, 2], t[:, 1])
    away = np.hypot(x - f["spot"]["x"], y - f["spot"]["y"]) > 60
    agl = z - g
    if f.get("film"):
        first, last = f["points"][0], f["points"][-1]
        a = int(np.argmax(t[:, 3] > first["up"] - 3))
        near = np.flatnonzero((np.hypot(x - last["x"], y - last["y"]) < 8) & (t[:, 0] > f["secs"] * 0.5))
        b = int(near[0]) if len(near) else len(t) - 1
        head = np.arctan2(np.gradient(x), np.gradient(y))
        cut = slice(a, b + 1)
        pts = streets(f, h)
        seen = in_picture(
            pts, x[cut][::2], y[cut][::2], np.maximum(agl[cut][::2], 1), head[cut][::2], FOV[f["model"]], 9 / 16
        )
        q = np.array(f["squares"])
        d = np.array([np.hypot(x[cut] - X, y[cut] - Y).min() for X, Y in q])
        off = []
        for (X, Y), s in zip(q, f["times"]):
            e = np.hypot(x[cut] - X, y[cut] - Y)
            c = np.flatnonzero(e < e.min() + 15)
            off.append(float(np.min(abs(t[cut][c, 0] - s))))
        P = np.array(r["photos"]) if r["photos"] else np.zeros((0, 6))
        snap = np.zeros(len(pts), bool)
        gap = 0
        if len(P):
            X, Y = T.transform(P[:, 3], P[:, 2])
            X, Y = np.array(X) - x0, np.array(Y) - y0
            snap = in_picture(
                pts, X, Y, P[:, 4] + z0 - height(P[:, 3], P[:, 2]), np.radians(P[:, 5]), FOV[f["model"]], 3 / 4
            )
            gap = float(np.hypot(np.diff(X), np.diff(Y)).max())
        films.append((len(pts), int(seen.sum()), int(snap.sum()), len(q), len(P), gap, max(off), float(np.median(off))))
        miss, at, done, want = d.tolist(), [0], len(q), len(q)
    else:
        ph = {q["photo"]: q for q in f["points"] if q.get("photo")}
        miss = [float(np.hypot(x - ph[n]["x"], y - ph[n]["y"]).min()) for n in ph]
        at = [
            np.hypot(*(np.array(T.transform(lo, la)) - (x0, y0) - (ph[n]["x"], ph[n]["y"])))
            for n, _, la, lo, _ in r["photos"]
        ]
        done, want = len(r["photos"]), len(ph)
    tow = min(
        (
            (np.hypot(x - o[0], y - o[1]) - o[2])[z < core.L.ground(float(o[0]), float(o[1])) + o[3] + 10].min(
                initial=9999
            )
            for o in h["obstacles"]
            if o[3] > 40
        ),
        default=9999,
    )
    air = np.hypot(x - h["airport"]["x"], y - h["airport"]["y"]).min() - h["airport"]["r"]
    group = f["name"].rsplit("-", 1)[0]
    tracks[group][r["name"]] = (t[:, 0], x, y, z)
    rows.append(
        (
            r["name"],
            f["secs"],
            r["secs"],
            r["secs"] / f["secs"] - 1,
            r["used"],
            done,
            want,
            max(miss),
            max(at),
            agl[away].min(),
            np.percentile(agl[away], 99),
            agl[away].max(),
            tow,
            air,
            float(np.hypot(x[-1] - f["spot"]["x"], y[-1] - f["spot"]["y"])),
            max(t[:, 4]),
        )
    )
print(
    f"{'flight':20s} plan  real   diff  batt%  points  worst miss  at trigger  height over ground: min  99%  max   tower  airport  landed  top speed"
)
for a in rows:
    print(
        f"{a[0]:20s} {a[1] / 60:4.1f}  {a[2] / 60:4.1f}  {a[3] * 100:+5.1f}%  {a[4]:4.0f}  {a[5]:3d}/{a[6]:<3d}  {a[7]:6.1f} m   {a[8]:6.1f} m   {a[9]:18.0f} {a[10]:4.0f} {a[11]:4.0f}   {a[12]:5.0f}  {a[13]:6.0f}  {a[14]:5.1f}  {a[15]:5.1f}"
    )
for g, d in (
    (g, d) for g, d in tracks.items() if len(d) > 1
):  # everybody takes off at the same moment: how close do they get?
    n = list(d)
    best = (1e9,)
    for i in range(len(n)):
        for j in range(i):
            s = np.arange(0, min(d[n[i]][0][-1], d[n[j]][0][-1]), 0.5)
            A, B = (np.array([np.interp(s, d[k][0], d[k][m]) for m in (1, 2, 3)]) for k in (n[i], n[j]))
            hd, vd = np.hypot(*(A - B)[:2]), abs((A - B)[2])
            k = np.argmin(np.hypot(hd, vd))
            best = min(
                best, (float(np.hypot(hd, vd)[k]), n[i][-1] + "/" + n[j][-1], round(float(hd[k])), round(float(vd[k])))
            )
    print(
        f"{g}: closest two drones {best[0]:.0f} m apart (drones {best[1]}, {best[2]} m across, {best[3]} m in height)"
    )
if rows:
    a = np.array([[v for v in r[1:]] for r in rows], float)
    print(
        f"\n{len(rows)} flights, {int(a[:, 4].sum())} of {int(a[:, 5].sum())} {'squares' if films else 'photos'}, real time {np.mean(a[:, 2]) * 100:+.1f}% on average (from {a[:, 2].min() * 100:+.1f} to {a[:, 2].max() * 100:+.1f}%), battery used {a[:, 3].mean():.0f}% on average, {a[:, 3].max():.0f}% at most"
    )
if films:
    F = np.array(films, float)
    print(
        f"film: {int(F[:, 1].sum())} of {int(F[:, 0].sum())} street pieces in the picture ({100 * F[:, 1].sum() / F[:, 0].sum():.2f}%), worst flight {100 * (F[:, 1] / F[:, 0]).min():.1f}%; from the autopilot's photos every 25 m {100 * F[:, 2].sum() / F[:, 0].sum():.2f}%, {int(F[:, 4].sum())} photos, widest gap {F[:, 5].max():.0f} m; film clock off by {np.median(F[:, 7]):.0f} s in the middle, {F[:, 6].max():.0f} s at worst"
    )
