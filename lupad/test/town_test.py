"""The 3D town and the line of sight check, in half a minute. python3 test/town_test.py"""

import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "sim/town"), str(ROOT / "sim/view")]
import see
from town import Town

bad = 0


def check(what, ok, got=""):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", what, got)


a = Town()
m = a.meshes()
c = np.array([p.centroid.coords[0] for p in a.polys])
wet = (a.flooded(*c.T) > 0.3).sum()
check("every house of the map stands", len(a.polys) == 5210, len(a.polys))
check("a third of them in the water of the satellite", wet == 1648, wet)
check("no corner is lost", all(np.isfinite(v.v).all() and v.f.max() < len(v.v) for v in m.values()))
check("no roof below its walls", (a.top >= a.eaves - 1e-6).all())
check("the sea is low, the hills are high", a.g.min() < -3 and a.g.max() > 150, (round(a.g.min(), 1), round(a.g.max())))

# line of sight, on a street of 5 m between two rows of houses 6 m high: worked out by hand
roof = np.zeros((400, 400), "u1")
roof[:195, :] = 60
roof[205:, :] = 60
street = np.array([[100, y] for y in np.arange(97.6, 102.5, 0.4)], "f4")
for side, share in ((0, 1.0), (40, None)):  # right above, and 40 m aside at 95 m
    t = np.array([[0, 100, 100 - side, 95, 0], [1, 100, 100 - side, 95, 0]], "f4")
    o = np.zeros((len(street), 3), "f4")
    see.L.look(roof, 400, 400, 0.5, t, 2, street, len(street), 2.0, 2.0, 0.3, 25.0, o)
    # a wall 6 m high at 97.5 m throws a shadow of 5.7 / 94.7 * (distance to the drone) for something 0.3 m high
    want = [y - 97.5 > 5.7 / 94.7 * (y - (100 - side)) - 0.3 for y in street[:, 1]] if side else [True] * len(street)
    same = np.mean((o[:, 1] > 0) == np.array(want))
    check(
        f"line of sight from {side} m aside",
        same > 0.9,
        f"{(o[:, 1] > 0).mean():.2f} of the street in view, {same:.2f} as worked out by hand",
    )

polys, H, mid = see.houses()
check("109,683 houses in Metro Cebu", len(polys) == 109683, len(polys))
seen = see.town("Naga_City", polys, H, mid)
check("98 of every 100 metres of street in view in Naga", 0.975 < seen["between"] < 0.99, round(seen["between"], 4))
sys.exit(bad > 0)
