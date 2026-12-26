"""Reads finished DJI files the way a stranger would: only the file, the raw height map and the raw street map. Nothing from the planner.
python3 test/outside_check.py <folder from make_many.ts>       docs/SOURCES.md says where the raw maps come from
REMOTE=3000 asks the same of a remote that reaches 3 km in the open, not 8"""

import json, os, pickle, re, sys, zipfile
from pathlib import Path
import numpy as np, rasterio, shapely
from pyproj import Geod, Transformer
from rasterio.merge import merge
import xml.etree.ElementTree as ET

D = Path(sys.argv[1])
SRC = Path(os.environ.get("SOURCES", Path(__file__).resolve().parent.parent / "sources"))
T = Transformer.from_crs(4326, 32651, always_xy=True)
REMOTE = float(os.environ.get("REMOTE", 8000))
W = "{http://www.dji.com/wpmz/1.0.2}"
K = "{http://www.opengis.net/kml/2.2}"
GEO = Geod(ellps="WGS84")
dem, tr = merge(
    [rasterio.open(p) for p in sorted((SRC / "dem").glob("Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif"))]
)
dem = dem[0]


def height(lon, lat):
    c, r = ~tr * (np.asarray(lon), np.asarray(lat))
    c, r = c - 0.5, r - 0.5
    i, j = np.floor(c).astype(int), np.floor(r).astype(int)
    a, b = c - i, r - j
    i, j = np.clip(i, 0, dem.shape[1] - 2), np.clip(j, 0, dem.shape[0] - 2)  # a power line may run off the map
    return (dem[j, i] * (1 - a) + dem[j, i + 1] * a) * (1 - b) + (dem[j + 1, i] * (1 - a) + dem[j + 1, i + 1] * a) * b


num = lambda v: float("".join(c for c in str(v).split(";")[0] if c in "0123456789.") or 0)
GUESS = dict(tower=60, communications_tower=60, mast=45, chimney=100, crane=60)
# Mactan airport as others publish it: PilotNav, SkyVector, SKYbrary, and the data sheet of the airport authority itself. Not taken from the open map: that knows other airstrips too.
ARPS = [(123.9797, 10.3093), (123.9795, 10.3075), (123.98111, 10.30889), (123.98278, 10.31333)]
tall, wires = [], []
for o in json.load(open(SRC / "raw/places.json")):
    t, g = o["t"], np.array(o["g"])
    h = max(num(t.get("height", 0)), 3.2 * num(t.get("building:levels", 0)))
    guess = 0
    if not h:
        h = guess = GUESS.get(
            t.get("man_made"), 50 if t.get("power") == "tower" else 0
        )  # no height on the map: count it as an ordinary tower of its kind
    if h >= 20:
        x, y = T.transform(g[:, 0], g[:, 1])
        tall.append(
            (
                shapely.Polygon(np.c_[x, y]) if len(g) > 3 else shapely.Point(np.mean(x), np.mean(y)).buffer(5),
                h,
                float(height(g[:, 0].mean(), g[:, 1].mean())) + h,
                guess,
            )
        )
    if (
        t.get("power") == "line" and len(g) > 1
    ):  # wires hang from tower top to tower top, 50 m up unless the map says otherwise
        x, y = T.transform(g[:, 0], g[:, 1])
        up = height(g[:, 0], g[:, 1]) + 50
        wires += [(x[i], y[i], up[i], x[i + 1], y[i + 1], up[i + 1]) for i in range(len(x) - 1)]
for l in open(Path(__file__).resolve().parent.parent / "data/towers.csv"):  # what the open map does not know
    if l[0] != "#" and l[:3] != "lat":
        la, lo, r, h = map(float, l.split(","))
        tall.append((shapely.Point(*T.transform(lo, la)).buffer(r), h, float(height(lo, la)) + h, h))
streets = pickle.load(open(SRC / "work/osm.pkl", "rb"))["streets"]
road = shapely.STRtree([shapely.LineString(np.c_[T.transform(*np.array(s["pts"]).T)]) for s in streets])
tree = shapely.STRtree([t[0] for t in tall])
WI = np.array(wires)
wt = shapely.STRtree(shapely.linestrings(WI[:, [0, 1, 3, 4]].reshape(-1, 2, 2)))


