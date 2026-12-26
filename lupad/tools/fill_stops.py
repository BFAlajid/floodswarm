"""Last step of an area pack: make sure that every street really has a take-off stop in sight. python3 tools/fill_stops.py <id> [...]

make_area.py picks the stops with a rough rule for the flight height. Here the planner's own heights decide: a stop counts for a square when it lies within 500 m and the drone would not have to
fly below its take-off height (LEAST in core/lupad.c). Squares that no stop serves get a dry roadside of their own."""

import gzip, json, struct, sys
from pathlib import Path
import numpy as np, shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core
from core import *
from heights import exact


def open_squares(
    h, ok, spots, ground, leave
):  # squares without a stop, for both square sizes and all three height layers
    out = []
    for size in (100, 120):
        n = setup(size=size, airport=leave)
        real = PK[: h["pieces"]] <= 3
        px, py = (PC[: h["pieces"], 0] + PC[: h["pieces"], 2]) / 2, (PC[: h["pieces"], 1] + PC[: h["pieces"], 3]) / 2
        street = set(
            zip((px[real] // size).astype(int).tolist(), (py[real] // size).astype(int).tolist())
        )  # driveways and alleys do not count
        for agl in (95, 105, 115):
            L.ready(agl)
            x, y, z, fly = QX[:n].copy(), QY[:n].copy(), QZ[:n].copy(), WHY[:n] == 0
            seen = np.zeros(n, bool)
            for s in np.flatnonzero(ok):
                seen |= (np.hypot(x - spots[s, 0], y - spots[s, 1]) <= 500) & (z >= ground[s] + 5)
            k = fly & ~seen & np.array([(int(u // size), int(v // size)) in street for u, v in zip(x, y)])
            out.append(np.c_[x[k], y[k], z[k]])
    return np.concatenate(out)


for a in sys.argv[1:]:
    p = ROOT / f"data/areas/{a}.bin"
    raw = gzip.decompress(p.read_bytes())
    k = struct.unpack("<I", raw[:4])[0]
    head = json.loads(raw[4 : 4 + k])
    h = load(a)
    n = h["pieces"]
    ns = len(h["spots"])
    leave = np.hypot(PC[:n, 0] - h["airport"]["x"], PC[:n, 1] - h["airport"]["y"]).max() < h["airport"]["r"]
    leave = int(leave)  # every street lies inside the circle: whoever flies there has written leave
    setup(airport=leave)
    spots, ground, ok = (
        SP[:ns].astype(float).copy(),
        SG[:ns].astype(float).copy(),
        OKS[:ns].astype(bool).copy() & np.array([s[7] for s in h["spots"]], bool),
    )
    need = open_squares(h, ok, spots, ground, leave)
    first = len(np.unique(need[:, :2], axis=0))
    mid = np.c_[(PC[:n, 0] + PC[:n, 2]) / 2, (PC[:n, 1] + PC[:n, 3]) / 2].astype(float)
    dry = np.flatnonzero((PL[:n] == 0) & (PK[:n] <= 3))
    wet = mid[PL[:n] > 0]
    x0, y0 = h["box"][:2]
    wires = shapely.union_all([shapely.LineString(np.array(l)[:, :2]) for l in h["lines"]]) if h["lines"] else None
    ax, ay, ar = h["airport"]["x"], h["airport"]["y"], 0 if leave else h["airport"]["r"] + 450
    for _ in range(40):
        if not len(need):
            break
        c = need[0]
        d = np.hypot(mid[dry, 0] - need[:, 0].mean(), mid[dry, 1] - need[:, 1].mean())
        near = dry[
            (np.abs(mid[dry, 0][:, None] - need[None, :, 0]).min(1) < 480)
            & (np.abs(mid[dry, 1][:, None] - need[None, :, 1]).min(1) < 480)
        ]
        best = None
        for j in near:
            x, y = mid[j]
            if np.hypot(x - ax, y - ay) < ar or np.hypot(wet[:, 0] - x, wet[:, 1] - y).min() < 45:
                continue
            if any(np.hypot(o[0] - x, o[1] - y) < o[2] + 45 and o[3] > 20 for o in h["obstacles"]):
                continue
            if wires is not None and shapely.distance(shapely.Point(x, y), wires) < 60:
                continue
            g = exact(x + x0, y + y0)
            w = int(((np.hypot(need[:, 0] - x, need[:, 1] - y) <= 490) & (need[:, 2] >= g + 6)).sum())
            if w and (best is None or w > best[0]):
                best = (w, j, g)
        if best is None:
            break
        w, j, g = best
        x, y = mid[j]
        b = h["barangays"][h["bg"][j]]
        nm = h["names"][h["name_of"][j]]
        head["spots"].append([round(float(x)), round(float(y)), "Roadside", nm, b[0], b[1], round(g, 1), 1])
        need = need[~((np.hypot(need[:, 0] - x, need[:, 1] - y) <= 490) & (need[:, 2] >= g + 6))]
    js = json.dumps(head, ensure_ascii=False, separators=(",", ":")).encode()
    js += b" " * (-(len(js) + 4) % 4)
    p.write_bytes(gzip.compress(struct.pack("<I", len(js)) + js + raw[4 + k :], 9, mtime=0))
    print(
        f"{a}: {first} squares had no stop in sight, {len(head['spots']) - ns} stops added, {len(np.unique(need[:, :2], axis=0)) if len(need) else 0} squares stay without one"
    )
