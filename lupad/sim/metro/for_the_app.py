"""From Metro Cebu to the maps of the app: the files that tools/make_area.py reads, for the maps Mactan, Danao and Carcar, and the flood of Tino for their five towns.
python3 sim/metro/for_the_app.py        after streets.py and map.py. SOURCES=<folder>, see docs/SOURCES.md. Writes build/metro/sources/. Then:

export SOURCES=build/metro/sources
python3 tools/make_area.py mactan 602400 1131500 "Mactan" "Lapu-Lapu, Cordova"
python3 tools/make_area.py danao 601200 1157300 "Danao" "Danao"
python3 tools/make_area.py carcar 567500 1113000 "Carcar" "Carcar, San Fernando"
python3 tools/add_towers.py mactan danao carcar ; python3 tools/fill_stops.py mactan danao carcar ; python3 tools/make_ground.py
python3 sim/metro/for_the_app.py floods"""

import gzip, json, os, pickle, struct, sys
from pathlib import Path
import geopandas as gpd, numpy as np, shapely
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get("SOURCES", ROOT / "sources"))
IN = ROOT / "build/metro"
OUT = IN / "sources"
NAMES = [str(n) for n in np.load(IN / "pieces.npz")["names"]]


def admin(level):
    g = gpd.read_file(SRC / f"raw/admin/phl_admin{level}.shp", bbox=(123.5, 10.0, 124.25, 10.68))
    return g, (g.adm2_name.astype(str).str.strip() == "Cebu") & g.adm3_name.isin(NAMES)


def sources():
    for d in ("raw", "work"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    z = np.load(IN / "pieces.npz")
    M = (z["A"] + z["B"]) / 2
    keep = np.ones(len(M), bool)
    keep[np.load(IN / "area.npz")["lost"]] = False  # an island without a bridge
    g, mine = admin(3)
    tree = shapely.STRtree(shapely.points(M))
    for p in g[~mine].to_crs(32651).geometry:  # streets of a town beyond the 13
        keep[tree.query(p, predicate="contains")] = False
    one = {k: z[k] if k in ("kinds", "names") else z[k][keep] for k in z.files}
    np.savez_compressed(OUT / "work/pieces.npz", **one)
    g, mine = admin(4)
    g[mine].reset_index(drop=True).to_crs(32651).to_pickle(OUT / "work/bgy.pkl")
    noah = pickle.load(open(IN / "noah.pkl", "rb"))
    for year in (5, 100):
        pickle.dump({v: noah[year, v] for v in (1, 2, 3)}, open(OUT / f"work/noah_{year}yr_parts.pkl", "wb"))
    osm = json.load(gzip.open(SRC / "raw/metro-osm.json.gz"))
    streets = [dict(id=s["id"], name=s["name"], pts=s["pts"]) for s in osm["streets"]]
    pickle.dump(dict(streets=streets, rivers=osm["rivers"]), open(OUT / "work/osm.pkl", "wb"))
    (OUT / "raw/places.json").write_text(json.dumps(osm["places"]))
    if not (OUT / "dem").exists():
        (OUT / "dem").symlink_to((SRC / "dem").resolve())
    print(keep.sum(), "of", len(keep), "pieces of street")


def floods():
    """Which streets of the finished maps the satellite saw under water. The weather is that of the nearest town that has it."""
    sys.path.insert(0, str(ROOT / "tools"))
    from core import RC, RK, load

    z = np.load(OUT / "work/pieces.npz")
    E, wet = np.c_[z["A"], z["B"]], z["sat"] & ~z["bridge"]
    F = ROOT / "sim/century/floods"
    for t, area, town, like in (
        ("lapulapu", "mactan", "Lapu-Lapu City", "talisay"),
        ("cordova", "mactan", "Cordova", "talisay"),
        ("danao", "danao", "Danao City", "compostela"),
        ("sanfernando", "carcar", "San Fernando", "talisay"),
        ("carcar", "carcar", "Carcar City", "talisay"),
    ):
        h = load(area)
        n = h["pieces"]
        o = np.array(h["box"][:2] * 2)
        d, i = cKDTree(np.clip(E - o, 0, 16383.75)).query(RC[:n].astype(float))
        assert d.max() < 1, d.max()
        b = gzip.decompress((F / f"{like}_tino.bin.gz").read_bytes())
        hours = struct.unpack("<iii", b[:12])[2]
        w = wet[i].astype("u1")
        b = struct.pack("<iii", 1, -n, hours) + b[12 : 28 + 16 * hours] + w.tobytes()
        (F / f"{t}_tino.bin.gz").write_bytes(gzip.compress(b, 9, mtime=0))
        mine = np.array([x[1] == town for x in h["barangays"]])[h["bg"]] & (RK[:n] < 4)
        print(town, mine.sum(), "pieces without driveways,", (mine & (w > 0)).sum(), "under water")


if __name__ == "__main__":
    floods() if "floods" in sys.argv else sources()
