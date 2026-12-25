"""Stage 1. Cut streets into pieces of about 50 m and tag each with its NOAH flood level.

usage: python3 -I build_pieces.py   (run from the project root)

Input : work/osm.pkl, raw/noah*/Cebu/*.shp
Output: work/pieces.npz  covering all of Metro Cebu, in metres (UTM zone 51N)
"""

import pickle

import numpy as np
import pyogrio
import shapely
from pyproj import Transformer

PIECE_M = 50.0
SAMPLES = 10  # points tested along each piece
MIN_HIT = 2  # a level needs at least 2 of 10 points, so about 10 m of street

T = Transformer.from_crs(4326, 32651, always_xy=True)
o = pickle.load(open("work/osm.pkl", "rb"))

A, B, way, kind, bridge = [], [], [], [], []
kinds = sorted({s["kind"] for s in o["streets"]})
for s in o["streets"]:
    p = np.array(s["pts"])
    x, y = T.transform(p[:, 0], p[:, 1])
    seg = np.hypot(np.diff(x), np.diff(y))
    cum = np.r_[0, np.cumsum(seg)]
    L = cum[-1]
    if L < 5:
        continue
    n = max(1, int(round(L / PIECE_M)))
    cuts = np.linspace(0, L, n + 1)
    cx, cy = np.interp(cuts, cum, x), np.interp(cuts, cum, y)
    for i in range(n):
        A.append((cx[i], cy[i]))
        B.append((cx[i + 1], cy[i + 1]))
        way.append(s["id"])
        kind.append(kinds.index(s["kind"]))
        bridge.append(bool(s["bridge"]) and s["bridge"] != "no")
    # the real mid-line length is kept so street kilometres are honest on bends
A, B = np.array(A), np.array(B)

# sample points follow the straight chord of each piece; pieces are short enough for that
f = (np.arange(SAMPLES) + 0.5) / SAMPLES
px = (A[:, None, 0] * (1 - f) + B[:, None, 0] * f).ravel()
py = (A[:, None, 1] * (1 - f) + B[:, None, 1] * f).ravel()
pts = shapely.points(px, py)

box = shapely.box(px.min() - 50, py.min() - 50, px.max() + 50, py.max() + 50)
levels = {}
repaired = {}
for yr in (5, 25, 100):
    d = pyogrio.read_dataframe(f"raw/noah{yr}/Cebu/PH072200000_FH_{yr}yr.shp").to_crs(32651)
    lev = np.zeros(len(A), np.uint8)
    for v in (1, 2, 3):
        g = d[d.Var == v].geometry.values
        parts = shapely.get_parts(np.asarray(g))
        parts = parts[shapely.intersects(parts, box)]
        bad = ~shapely.is_valid(parts)
        repaired[(yr, v)] = (int(bad.sum()), len(parts))
        parts[bad] = shapely.make_valid(parts[bad])
        tree = shapely.STRtree(pts)
        hit = np.zeros(len(pts), bool)
        hit[np.unique(tree.query(parts, predicate="intersects")[1])] = True
        share = hit.reshape(-1, SAMPLES).sum(1)
        lev[share >= MIN_HIT] = v  # higher levels overwrite lower ones
    levels[yr] = lev
    print(yr, "yr pieces by level", np.bincount(lev, minlength=4), flush=True)
print("polygons repaired (bad, total):", repaired)

np.savez_compressed(
    "work/pieces.npz",
    A=A,
    B=B,
    way=np.array(way),
    kind=np.array(kind, np.uint8),
    kinds=np.array(kinds),
    bridge=np.array(bridge),
    l5=levels[5],
    l25=levels[25],
    l100=levels[100],
)
ln = np.hypot(*(B - A).T)
print(
    "pieces",
    len(A),
    "km",
    round(ln.sum() / 1000),
    "median length",
    round(float(np.median(ln)), 1),
    "bridge pieces",
    int(np.sum(bridge)),
)
