"""Backtest: message rate and radio range together, because a real radio trades one for the other.

A 200-byte LoRa message takes about 0.16 s on the fast short-range setting (SF7, 250 kHz), 0.52 s on the middle one
(SF9) and 1.75 s on Meshtastic's default long-range one (SF11). Slow settings reach further but must send less often.
Output: results/radio_sets.csv
"""

import sys, json, time

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
keys, rows = [], []
for iv in (5, 10, 15, 20, 30, 60):
    for rg in (1200, 2400, 5000):
        for k in (0, 3, 6):
            for st in (0, 1, 2, 3):
                for s in range(1, 101):
                    keys.append((iv, rg, LABEL[st], k, s))
                    rows.append(job(st, s, tuned=tuned, loss=0.08, ndead=k, interval=iv, range=rg))
t = time.time()
o, _ = run(rows)
d = pd.DataFrame(keys, columns=["interval", "range", "strategy", "drones_lost", "seed"])
for c in ("hands", "hands_hard"):
    for m in (60, 120, 180):
        d[f"{c}_{m}"] = np.round(100 * o[:, COL[f"{c}{m}"]] / (TOT_HARD if "hard" in c else TOT_WET), 3)
d.to_csv("results/radio_sets.csv", index=False)
print(len(d), "missions", round(time.time() - t), "s")
for c in ("hands_120", "hands_hard_120"):
    print(c)
    print(
        d.pivot_table(index=["interval", "range"], columns=["drones_lost", "strategy"], values=c).round(1).to_string()
    )
w = d.pivot_table(index=["interval", "range", "drones_lost", "seed"], columns="strategy", values="hands_120")
for g, q in w.groupby(level=[0, 1, 2]):
    print(
        *g,
        *(
            f"| {x} {'%+.1f [%+.1f,%+.1f]' % ci(q[x] - q['Fixed zones'])}"
            for x in ("Nearest gap", "Bidding", "Careful bidding")
        ),
    )
