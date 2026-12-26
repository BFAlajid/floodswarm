"""Every house of Metro Cebu that Google's AI found on satellite photos, with its height.
python3 sim/metro/houses.py        after streets.py. SOURCES=<folder>, see docs/SOURCES.md. Writes height2m.npy and houses.npz into build/metro/. Needs 6 GB of memory and numba.

Outlines: Google Open Buildings v3, one file for each S2 cell, no header: latitude, longitude, area, confidence, outline, plus code.
Heights: Google Open Buildings 2.5D Temporal, band building_height, 2023-06-30, the 2 m overview of the 22 tiles over Metro Cebu. google/heights-2023.bin holds the blocks of those TIFF files as they are:
u32 length of the head, a JSON head with one entry per tile (x and y of the corner in UTM 51N, size, offsets and counts of its blocks of 512 x 512), then the blocks.
Held against 1,644 houses whose height OpenStreetMap knows, a height is 5 m off on average. Google caps it at 100 m."""

import gzip, json, os, struct, time, zlib
from pathlib import Path
import geopandas as gpd, numba as nb, numpy as np, shapely
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get("SOURCES", ROOT / "sources"))
OUT = ROOT / "build/metro"
t0 = time.time()
say = lambda *a: print(*a, f"({time.time() - t0:.0f} s)", flush=True)

# ---- heights: one picture of 2 m pixels, in half metres, 255 where nothing is known ----
b = open(SRC / "google/heights-2023.bin", "rb").read()
n = struct.unpack("<I", b[:4])[0]
head, body = json.loads(b[4 : 4 + n]), memoryview(b)[4 + n :]
X0, Y1, RES, SIDE = 556880, 1177848, 2, 512
W, H = (631000 - X0) // RES, (Y1 - 1106000) // RES
R = np.full((H, W), 255, "u1")
for t in head["tiles"]:
    k, across = t["size"], -(-t["size"] // SIDE)
    m = np.full((across * SIDE, across * SIDE), -99, "f4")
    for i, (o, c) in enumerate(zip(t["offsets"], t["counts"])):
        if (
            o >= 0 and c
        ):  # TIFF's predictor for floats: the bytes of a row in four planes, each byte as the difference to the one before
            a = np.frombuffer(zlib.decompress(body[o : o + c]), "u1").reshape(SIDE, SIDE * 4)
            a = np.cumsum(a, axis=1, dtype="u1").reshape(SIDE, 4, SIDE).transpose(0, 2, 1)
            r, q = divmod(i, across)
            m[r * SIDE :, q * SIDE :][:SIDE, :SIDE] = a.copy().reshape(SIDE, SIDE * 4).view(">f4")
    i0, j0 = (Y1 - t["y"]) // RES, (t["x"] - X0) // RES
    a0, a1, b0, b1 = max(0, i0), min(H, i0 + k), max(0, j0), min(W, j0 + k)
    if a1 <= a0 or b1 <= b0:
        continue
    v = m[a0 - i0 : a1 - i0, b0 - j0 : b1 - j0]
    q = np.where(v < 0, 255, np.clip(np.round(v * 2), 0, 254)).astype("u1")
    s = R[a0:a1, b0:b1]
    s[:] = np.where(q == 255, s, np.where(s == 255, q, np.maximum(s, q)))
np.save(OUT / "height2m.npy", R)
say("heights", R.shape)

# ---- outlines ----
WEST, SOUTH, EAST, NORTH = 123.56, 10.05, 124.19, 10.62
lat, lon, area, conf, geo = [], [], [], [], []
for f in ("33a9", "33ab"):
    with gzip.open(SRC / f"google/{f}_buildings.csv.gz", "rt") as h:
        for l in h:
            y, x, rest = l.split(",", 2)
            if WEST <= float(x) <= EAST and SOUTH <= float(y) <= NORTH:
                p, q = rest.index('"'), rest.rindex('"')
                a, c = rest[:p].rstrip(",").split(",")
                lat.append(float(y)), lon.append(float(x)), area.append(float(a)), conf.append(float(c))
                geo.append(rest[p + 1 : q])
    say(f, len(lat), "outlines")
T = Transformer.from_crs(4326, 32651, always_xy=True)
x, y = T.transform(np.array(lon), np.array(lat))
g = shapely.transform(shapely.from_wkt(np.array(geo, object)), lambda c: np.c_[T.transform(c[:, 0], c[:, 1])])
towns = gpd.read_file(OUT / "towns.gpkg").to_crs(32651)
of = np.full(len(x), -1, "i1")
for i, p in enumerate(towns.geometry):
    shapely.prepare(p)
    of[shapely.contains(p, shapely.points(x, y))] = i
k = of >= 0
g, x, y, of, area, conf = g[k], x[k], y[k], of[k], np.array(area, "f4")[k], np.array(conf, "f4")[k]
c, idx = shapely.get_coordinates(g, return_index=True)
first = np.searchsorted(idx, np.arange(len(g) + 1))
say(len(g), "houses in Metro Cebu")


@nb.njit
def middle(R, X0, Y1, c, first, out):
    """The height that three quarters of the pixels inside an outline stay below. -1: none known."""
    H, W = R.shape
    for k in range(len(first) - 1):
        p = c[first[k] : first[k + 1]]
        x0, x1, y0, y1 = p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()
        h, m = np.zeros(256, np.int64), 0
        for i in range(max(0, int((Y1 - y1) / 2)), min(H - 1, int((Y1 - y0) / 2)) + 1):
            for j in range(max(0, int((x0 - X0) / 2)), min(W - 1, int((x1 - X0) / 2)) + 1):
                x, y, inside, q = X0 + j * 2 + 1.0, Y1 - i * 2 - 1.0, False, len(p) - 1
                for a in range(len(p)):
                    if (p[a, 1] > y) != (p[q, 1] > y):
                        if x < (p[q, 0] - p[a, 0]) * (y - p[a, 1]) / (p[q, 1] - p[a, 1]) + p[a, 0]:
                            inside = not inside
                    q = a
                if inside and R[i, j] != 255:
                    h[R[i, j]] += 1
                    m += 1
        if m == 0:  # smaller than a pixel: the pixel of its middle
            i, j = int((Y1 - (y0 + y1) / 2) / 2), int(((x0 + x1) / 2 - X0) / 2)
            if 0 <= i < H and 0 <= j < W and R[i, j] != 255:
                h[R[i, j]] += 1
                m = 1
        out[k] = -1
        s = 0
        for v in range(256):
            s += h[v]
            if m and s >= 0.75 * m:
                out[k] = v / 2.0
                break


out = np.zeros(len(g), "f4")
middle(R, X0 - 3.5, Y1 - 7.0, c, first, out)  # the heights lie 3.5 m east and 7 m north of the outlines
np.savez_compressed(OUT / "houses.npz", x=x, y=y, area=area, conf=conf, town=of, c=c, first=first, h=out)
say("height of the middle house", np.median(out[out >= 0]), "m, none known for", (out < 0).sum())
