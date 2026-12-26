"""Metro Cebu as one map for the replays: 69 x 64 km, all 13 cities and towns. The planner gets the streets, the ground, towers and masts, power lines and take-off spots, by the rules of tools/make_area.py.
python3 sim/metro/map.py        after streets.py. SOURCES=<folder>, see docs/SOURCES.md. Writes metro.raw, metro_tino.bin and metro_morning.bin for core/century.c built with -DMETRO, and area.npz for the page, into build/metro/."""

import csv, glob, gzip, json, os, pickle, re, struct, sys, time
from pathlib import Path
import numpy as np, rasterio, shapely
from pyproj import Transformer
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = Path(os.environ.get("SOURCES", ROOT / "sources"))
OUT = ROOT / "build/metro"
sys.path[:0] = [str(HERE), str(ROOT / "sim/century")]
from net import join
from replay import morning

t0 = time.time()
say = lambda *a: print(*a, f"({time.time() - t0:.0f} s)", flush=True)
T = Transformer.from_crs(4326, 32651, always_xy=True)
back = Transformer.from_crs(32651, 4326, always_xy=True)
num = lambda v: float("".join(c for c in str(v).split(";")[0] if c in "0123456789.") or 0)
GW, GH = 690, 640  # squares of 100 m
W, H = GW * 100, GH * 100
X0, Y0 = 561800, 1110600
CAPITOL = 36063, 30001  # the car park of the Provincial Capitol, metres on this map

# ---- streets ----
z = np.load(OUT / "pieces.npz", allow_pickle=True)
A, B, town, bridge = z["A"], z["B"], z["town"], z["bridge"]
M = (A + B) / 2
names = [str(n) for n in z["names"]]
MAIN = ("motorway", "trunk", "primary", "motorway_link", "trunk_link", "primary_link")
CLASS = {
    **{k: 0 for k in MAIN},
    "secondary": 1,
    "secondary_link": 1,
    "tertiary": 2,
    "tertiary_link": 2,
    "service": 4,
}
cls = np.array([CLASS.get(str(k), 3) for k in z["kinds"]], "u1")[z["kind"]]
lev = np.maximum(np.maximum(z["l5"], z["l25"]), z["l100"]).copy()
lev[bridge] = 0
here = ((np.minimum(A, B) > [X0, Y0]) & (np.maximum(A, B) < [X0 + W, Y0 + H])).all(1)
k = np.flatnonzero(here)
far = np.hypot(*(M[k] - [X0 + CAPITOL[0], Y0 + CAPITOL[1]]).T) + 1e6 * (cls[k] > 3)
links, on = join(A[k], B[k], int(np.argmin(far)), say=say)
lost = np.zeros(len(A), bool)
lost[k[~on]] = True  # an island without a bridge: no crew gets there, and it is not part of the job
away = lost & (town >= 0) & (cls < 4)
print(
    "no car gets there:",
    {n: int((away & (town == i)).sum()) for i, n in enumerate(names) if (away & (town == i)).any()},
)
town = np.where(lost, -1, town).astype("i1")
here &= ~lost
job = (town >= 0) & here
say(here.sum(), "pieces on the map,", job.sum(), "of them the job")

