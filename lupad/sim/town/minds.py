"""Packs a flight of drones that think for themselves (sim/webots/brain.py) for the 3D page. python3 minds.py <flown folder> [out file]

What the page gets: where every drone was, what its eye said over every square, every route it had in mind, every message that reached it, and the second at which each drone knew of each look. All of it comes from the drones' own records."""

import ctypes as C, json, math, sys
from pathlib import Path
import numpy as np
from pyproj import Transformer
from to_page import MID, Pack, place
from town import Town

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim/century"))
from replay import ready

HZ, NEVER = 5, 65535
flown = Path(sys.argv[1])
out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "sim/page/minds.json")
o = json.loads((flown / "all.json").read_text())
ND = o["drones"]
town = Town()
K, (lon0, lat0) = 111318.84502145034, town.origin
geo = Transformer.from_crs(32651, 4326, always_xy=True)
tenth = lambda t: np.clip(np.round(np.asarray(t, float) * 10), 0, NEVER).astype("u2")


def here(p):
    """Map metres of the brain -> metres of the 3D town."""
    p = np.asarray(p, float).reshape(-1, 2) + o["box"]
    lon, lat = geo.transform(p[:, 0], p[:, 1])
    return np.c_[(lon - lon0) * K * math.cos(math.radians(lat0)), (lat - lat0) * K]


# the squares, as the brains know them
raw, flood = ready(o["town"], "tino")
L = C.CDLL(str(ROOT / "build/libbrain.so"))
L.my_town.argtypes = [C.c_char_p, C.c_char_p, C.c_double]
nq = L.my_town(str(raw).encode(), str(flood).encode(), 1.0)
get = lambda n, t: np.ctypeslib.as_array((t * nq).in_dll(L, n)).copy()
Q, WET = np.c_[get("QX", C.c_float), get("QY", C.c_float)].astype(float), get("WET", C.c_ubyte) > 0

R = [json.loads((flown / f"drone{k}.json").read_text()) for k in range(ND)]
B = [np.fromfile(flown / f"drone{k}.bin", "f4").reshape(-1, 13).astype(float) for k in range(ND)]
t0 = min(b[np.flatnonzero(b[:, 3] > b[0, 3] + 0.3)[0], 0] for b in B) - 3
P, drones = Pack(), []
used_squares = sorted({l[1] for r in R for l in r["looks"]})
for k, (r, b) in enumerate(zip(R, B)):
    b[:, 1:3] += o["mid"]
    # the brain counts from its own take-off, the simulator from its start: lay one path over the other
    tr = np.array([q[:3] for q in r["track"]], float)
    tr = tr[(tr[:, 0] > 30) & (tr[:, 0] < r["secs"] - 60)][::10]
    off = lambda s: np.hypot(*(np.interp(tr[:, 0] + s, b[:, 0], b[:, i]) - tr[:, i] for i in (1, 2))).mean()
    s = min(np.arange(0, 60, 0.5), key=off)
    s = min(np.arange(s - 0.6, s + 0.6, 0.05), key=off)
    late = s - t0  # brain seconds + late = seconds of the page
    r["late"], r["err"] = late, off(s)
    up = b[:, 3] - b[0, 3]
    down = np.flatnonzero(up > 0.3)[-1]
    t = np.arange(t0, min(b[-1, 0], b[down, 0] + 6), 1 / HZ)
    q = b[:, 4:8].copy()
    q[1:] *= np.sign(np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)))[:, None]
    g = lambda a: np.interp(t, b[:, 0], a)
    quat = np.c_[tuple(g(q[:, i]) for i in range(4))]
    quat /= np.linalg.norm(quat, axis=1, keepdims=True)
    xy, h = here(np.c_[g(b[:, 1]), g(b[:, 2])]), g(b[:, 3]) - b[0, 3]
    pad = float(
        town.height(xy[:1, 0], xy[:1, 1])[0]
    )  # the 3D town's ground is up to 4 m off the brain's map: matters only near the pad
    z = h + b[0, 3] + (pad - b[0, 3]) * np.clip(1 - h / 80, 0, 1)
    used = g(np.cumsum(b[:, 12]) * 0.04 / 3600)
    P.add(f"t{k}P", np.round((np.c_[xy, z] - [*MID, 0]) * 100).astype("i4"))
    P.add(f"t{k}Q", np.round(quat * 32000).astype("i2"))
    P.add(f"t{k}W", np.round(np.c_[g(b[:, 10]), g(b[:, 11])] * 5).clip(-127, 127).astype("i1"))
    P.add(f"t{k}B", np.round((used - used[0]) / 263.2 * 1000).astype("u2"))
    # its own looks: when, where, what the eye said, what was there
    looks = [(l[0] + late, l[1], int(l[2]), int(l[3])) for l in r["looks"]]
    sq = here(Q[[l[1] for l in looks]])
    drones.append(
        dict(
            name=f"b{k}",
            x=float(xy[0, 0]),
            y=float(xy[0, 1]),
            z=float(z[0]),
            secs=r["secs"],
            used=round(100 * r["used"], 1),
            km=round(float(np.hypot(*np.diff(b[::5, 1:3], axis=0).T).sum()) / 1000, 1),
            squares=[[round(float(p[0])), round(float(p[1])), round(l[0], 1), l[2], l[3]] for p, l in zip(sq, looks)],
        )
    )
    # every route it had in mind. Each point: where, whether it is a square (and which), when the drone came past
    ways = [(w[0] + late, np.array(w[1], float)) for w in r["ways"]]
    T, N, S_, A_, XYZ = [], [], [], [], []
    seen = np.array([l[0] for l in looks])
    for i, (w0, p) in enumerate(ways):
        w1 = ways[i + 1][0] if i + 1 < len(ways) else 1e9
        mine = seen[(seen > w0 + 0.05) & (seen <= w1 + 0.05)]
        is_sq = p[:, 3] == 1
        at = np.full(len(p), np.nan)
        at[0] = w0
        j = np.flatnonzero(is_sq & (np.arange(len(p)) > 0))
        at[j[: len(mine)]] = mine[: len(j)]
        end = j[len(mine) - 1] if len(mine) and len(j) else 0
        if i + 1 == len(ways):  # the last one is flown to its end
            at[-1] = r["secs"] + late
            end = len(p) - 1
        known = np.flatnonzero(~np.isnan(at))
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
        a = np.interp(far, far[known], at[known])
        a[np.arange(len(p)) > end] = 6553.5
        near = np.full(len(p), NEVER)
        d = np.hypot(p[:, None, 0] - Q[None, :, 0], p[:, None, 1] - Q[None, :, 1])
        hit = is_sq & (d.min(1) < 3)
        near[hit] = d.argmin(1)[hit]
        assert (is_sq == hit).all(), "a square of the route is not on the map"
        T.append(w0), N.append(len(p)), S_.append(near), A_.append(a)
        XYZ.append(np.c_[here(p[:, :2]), p[:, 2]])
    used_squares = sorted({*used_squares, *(int(v) for s_ in S_ for v in s_ if v != NEVER)})
    r["pack"] = T, N, S_, A_, XYZ, looks
