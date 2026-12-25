"""Land outline, rivers and place names for the page. Writes data/page_map.json (metres inside the box)."""

import json, pickle
import numpy as np, pandas as pd, shapely
from shapely import ops
from pyproj import Transformer

X0, Y0, W, H = 593000, 1136000, 12000, 14000
T = Transformer.from_crs(4326, 32651, always_xy=True)
box = shapely.box(X0, Y0, X0 + W, Y0 + H)
b = pd.read_pickle("work/bgy.pkl").to_crs(32651)
near = b[b.intersects(box)]
isle = near.adm3_name.isin(["Lapu-Lapu City (Opon)", "Cordova"])


def rings(g, tol):
    g = shapely.simplify(shapely.intersection(g, box), tol)
    out = []
    for p in shapely.get_parts(g):
        if p.geom_type == "Polygon" and p.area > 20000:
            out.append([[round(x - X0), round(y - Y0)] for x, y in p.exterior.coords])
    return out


z = np.load("work/pieces.npz")
M = (z["A"] + z["B"]) / 2
k = ~z["bridge"] & (M[:, 0] > X0 - 200) & (M[:, 0] < X0 + W + 200) & (M[:, 1] > Y0 - 200) & (M[:, 1] < Y0 + H + 200)
main = near[~isle].geometry.union_all()
ok = ~shapely.contains(near[isle].geometry.union_all().buffer(150), shapely.points(M[k]))
# the official outline leaves out reclaimed land, so land also includes ground around mapped streets
main = (
    main.union(shapely.union_all(shapely.points(M[k][ok]).tolist() and shapely.buffer(shapely.points(M[k][ok]), 170)))
    .buffer(60)
    .buffer(-140)
)
land = [r for r in rings(main.union(near[~isle].geometry.union_all()), 8)]
land = [r for r in land if shapely.Polygon(r).area > 4e6]
other = rings(near[isle].geometry.union_all().buffer(2).buffer(-2), 8)
o = pickle.load(open("work/osm.pkl", "rb"))
by = {}
for r in o["rivers"]:
    if r["kind"] in ("river", "stream", "canal"):
        p = np.array(r["pts"])
        x, y = T.transform(p[:, 0], p[:, 1])
        g = shapely.LineString(np.c_[x, y])
        if g.intersects(box):
            by.setdefault((r["name"], r["kind"]), []).append(g)
print(
    "named water:",
    sorted(
        {n: round(sum(g.intersection(box).length for g in v)) for (n, k), v in by.items() if n}.items(),
        key=lambda q: -q[1],
    )[:20],
)
rivers = []
for (n, k), v in by.items():
    if not n and k != "river":
        continue
    m = shapely.intersection(ops.linemerge(shapely.unary_union(v)) if len(v) > 1 else v[0], box)
    for l in shapely.get_parts(m):
        if l.geom_type == "LineString" and l.length > 300:
            rivers.append(
                dict(n=n or "", p=[[round(x - X0), round(y - Y0)] for x, y in shapely.simplify(l, 10).coords])
            )
lab = []
for n in (
    "Bacayan",
    "Talamban",
    "Lahug (Pob.)",
    "Guadalupe",
    "Banilad",
    "Mabolo",
    "Basak Pardo",
    "Tisa",
    "Pulangbato",
    "Busay (Pob.)",
    "Bulacao",
    "Pit-os",
):
    q = near[near.adm4_name == n]
    if len(q):
        c = shapely.point_on_surface(q.geometry.values[0])
        lab.append([n.replace(" (Pob.)", ""), round(c.x - X0), round(c.y - Y0)])
for n, c in (("Mandaue", "Mandaue City"),):
    q = near[near.adm3_name == c].geometry.union_all()
    p = shapely.centroid(q)
    lab.append([n, round(p.x - X0), round(p.y - Y0)])
print(lab)
print(
    "land rings",
    len(land),
    sum(map(len, land)),
    "island",
    len(other),
    "river lines",
    len(rivers),
    sum(len(r["p"]) for r in rivers),
)
json.dump(
    dict(land=land, isle=other, rivers=rivers, labels=lab), open("data/page_map.json", "w"), separators=(",", ":")
)
