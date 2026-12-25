"""The faded map beyond the edges of the planning areas: coast, roads, rivers and town names. One file for all areas.

usage: python3 tools/make_around.py <around.json.gz from extract_around.py> <folder with the OCHA adm2 shapefile>
Writes data/areas/around.bin = gzip(JSON), positions in steps of 4 m, each line as a start and its changes. Small streets come in 4 km tiles.
"""

import gzip, json, struct, sys
from collections import defaultdict
from pathlib import Path
import geopandas as gpd, numpy as np, shapely
from pyproj import Transformer
from shapely import ops

ROOT = Path(__file__).resolve().parent.parent
T = Transformer.from_crs(4326, 32651, always_xy=True)
U, TILE = 4, 4000
X0, Y0, X1, Y1 = 547000, 1106000, 646000, 1198000
box = shapely.box(X0, Y0, X1, Y1)
near = shapely.box(571000, 1115500, 623000, 1169000)  # the three areas and 10 km around them
o = json.load(gzip.open(sys.argv[1]))
adm = gpd.read_file(Path(sys.argv[2]) / "phl_admin2.shp", bbox=(123.3, 9.9, 124.45, 10.95)).to_crs(32651)


def pack(c):
    q = np.round((np.asarray(c)[:, :2] - (X0, Y0)) / U).astype(int)
    q = q[np.r_[True, (np.diff(q, axis=0) != 0).any(1)]]
    return [int(v) for v in np.r_[q[:1], np.diff(q, axis=0)].ravel()] if len(q) > 1 else None


def lines(kind, tol, least, inside=box):
    g = [shapely.LineString(np.c_[T.transform(*np.array(p).T)]) for k, _, p in o["ways"] if k == kind]
    m = ops.linemerge(shapely.unary_union(g, grid_size=0.5)) if g else None
    return [
        l
        for l in (
            shapely.simplify(l, tol)
            for l in shapely.get_parts(shapely.intersection(m, inside))
            if l.geom_type == "LineString" and l.length >= least
        )
    ]


def packed(l):
    return [q for q in (pack(x.coords) for x in l) if q]


def pack_land(f):
    """The coast of a planning area. It has the reclaimed land with streets that the municipal borders leave out, so both maps meet at the edge."""
    b = gzip.decompress(f.read_bytes())
    h = json.loads(b[4 : 4 + struct.unpack("<I", b[:4])[0]])
    return [shapely.make_valid(shapely.Polygon(np.array(r) + h["box"][:2])) for r in h["land"]]


packs = [g for f in sorted((ROOT / "data/areas").glob("*.bin")) if f.name != "around.bin" for g in pack_land(f)]
# the same for the places right outside the areas: where small streets run, there is land. Main roads are left out, because their bridges cross the sea
streets = shapely.union_all(shapely.segmentize(np.array(lines(3, 1, 45, near)), 60))
streets = shapely.union_all(shapely.buffer(shapely.points(shapely.get_coordinates(streets)), 170, quad_segs=4))
adm = shapely.union_all([*shapely.make_valid(adm.geometry.values), *packs])
land = shapely.union(adm, shapely.buffer(shapely.buffer(shapely.union(adm, streets), 60), -140))
land = shapely.simplify(shapely.intersection(land, box), 15)
tiles = defaultdict(list)
for l in lines(3, 9, 45, near):
    c = l.centroid
    q = pack(l.coords)
    if q:
        tiles[int((c.x - X0) // TILE), int((c.y - Y0) // TILE)].append(q)
out = dict(
    u=U,
    x=X0,
    y=Y0,
    w=X1 - X0,
    h=Y1 - Y0,
    land=[
        pack(r.coords)
        for p in shapely.get_parts(land)
        if p.geom_type == "Polygon" and p.area > 15000
        for r in (p.exterior, *[i for i in p.interiors if shapely.Polygon(i).area > 60000])
    ],
    main=packed(lines(0, 8, 100)),
    mid=packed(lines(1, 8, 100)),
    small=packed(lines(2, 10, 100)),
    rivers=packed(lines(9, 25, 1200)),
    tiles=[tiles[k] for k in sorted(tiles)],
    towns=[
        [
            n.replace("City of ", "").replace(" City", "") if n not in ("Cebu City",) else n,
            *[round(v) for v in np.array(T.transform(x, y)) - (X0, Y0)],
        ]
        for n, x, y in o["towns"]
    ],
)
raw = json.dumps(out, separators=(",", ":"), ensure_ascii=False).encode()
f = ROOT / "data/areas/around.bin"
f.write_bytes(gzip.compress(raw, 9, mtime=0))
count = lambda v: (len(v), sum(len(x) for x in v) // 2)
print(
    {k: count(out[k]) for k in ("land", "main", "mid", "small", "rivers")},
    "small streets:",
    len(tiles),
    "tiles",
    count([l for t in out["tiles"] for l in t]),
    "lines and points;",
    len(out["towns"]),
    f"towns; {f.stat().st_size // 1024} KB",
)