def over_wires(ax, ay, az, bx, by, bz):  # how far above every wire it crosses does a straight stretch pass?
    i, j = wt.query(shapely.linestrings(np.stack([np.c_[ax, ay], np.c_[bx, by]], 1)), predicate="intersects")
    w = WI[j]
    dx, dy, ex, ey = bx[i] - ax[i], by[i] - ay[i], w[:, 3] - w[:, 0], w[:, 4] - w[:, 1]
    det = dx * ey - dy * ex
    ok = abs(det) > 1e-6
    t = np.where(ok, ((w[:, 0] - ax[i]) * ey - (w[:, 1] - ay[i]) * ex) / np.where(ok, det, 1), 0)
    u = np.where(ok, ((w[:, 0] - ax[i]) * dy - (w[:, 1] - ay[i]) * dx) / np.where(ok, det, 1), 0)
    d = az[i] + (bz[i] - az[i]) * t - w[:, 2] - (w[:, 5] - w[:, 2]) * u
    # far below a wire high over a valley is fine too: count from what a long span sags and 20 m for lower towers
    return np.where(d < -40, -d - 20 - (ex**2 + ey**2) / 11000, d), d < -40


def no_signal(lon0, lat0, eye, lon, lat, z):
    """Where a hill cuts the signal between a remote at 1.8 m and the drone: the loss over an edge at 2.4 GHz, against what is left at that distance for a remote that reaches so far in the open."""
    t = (np.arange(140) + 0.5) / 140
    d = GEO.inv(np.full_like(lon, lon0), np.full_like(lat, lat0), lon, lat)[2]
    d1, d2 = d[:, None] * t, d[:, None] * (1 - t)
    h = height(lon0 + (lon - lon0)[:, None] * t, lat0 + (lat - lat0)[:, None] * t) - eye - (z - eye)[:, None] * t
    v = np.where((d1 > 60) & (d2 > 30), h * np.sqrt(16 * d[:, None] / np.maximum(d1 * d2, 1)), -9).max(1)
    return (v > -0.78) & (2.213 * (np.sqrt((v - 0.1) ** 2 + 1) + v - 0.1) > REMOTE / np.maximum(d, 1))


span = shapely.linestrings(WI[:, [0, 1, 3, 4]].reshape(-1, 2, 2))
hills, mute = [], []
wire, wirehome, lo, hi, air, off, bad, homes = ([] for _ in range(8))
n = km = over = much = wayhit = films = under = underhome = warned = steep = 0
silent, up = [], []
for f in json.load(open(D / "list.json")):
    r = ET.fromstring(zipfile.ZipFile(D / f["file"]).read("wpmz/waylines.wpml"))
    P = [
        (
            *map(float, p.find(f"{K}Point/{K}coordinates").text.split(",")),
            float(p.find(f"{W}executeHeight").text),
            "takePhoto" in [e.text for e in p.iter(f"{W}actionActuatorFunc")],
        )
        for p in r.iter(f"{K}Placemark")
    ]
    g0 = float(height(P[0][0], P[0][1]))
    lon, lat, z = [], [], []
    for a, b in zip(P, P[1:]):
        m = max(1, int(GEO.inv(a[0], a[1], b[0], b[1])[2] / 20))
        q = np.arange(m) / m
        lon += list(a[0] + (b[0] - a[0]) * q)
        lat += list(a[1] + (b[1] - a[1]) * q)
        z += list(a[2] + (b[2] - a[2]) * q)
        km += m * 0.02
    lon, lat, z = map(np.array, (lon, lat, z))
    g = height(lon, lat)
    # without the last leg: on its way home a drone needs no signal
    out = max(1, len(lon) - m)
    b = no_signal(lon[0], lat[0], g0 + 1.8, lon[:out], lat[:out], z[:out] + g0)
    hills.append(b.mean())
    row = longest = 0
    for one in b:
        row = row + 1 if one else 0
        longest = max(longest, row)
    mute += [f["file"]] if longest >= 3 else []  # 60 m or more, five seconds
    agl = z + g0 - g
    lo.append(agl.min())
    hi.append(agl.max())
    over += (agl > 121).sum() * 0.02
    much += (agl > 130).sum() * 0.02
    warned += f["top"] > 119
    if (agl > 125).sum() >= 2:  # at least 40 m of the way clearly over the legal height: does the app tell the crew?
        steep += 1
        silent += [f["file"]] if f["top"] <= 119 else []
    n += len(P)
    d = min(GEO.inv(lon, lat, np.full_like(lon, a), np.full_like(lat, b))[2].min() for a, b in ARPS)
    air += [d] if not f["clear"] else []
    x, y = T.transform(lon, lat)
    p0 = shapely.Point(*T.transform(P[0][0], P[0][1]))  # straight up from here
    up.append(
        (float(shapely.distance(span, p0).min()), float(shapely.distance(np.array([t[0] for t in tall]), p0).min()))
    )
    pts = shapely.points(x, y)
    d, u = over_wires(x[:-1], y[:-1], z[:-1] + g0, x[1:], y[1:], z[1:] + g0)
    wire += list(d)
    under += u.sum()
    i, j = tree.query(pts, predicate="dwithin", distance=5)
    hit = [(tall[b][1], z[a] + g0 - tall[b][2]) for a, b in zip(i, j) if z[a] + g0 < tall[b][2]]
    bad += [(f["file"], hit[0])] if hit else []
    s = shapely.points(*T.transform([p[0] for p in P if p[3]], [p[1] for p in P if p[3]]))
    off += list(road.query_nearest(s, return_distance=True, all_matches=False)[1]) if len(s) else []
    far = max(GEO.inv(P[0][0], P[0][1], p[0], p[1])[2] for p in P)
    assert far <= f["range"] + 80, (f, far)
    assert len(s) == f["photos"], f
    F = [e.text for e in r.iter(f"{W}actionActuatorFunc")]
    assert not f["film"] or "takePhoto" not in F
    films += f["film"]
    hh = float(r.find(f".//{W}globalRTHHeight").text)
    c = np.arange(0, len(lon), 4)
    q = np.linspace(0, 1, 100)  # straight home at the return height, from every 80 m of the route
    w = float(
        (hh + g0 - height(lon[c][:, None] * (1 - q) + P[0][0] * q, lat[c][:, None] * (1 - q) + P[0][1] * q)).min()
    )
    e = shapely.linestrings(np.stack([np.c_[x[c], y[c]], np.tile(T.transform(P[0][0], P[0][1]), (len(c), 1))], 1))
    i, j = tree.query(e, predicate="dwithin", distance=5)
    wayhit += any(hh + g0 < tall[b][2] for b in j)
    hx, hy = T.transform(P[0][0], P[0][1])
    one = np.ones(len(c))
    e = np.maximum(hh, z[c]) + g0  # a drone that is higher than the return height comes home at the height it has
    d, u = over_wires(x[c], y[c], e, one * hx, one * hy, e)
    wirehome += list(d)
    underhome += u.sum()
    homes.append(w)
