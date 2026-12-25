"""Backtest: the two radio settings measured at street level in Zurich (arXiv 2509.22568, table 3), as they were sent there.

LongFast: one message every 30 s, 1,274 m, 8% lost. ShortFast: one every 15 s, 786 m, 41.4% lost.
The standard mission sends one every 5 s over 1.2 km with 8% lost, which is faster than either.
Output: results/real_radio.csv
"""

import sys, json, time

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
SET = {
    "standard": dict(interval=5, range=1200, loss=0.08),
    "LongFast": dict(interval=30, range=1274, loss=0.08),
    "ShortFast": dict(interval=15, range=786, loss=0.4143),
}
keys, rows = [], []
for n, kw in SET.items():
    for k in (0, 3, 6):
        for st in (0, 1, 2, 3):
            for s in range(1, 101):
                keys.append((n, LABEL[st], k, s))
                rows.append(job(st, s, tuned=tuned, ndead=k, **kw))
t = time.time()
o, _ = run(rows)
d = pd.DataFrame(keys, columns=["radio", "strategy", "drones_lost", "seed"])
for c in ("hands", "hands_hard"):
    for m in (60, 120, 180):
        d[f"{c}_{m}"] = np.round(100 * o[:, COL[f"{c}{m}"]] / (TOT_HARD if "hard" in c else TOT_WET), 3)
d.to_csv(sys.argv[1] if len(sys.argv) > 1 else "results/real_radio.csv", index=False)
print(len(d), "missions", round(time.time() - t), "s")
for c in ("hands_60", "hands_120", "hands_180", "hands_hard_120"):
    w = d.pivot_table(index=["radio", "drones_lost", "seed"], columns="strategy", values=c)
    print(c)
    for g, q in w.groupby(level=[0, 1]):
        print(
            "  ",
            *g,
            "zones %.1f" % q["Fixed zones"].mean(),
            *(
                f"| {x} {'%+.1f [%+.1f,%+.1f]' % ci(q[x] - q['Fixed zones'])}"
                for x in ("Nearest gap", "Bidding", "Careful bidding")
            ),
        )
