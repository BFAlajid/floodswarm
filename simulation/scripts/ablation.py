"""Which part of careful bidding does the work? The two measured radios, race seeds, one habit at a time. Output: results/ablation.csv"""

import sys, json

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
SET = {
    "standard": {},
    "standard, 90% lost": dict(loss=0.9),
    "LongFast": dict(interval=30, range=1274, loss=0.08),
    "ShortFast": dict(interval=15, range=786, loss=0.4143),
}
WHO = {
    "Fixed zones": (0, {}),
    "Bidding": (2, {}),
    "Bidding + crew's map": (2, dict(mailbox=1)),
    "Bidding + stays near home": (3, dict(mailbox=0)),
    "Careful bidding (both)": (3, {}),
}
keys, rows = [], []
for r, rk in SET.items():
    for k in (0, 3, 6):
        for w, (st, kw) in WHO.items():
            for s in range(1, 101):
                keys.append((r, k, w, s))
                rows.append(job(st, s, tuned=tuned, ndead=k, **{**rk, **kw}))
o, _ = run(rows)
d = pd.DataFrame(keys, columns=["radio", "drones_lost", "who", "seed"])
for m in (60, 120, 180):
    d[f"hands_{m}"] = np.round(100 * o[:, COL[f"hands{m}"]] / TOT_WET, 3)
d.to_csv("results/ablation.csv", index=False)
for m in (60, 120, 180):
    w = d.pivot_table(index=["radio", "drones_lost"], columns="who", values=f"hands_{m}")[list(WHO)]
    print(m, "points against fixed zones")
    print(w.sub(w["Fixed zones"], axis=0).drop(columns="Fixed zones").round(1).to_string())