pc = lambda v, *q: " ".join(f"{x:.0f}" for x in np.percentile(v, q))
print(f"{len(lo)} files, {films} of them film flights, {n} points, {km:.0f} km read back from the files alone")
print(
    f"height over the 30 m map: lowest {min(lo):.0f} m (1% of flights under {pc(lo, 1)}), highest {max(hi):.0f} m (99% of flights stay under {pc(hi, 99)}). Over 120 m on {100 * over / km:.2f}% of the way, over 130 m on {100 * much / km:.2f}%"
)
print(
    f"over 125 m for 40 m of the way or more: {steep} files, the app says nothing about {len(silent)} of them {silent[:5]}. It warns on {warned} files in all"
)
print(f"closest to any published reference point of the airport without clearance: {min(air) / 1000:.2f} km")
print(
    f"flights through a mapped building or tower of 20 m or more ({len(tall)} of them, {sum(t[3] > 0 for t in tall)} with a guessed height): {len(bad)}",
    bad[:3],
)
up = np.array(up)
print(
    f"take-off spots: {up[:, 0].min():.0f} m or more from every power line, {up[:, 1].min():.0f} m or more from everything of 20 m and taller. Under 40 m from a line: {(up[:, 0] < 40).sum()}, under 10 m from something tall: {(up[:, 1] < 10).sum()}"
)
print(
    f"signal over the raw map: gone on {100 * np.average(hills):.2f}% of the way. Flights that lose it for five seconds or more: {len(mute)} of {len(hills)}, {100 * len(mute) / len(hills):.1f}%",
    mute[:3],
)
print(f"photo to nearest street: median {pc(off, 50)} m, 95% {pc(off, 95)} m, worst {max(off):.0f} m")
print(
    f"way straight home at the return height, from every 80 m of the route: lowest {min(homes):.0f} m over the ground, {wayhit} flights through a mapped building or tower"
)
print(
    f"power lines on the raw map: {len(wires)} spans. Crossed {len(wire):,} times on the route, {under} of them far below, always with {min(wire):.0f} m or more to spare. "
    f"{len(wirehome):,} times on the way home, {underhome} of them far below, always with {min(wirehome):.0f} m or more to spare"
    if wire and wirehome
    else "no power line crossed"
)
