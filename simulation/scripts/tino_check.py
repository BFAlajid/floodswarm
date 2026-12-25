"""Check the NOAH flood areas against what was reported and seen during Typhoon Tino.

usage: python3 -I tino_check.py   (run from the project root)

Two tests:
 1. Barangays named as flooded in NDRRMC report 14 or the press, against NOAH.
 2. Satellite flood pixels (EOS-RS, 4 Nov 2025), against NOAH.
A barangay missing from the reports is NOT known to be dry, so only hits and
the ranking between named and unnamed barangays mean anything.
"""

import json
import numpy as np, pandas as pd, shapely

rng = np.random.default_rng(7)
pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 400)

z = np.load("work/pieces.npz")
M = (z["A"] + z["B"]) / 2
b = pd.read_pickle("work/bgy.pkl").to_crs(32651)
key = pd.read_csv("data/tino_reports.csv")
cities = sorted(key.city.unique())
b = b[b.adm3_name.isin(cities)].reset_index(drop=True)
tree = shapely.STRtree(shapely.points(M))
owner = np.full(len(M), -1)
bi, pi = tree.query(b.geometry.values, predicate="contains")
owner[pi] = bi

rows = []
for i, r in b.iterrows():
    k = owner == i
    n = int(k.sum())
    d = dict(city=r.adm3_name, barangay=r.adm4_name, pieces=n)
    for yr in (5, 25, 100):
        l = z[f"l{yr}"][k]
        d[f"wet{yr}"] = float((l > 0).mean()) if n else np.nan
        d[f"hard{yr}"] = float((l > 1).mean()) if n else np.nan
        d[f"deep{yr}"] = float((l > 2).mean()) if n else np.nan
    l = np.maximum(np.maximum(z["l5"], z["l25"]), z["l100"])[k]  # the map the simulation uses
    d["wetAll"], d["hardAll"], d["deepAll"] = ((float((l > v).mean()) if n else np.nan) for v in (0, 1, 2))
    rows.append(d)
t = pd.DataFrame(rows)
t["reported"] = [(c, n) in set(zip(key.city, key.barangay)) for c, n in zip(t.city, t.barangay)]
assert t.reported.sum() == len(key)
t.to_csv("work/tino_barangays.csv", index=False)


def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(((pos[:, None] > neg).mean() + (pos[:, None] == neg).mean() / 2))


out = {}
print("\nWet share of street pieces by city and map")
g = t.assign(p=t.pieces)
for yr in (5, 25, 100, "All"):
    s = {c: round(float((x[f"wet{yr}"] * x.pieces).sum() / x.pieces.sum()), 3) for c, x in t.groupby("city")}
    print(yr, s)
    out[f"city_wet_{yr}"] = s

for yr in (5, 25, 100, "All"):
    for m in ("wet", "hard", "deep"):
        c = f"{m}{yr}"
        u = t[t.pieces > 0]
        pos, neg = u[u.reported][c], u[~u.reported][c]
        a = auc(pos, neg)
        bs = [auc(rng.choice(pos, len(pos)), rng.choice(neg, len(neg))) for _ in range(2000)]
        out[c] = dict(
            auc=round(a, 3),
            lo=round(float(np.quantile(bs, 0.025)), 3),
            hi=round(float(np.quantile(bs, 0.975)), 3),
            reported_median=round(float(pos.median()), 3),
            other_median=round(float(neg.median()), 3),
            reported_over5pct=int((pos >= 0.05).sum()),
            reported_n=len(pos),
            other_over5pct=int((neg >= 0.05).sum()),
            other_n=len(neg),
        )
        print(c, out[c])
print("\nReported barangays, 100-year map")
print(
    t[t.reported]
    .sort_values("hard100")[["city", "barangay", "pieces", "wet25", "wet100", "hard100", "deep100"]]
    .round(2)
    .to_string(index=False)
)
json.dump(out, open("work/tino_reports_check.json", "w"), indent=1)