# ---- ground ----
dem, tr = merge(
    [rasterio.open(p) for p in sorted(glob.glob(str(SRC / "dem/Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif")))]
)
dem = dem[0]
g20 = np.zeros((H // 20, W // 20), "f4")
reproject(
    dem,
    g20,
    src_transform=tr,
    src_crs="EPSG:4326",
    dst_transform=from_origin(X0, Y0 + H, 20, 20),
    dst_crs="EPSG:32651",
    resampling=Resampling.bilinear,
)
q = g20[::-1].reshape(GH, 5, GW, 5).transpose(0, 2, 1, 3).reshape(GH, GW, 25)
u2 = lambda v: np.clip(v, 0, 65535).astype("<u2")
mid, hi, lo = u2(np.round(np.median(q, 2))), u2(np.ceil(q.max(2))), u2(np.floor(q.min(2)))
fine = u2(np.round(g20[::-1].reshape(GH * 5 // 2, 2, GW * 5 // 2, 2).mean((1, 3)) * 2))


def exact(x, y):
    c, r = ~tr * back.transform(np.asarray(x, float), np.asarray(y, float))
    return map_coordinates(dem, [np.asarray(r) - 0.5, np.asarray(c) - 0.5], order=1, mode="nearest")


RW, RH = GW * 10 // 3, (GH * 10 + 2) // 3  # the raw map every 30 m, for the replay
x, y = np.meshgrid(X0 + (np.arange(RW) + 0.5) * 30, Y0 + (np.arange(RH) + 0.5) * 30)
raw = u2(np.round(exact(x.ravel(), y.ravel()).reshape(RH, RW) * 4))
say("ground, up to", int(mid.max()), "m")

# ---- towers, masts, power lines, open places ----
HEIGHT = dict(tower=60, communications_tower=60, mast=45, chimney=100, water_tower=30, silo=40, crane=60)
SPOT = {
    "leisure": dict(pitch=10, stadium=9, track=9, sports_centre=7, playground=6, park=6, common=7),
    "landuse": dict(recreation_ground=8, village_green=7, grass=3, meadow=4),
    "amenity": dict(
        school=8,
        townhall=7,
        community_centre=6,
        fire_station=6,
        police=5,
        parking=4,
        marketplace=3,
        university=6,
        college=6,
    ),
    "emergency": dict(assembly_point=9, disaster_response=8),
}
INDOOR = re.compile(
    r"gym|badminton|squash|laser|bowling|fitness|billiard|indoor|covered|mall|hotel|table_tennis|swimming|shooting|dance|martial|boxing|skat",
    re.I,
)
ARP = np.array(T.transform(123.9797, 10.3093))
obst, lines, cand, air = [], [], [], []
for p in json.load(gzip.open(SRC / "raw/metro-osm.json.gz"))["places"]:
    t = p["t"]
    x, y = (np.atleast_1d(v) for v in T.transform(*np.array(p["g"]).T))
    if t.get("aeroway") == "runway" and np.hypot(*(np.array([x.mean(), y.mean()]) - ARP)) < 4000:
        air.append((x.mean(), y.mean()))  # Mactan. The open map knows small airstrips too
    if not ((x > X0) & (x < X0 + W) & (y > Y0) & (y < Y0 + H)).any():
        continue
    cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
    r = max(8, np.hypot(np.ptp(x), np.ptp(y)) / 2)
    h = max(num(t.get("height", 0)), 3.2 * num(t.get("building:levels", 0)))
    label = t.get("name", "")
    if h >= 25:
        obst.append([cx, cy, min(r, 90), h, 0])
    elif t.get("man_made") in HEIGHT:
        obst.append([cx, cy, min(r, 40), h or HEIGHT[t["man_made"]], 1 if h else 2])
    elif t.get("power") in ("tower", "portal"):
        obst.append([cx, cy, 15, 50 if t["power"] == "tower" else 25, 3])
    if t.get("power") == "line" and len(x) > 1:
        lines.append(np.c_[x, y])
    for key, v in SPOT.items():
        if t.get(key) in v and not INDOOR.search(f"{label} {t.get('sport', '')}") and "building" not in t:
            cand.append((v[t[key]] + (1.5 if label else 0), cx, cy, label or t[key]))
# Google's heights, inferred from satellite photos: 10% and 3 m on top
rows = [list(map(float, r)) for r in csv.reader(open(ROOT / "data/towers.csv")) if r[0][0] != "#" and r[0] != "lat"]
lat, lon, radius, high = np.array(rows).T
C = np.c_[np.stack(T.transform(lon, lat), 1), radius, high]
C = C[np.argsort(-C[:, 3])]
base, new = np.array(obst), []
near = cKDTree(base[:, :2])
for x, y, r, h in C:
    top = 1.1 * h + 3
    known = [
        j
        for j in near.query_ball_point((x, y), 100)
        if np.hypot(base[j, 0] - x, base[j, 1] - y) + r <= base[j, 2] + 4 and base[j, 3] >= 0.95 * top
    ]
    if not known:
        new.append([x, y, max(8, r), top, 4])
O = np.array(obst + new)
air = np.mean(air, 0)
say(
    len(obst),
    "obstacles of the open map,",
    len(new),
    "tall buildings from Google's heights,",
    len(lines),
    "power lines",
)
u = np.clip((O[:, 0] - X0) / 100 - 0.5, 0, GW - 1.001)
v = np.clip((O[:, 1] - Y0) / 100 - 0.5, 0, GH - 1.001)
smooth = map_coordinates(mid.astype(float), [v, u], order=1)  # the ground as the planner sees it
turn = np.linspace(0, 2 * np.pi, 16, endpoint=False)
ring = np.median([exact(O[:, 0] + (O[:, 2] + 35) * np.cos(a), O[:, 1] + (O[:, 2] + 35) * np.sin(a)) for a in turn], 0)
own = np.where((O[:, 4] > 0) & (O[:, 4] < 4), exact(O[:, 0], O[:, 1]), 0)
O[:, 3] += np.maximum(0, np.ceil(np.maximum(ring, own) - smooth))
spans = []
for l in lines:
    e = np.round(exact(l[:, 0], l[:, 1])) + 50
    l = l - [X0, Y0]
    spans += [[*l[i], *l[i + 1], e[i], e[i + 1]] for i in range(len(l) - 1)]
spans = np.array(spans, "f4").reshape(-1, 6)
inside = lambda v, most: (v.max(1) > -500) & (v.min(1) < most + 500)
spans = spans[inside(spans[:, [0, 2]], W) & inside(spans[:, [1, 3]], H)]

# ---- take-off spots ----
noah = pickle.load(open(OUT / "noah.pkl", "rb"))
wet = shapely.STRtree(np.concatenate([noah[year, v] for year in (5, 100) for v in (1, 2, 3)]))
middle = cKDTree(M)
road = shapely.STRtree(shapely.linestrings(np.stack([A, B], 1)))
wires = shapely.STRtree(shapely.linestrings(np.stack([spans[:, :2], spans[:, 2:4]], 1) + [X0, Y0]))
tall = O[O[:, 3] > 20]
tower = cKDTree(tall[:, :2])


def good(p):
    q = shapely.points(p)
    ok = np.zeros(len(p), bool)
    ok[np.unique(road.query(q, predicate="dwithin", distance=90)[0])] = True
    ok[np.unique(wet.query(q, predicate="dwithin", distance=25)[0])] = False
    ok[np.unique(wires.query(q, predicate="dwithin", distance=60)[0])] = False
    for i, js in enumerate(tower.query_ball_point(p, 140)):
        if any(np.hypot(*(tall[j, :2] - p[i])) < tall[j, 2] + 45 for j in js):
            ok[i] = False
    return ok & (town[middle.query(p)[1]] >= 0) & ((p > [X0, Y0]) & (p < [X0 + W, Y0 + H])).all(1)


spots, grid = [], {}


def put(x, y, label, gap):
    i, j = int(x // 1200), int(y // 1200)
    for a in (i - 1, i, i + 1):
        for b in (j - 1, j, j + 1):
            if any(np.hypot(u - x, v - y) < gap for u, v in grid.get((a, b), ())):
                return
    spots.append((x, y, label))
    grid.setdefault((i, j), []).append((x, y))


cand.sort(key=lambda c: -c[0])
for c, ok in zip(cand, good(np.array([c[1:3] for c in cand]))):
    if ok:
        put(*c[1:], 420)
n_open = len(spots)
side = np.random.default_rng(1).permutation(np.flatnonzero((lev == 0) & (cls <= 3) & ~bridge & job))
for j, ok in zip(side, good(M[side])):  # fill the gaps with dry roadsides
    if ok:
        put(*M[j], "roadside", 1100)
S = np.array([s[:2] for s in spots])
SG = exact(S[:, 0], S[:, 1])
of = town[middle.query(S)[1]]
say(len(S), "take-off spots,", n_open, "of them open places:", {n: int((of == i).sum()) for i, n in enumerate(names)})

# ---- write ----
off = np.array([X0, Y0, X0, Y0])
f4 = lambda a: np.asarray(a, "<f4").tobytes()
i4 = lambda *a: np.array(a, "<i4").tobytes()
pc = np.c_[A, B] - off
k, j, m = np.flatnonzero(here), np.flatnonzero(job), len(links)
number = np.full(len(A), -1)
number[j] = np.arange(len(j))
with open(OUT / "metro.raw", "wb") as f:  # see raw_area.py and load() in core/century.c
    f.write(i4(len(j), len(O), len(S), round(air[0] - X0), round(air[1] - Y0), 10200))
    f.write(f4(pc[j]) + lev[j].astype("u1").tobytes() + cls[j].tobytes())
    f.write(mid.tobytes() + hi.tobytes() + lo.tobytes())
    f.write(f4(O[:, :4] - [X0, Y0, 0, 0]) + f4(S - [X0, Y0]) + f4(SG) + np.ones(len(S), "u1").tobytes())
    f.write(i4(len(k) + m) + f4(np.r_[pc[k], links - off]))
    f.write(np.r_[cls[k], np.full(m, 4, "u1")].tobytes() + i4(*number[k], *[-1] * m))
    f.write(i4(len(spans)) + f4(spans) + fine.tobytes() + raw.tobytes())
flood = (z["sat"] & ~bridge)[k]
np.savez_compressed(
    OUT / "area.npz",
    x0=X0,
    y0=Y0,
    w=W,
    h=H,
    job=j,
    roads=k,
    spots=S,
    spot_town=of,
    spot_name=np.array([s[2] for s in spots]),
    spot_h=SG,
    wet=flood,
    links=links,
    lost=np.flatnonzero(lost),
    town=town,
)
b = gzip.decompress((ROOT / "sim/century/floods/talisay_tino.bin.gz").read_bytes())  # the weather of that day
_, n, hours = struct.unpack("<iii", b[:12])
on = np.r_[flood, np.zeros(m, bool)].astype("u1")
b = struct.pack("<iii", 1, -len(on), hours) + b[12 : 28 + 16 * hours] + on.tobytes()
(OUT / "metro_tino.bin").write_bytes(b)
(OUT / "metro_morning.bin").write_bytes(morning(b))
say(
    f"metro.raw, {(OUT / 'metro.raw').stat().st_size >> 20} MB, {len(k)} streets,",
    (z["sat"] & ~bridge & job & (cls < 4)).sum(),
    "of the job under water without driveways",
)
