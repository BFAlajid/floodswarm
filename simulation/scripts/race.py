"""The race: 3 strategies (plus one extra) x 4 radio losses x 3 drone losses x 100 seeds.

Every strategy meets the same 100 seeds, so the same drones die at the same second.
Output: results/race.csv (one row per mission) and work/race_curves.npz (minute by minute).
"""

import sys, json, os

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
os.makedirs("results", exist_ok=True)
keys, rows = [], []
for st in (0, 1, 2, 3):
    for l in (0.08, 0.3, 0.6, 0.9):
        for k in (0, 3, 6):
            for s in range(1, 101):
                keys.append((LABEL[st], l, k, s))
                rows.append(job(st, s, tuned=tuned, loss=l, ndead=k))
o, cv = run(rows, curves=True)
d = pd.DataFrame(keys, columns=["strategy", "radio_loss", "drones_lost", "seed"])
for c in ("found", "hands", "found_hard", "hands_hard", "held", "ever"):
    for m in (30, 60, 90, 120, 150, 180):
        d[f"{c}_{m}"] = np.round(100 * o[:, COL[f"{c}{m}"]] / (TOT_HARD if "hard" in c else TOT_WET), 3)
for c in (
    "visits",
    "wasted",
    "last_diff",
    "sent",
    "heard",
    "agree_end",
    "t50_found",
    "t80_found",
    "t90_found",
    "t50_hands",
    "t80_hands",
    "t90_hands",
    "sorties",
):
    d[c] = o[:, COL[c]].astype(int)
d.to_csv("results/race.csv", index=False)
np.savez_compressed("work/race_curves.npz", cv=cv[:, :, :181].astype("i2"))
print(len(d), "missions")
print(tuned)
