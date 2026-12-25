"""Outside check: the same race on two other parts of Metro Cebu, with every setting left as it was.

north = Consolacion, Liloan, Compostela. south = Talisay, Minglanilla, Naga.
Output: results/other_maps.csv
"""

import sys, json, struct

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
out = []
for name in ("north", "south"):
    b = open(f"data/{name}_map.bin", "rb").read()
    NC = struct.unpack("<I", b[12:16])[0]
    a = np.frombuffer(b[20 : 20 + 5 * NC], "u1").reshape(5, NC).astype(float)
    wet = a[3].sum()
    deep = a[4].sum()
    p = np.c_[(a[0] + 0.5) * 100, (a[1] + 0.5) * 100]
    g = np.random.default_rng(5)
    c = p[g.choice(NC, 4, False)]
    for _ in range(80):  # four launch points in the middle of the streets, moved to dry squares
        k = ((p[:, None] - c) ** 2).sum(2).argmin(1)
        c = np.array([np.average(p[k == i], axis=0, weights=a[2][k == i]) for i in range(4)])
    dry = p[a[3] == 0]
    c = np.array([dry[((dry - q) ** 2).sum(1).argmin()] for q in c])
    s = c.ravel().tolist()
    print(name, "launch points", s)
    keys, rows = [], []
    for st in (0, 1, 2, 3):
        for l in (0.08, 0.3, 0.6, 0.9):
            for k in (0, 3, 6):
                for sd in range(1, 101):
                    keys.append((name, LABEL[st], l, k, sd))
                    rows.append(job(st, sd, sites=s, tuned=tuned, loss=l, ndead=k))
    o, _ = run(rows, map=name)
    d = pd.DataFrame(keys, columns=["map", "strategy", "radio_loss", "drones_lost", "seed"])
    for m in (30, 60, 90, 120, 180):
        d[f"hands_{m}"] = np.round(100 * o[:, COL[f"hands{m}"]] / wet, 3)
        d[f"hands_hard_{m}"] = np.round(100 * o[:, COL[f"hands_hard{m}"]] / deep, 3)
    out.append(d)
    for m in ("60", "120", "hard_120"):
        w = d.pivot_table(index=["drones_lost", "radio_loss", "seed"], columns="strategy", values=f"hands_{m}")
        for (k, l), q in w.groupby(level=[0, 1]):
            print(
                name,
                m,
                "min lost",
                k,
                "loss",
                l,
                "zones",
                round(q["Fixed zones"].mean(), 1),
                *(
                    f"| {x} {ci(q[x] - q['Fixed zones'])[0]:+.1f} [{ci(q[x] - q['Fixed zones'])[1]:+.1f},{ci(q[x] - q['Fixed zones'])[2]:+.1f}]"
                    for x in ("Nearest gap", "Bidding", "Careful bidding")
                ),
            )
pd.concat(out).to_csv("results/other_maps.csv", index=False)
