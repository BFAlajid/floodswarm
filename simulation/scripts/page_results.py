"""Boil the result files down to the few numbers the page and the doc show. Writes work/page_results.json."""

import sys, json, os

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

r1 = lambda x: round(float(x), 1)
d = pd.read_csv("results/race.csv")
ST = ["Fixed zones", "Nearest gap", "Bidding", "Careful bidding"]
race = {}
for key, col in (("all", "hands"), ("deep", "hands_hard")):
    race[key] = [
        [
            [
                [
                    r1(d[(d.strategy == s) & (d.drones_lost == k) & (d.radio_loss == l)][f"{col}_{m}"].mean())
                    for l in (0.08, 0.3, 0.6, 0.9)
                ]
                for s in ST
            ]
            for k in (0, 3, 6)
        ]
        for m in (60, 120, 180)
    ]
diff = {}
for key, col in (("all", "hands"), ("deep", "hands_hard")):
    diff[key] = []
    for m in (60, 120, 180):
        w = d.pivot_table(index=["drones_lost", "radio_loss", "seed"], columns="strategy", values=f"{col}_{m}")
        a = []
        for k in (0, 3, 6):
            for l in (0.08, 0.3, 0.6, 0.9):
                g = w.loc[(k, l)]
                a.append([[r1(v) for v in ci((g[s] - g["Fixed zones"]).values, seed=1)] for s in ST[1:]])
        diff[key].append(a)
out = dict(race=race, diff=diff)
sw = {}
for f in sorted(os.listdir("results")):
    if f.startswith("sweep_"):
        n = f[6:-4]
        q = pd.read_csv("results/" + f)
        vals = list(dict.fromkeys(q[n]))
        sw[n] = [
            [
                str(v),
                *[
                    [
                        r1(
                            q[
                                (q[n] == v)
                                & (q.strategy == s)
                                & (q.radio_loss == (0.08 if n != "loss" else v))
                                & (q.drones_lost == k)
                            ]["hands_120"].mean()
                        )
                        for s in ST
                    ]
                    for k in (0, 3)
                ],
            ]
            for v in vals
        ]
out["sweeps"] = sw
# the two radio settings measured in Zurich
q = pd.read_csv("results/real_radio.csv")
w = q.pivot_table(index=["radio", "drones_lost", "seed"], columns="strategy", values="hands_120")
out["real"] = [
    [
        n,
        note,
        [
            [s, [r1((w.loc[(r, k)][s] - w.loc[(r, k)]["Fixed zones"]).mean()) for k in (0, 3, 6)]]
            for s in ("Bidding", "Careful bidding")
        ],
    ]
    for r, n, note in (
        ("LongFast", "Long range", "every 30 s, 1.27 km, 8% lost"),
        ("ShortFast", "Fast", "every 15 s, 0.79 km, 41% lost"),
    )
]
# how far one assumption can push the result: careful bidding, 8% loss, no crashes, 2 hours
WHAT = [
    ("drones", "Number of drones", "4 to 48"),
    ("battery", "Battery", "15 to 45 minutes"),
    ("speed", "Speed", "8 to 18 m/s"),
    ("launch", "Launch points", "1 to 12"),
    ("swap", "Battery swap", "30 minutes to 1"),
    ("turn", "Time lost per turn", "4 seconds to none"),
    ("interval", "Time between messages", "60 seconds to 1"),
    ("range", "Radio range", "300 m to 10 km"),
    ("loss", "Messages lost", "all to none"),
    ("block", "Size of a claimed block", "200 m to 1 km"),
]
rows = []
for n, name, note in WHAT:
    if n not in sw or not os.path.exists(f"results/sweep_{n}.csv"):
        continue
    q = pd.read_csv(f"results/sweep_{n}.csv")
    q = q[(q.strategy == "Careful bidding") & (q.drones_lost == 0) & (q[n].astype(str) != "4 random")]
    v = (q if n == "loss" else q[q.radio_loss == 0.08]).groupby(n)["hands_120"].mean()
    rows.append([name, note, round(float(v.min()), 2), round(float(v.max()), 2)])
rows.sort(key=lambda x: x[2] - x[3])
out["moves"] = dict(std=race["all"][1][0][3][0], rows=rows)
out["movesay"] = (
    "Fleet size matters most, by a wide margin. The radio moves the result less than the drones and their batteries do."
)
for x in rows:
    print(x)
json.dump(out, open("work/page_results.json", "w"))
