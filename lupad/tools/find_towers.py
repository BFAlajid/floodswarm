"""Every building of 40 m or more in Google's height map of 2023, as circles, for the maps of the app: data/towers.csv.
python3 tools/find_towers.py        after sim/metro/streets.py and sim/metro/houses.py

The open map knows the height of few buildings. A building that fits into a circle of 35 m gets one circle, a bigger one a circle for every 40 m of it. The towns get 2,500 m around them, because towers stand on reclaimed land too."""

from pathlib import Path
import geopandas as gpd, numpy as np, shapely
from pyproj import Transformer
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "build/metro"
LEAST = 40
R = np.load(IN / "height2m.npy", mmap_mode="r")
X0, Y1 = 556880 - 3.5, 1177848 - 7.0  # the heights lie 3.5 m east and 7 m north of the outlines
back = Transformer.from_crs(32651, 4326, always_xy=True)
towns = gpd.read_file(IN / "towns.gpkg").to_crs(32651).union_all().buffer(2500)
shapely.prepare(towns)
middle = lambda x, y: ((x.min() + x.max()) / 2, (y.min() + y.max()) / 2)
out, buildings = [], 0
for i0 in range(0, R.shape[0], 4000):  # a building on the edge of a strip becomes two circles, which does no harm
    a = np.array(R[i0 : i0 + 4000])
    a[a == 255] = 0
    lab, n = nd.label(a >= LEAST * 2, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    i, j = np.nonzero(((size >= 25) & (np.arange(n + 1) > 0))[lab])  # 100 m2 or more
    if not len(i):
        continue
    l, h = lab[i, j], a[i, j] / 2.0
    x, y = X0 + (j + 0.5) * 2, Y1 - (i + i0 + 0.5) * 2
    o = np.argsort(l, kind="stable")
    x, y, h, l = x[o], y[o], h[o], l[o]
    edge = np.r_[np.flatnonzero(np.r_[True, np.diff(l) > 0]), len(l)]
    buildings += len(edge) - 1
    for p, q in zip(edge, edge[1:]):
        s = np.arange(p, q)
        c = middle(x[s], y[s])
        r = np.hypot(x[s] - c[0], y[s] - c[1]).max() + 1.5
        if r <= 35:
            out.append((*c, r, h[s].max()))
            continue
        cell = np.floor((x[s] - x[s].min()) / 40).astype(int) * 1000 + np.floor((y[s] - y[s].min()) / 40).astype(int)
        for v in np.unique(cell):
            t = s[cell == v]
            if len(t) >= 10:
                c = middle(x[t], y[t])
                out.append((*c, np.hypot(x[t] - c[0], y[t] - c[1]).max() + 1.5, h[t].max()))
out = np.array(out)
out = out[shapely.contains_xy(towns, out[:, 0], out[:, 1])]
lon, lat = back.transform(out[:, 0], out[:, 1])
with open(ROOT / "data/towers.csv", "w") as f:
    f.write(
        "# Buildings of 40 m or more in Metro Cebu, 2023, as circles. Inferred from satellite photos: Google Open Buildings 2.5D Temporal Dataset, CC BY 4.0, https://sites.research.google/gr/open-buildings/temporal\n"
        "# Changed: cut out, moved 3.5 m west and 7 m south onto the house outlines, turned into circles by tools/find_towers.py. Google caps heights at 100 m.\n"
        "lat,lon,radius_m,height_m\n"
    )
    for k in np.argsort(-out[:, 3]):
        f.write(f"{lat[k]:.6f},{lon[k]:.6f},{out[k, 2]:.0f},{out[k, 3]:.0f}\n")
print(buildings, "buildings,", len(out), "circles inside the towns")
