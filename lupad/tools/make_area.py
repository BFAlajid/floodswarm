"""Build one area pack for the app: streets, flood likelihood, barangays, ground height, obstacles, take-off spots.

usage: python3 tools/make_area.py <id> <x0> <y0> "<name>" "<towns>"     (run from lupad/, metres in UTM zone 51N)

Reads the files that the scripts of the first simulation made, and two Copernicus height tiles: docs/SOURCES.md.
Writes data/areas/<id>.bin  = gzip( u32 header length, JSON header, arrays ).
"""

import gzip, json, pickle, re, struct, sys
from pathlib import Path
import numpy as np, pandas as pd, shapely
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from shapely import ops
from heights import SRC, back, exact, m, tr

ID, X0, Y0, NAME, TOWNS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
W, H, C = 12000, 14000, 100
ROOT = Path(__file__).resolve().parent.parent
T = Transformer.from_crs(4326, 32651, always_xy=True)
box = shapely.box(X0, Y0, X0 + W, Y0 + H)
num = lambda v: float("".join(c for c in str(v).split(";")[0] if c in "0123456789.") or 0)

# ---- streets, exactly the ones the simulation used ----
z = np.load(SRC / "work/pieces.npz", allow_pickle=True)
A, B = z["A"], z["B"]
M = (A + B) / 2
bgy = pd.read_pickle(SRC / "work/bgy.pkl").to_crs(32651)
# what is only drawn faded: the other side of the channel
ISLE = ["Lapu-Lapu City (Opon)", "Cordova"]
if ID == "mactan":
    ISLE = [t for t in bgy.adm3_name.unique() if t not in ISLE]
isle = bgy[bgy.adm3_name.isin(ISLE)].geometry.union_all()
i = np.flatnonzero((M[:, 0] >= X0) & (M[:, 0] < X0 + W) & (M[:, 1] >= Y0) & (M[:, 1] < Y0 + H))
i = i[~shapely.contains(isle.buffer(150), shapely.points(M[i]))]
lev = np.maximum(np.maximum(z["l5"], z["l25"]), z["l100"])[i]
lev[z["bridge"][i]] = 0
A, B, M, bridge = A[i], B[i], M[i], z["bridge"][i]
kinds = [str(k) for k in z["kinds"]]
CLASS = {
    **{k: 0 for k in ("motorway", "trunk", "primary", "motorway_link", "trunk_link", "primary_link")},
    "secondary": 1,
    "secondary_link": 1,
    "tertiary": 2,
    "tertiary_link": 2,
    "service": 4,
}
cls = np.array([CLASS.get(k, 3) for k in kinds], "u1")[z["kind"][i]]
streets = {s["id"]: s["name"] for s in pickle.load(open(SRC / "work/osm.pkl", "rb"))["streets"]}
nm = [streets[w] or "" for w in z["way"][i]]
names = [""] + sorted(set(nm) - {""})
at = {n: k for k, n in enumerate(names)}
name = np.array([at[n] for n in nm], "<u2")

# ---- barangay of every piece ----
near = bgy[bgy.intersects(box.buffer(300)) & ~bgy.adm3_name.isin(ISLE)].reset_index(drop=True)
tree = shapely.STRtree(near.geometry.values)
hit = np.full(len(M), -1)
p, g = tree.query(shapely.points(M), predicate="within")
hit[p] = g
miss = np.flatnonzero(hit < 0)
hit[miss] = tree.nearest(shapely.points(M[miss]))
used = np.unique(hit)
remap = np.full(len(near), 0)
remap[used] = np.arange(len(used))
bg = remap[hit].astype("u1")
assert len(used) < 256
clean = lambda s: s.replace(" (Pob.)", "").replace(" (Capital)", "").replace("City of ", "").strip()
town = lambda s: {
    "Cebu City (Capital)": "Cebu City",
    "City of Naga": "Naga City",
    "City of Talisay": "Talisay City",
    "City of Carcar": "Carcar City",
    "Lapu-Lapu City (Opon)": "Lapu-Lapu City",
}.get(s, s)
barangays = [[clean(near.adm4_name[k]), town(near.adm3_name[k])] for k in used]

