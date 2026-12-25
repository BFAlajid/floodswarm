"""Ground, rivers and catchments for the flood model, 30 m squares, UTM 51N."""

import glob, pickle, numpy as np, rasterio, shapely
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
from scipy import ndimage as nd
from pyproj import Transformer

T = Transformer.from_crs(4326, 32651, always_xy=True)
X0, Y0, X1, Y1, RES = 560010, 1112010, 625020, 1180020, 30
W, H = (X1 - X0) // RES, (Y1 - Y0) // RES
TR = from_origin(X0, Y1, RES, RES)
print(W, H)
tiles = sorted(glob.glob("data/Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif"))
m, tr = merge([rasterio.open(t) for t in tiles])
dem = np.zeros((H, W), "f4")
reproject(
    m[0],
    dem,
    src_transform=tr,
    src_crs="EPSG:4326",
    dst_transform=TR,
    dst_crs="EPSG:32651",
    resampling=Resampling.bilinear,
)
sea = nd.label(dem <= 0.05)[0]
big = np.bincount(sea.ravel())
sea = (big[sea] > 3000) & (dem <= 0.05)
# lower envelope: roofs and trees off, valleys kept
low = nd.percentile_filter(dem, 25, size=3)
low = np.minimum(low, dem)
g = low.copy()
osm = pickle.load(open("data/osm.pkl", "rb"))
chan = np.zeros((H, W), "u1")
n = 0


def cell(p):
    return ((Y1 - p[:, 1]) // RES).astype(int), ((p[:, 0] - X0) // RES).astype(int)


order = {"river": 0, "canal": 1, "stream": 2, "tidal_channel": 1, "drain": 3, "ditch": 3, "flowline": 2, "dam": 9}
cut = {"river": 2.5, "canal": 2.0, "tidal_channel": 2.0, "stream": 1.5, "drain": 1.2, "ditch": 1.0, "flowline": 1.5}
for r in sorted(osm["rivers"], key=lambda r: order.get(r["kind"], 9)):
    if r["kind"] not in cut:
        continue
    l = shapely.LineString(np.c_[T.transform(*np.array(r["pts"]).T)])
    q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(0, l.length + 10, 10)))
    i, j = cell(q)
    ok = (i > 1) & (j > 1) & (i < H - 2) & (j < W - 2)
    i, j = i[ok], j[ok]
    if len(i) < 2:
        continue
    z = (
        nd.minimum_filter(low, 3)[i, j]
        if False
        else np.array([low[a - 1 : a + 2, b - 1 : b + 2].min() for a, b in zip(i, j)])
    )
    if z[0] < z[-1] - 1:
        i, j, z = i[::-1], j[::-1], z[::-1]  # drawn upstream
    z = np.minimum.accumulate(z) - cut[r["kind"]]
    np.minimum.at(g, (i, j), z)
    np.maximum.at(chan, (i, j), 3 if r["kind"] == "river" else 2 if cut[r["kind"]] >= 1.5 else 1)
    n += 1
print("rivers burnt", n, "cells", (chan > 0).sum(), "sea share", sea.mean().round(3))
g[sea] = -3
np.savez_compressed(
    "terrain.npz", dem=dem, low=low, g=g.astype("f4"), chan=chan, sea=sea, box=np.array([X0, Y0, X1, Y1, RES])
)
g.astype("f4").tofile("g.raw")
chan.tofile("chan.raw")
sea.astype("u1").tofile("sea.raw")
open("size.txt", "w").write(f"{W} {H}")
