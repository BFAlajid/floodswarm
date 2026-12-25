"""Paired comparison against fixed zones, seed by seed. Writes results/verdict.csv."""

import sys

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

d = pd.read_csv("results/race.csv")
out = []
for m in (60, 120, 180):
    w = d.pivot_table(index=["drones_lost", "radio_loss", "seed"], columns="strategy", values=f"hands_{m}")
    for (k, l), g in w.groupby(level=[0, 1]):
        for st in ("Nearest gap", "Bidding", "Careful bidding"):
            a, lo, hi = ci((g[st] - g["Fixed zones"]).values, seed=1)
            out.append(
                dict(
                    minute=m,
                    drones_lost=k,
                    radio_loss=l,
                    strategy=st,
                    value=round(g[st].mean(), 2),
                    zones=round(g["Fixed zones"].mean(), 2),
                    diff=round(a, 2),
                    lo=round(lo, 2),
                    hi=round(hi, 2),
                    wins=int((g[st] > g["Fixed zones"]).sum()),
                    verdict="holds" if lo > 0 else "falls apart" if hi < 0 else "ties",
                )
            )
        a, lo, hi = ci((g["Bidding"] - g["Nearest gap"]).values, seed=2)
        out.append(
            dict(
                minute=m,
                drones_lost=k,
                radio_loss=l,
                strategy="Bidding minus nearest",
                value=round(g["Bidding"].mean(), 2),
                zones=np.nan,
                diff=round(a, 2),
                lo=round(lo, 2),
                hi=round(hi, 2),
                wins=int((g["Bidding"] > g["Nearest gap"]).sum()),
                verdict="",
            )
        )
v = pd.DataFrame(out)
v.to_csv("results/verdict.csv", index=False)
pd.set_option("display.width", 200)
print(v[v.minute == 120].drop(columns="minute").to_string(index=False))
print(
    v[(v.minute != 120) & v.strategy.isin(["Nearest gap", "Bidding"])]
    .pivot_table(index=["minute", "strategy"], columns=["drones_lost", "radio_loss"], values="diff")
    .round(1)
    .to_string()
)