number = {q: i for i, q in enumerate(used_squares)}
for k, r in enumerate(R):
    T, N, S_, A_, XYZ, looks = r["pack"]
    P.add(f"w{k}T", tenth(T))
    P.add(f"w{k}N", np.array(N, "u1"))
    P.add(f"w{k}S", np.array([number.get(int(v), NEVER) for s_ in S_ for v in s_], "u2"))
    P.add(f"w{k}A", tenth(np.concatenate(A_)))
    P.add(f"w{k}P", place(np.concatenate(XYZ)))
    P.add(f"l{k}S", np.array([number[l[1]] for l in looks], "u2"))
    # when it knew of every look of every drone: its own at once, the others by radio
    news = np.array(r["news"], float)
    for j in range(ND):
        if j == k:
            when = np.array([l[0] for l in looks])
        else:
            m = np.array(
                [np.argmax(news[:, 1 + j] > i) if news[-1, 1 + j] > i else -1 for i in range(len(R[j]["looks"]))]
            )
            when = np.where(m >= 0, news[m, 0] + r["late"], 6553.5)
        P.add(f"k{k}{j}", tenth(when))
    mail = np.array(r["mail"], float)
    P.add(f"m{k}T", tenth(mail[:, 0] + r["late"]))
    P.add(f"m{k}F", mail[:, 1].astype("u1"))
xy = here(Q[used_squares])
P.add("sqP", place(np.c_[xy, town.height(xy[:, 0], xy[:, 1])]))
P.add("sqW", WET[used_squares].astype("u1"))
P.write(
    out,
    mid=MID,
    hz=HZ,
    drones=drones,
    sent=o["sent"],
    got=o["got"],
    wind=[o["wind"], o["from"]],
    radio=o["radio"],
    hit=o["hit"],
    false=o["false"],
)
for k, r in enumerate(R):
    print(
        f"drone {k + 1}: {r['late']:+.2f} s, {r['err']:.1f} m between its own path and the simulator's,",
        f"{len(r['looks'])} squares, {len(r['ways']) - 1} new routes, {len(r['mail'])} messages",
    )
print(f"{len(used_squares)} squares, {out.stat().st_size / 1024:.0f} KB")
