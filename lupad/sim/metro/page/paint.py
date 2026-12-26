"""Paints the ground of Metro Cebu for the 3D page, 8 m a pixel: trees from Meta's canopy map, houses from Google's outlines, hills from Copernicus, coast and rivers from OpenStreetMap, the flood from the satellite.
python3 sim/metro/page/paint.py        after streets.py, houses.py and trees.py. SOURCES=<folder>, see docs/SOURCES.md. Writes ground8.png, z20.npy and the layers for pack.py into build/metro/."""

import glob, gzip, json, os, time
from pathlib import Path
import cv2, geopandas as gpd, numpy as np, rasterio, shapely
from pyproj import Transformer
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[3]
SRC = Path(os.environ.get("SOURCES", ROOT / "sources"))
OUT = ROOT / "build/metro"
t0 = time.time()
say = lambda *a: print(*a, f"({time.time() - t0:.0f} s)", flush=True)
cv2.setNumThreads(1)
X0, Y0, W, H, R = 561800, 1110600, 69000, 64000, 8
w, h = W // R, H // R
T = Transformer.from_crs(4326, 32651, always_xy=True)
AREA = cv2.INTER_AREA
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
px = lambda x, y: np.stack([(np.asarray(x) - X0) / R, (Y0 + H - np.asarray(y)) / R], -1)  # row 0 is the north
corners = lambda ring, s=1: np.round(px(*np.array(ring).T) / s * 16).astype("i4")
u1 = lambda a: np.round(a).astype("u1")
save = lambda name, a: np.save(OUT / f"{name}.npy", a)

# ---- trees ----
cover, tall, known = (np.zeros((h, w), "u1") for _ in range(3))
for f in glob.glob(str(OUT / "trees/*.npy")):
    a, b = map(int, Path(f).stem.split("_"))
    t = np.load(f)
    no = t == 255
    t[no] = 0
    crown = (t >= 3).astype("f4")
    s = cv2.resize(crown, (625, 625), interpolation=AREA)
    g = cv2.resize(t.astype("f4") * crown, (625, 625), interpolation=AREA) / np.maximum(s, 0.02)
    k = cv2.resize((~no).astype("f4"), (625, 625), interpolation=AREA)
    j, i = (a - X0) // R, (Y0 + H - (b + 5000)) // R
    i0, i1, j0, j1 = max(0, i), min(h, i + 625), max(0, j), min(w, j + 625)
    if i1 <= i0 or j1 <= j0:
        continue
    q, p = np.s_[i0 - i : i1 - i, j0 - j : j1 - j], np.s_[i0:i1, j0:j1]
    cover[p], tall[p], known[p] = np.round(s[q] * 255), np.clip(g[q] * 8, 0, 255), k[q] * 255
save("cover", cover), save("tall", tall)
say("trees")

# ---- houses ----
z = np.load(OUT / "houses.npz")
i, j = ((Y0 + H - z["y"]) / R).astype(int), ((z["x"] - X0) / R).astype(int)
ok = (i >= 0) & (i < h) & (j >= 0) & (j < w)
b = np.bincount(i[ok] * w + j[ok], z["area"][ok], w * h).reshape(h, w).astype("f4") / R / R
built = u1(np.clip(blur(b, 1.1) * 1.15, 0, 1) * 255)
save("built", built)
say("houses")

