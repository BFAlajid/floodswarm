"""The streets of Metro Cebu, all 13 cities and towns, in pieces of 50 m: their flood level (Project NOAH), town, barangay, and what the satellite saw under water on 4 November 2025.
python3 sim/metro/streets.py        SOURCES=<folder>, see docs/SOURCES.md. Writes pieces.npz, noah.pkl and towns.gpkg into build/metro/. Metres in UTM zone 51N."""

import glob, gzip, json, os, pickle, time, warnings
from pathlib import Path
import geopandas as gpd, numpy as np, pyogrio, rasterio, shapely
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy import ndimage as nd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get("SOURCES", ROOT / "sources"))
OUT = ROOT / "build/metro"
OUT.mkdir(parents=True, exist_ok=True)
NAMES = [
    "City of Carcar",
    "Cebu City (Capital)",
    "Compostela",
    "Consolacion",
    "Cordova",
    "Danao City",
    "Lapu-Lapu City (Opon)",
    "Liloan",
    "Mandaue City",
    "Minglanilla",
    "City of Naga",
    "San Fernando",
    "City of Talisay",
]
PIECE, SAMPLES, LEAST = 50.0, 10, 2  # a piece is wet when 2 of its 10 points lie in the flood area
t0 = time.time()
say = lambda *a: print(*a, f"({time.time() - t0:.0f} s)", flush=True)
T = Transformer.from_crs(4326, 32651, always_xy=True)


def admin(level):  # OCHA's borders, only Cebu province: some names occur elsewhere too
    g = gpd.read_file(SRC / f"raw/admin/phl_admin{level}.shp", bbox=(123.5, 10.0, 124.25, 10.68))
    return g[(g.adm2_name.astype(str).str.strip() == "Cebu") & g.adm3_name.isin(NAMES)].reset_index(drop=True)


admin(3).set_index("adm3_name").loc[NAMES].reset_index()[["adm3_name", "geometry"]].to_file(OUT / "towns.gpkg")

# ---- pieces ----
osm = json.load(gzip.open(SRC / "raw/metro-osm.json.gz"))
kinds = sorted({s["kind"] for s in osm["streets"]})
A, B, way, kind, bridge = [], [], [], [], []
for s in osm["streets"]:
    x, y = T.transform(*np.array(s["pts"]).T)
    at = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    if at[-1] < 5:
        continue
    n = max(1, int(round(at[-1] / PIECE)))
    c = np.linspace(0, at[-1], n + 1)
    c = np.c_[np.interp(c, at, x), np.interp(c, at, y)]
    A.append(c[:-1])
    B.append(c[1:])
    way += [s["id"]] * n
    kind += [kinds.index(s["kind"])] * n
    bridge += [bool(s["bridge"]) and s["bridge"] != "no"] * n
A, B = np.concatenate(A), np.concatenate(B)
M = (A + B) / 2
way, kind, bridge = np.array(way), np.array(kind, "u1"), np.array(bridge)
say(len(A), "pieces")

# ---- flood level ----
f = (np.arange(SAMPLES) + 0.5) / SAMPLES
points = shapely.points((A[:, None] * (1 - f)[:, None] + B[:, None] * f[:, None]).reshape(-1, 2))
tree = shapely.STRtree(points)
box = shapely.box(*(M.min(0) - 100), *(M.max(0) + 100))
level, parts = {}, {}
for year in (5, 25, 100):
    d = pyogrio.read_dataframe(SRC / f"raw/noah{year}/Cebu/PH072200000_FH_{year}yr.shp").to_crs(32651)
    level[year] = np.zeros(len(A), "u1")
    for v in (1, 2, 3):
        q = shapely.get_parts(np.asarray(d[d.Var == v].geometry.values))
        q = q[shapely.intersects(q, box)]
        bad = ~shapely.is_valid(q)
        q[bad] = shapely.make_valid(q[bad])
        hit = np.zeros(len(points), bool)
        hit[np.unique(tree.query(q, predicate="intersects")[1])] = True
        level[year][hit.reshape(-1, SAMPLES).sum(1) >= LEAST] = v
        parts[year, v] = q
    say(year, "year map", np.bincount(level[year], minlength=4))
pickle.dump(parts, open(OUT / "noah.pkl", "wb"))

# ---- town ----
bg = admin(4).to_crs(32651)
own = np.full(len(M), -1)
g, p = shapely.STRtree(shapely.points(M)).query(bg.geometry.values, predicate="contains")
own[p] = g
miss = np.flatnonzero(own < 0)  # reclaimed land and piers beyond the municipal line
i, d = shapely.STRtree(bg.geometry.values).query_nearest(
    shapely.points(M[miss]), return_distance=True, all_matches=False
)
own[miss[i[0][d <= 200]]] = i[1][d <= 200]
town = np.where(own >= 0, np.r_[[NAMES.index(n) for n in bg.adm3_name], -1][own], -1).astype("i1")

# ---- what the satellite saw ----
X0, Y0, X1, Y1, RES = 560000, 1108000, 634000, 1178000, 30
W, H = (X1 - X0) // RES, (Y1 - Y0) // RES
src = rasterio.open(glob.glob(str(SRC / "raw/eos/*.tif"))[0])
sat = np.zeros((H, W), "u1")
reproject(
    rasterio.band(src, 4),
    sat,
    src_transform=src.transform,
    src_crs=src.crs,
    dst_transform=from_origin(X0, Y1, RES, RES),
    dst_crs="EPSG:32651",
    resampling=Resampling.nearest,
)
lab, _ = nd.label(sat > 0, np.ones((3, 3)))
size = np.bincount(lab.ravel())
sat = ((size >= 4) & (np.arange(len(size)) > 0))[lab]  # specks of fewer than 4 pixels are noise
wet = nd.map_coordinates(sat.astype("f4"), [(Y1 - M[:, 1]) / RES - 0.5, (M[:, 0] - X0) / RES - 0.5], order=0) > 0.5
np.savez_compressed(OUT / "sat.npz", sat=sat, x0=X0, y1=Y1, res=RES)
np.savez_compressed(
    OUT / "pieces.npz",
    A=A,
    B=B,
    way=way,
    kind=kind,
    kinds=np.array(kinds),
    bridge=bridge,
    l5=level[5],
    l25=level[25],
    l100=level[100],
    town=town,
    names=np.array(NAMES),
    sat=wet,
)
real = np.array(kinds)[kind] != "service"
long = np.hypot(*(B - A).T)
for k, name in enumerate(NAMES):
    q = (town == k) & real
    w = q & wet & ~bridge
    print(f"{name:24s} {q.sum():6d} pieces without driveways, {w.sum():5d} under water, {long[w].sum() / 1000:5.1f} km")
