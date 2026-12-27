"""What came out of the drones that think for themselves (brain.py). python3 brain_judge.py <flown folder> [save=<name>]

Everything about the bodies is measured on the simulator's own record, not on what an autopilot or a brain believed."""

import ctypes as C, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
opt = dict(a.split("=", 1) for a in sys.argv[2:])
out = Path(sys.argv[1])
o = json.load(open(out / "all.json"))
sys.path.insert(0, str(ROOT / "sim/century"))
from replay import ready

raw, flood = ready(o["town"], "tino")
L = C.CDLL(str(ROOT / "build/libbrain.so"))
L.my_town.argtypes = [C.c_char_p, C.c_char_p, C.c_double]
L.ground.restype, L.ground.argtypes = C.c_double, [C.c_double] * 2
nq = L.my_town(str(raw).encode(), str(flood).encode(), 1.0)
get = lambda n, t, *s: np.ctypeslib.as_array((t * int(np.prod(s))).in_dll(L, n)).reshape(s)
Q = np.c_[get("QX", C.c_float, nq), get("QY", C.c_float, nq)].astype(float)
WET, QN = get("WET", C.c_ubyte, nq).copy(), get("QN", C.c_float, nq).copy()
OB = get("OB", C.c_float, 1600, 4)[: C.c_int.in_dll(L, "no").value].astype(float)
OB[:, 3] += [L.ground(*q[:2]) for q in OB]
RAW = get("RAW", C.c_ushort, 467, 400)
rs = [json.load(open(out / f"drone{k}.json")) for k in range(o["drones"])]
bodies, rows = [], []
for k, r in enumerate(rs):
    b = np.fromfile(out / f"drone{k}.bin", "f4").reshape(-1, 13).astype(float)
    b[:, 1] += o["mid"][0]
    b[:, 2] += o["mid"][1]
    air = np.flatnonzero(b[:, 3] > b[0, 3] + 0.3)
    a = b[air[0] : air[-1]]
    bodies.append(b)
    way = a[a[:, 3] > b[0, 3] + 60][::5]
    beside = np.maximum(
        np.hypot(way[:, 1, None] - OB[None, :, 0], way[:, 2, None] - OB[None, :, 1]) - OB[None, :, 2], 0
    )
    house = np.hypot(beside, np.maximum(way[:, 3, None] - OB[None, :, 3], 0)).min()
    land = way[:, 3] - RAW[(way[:, 2] / 30).astype(int), (way[:, 1] / 30).astype(int)] / 4
    sq = np.array([l[1] for l in r["looks"]])
    miss = np.sqrt(((Q[sq, None] - a[None, ::3, 1:3]) ** 2).sum(2)).min(1)
    v = np.hypot(*np.gradient(a[:, 1:3], 0.04, axis=0).T)
    # a brain thinks its route over some 40 times and mostly keeps it. How often did another one come out?
    other, old, since = 0, None, 0
    for t, p in r["ways"]:
        now = [tuple(q[:2]) for q in p if q[3] == 1]
        if old is not None:
            other += now != old[sum(since + 0.05 < l[0] <= t + 0.05 for l in r["looks"]) :]
        old, since = now, t
    rows.append(
        dict(
            minutes=round(r["secs"] / 60, 1),
            battery=round(100 * r["used"], 1),
            wh=round(float(b[:, 12].sum() * 0.04 / 3600)),
            km=round(float(v.sum() * 0.04 / 1000), 1),
            squares=len(sq),
            wet=int(sum(l[3] for l in r["looks"])),
            found=int(sum(l[2] and l[3] for l in r["looks"])),
            invented=int(sum(l[2] and not l[3] for l in r["looks"])),
            routes=len(r["routes"]),
            other=other,
            anew=int(sum(q[2] for q in r["routes"])),
            miss=round(float(miss.max()), 1),
            late=int((miss > 15).sum()),
            house=round(float(house)),
            land=round(float(land.min())),
            home_cm=round(100 * float(np.hypot(b[-1, 1] - b[0, 1], b[-1, 2] - b[0, 2]))),
            wind=round(float(np.hypot(a[:, 10], a[:, 11]).mean()), 1),
            bytes_a_second=round(r["bytes"] / r["secs"]),
            said=r["said"],
            heard=r["heard"],
            warnings=r["texts"],
        )
    )
n = min(map(len, bodies))
apart = min(
    float(
        np.sqrt(((bodies[i][:n, 1:4] - bodies[j][:n, 1:4]) ** 2).sum(1))[
            (bodies[i][:n, 3] > bodies[i][0, 3] + 60) & (bodies[j][:n, 3] > bodies[j][0, 3] + 60)
        ].min()
    )
    for i in range(len(rs))
    for j in range(i)
)
seen = [l[1] for r in rs for l in r["looks"]]
made = [len(r["looks"]) for r in rs]
knows = [sum(len(x) for x in r["knows"]) for r in rs]
# how long until a look reached the others: from the lists at the end only the share
all_ = dict(
    town=o["town"],
    wind=o["wind"],
    drones=rows,
    apart=round(apart),
    squares=len(set(seen)),
    twice=len(seen) - len(set(seen)),
    flooded=int(WET.sum()),
    found=len({l[1] for r in rs for l in r["looks"] if l[2] and l[3]}),
    messages=o["sent"],
    arrived=o["got"],
    looks=sum(made),
    known_at_the_end=knows,
    wall=o["wall"],
)
print(json.dumps({k: v for k, v in all_.items() if k != "drones"}))
for k, r in enumerate(rows):
    print(k, json.dumps(r))
if "save" in opt:
    (HERE / f"results/{opt['save']}.json").write_text(json.dumps(all_, indent=1))
