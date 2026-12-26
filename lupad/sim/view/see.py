"""How much of each street does the camera really see between the houses? Every flight that the app plans for eight towns, over the 109,000 houses on the map.

python3 see.py [more storeys on every house, default 0] [town ...]      towns as the files in flights/ are called
houses.npz has the houses (python3 see.py pack <cebu-3d.json.gz> makes it), flights/ the flights that flights.ts made. A street piece is 50 m long; it is sampled every 2 m on its middle line and on two lines beside it."""

import ctypes as C, json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from pyproj import Transformer
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import core

LIB = HERE.parents[1] / "build/libsee.so"
if not LIB.exists() or LIB.stat().st_mtime < (HERE / "see.c").stat().st_mtime:
    LIB.parent.mkdir(exist_ok=True)
    subprocess.check_call(
        [
            "gcc",
            "-O3",
            "-march=native",
            "-ffast-math",
            "-shared",
            "-fPIC",
            "-Wall",
            "-o",
            str(LIB),
            str(HERE / "see.c"),
            "-lm",
        ]
    )
L = C.CDLL(str(LIB))
F = np.ctypeslib.ndpointer("f4", flags="C")
L.look.argtypes = [
    np.ctypeslib.ndpointer("u1", flags="C"),
    C.c_int,
    C.c_int,
    C.c_float,
    F,
    C.c_int,
    F,
    C.c_int,
    C.c_float,
    C.c_float,
    C.c_float,
    C.c_float,
    F,
]
T = Transformer.from_crs(4326, 32651, always_xy=True)
CELL = 0.5
HALF = np.tan(np.radians(84 / 2))  # the wide camera of the Matrice 30T: 84 degrees corner to corner, 4:3
LONG = HALF * 0.8
SHORT = LONG * 9 / 16  # films are 16:9: as wide as a photo, but not as high
WIDTH = np.array([13, 8.5, 5, 4, 3.0])  # metres of street by the planner's five classes
EYE = 0.3  # what is looked for lies 30 cm above the street: water


def pack(src):
    """Makes houses.npz from the file that sim/town/clip_3d.py cuts out of OpenStreetMap: every outline as its first point and steps from there, in millionths of a degree."""
    import gzip

    d = json.load(gzip.open(src))
    rings, levels = [], []

    for tags, ring in d["ways"] + [(t, m[0][1]) for t, m in d["relations"] if m]:
        if "building" not in tags:
            continue
        try:
            storeys = max(1, round(float(tags["building:levels"]))) if "building:levels" in tags else 0
        except ValueError:
            storeys = 0
        rings.append(np.array(ring, "i4"))
        levels.append(min(255, max(0, storeys)))
    step = np.concatenate([np.diff(r, axis=0, prepend=r[:1]) for r in rings])
    np.savez_compressed(
        HERE / "houses.npz",
        n=np.array([len(r) for r in rings], "u2"),
        first=np.array([r[0] for r in rings]),
        step=step.astype("i2"),
        levels=np.array(levels, "u1"),
    )


def houses(more=0):
    """Outlines in metres and heights of all houses. Heights are on the map for 1 in 100; the rest are guessed from the size, as in town.py."""
    z = np.load(HERE / "houses.npz")
    end = np.cumsum(z["n"])
    start = end - z["n"]
    walk = np.cumsum(z["step"].astype("i8"), 0)
    all_ = walk - np.repeat(walk[start], z["n"], 0) + np.repeat(z["first"], z["n"], 0)
    r = np.random.default_rng(7)
    out, H, mid = [], [], []
    for s, e, storeys in zip(start, end, z["levels"].tolist()):
        a = all_[s:e] / 1e6
        x, y = T.transform(a[:, 0], a[:, 1])
        q = np.c_[x, y]
        area = abs(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1])) / 2
        u = r.random()
        guess = (
            (2 if u < 0.7 else 1)
            if area < 48
            else (2 if u < 0.42 else 1)
            if area < 130
            else (3 if u < 0.1 else 2 if u < 0.6 else 1)
            if area < 420
            else 2
        )
        n = storeys or guess
        h = (n + more) * 2.9 + (1.2 if area < 700 else 2.0)  # with the roof
        out.append(q)
        H.append(min(25.0, h))
        mid.append(q[:-1].mean(0))
    return out, np.array(H), np.array(mid)


