"""Stage 1b. Clip to the study box, group street pieces into 100 m squares, write the map file.

usage: python3 -I build_map.py [name x0 y0]   (run from the project root)

With no arguments it builds the main box. The north and south boxes are for the "other maps" test.
Output: data/<name>_map.bin (read by the C core and by the page) and data/<name>_map.json (facts)

The flood level of a piece is the highest of the 5, 25 and 100-year NOAH maps.
Reason: the 5 and 25-year files have no data over central Cebu City and Mandaue, and the
100-year file is missing some areas that the 25-year file floods. Anything a smaller flood
reaches, a 100-year flood reaches too, so the highest of the three is the fullest picture.
"""

import json, pickle, struct, sys
import numpy as np, pandas as pd, shapely
from pyproj import Transformer

NAME = sys.argv[1] if len(sys.argv) > 1 else "cebu"
X0, Y0 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (593000, 1136000)
W, H, C = 12000, 14000, 100
NX, NY = W // C, H // C
z = np.load("work/pieces.npz")
A, B = z["A"], z["B"]
M = (A + B) / 2
lev = np.maximum(np.maximum(z["l5"], z["l25"]), z["l100"])
only100 = z["l100"].copy()
bridge = z["bridge"]

b = pd.read_pickle("work/bgy.pkl").to_crs(32651)
isle = b[b.adm3_name.isin(["Lapu-Lapu City (Opon)", "Cordova"])].geometry.union_all()
k = (M[:, 0] >= X0) & (M[:, 0] < X0 + W) & (M[:, 1] >= Y0) & (M[:, 1] < Y0 + H)
idx = np.flatnonzero(k)
on_isle = shapely.contains(isle.buffer(150), shapely.points(M[idx]))
idx = idx[~on_isle]
lv = lev[idx].copy()
wet_bridges = int((bridge[idx] & (lv > 0)).sum())
lv[bridge[idx]] = 0  # NOAH maps the river under a bridge, not the deck
A, B, M = A[idx], B[idx], M[idx]
ln = np.hypot(*(B - A).T)

ix = ((M[:, 0] - X0) // C).astype(int)
iy = ((M[:, 1] - Y0) // C).astype(int)
cell = iy * NX + ix
order = np.lexsort((np.arange(len(cell)), cell))
A, B, lv, cell, ln = A[order], B[order], lv[order], cell[order], ln[order]
uc, start = np.unique(cell, return_index=True)
end = np.r_[start[1:], len(cell)]
n_all = end - start
n_wet = np.add.reduceat((lv > 0).astype(int), start)
n_hard = np.add.reduceat((lv > 1).astype(int), start)
assert n_all.max() < 256
# how far each square is from a mapped river, creek or canal. This is public map knowledge, so drones may use it.
T = Transformer.from_crs(4326, 32651, always_xy=True)
water = []
for r in pickle.load(open("work/osm.pkl", "rb"))["rivers"]:
    if r["kind"] in ("river", "stream", "canal", "drain", "ditch"):
        p = np.array(r["pts"])
        water.append(shapely.LineString(np.c_[T.transform(p[:, 0], p[:, 1])]))
river = shapely.distance(
    shapely.points((uc % NX + 0.5) * C + X0, (uc // NX + 0.5) * C + Y0), shapely.unary_union(water)
)
q = lambda v, o: np.clip(np.round((v - o) * 4), 0, 65535).astype("<u2")  # quarter-metre units

with open(f"data/{NAME}_map.bin", "wb") as f:
    f.write(struct.pack("<4sHHHHII", b"CEBU", 1, NX, NY, C, len(uc), len(cell)))
    f.write((uc % NX).astype("u1").tobytes())
    f.write((uc // NX).astype("u1").tobytes())
    f.write(n_all.astype("u1").tobytes())
    f.write(n_wet.astype("u1").tobytes())
    f.write(n_hard.astype("u1").tobytes())
    f.write(b"\0" * ((-len(uc) * 5) % 4))
    f.write(np.c_[q(A[:, 0], X0), q(A[:, 1], Y0), q(B[:, 0], X0), q(B[:, 1], Y0)].astype("<u2").tobytes())
    f.write(lv.astype("u1").tobytes())
    f.write(np.clip(river / 10, 0, 255).astype("u1").tobytes())  # tens of metres

facts = dict(
    box=[X0, Y0, W, H],
    cell_m=C,
    squares=int(len(uc)),
    pieces=int(len(cell)),
    km=round(float(ln.sum()) / 1000, 1),
    by_level=np.bincount(lv, minlength=4).tolist(),
    wet=int((lv > 0).sum()),
    over_half_metre=int((lv > 1).sum()),
    wet_km=round(float(ln[lv > 0].sum()) / 1000, 1),
    pieces_added_by_smaller_floods=int(((lev[idx][order] > 0) & (only100[idx][order] == 0)).sum()),
    wet_bridges_set_dry=wet_bridges,
    wet_100_only=int((only100[idx][order] > 0).sum()),
    wet_25_only=int((z["l25"][idx][order] > 0).sum()),
    squares_with_water=int((n_wet > 0).sum()),
    median_piece_m=round(float(np.median(ln)), 1),
)
print(json.dumps(facts, indent=1))
json.dump(facts, open(f"data/{NAME}_map.json", "w"), indent=1)
