"""The trees of Metro Cebu from Meta's and WRI's canopy map (CHMv2), and how much of every street has no crown above it.
python3 sim/metro/trees.py        after streets.py. SOURCES=<folder>, see docs/SOURCES.md. Writes trees/*.npy (height in whole metres, pixels of 1 m, 255 where nothing is known) and open_share.npy into build/metro/.

Held against 36 places by eye: all 8 crowns that are plain to see are on the map. Of the 18 crowns that the map names, 8 were plain, 5 partly there, 5 looked open."""

import glob, os, time
from pathlib import Path
import geopandas as gpd, numpy as np, rasterio, shapely
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get("SOURCES", ROOT / "sources"))
OUT = ROOT / "build/metro"
t0 = time.time()
S, X0, Y1, SIZE = 5000, 560000, 1180000, 72000
towns = gpd.read_file(OUT / "towns.gpkg").to_crs(32651).union_all().buffer(300)
shapely.prepare(towns)
(OUT / "trees").mkdir(exist_ok=True)
maps = [
    WarpedVRT(
        rasterio.open(SRC / f"meta/{f}.tif"),
        crs="EPSG:32651",
        resampling=Resampling.nearest,
        transform=from_origin(X0, Y1, 1, 1),
        width=SIZE,
        height=SIZE,
        nodata=255,
    )
    for f in ("1323300020", "1323300002", "1323211131", "1323211133")
]
for y in range(1108000, 1178000, S):
    for x in range(X0, X0 + SIZE - S + 1, S):
        if not towns.intersects(shapely.box(x, y, x + S, y + S)):
            continue
        a = np.full((S, S), 255, "u1")
        for m in maps:
            w = from_bounds(x, y, x + S, y + S, m.transform)
            q = m.read(1, window=w)
            if q.shape == (S, S):
                a = np.where((a == 255) & (q != 255), q, a)
        np.save(OUT / f"trees/{x}_{y}.npy", a)
print(f"trees on a grid of 1 m, {time.time() - t0:.0f} s", flush=True)

# ---- every street piece: 36 points on its surface, how many have no crown of 3 m or more above them? ----
z = np.load(OUT / "pieces.npz", allow_pickle=True)
A, B, kinds = z["A"], z["B"], [str(k) for k in z["kinds"]]
WIDE = dict(trunk=14, primary=12, motorway=16, secondary=9, tertiary=7, service=4)
wide = np.array([WIDE.get(k, 5.5) for k in kinds])[z["kind"]]
d = B - A
n = np.maximum(np.hypot(*d.T), 0.1)
side = np.c_[-d[:, 1], d[:, 0]] / n[:, None]
points = [
    A + d * f + side * (wide * c)[:, None] for f in (np.arange(12) + 0.5) / 12 for c in np.array([-0.33, 0, 0.33])
]
known, under = np.zeros(len(A)), np.zeros(len(A))
for f in glob.glob(str(OUT / "trees/*.npy")):
    a, b = map(int, Path(f).stem.split("_"))
    t = np.load(f)
    for p in points:
        k = np.flatnonzero((p[:, 0] >= a) & (p[:, 0] < a + S) & (p[:, 1] >= b) & (p[:, 1] < b + S))
        v = t[S - 1 - (p[k, 1] - b).astype(int), (p[k, 0] - a).astype(int)]
        known[k] += v < 255
        under[k] += (v < 255) & (v >= 3)
share = np.where(known > 5, 1 - under / np.maximum(known, 1), np.nan)
np.save(OUT / "open_share.npy", np.nan_to_num(share, nan=1).astype("f4"))
job = (z["town"] >= 0) & (np.array(kinds)[z["kind"]] != "service") & np.isfinite(share)
for name, k in (("all streets", job), ("under water", job & z["sat"] & ~z["bridge"])):
    s = share[k]
    print(
        f"{name}: {k.sum()} pieces, {100 * np.average(s, weights=n[k]):.0f}% of the surface open to the sky, less than a quarter open {100 * (s < 0.25).mean():.0f}% of the pieces"
    )