def track(points, hz=5, speed=12.0):
    """Straight lines between the points of the file, as x, y, height above the ground and heading, five times a second."""
    p = np.array(points, float)
    d = np.hypot(*np.diff(p[:, :2], axis=0).T)
    k = np.r_[True, d > 0.5]
    p, d = p[k], np.hypot(*np.diff(p[k][:, :2], axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    t = np.arange(0, s[-1] / speed, 1 / hz)
    x, y, h = (np.interp(t * speed, s, p[:, i]) for i in range(3))
    i = np.clip(np.searchsorted(s, t * speed, "right") - 1, 0, len(d) - 1)
    return np.c_[t, x, y, h, np.arctan2(p[i + 1, 1] - p[i, 1], p[i + 1, 0] - p[i, 0])].astype("f4")


def pieces(area, town, squares):
    """Street pieces of the flown squares: ends, class, and whether the map has houses beside them."""
    h = core.load(area)
    k = h["pieces"]
    P = core.RC[:k].copy()
    c = core.RK[:k].copy()
    mid = np.c_[(P[:, 0] + P[:, 2]) / 2, (P[:, 1] + P[:, 3]) / 2]
    mine = np.array([x[1] == town for x in h["barangays"]])[h["bg"]]
    near = cKDTree(np.array(squares)).query(mid)[0] < 75
    m = mine & near
    return P[m], c[m], mid[m], np.array(h["box"][:2], float)


def samples(P, c):
    """Points on every piece: along it every 2 m, on the middle line and at 0.35 of the width to both sides."""
    s, o = [], []
    for i, (a, b, x, y) in enumerate(P):
        n = max(2, int(np.hypot(x - a, y - b) / 2) + 1)
        t = np.linspace(0, 1, n)
        l = max(0.1, np.hypot(x - a, y - b))
        w = WIDTH[min(c[i], 4)] * 0.35
        for side in (-w, 0, w):
            s.append(np.c_[a + (x - a) * t - (y - b) / l * side, b + (y - b) * t + (x - a) / l * side])
            o.append(np.full(n, i))
    return np.concatenate(s).astype("f4"), np.concatenate(o)


def roofs(H, polys, mid, box, W=12000, Hh=14000):
    im = np.zeros((int(Hh / CELL), int(W / CELL)), "u1")
    m = (
        (mid[:, 0] > box[0] - 50)
        & (mid[:, 0] < box[0] + W + 50)
        & (mid[:, 1] > box[1] - 50)
        & (mid[:, 1] < box[1] + Hh + 50)
    )
    for i in np.flatnonzero(m)[np.argsort(H[m])]:
        cv2.fillPoly(im, [np.round((polys[i] - box) / CELL * 16 - 8).astype("i4")], int(H[i] * 10), cv2.LINE_8, 4)
    return im


def see(roof, tracks, s, eye=EYE, long_=LONG, short_=SHORT):
    out = np.zeros((len(s), 3), "f4")
    tot = np.zeros((len(s), 3), "f4")
    tot[:, 2] = 9
    for t in tracks:
        L.look(roof, roof.shape[1], roof.shape[0], CELL, t, len(t), s, len(s), long_, short_, eye, 25.0, out)
        tot[:, :2] += out[:, :2]
        tot[:, 2] = np.minimum(tot[:, 2], out[:, 2])
    return tot


_roof = {}


def town(name, polys, H, mid):
    """One town with all its planned flights. in_picture, all, between: share of the street's surface; pieces: what is seen of each one with houses beside it."""
    d = json.load(open(HERE / f"flights/{name}.json"))
    P, c, m, box = pieces(d["area"], d["town"], [q for g in d["flights"] for q in g["squares"]])
    if d["area"] not in _roof:
        _roof.clear()
        _roof[d["area"]] = roofs(H, polys, mid, box)
    roof = _roof[d["area"]]
    near = cKDTree(mid - box).query_ball_point(m, 40, return_length=True)
    s, o = samples(P, c)
    j = np.clip((s[:, 1] / CELL).astype(int), 0, roof.shape[0] - 1)
    i = np.clip((s[:, 0] / CELL).astype(int), 0, roof.shape[1] - 1)
    ok = roof[j, i] == 0  # a point under a roof is not street
    t = see(roof, [track(g["points"]) for g in d["flights"]], s)
    n = np.bincount(o[ok], minlength=len(P))
    shown = np.bincount(o[ok], t[ok, 0] >= 1, len(P)) / np.maximum(n, 1)
    seen = np.bincount(o[ok], t[ok, 1] >= 1, len(P)) / np.maximum(n, 1)
    good = n > 5
    built = good & (near >= 3)
    return dict(
        town=d["town"],
        flights=len(d["flights"]),
        count=int(good.sum()),
        built=float(built.sum() / good.sum()),
        in_picture=float(shown[good].mean()),
        all=float(seen[good].mean()),
        between=float(seen[built].mean()),
        pieces=seen[built],
        shown=shown[built],
        kind=c[built],
    )


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "pack":
        pack(sys.argv[2])
        raise SystemExit("houses.npz written")
    more = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    want = sys.argv[2:]
    polys, H, mid = houses(more)
    R = []
    for f in sorted((HERE / "flights").glob("*.json")):
        if want and f.stem not in want:
            continue
        r = town(f.stem, polys, H, mid)
        R.append(r)
        p = r["pieces"]
        print(
            f"{r['town']:14s} {r['flights']:3d} flights {r['count']:6d} pieces, {100 * r['built']:3.0f}% with houses on the map"
            f" | in the picture 1 s or more: {100 * r['in_picture']:5.1f}% of the street | really visible: all {100 * r['all']:5.1f}%, between houses {100 * r['between']:5.1f}%"
            f" | pieces between houses seen by half or more {100 * (p >= 0.5).mean():5.1f}%, nothing seen {100 * (p < 0.05).mean():4.2f}%",
            flush=True,
        )
    a, b, c = (np.concatenate([r[k] for r in R]) for k in ("pieces", "shown", "kind"))
    print(
        f"all towns: {len(a)} pieces between houses; visible {100 * a.mean():.1f}% of the street, in the picture {100 * b.mean():.1f}%;"
        f" seen by half or more {100 * (a >= 0.5).mean():.1f}%, a quarter or more {100 * (a >= 0.25).mean():.1f}%, nothing {100 * (a < 0.05).mean():.2f}%"
    )
    for k, n in enumerate(("main road", "through road", "street", "small street", "path")):
        if (c == k).any():
            print(
                f"   {n:13s} {(c == k).sum():6d} pieces, visible {100 * a[c == k].mean():.1f}%, by half or more {100 * (a[c == k] >= 0.5).mean():.1f}%"
            )
