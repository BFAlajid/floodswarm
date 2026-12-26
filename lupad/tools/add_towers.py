"""Puts the tall buildings of data/towers.csv into an area pack. python3 tools/add_towers.py <id> [...], between make_area.py and fill_stops.py

OpenStreetMap knows the height of few buildings. Google's height map of 2023, worked out by an AI from satellite photos, shows the others. A guessed height gets 10% and 3 m on top: held against 1,644
buildings with a known height, 5 m is the usual miss. Take-off spots beside a tower go."""

import csv, gzip, json, struct, sys
from pathlib import Path
import numpy as np
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heights import exact

ROOT = Path(__file__).resolve().parent.parent
GW, GH = 120, 140
T = Transformer.from_crs(4326, 32651, always_xy=True)
rows = [
    [float(v) for v in r]
    for r in csv.reader(l for l in open(ROOT / "data/towers.csv") if l[0] != "#" and l[:3] != "lat")
]
lat, lon, radius, height = np.array(rows).T
X, Y = T.transform(lon, lat)

for a in sys.argv[1:]:
    p = ROOT / f"data/areas/{a}.bin"
    raw = gzip.decompress(p.read_bytes())
    k = struct.unpack("<I", raw[:4])[0]
    h = json.loads(raw[4 : 4 + k])
    x0, y0, w, t = h["box"]
    mid = np.frombuffer(raw, "<u2", GW * GH, 4 + k + h["pieces"] * 10).reshape(GH, GW).astype(float)

    def smooth(x, y):  # the ground as the planner sees it (ground() in core/lupad.c)
        u, v = np.clip(x / 100 - 0.5, 0, GW - 1.001), np.clip(y / 100 - 0.5, 0, GH - 1.001)
        i, j = int(u), int(v)
        f, g = u - i, v - j
        return (mid[j, i] * (1 - f) + mid[j, i + 1] * f) * (1 - g) + (
            mid[j + 1, i] * (1 - f) + mid[j + 1, i + 1] * f
        ) * g

    old = [o for o in h["obstacles"] if o[4] != 4]
    B = np.array([o[:4] for o in old], float).reshape(-1, 4)
    new = []
    for x, y, r, z in zip(X - x0, Y - y0, radius, height):
        if not (-500 < x < w + 500 and -500 < y < t + 500):
            continue
        top = 1.1 * z + 3
        if ((np.hypot(B[:, 0] - x, B[:, 1] - y) + r <= B[:, 2] + 4) & (B[:, 3] >= 0.95 * top)).any():
            continue  # the open map knows it already
        ring = np.median(
            [
                exact(x0 + x + (r + 35) * np.cos(q), y0 + y + (r + 35) * np.sin(q))
                for q in np.linspace(0, 2 * np.pi, 16, endpoint=False)
            ]
        )
        top += max(0, np.ceil(ring - smooth(x, y)))
        new.append([round(x), round(y), max(8, round(r)), round(top), 4, "tall building"])
    h["obstacles"] = old + new
    N = np.array([o[:4] for o in new], float).reshape(-1, 4)
    spots = [s for s in h["spots"] if not (np.hypot(N[:, 0] - s[0], N[:, 1] - s[1]) < N[:, 2] + 45).any()]
    gone = len(h["spots"]) - len(spots)
    h["spots"] = spots
    more = " Tall buildings: Google Open Buildings 2.5D Temporal (CC BY 4.0)."
    h["credit"] = h["credit"].replace(more, "") + more
    js = json.dumps(h, ensure_ascii=False, separators=(",", ":")).encode()
    js += b" " * (-(len(js) + 4) % 4)
    p.write_bytes(gzip.compress(struct.pack("<I", len(js)) + js + raw[4 + k :], 9, mtime=0))
    print(
        f"{a}: {len(new)} towers added to {len(old)} obstacles, {sum(o[3] > 100 for o in new)} of them too tall to pass over; {gone} take-off spots beside a tower taken out"
    )
