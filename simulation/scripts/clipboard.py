"""A tougher rival. Fixed zones, plus ground crews who hand a missing drone's slice to its neighbours at the next landing.

Same 100 seeds as the race. Output: results/clipboard.csv
"""

import sys, json

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
keys, rows = [], []
for l in (0.08, 0.3, 0.6, 0.9):
    for k in (0, 3, 6):
        for s in range(1, 101):
            keys.append(("Fixed zones + crews", l, k, s))
            rows.append(job(ZONES, s, tuned=tuned, loss=l, ndead=k, clip=1))
o, _ = run(rows)
d = pd.DataFrame(keys, columns=["strategy", "radio_loss", "drones_lost", "seed"])
for m in (60, 120, 180):
    d[f"hands_{m}"] = np.round(100 * o[:, COL[f"hands{m}"]] / TOT_WET, 3)
    d[f"hands_hard_{m}"] = np.round(100 * o[:, COL[f"hands_hard{m}"]] / TOT_HARD, 3)
d.to_csv("results/clipboard.csv", index=False)
r = pd.concat([pd.read_csv("results/race.csv"), d])
for c in ("hands_60", "hands_120", "hands_180", "hands_hard_120", "hands_hard_180"):
    w = r.pivot_table(index=["drones_lost", "radio_loss", "seed"], columns="strategy", values=c)
    print(c)
    for (k, l), g in w.groupby(level=[0, 1]):
        f = lambda s: "%+.1f [%+.1f,%+.1f]" % ci(g[s] - g["Fixed zones + crews"])
        print(
            "  lost",
            k,
            "loss",
            l,
            "zones %.1f crews %.1f" % (g["Fixed zones"].mean(), g["Fixed zones + crews"].mean()),
            "| bidding minus crews",
            f("Bidding"),
            "| careful minus crews",
            f("Careful bidding"),
        )
