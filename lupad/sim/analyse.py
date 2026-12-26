"""Sums up the big run. python3 sim/analyse.py [folder]"""

import json, sys
from pathlib import Path
import numpy as np

R = Path(__file__).resolve().parent.parent
D = Path(sys.argv[1]) if len(sys.argv) > 1 else R / "build/mass"
NAME = [
    "Lupad",
    "same slices and routes, no sharing",
    "every pilot alone, nearest street first",
    "slices on paper, flown nearest first",
]
X = {}
for a in ("north", "south", "city", "mactan", "danao", "carcar"):
    f = sorted(D.glob(f"{a}_*.csv"), key=lambda p: int(p.stem.split("_")[1]))
    rows = np.array(
        [[float(v) for v in l.split(",")] for p in f for l in p.read_text().splitlines() if l.count(",") == 41]
    )
    n = len(rows) // 4
    rows = rows[: n * 4].reshape(n, 4, -1)
    assert (rows[:, :, 0] == rows[:, :1, 0]).all() and (rows[:, :, 1] == np.arange(4)).all()
    X[a] = rows
m = min(len(v) for v in X.values())
A = np.concatenate([v[:m] for v in X.values()])
K, P, O = A[:, :, 8:16], A[:, :, 16:20], A[:, :, 20:]
H = [1, 3, 5, 7]
pc = lambda v: " ".join(f"{100 * x:5.1f}" for x in v)
print(
    f"{len(A)} random operations ({m} in each area), four ways of working: {A.shape[0] * 4} missions, {int(O[:, :, 0].sum()):,} flights, {O[:, :, 10].sum() / 1e6:.1f} million km, {O[:, :, 9].sum() / 3600 / 24 / 365:.0f} years in the air"
)


def table(k, t):
    if k.sum() < 30:
        return
    d = (K[k, 0][:, H] - K[k, 3][:, H]) * 100
    e = d.std(0) / np.sqrt(k.sum())
    print(f"\n{t} ({k.sum()} operations). Share known after 1, 2, 3, 4 hours")
    for w in range(4):
        print(f"  {NAME[w]:42s} {pc(K[k, w][:, H].mean(0))}   at the command post {pc(P[k, w].mean(0))}")
    s = (K[k, 0][:, H] - K[k, 1][:, H]) * 100
    print(
        f"  Lupad against paper slices: {' '.join(f'{a:+.1f}' for a in d.mean(0))} points (error {e.max():.1f}). Against the same plan without sharing: {' '.join(f'{a:+.1f}' for a in s.mean(0))} (error {(s.std(0) / np.sqrt(k.sum())).max():.1f})"
    )


nd, rg, sync, lose, lost = A[:, 0, 2], A[:, 0, 3], A[:, 0, 5], A[:, 0, 6], O[:, 0, 7]
table(np.ones(len(A), bool), "All")
table(rg == 500, "In sight, 500 m")
table(rg == 1000, "1 km")
table(rg == 2000, "2 km")
table(rg == 4000, "4 km")
for lo, hi in ((1, 2), (3, 5), (6, 8), (9, 12)):
    table((nd >= lo) & (nd <= hi), f"{lo} to {hi} drones")
table(lose == 0, "No drone lost")
table(lost >= 2, "Two or more drones lost")
table((sync < 0.35) & (nd > 1), "Crews seldom reach each other")
table((sync > 0.8) & (nd > 1), "Crews nearly always reach each other")
table((lost >= 2) & (sync > 0.5), "Two or more lost, crews mostly in contact")
print("\nSafety, all flights")
for w in range(4):
    o = O[:, w]
    f = o[:, 0].sum()
    print(
        f"  {NAME[w]:42s} flights {int(f):9,d}  turned back early {100 * o[:, 3].sum() / f:4.1f}%  least battery left {100 * o[:, 4].min():.0f}%  empty in the air {int(o[:, 6].sum())}  inside airport circle {int(o[:, 11].sum())}  through a tall building {int(o[:, 14].sum())}  close to another drone {100 * o[:, 16].sum() / f:.2f} per 100 flights (without height layers {100 * o[:, 17].sum() / f:.2f})  photographed twice {100 * o[:, 2].sum() / o[:, 1].sum():.0f}%"
    )
o = O[:, 0]
print(
    "  Lupad path samples every 40 m:",
    f"{o[:, 10].sum() * 25:,.0f}",
    "too low",
    int(o[:, 12].sum()),
    "too high",
    int(o[:, 13].sum()),
    "flights with an unsafe way home",
    int(o[:, 18].sum()),
    "flights that left in the dark or in more wind than allowed",
    int(o[:, 19].sum()),
    "flights planned behind a hill",
    int(o[:, 20].sum()),
    f"flights that came home because a hill cut the signal on the finer map {int(o[:, 21].sum())} ({100 * o[:, 21].sum() / o[:, 0].sum():.2f}%)",
)
json.dump(
    {
        "operations": len(A),
        "lupad_flights": int(o[:, 0].sum()),
        "too_low": int(o[:, 12].sum()),
        "airport": int(o[:, 11].sum()),
        "tower": int(o[:, 14].sum()),
        "empty": int(o[:, 6].sum()),
        "way_home": int(o[:, 18].sum()),
        "sky": int(o[:, 19].sum()),
        "behind_a_hill": int(o[:, 20].sum()),
        "signal_lost": int(o[:, 21].sum()),
        "missions": len(A) * 4,
        "flights": int(O[:, :, 0].sum()),
        "known": {NAME[w]: K[:, w][:, H].mean(0).round(4).tolist() for w in range(4)},
    },
    open(R / "sim/results.json", "w"),
    indent=1,
)