# ---- ground height: middle, highest and lowest value in every 100 m square ----
dem = np.zeros((H // 20, W // 20), "f4")
reproject(
    m[0],
    dem,
    src_transform=tr,
    src_crs="EPSG:4326",
    dst_transform=from_origin(X0, Y0 + H, 20, 20),
    dst_crs="EPSG:32651",
    resampling=Resampling.bilinear,
)
q = dem[::-1].reshape(H // C, 5, W // C, 5).transpose(0, 2, 1, 3).reshape(H // C, W // C, 25)
mid, hi, lo = (
    np.clip(v, 0, 9999).astype("<u2") for v in (np.round(np.median(q, 2)), np.ceil(q.max(2)), np.floor(q.min(2)))
)
FC = 40  # finer ground, for the exact height of a take-off spot: half metres, every 40 m
fine = np.clip(np.round(dem[::-1].reshape(H // FC, 2, W // FC, 2).mean((1, 3)) * 2), 0, 65535).astype("<i4")

# ---- obstacles and take-off spots from OpenStreetMap ----
places = json.load(open(SRC / "raw/places.json"))
obst, lines, cand, marks = [], [], [], []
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
WORD = dict(
    pitch="Court or field",
    stadium="Stadium",
    track="Running track",
    sports_centre="Sports centre",
    playground="Playground",
    park="Park",
    common="Open ground",
    recreation_ground="Open ground",
    village_green="Open ground",
    grass="Grass area",
    meadow="Grass area",
    school="School grounds",
    townhall="Barangay hall",
    community_centre="Community centre",
    fire_station="Fire station",
    police="Police station",
    parking="Car park",
    marketplace="Market",
    university="Campus",
    college="Campus",
    assembly_point="Assembly point",
    disaster_response="Disaster office",
)
INDOOR = re.compile(
    r"gym|badminton|squash|laser|bowling|fitness|billiard|indoor|covered|mall|hotel|table_tennis|swimming|shooting|dance|martial|boxing|skat",
    re.I,
)
HEIGHT = dict(tower=60, communications_tower=60, mast=45, chimney=100, water_tower=30, silo=40, crane=60)
for o in places:
    t = o["t"]
    x, y = T.transform(*np.array(o["g"]).T)
    x, y = np.atleast_1d(x), np.atleast_1d(y)
    if not ((x > X0 - 500) & (x < X0 + W + 500) & (y > Y0 - 500) & (y < Y0 + H + 500)).any():
        continue
    cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
    r = max(8, np.hypot(np.ptp(x), np.ptp(y)) / 2)
    h = max(num(t.get("height", 0)), 3.2 * num(t.get("building:levels", 0)))
    label = t.get("name", "")
    if h >= 25:
        obst.append([cx, cy, min(r, 90), h, 0, label])
    elif t.get("man_made") in HEIGHT:
        obst.append(
            [cx, cy, min(r, 40), h or HEIGHT[t["man_made"]], 1 if h else 2, label or t["man_made"].replace("_", " ")]
        )
    elif t.get("power") in ("tower", "portal"):
        obst.append([cx, cy, 15, 50 if t["power"] == "tower" else 25, 3, "power line tower"])
    if t.get("power") == "line" and len(x) > 1:
        lines.append([[round(a - X0), round(b - Y0), round(exact(a, b)) + 50] for a, b in zip(x, y)])
    if t.get("aeroway") in ("helipad", "heliport"):
        marks.append([round(cx - X0), round(cy - Y0), "helipad", label or "Helipad"])
    if t.get("amenity") in ("hospital", "fire_station", "police") and X0 < cx < X0 + W and Y0 < cy < Y0 + H:
        marks.append([round(cx - X0), round(cy - Y0), t["amenity"], label])
    for k, v in SPOT.items():
        if (
            t.get(k) in v
            and not INDOOR.search(f"{label} {t.get('sport', '')}")
            and "building" not in t
            and X0 < cx < X0 + W
            and Y0 < cy < Y0 + H
        ):
            cand.append([v[t[k]] + (1.5 if label else 0), cx, cy, WORD[t[k]], label])


def smooth(x, y):  # the ground as the planner sees it (ground() in core/lupad.c): the middle values, blended
    u, v = np.clip((x - X0) / C - 0.5, 0, W // C - 1.001), np.clip((y - Y0) / C - 0.5, 0, H // C - 1.001)
    i, j = int(u), int(v)
    a, b, g = u - i, v - j, mid.astype(float)
    return (g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b


for o in obst:  # a tower on a ridge stands higher than the smooth ground says: put the difference on top of it
    ring = float(
        np.median(
            [
                exact(o[0] + (o[2] + 35) * np.cos(t), o[1] + (o[2] + 35) * np.sin(t))
                for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)
            ]
        )
    )
    o[3] += max(0, np.ceil(max(ring, exact(o[0], o[1]) if o[4] else 0) - smooth(o[0], o[1])))
O = np.array([[o[0], o[1], o[2], o[3]] for o in obst]) if obst else np.zeros((0, 4))
P5, P100 = (pickle.load(open(SRC / f"work/noah_{y}yr_parts.pkl", "rb")) for y in (5, 100))
parts = np.array(
    [
        g
        for d in (P5, P100)
        for v in (d.values() if isinstance(d, dict) else d)
        for g in (v if isinstance(v, (list, np.ndarray)) else [v])
        if hasattr(g, "geom_type")
    ],
    object,
)
wet = shapely.STRtree(parts[shapely.intersects(parts, box.buffer(300))])
road = shapely.STRtree(shapely.linestrings(np.stack([A, B], 1)))
mt = shapely.STRtree(shapely.points(M))
wires = shapely.union_all([shapely.LineString(np.array(l)[:, :2] + [X0, Y0]) for l in lines]) if lines else None


def good(x, y):
    q = shapely.Point(x, y)
    if len(wet.query(q.buffer(25), predicate="intersects")):
        return False  # stays dry in the 100-year map
    if wires is not None and shapely.distance(q, wires) < 60:
        return False  # no power line overhead
    k = road.nearest(q)
    if shapely.distance(q, road.geometries[k]) > 90:
        return False  # a car can get there
    return (
        not len(O) or not ((np.hypot(O[:, 0] - x, O[:, 1] - y) < O[:, 2] + 45) & (O[:, 3] > 20)).any()
    )  # nothing tall beside it


cand.sort(key=lambda c: -c[0])
spots = []


def add(x, y, what, label, gap):
    if any(np.hypot(s[0] - x, s[1] - y) < gap for s in spots) or not good(x, y):
        return
    j = hit[mt.nearest(shapely.Point(x, y))]
    spots.append([x, y, what, label, clean(near.adm4_name[j]), town(near.adm3_name[j])])


for s, x, y, what, label in cand:
    add(x, y, what, label, 420)
n_open = len(spots)
rng = np.random.default_rng(1)  # fill the gaps with dry roadsides
for j in rng.permutation(np.flatnonzero((lev == 0) & (cls <= 3) & ~bridge)):
    if not any(np.hypot(s[0] - M[j, 0], s[1] - M[j, 1]) < 1100 for s in spots):
        add(M[j, 0], M[j, 1], "Roadside", nm[j], 1100)
# The middle of Mactan's two runways. The open map knows small airstrips too: only what lies near 10.3093 N, 123.9797 E counts.
# The reference points that others publish for this airport lie up to 456 m away from that middle, so the circle gets 200 m more than its 10 km.
# With the 400 m that the planner adds, nothing flies within 10 km of any of them, the way home included. test/core_test.py checks it.
ARP, R = np.array(T.transform(123.9797, 10.3093)), 10200
air = [np.array(T.transform(*np.array(o["g"]).T)).mean(1) for o in places if o["t"].get("aeroway") == "runway"]
air = np.mean([a for a in air if np.hypot(*(a - ARP)) < 4000], 0)
# the stops for a pilot who must keep the drone in sight: the fewest places from which every street is within 500 m, open places preferred, dry roadsides elsewhere
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix, vstack

# where every street lies inside the circle, every flight needs written leave, and the stops are for crews that have it
ALL = np.hypot(M[:, 0] - air[0], M[:, 1] - air[1]).max() < R
free = lambda p, r: np.full(len(p), ALL) | (np.hypot(p[:, 0] - air[0], p[:, 1] - air[1]) > r)
grid = lambda k, size: np.unique((np.floor((M[k] - [X0, Y0]) / size) + 0.5) * size + [X0, Y0], axis=0)
street = np.flatnonzero((cls <= 3) & ~bridge)
need = np.concatenate([grid(street, z_) for z_ in (100, 120)])
need = need[free(need, R + 400)]  # both square sizes the app uses
pool = np.flatnonzero((lev == 0) & (cls <= 3) & ~bridge & free(M, R + 450))
pool = pool[np.unique(np.floor(M[pool] / 100).astype(int), axis=0, return_index=True)[1]]


def dry(p):
    q = shapely.points(p)
    ok = np.ones(len(p), bool)
    ok[wet.query(shapely.buffer(q, 12), predicate="intersects")[0]] = False
    if wires is not None:
        ok &= shapely.distance(q, wires) >= 60
    for o in O[O[:, 3] > 20] if len(O) else []:
        ok &= np.hypot(p[:, 0] - o[0], p[:, 1] - o[1]) >= o[2] + 45
    return ok


pool = pool[dry(M[pool])]
old = np.array([s[:2] for s in spots], float)
out = ~free(old, R + 450)
P = np.r_[old, M[pool]]
cost = np.r_[np.where(out, 50, np.where(np.arange(len(old)) < n_open, 0.8, 0.95)), np.ones(len(pool))]
rows, kept = [], []
deep = np.array([exact(*q) for q in need]) + 95 - 8
high = np.array(
    [exact(*q) for q in P]
)  # a flight never goes below its take-off height (LEAST in the core), so a spot high above a valley does not see into it
for i0 in range(0, len(need), 2000):
    rows.append(
        csr_matrix(
            (
                np.hypot(need[i0 : i0 + 2000, None, 0] - P[None, :, 0], need[i0 : i0 + 2000, None, 1] - P[None, :, 1])
                <= 500
            )
            & (deep[i0 : i0 + 2000, None] >= high[None, :]),
            dtype=float,
        )
    )
A_ = vstack(rows).tocsr()
reach_ = np.asarray(A_.sum(1)).ravel() > 0
A_ = np.unique(A_[reach_].toarray().astype("u1"), axis=0)
r_ = milp(
    cost,
    constraints=LinearConstraint(csr_matrix(A_.astype(float)), 1, np.inf),
    integrality=np.ones(len(P)),
    bounds=Bounds(0, 1),
    options=dict(time_limit=240, mip_rel_gap=0.01),
)
pick = np.flatnonzero(r_.x > 0.5)
stop = set(int(k) for k in pick if k < len(old))
n_gap = len(spots)
for k in pick[pick >= len(old)]:
    j = pool[k - len(old)]
    stop.add(len(spots))
    spots.append([*M[j], "Roadside", nm[j], clean(near.adm4_name[hit[j]]), town(near.adm3_name[hit[j]])])
in_sight = 100 * reach_.mean()


# ---- land, rivers, labels ----
def rings(g, tol):
    g = shapely.simplify(shapely.intersection(g, box), tol)
    return [
        [[round(x - X0), round(y - Y0)] for x, y in p.exterior.coords]
        for p in shapely.get_parts(g)
        if p.geom_type == "Polygon" and p.area > 20000
    ]


land = (
    near.geometry.union_all()
    .union(shapely.union_all(shapely.buffer(shapely.points(M[~bridge]), 170)))
    .buffer(60)
    .buffer(-140)
    .union(near.geometry.union_all())
)
by = {}
for r in pickle.load(open(SRC / "work/osm.pkl", "rb"))["rivers"]:
    if r["kind"] in ("river", "stream", "canal"):
        g = shapely.LineString(np.c_[T.transform(*np.array(r["pts"]).T)])
        if g.intersects(box):
            by.setdefault((r["name"], r["kind"]), []).append(g)
rivers = []
for (n, k), v in by.items():
    if not n and k != "river":
        continue
    for l in shapely.get_parts(
        shapely.intersection(ops.linemerge(shapely.unary_union(v)) if len(v) > 1 else v[0], box)
    ):
        if l.geom_type == "LineString" and l.length > 300:
            rivers.append([[round(x - X0), round(y - Y0)] for x, y in shapely.simplify(l, 10).coords])
labels = []
for t in sorted(near.adm3_name.unique()):
    g = shapely.intersection(near[near.adm3_name == t].geometry.union_all(), box)
    k = np.isin(hit, near.index[near.adm3_name == t])
    if k.sum() > 300:
        labels.append(
            [
                town(t).replace(" City", "") if t != "Cebu City (Capital)" else "Cebu City",
                *[round(float(v)) for v in np.median(M[k], 0) - (X0, Y0)],
                1,
            ]
        )
size = np.bincount(hit, minlength=len(near))
for j in np.argsort(-size):
    if size[j] <= 40:
        break
    c = shapely.point_on_surface(shapely.intersection(near.geometry[j], box))
    x, y = c.x - X0, c.y - Y0
    if 500 < x < W - 500 and 300 < y < H - 300 and all(np.hypot(l[1] - x, l[2] - y) > 1250 for l in labels):
        labels.append([clean(near.adm4_name[j]), round(x), round(y), 0])

head = dict(
    id=ID,
    name=NAME,
    towns=TOWNS,
    box=[X0, Y0, W, H],
    zone=51,
    pieces=len(M),
    names=names,
    barangays=barangays,
    obstacles=[[round(o[0] - X0), round(o[1] - Y0), round(o[2]), round(o[3]), o[4], o[5]] for o in obst],
    lines=lines,
    spots=[
        [round(s[0] - X0), round(s[1] - Y0), s[2], s[3], s[4], s[5], round(exact(s[0], s[1]), 1), int(k in stop)]
        for k, s in enumerate(spots)
    ],
    marks=marks,
    airport=dict(
        name="Mactan-Cebu International Airport", x=round(float(air[0]) - X0), y=round(float(air[1]) - Y0), r=R
    ),
    land=rings(land, 8),
    isle=rings(isle.buffer(2).buffer(-2), 8),
    rivers=rivers,
    labels=labels,
    credit="Streets and places: OpenStreetMap contributors (ODbL). Flood areas: Project NOAH, UP (ODbL). Heights: Copernicus GLO-30, ESA. Barangays: PSA and NAMRIA via OCHA.",
)
q4 = lambda v, o: np.clip(np.round((v - o) * 4), 0, 65535).astype("<u2")
js = json.dumps(head, ensure_ascii=False, separators=(",", ":")).encode()
js += b" " * (-(len(js) + 4) % 4)
step = np.diff(fine, axis=1, prepend=0).astype("<i2")  # differences pack smaller
raw = (
    struct.pack("<I", len(js))
    + js
    + b"".join(
        a.tobytes()
        for a in (
            q4(A[:, 0], X0),
            q4(A[:, 1], Y0),
            q4(B[:, 0], X0),
            q4(B[:, 1], Y0),
            name,
            mid,
            hi,
            lo,
            step,
            (lev | cls << 2 | bridge.astype("u1") << 5).astype("u1"),
            bg,
        )
    )
)
out = ROOT / f"data/areas/{ID}.bin"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(gzip.compress(raw, 9, mtime=0))
print(
    f"{ID}: {len(M)} street pieces, {int((lev > 0).sum())} likely to flood, {len(names) - 1} street names, {len(barangays)} barangays, {len(obst)} obstacles, {len(lines)} power lines, "
    f"{len(spots)} take-off spots ({n_open} open places, {len(spots) - n_gap} added so that {len(stop)} stops see {in_sight:.1f}% of the streets outside the airport circle from 500 m), {len(rivers)} rivers, ground {int(mid.min())} to {int(mid.max())} m, pack {out.stat().st_size // 1024} KB"
)