# ---- coast: the lines of the open map cut the frame into areas, and an area with ground above the sea is land ----
osm = json.load(gzip.open(SRC / "raw/metro-osm.json.gz"))
line = lambda c: shapely.linestrings(np.stack(T.transform(*np.array(c).T), 1))
frame = shapely.box(X0 - 2000, Y0 - 2000, X0 + W + 2000, Y0 + H + 2000)
net = shapely.unary_union(
    [shapely.intersection(shapely.union_all([line(c) for c in osm["coast"]]), frame), frame.exterior]
)
tiles = sorted(glob.glob(str(SRC / "dem/Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif")))
dem, tr = merge([rasterio.open(p) for p in tiles])
z20 = np.zeros((H // 20, W // 20), "f4")
reproject(
    dem[0],
    z20,
    src_transform=tr,
    src_crs="EPSG:4326",
    dst_transform=from_origin(X0, Y0 + H, 20, 20),
    dst_crs="EPSG:32651",
    resampling=Resampling.bilinear,
)
land = np.zeros((h, w), "u1")
for p in sorted(shapely.get_parts(shapely.polygonize([net])), key=lambda p: -p.area):
    rings = [r.coords for r in (p.exterior, *p.interiors)]
    m = np.zeros((h // 4, w // 4), "u1")
    cv2.fillPoly(m, [corners(r, 4) for r in rings], 1, cv2.LINE_8, 4)
    up = cv2.resize(z20, (w // 4, h // 4), interpolation=AREA)[m > 0]
    if len(up) and np.mean(up > 0.4) > 0.35:
        cv2.fillPoly(land, [corners(r) for r in rings], 255, cv2.LINE_8, 4)
wet = np.zeros((h, w), "u1")
for c in osm["water"]:
    cv2.fillPoly(wet, [corners(np.stack(T.transform(*np.array(c).T), 1))], 255, cv2.LINE_AA, 4)
for r in osm["rivers"]:
    big, p = r["kind"] == "river", corners(np.stack(T.transform(*np.array(r["pts"]).T), 1))
    cv2.polylines(wet, [p], False, 255 if big else 90, 2 if big else 1, cv2.LINE_AA, 4)
say("coast and rivers")

# ---- hills: the raw height map shows every house as a bump, so built-up ground is smoothed more ----
near = cv2.resize(built, (W // 20, H // 20), interpolation=AREA).astype("f4") / 255
low = nd.percentile_filter(z20, 30, size=7)
k = np.clip(blur(near, 6) * 5, 0, 1)
zs = blur(z20, 1.6) * (1 - k) + blur(low, 5) * k
zs = np.where(cv2.resize(land, (W // 20, H // 20), interpolation=AREA) > 127, np.maximum(zs, 0.6), 0)
save("z20", zs.astype("f4"))
gy, gx = np.gradient(zs, 20)
gy = -gy
az, el = np.radians(232), np.radians(38)
sun = np.array([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)])
shade = (-gx * sun[0] - gy * sun[1] + sun[2]) / np.sqrt(1 + gx * gx + gy * gy) / sun[2]
shade = np.clip(0.36 + 0.64 * shade, 0.28, 1.55)
shade *= 1 + 0.55 * np.clip((zs - blur(zs, 14)) / 60, -0.35, 0.35)
shade = shade.astype("f4")

# ---- the flood ----
s = np.load(OUT / "sat.npz")
r = int(s["res"])
jj, ii = (X0 - int(s["x0"])) / r, (int(s["y1"]) - (Y0 + H)) / r
M = np.float32([[r / R, 0, -jj * r / R + (r / R - 1) / 2], [0, r / R, -ii * r / R + (r / R - 1) / 2]])
flood = cv2.warpAffine(blur(s["sat"].astype("f4"), 0.55), M, (w, h), flags=cv2.INTER_CUBIC)
flood = np.clip((flood - 0.36) / 0.22, 0, 1)
save("flood", u1(flood * (land > 0) * 255))

# ---- the 13 towns in colour, the rest fades ----
town = np.zeros((h // 2, w // 2), "u1")
for p in shapely.get_parts(gpd.read_file(OUT / "towns.gpkg").to_crs(32651).geometry.values):
    cv2.fillPoly(town, [corners(p.exterior.coords, 2)], 255, cv2.LINE_8, 4)
near = cv2.dilate(town, np.ones((61, 61), "u1"))  # reclaimed land belongs to them
town = np.where(land[: h // 2 * 2 : 2, : w // 2 * 2 : 2] > 0, np.maximum(town, near), town).astype("f4")
town = cv2.resize(blur(town, 6), (w, h)) / 255

rng = np.random.default_rng(3)
noise = lambda n, s: (
    cv2.resize(blur(rng.random((h // n + 2, w // n + 2), "f4"), s), (w, h), interpolation=cv2.INTER_CUBIC) - 0.5
)
n1, n2 = noise(4, 1.2) * 4, noise(40, 1.5) * 4
off = cv2.distanceTransform((land == 0).astype("u1"), cv2.DIST_L2, 5) * R
out = np.zeros((h, w, 3), "u1")
C = lambda *c: np.array(c, "f4")
mix = lambda a, b, k: a + (b - a) * k
for a in range(0, h, 400):
    q = np.s_[a : a + 400]
    c, high, bu = cover[q].astype("f4") / 255, tall[q].astype("f4") / 8, built[q].astype("f4") / 255
    kn = known[q].astype("f4") / 255
    n = n1[q] * 0.6 + n2[q] * 0.5
    c = c * kn + (1 - kn) * np.clip(0.62 + n * 0.3, 0, 1)
    high = high * kn + (1 - kn) * 9
    n = n[..., None]
    soil = C(148, 146, 108) + n * C(22, 16, 14)
    leaf = mix(C(88, 108, 62), C(48, 72, 42), np.clip((high - 4) / 13, 0, 1)[..., None]) * (1 + 0.16 * n)
    col = mix(soil, leaf, np.clip(c * 1.12, 0, 1)[..., None])
    col = mix(col, C(168, 161, 151) + n * C(12, 12, 12), np.clip(bu * 1.25, 0, 1)[..., None])
    xx = np.tile(((np.arange(w) + 0.5) * R / 20 - 0.5).astype("f4"), (len(col), 1))
    yy = np.tile(((np.arange(a, a + len(col)) + 0.5) * R / 20 - 0.5).astype("f4")[:, None], (1, w))
    col *= cv2.remap(shade, xx, yy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[..., None]
    col += (C(78, 92, 88) - col) * (wet[q].astype("f4")[..., None] / 255) * 0.85
    col += (C(139, 114, 84) - col) * flood[q][..., None] * 0.88
    grey, tn = col.mean(-1, keepdims=True), town[q][..., None]
    col = (grey + (col - grey) * (0.35 + 0.65 * tn)) * (0.62 + 0.38 * tn) + (1 - tn) * C(26, 28, 30)
    sea = mix(C(40, 66, 78), C(104, 134, 122), np.exp(-off[q][..., None] / 260) * 0.75) + n * 3
    la = (land[q].astype("f4") / 255)[..., None]
    out[q] = np.clip(col * la + sea * (1 - la), 0, 255)
cv2.imwrite(str(OUT / "ground8.png"), out[..., ::-1])
say("painted")
