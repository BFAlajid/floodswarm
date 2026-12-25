"""Hourly rain and wind for every storm, scaled to the gauge where a gauge reading exists."""

import json, re, numpy as np, pandas as pd

b = pd.read_csv("near_all2.csv", parse_dates=["utc"]).set_index("id")
rows = {}
for f in ("raw_a.json", "raw_b1.json", "raw_b2.json"):
    s = json.loads(open(f).read())[0]["text"]
    for m in re.finditer(r'"(N?ERA) (\d+) (\S+) (\d+) ([0-9a-z]+) ([0-9a-z]+) ([0-9a-z]+) ([0-9a-z]+)"', s):
        k, i, t, n, r, g, w, d = m.groups()
        n = int(n)
        if len(r) != 2 * n or len(w) != n:
            continue
        rows[(k, int(i))] = dict(
            t0=pd.Timestamp(t),
            rain=np.array([int(r[2 * j : 2 * j + 2], 36) / 10 for j in range(n)]),
            gust=np.array([int(c, 36) for c in g], float),
            wind=np.array([int(c, 36) / 2 for c in w]),
            dir=np.array([int(c, 36) * 10 for c in d]),
        )
S = sorted(i for k, i in rows if k == "ERA")
N = sorted(i for k, i in rows if k == "NERA")
print(len(S), len(N), set(S) - set(N))
# readings of the Mactan station: PAGASA's published figures first, then the station record (GHCN)
pagasa = {324: 183.0, 211: 276.1, 177: 141.3, 227: 174.0, 236: 166.1, 252: 185.4, 186: 42.2}
ghcn = {
    225: 104.9,
    248: 147.1,
    174: 180.1,
    153: 73.9,
    265: 54.9,
    285: 23.1,
    291: 64.0,
    306: 56.6,
    206: 33.0,
    229: 11.9,
    276: 42.7,
}
record = {
    1: 126.6,
    2: 107.2,
    3: 141.3,
    4: 174.0,
    5: 106.0,
    6: 88.0,
    7: 151.9,
    8: 96.6,
    9: 127.0,
    10: 166.1,
    11: 276.1,
    12: 185.4,
}  # most rain in a day per month at Mactan, 1973 to 2020 (PAGASA)


def day(x):
    c = np.r_[0, np.cumsum(x)]
    s = c[24:] - c[:-24]
    return s.max(), int(s.argmax()) + 24


out = []
for i in S:
    e, n = rows[("ERA", i)], rows[("NERA", i)]
    a, ea = day(e["rain"])
    c, _ = day(n["rain"])
    y = e["t0"].year + e["t0"].month / 12
    st = pagasa.get(i, ghcn.get(i))
    want = max(a, st or 0)
    m = (e["t0"] + pd.Timedelta(hours=ea - 12)).month
    if y > 1973 and i not in pagasa:
        want = min(want, record[m])
    if i in pagasa:
        want = pagasa[i] if i != 186 else 42.2
    f = want / a
    end = e["t0"] + pd.Timedelta(hours=ea + 8)
    out.append(
        dict(
            id=i,
            name=b.loc[i, "name"],
            year=int(b.loc[i, "utc"].year),
            km=b.loc[i, "km"],
            wind=b.loc[i, "wind"],
            era24=round(a, 1),
            north24=round(c, 1),
            station=st,
            used24=round(want, 1),
            factor=round(f, 2),
            source="PAGASA" if i in pagasa else "station" if st and st >= a else "ERA5",
            wettest_day_ends_ph=end,
            max1h=round(e["rain"].max() * f, 1),
            max6h=round(max(np.convolve(e["rain"], np.ones(6), "valid")) * f, 1),
        )
    )
d = pd.DataFrame(out)
d.to_csv("storms.csv", index=False)
pd.to_pickle(rows, "rows.pkl")
print(d.to_string(index=False))
e = rows[("ERA", 324)]
ph = e["t0"] + pd.Timedelta(hours=8)
met = {
    0: 5.4,
    1: 5.4,
    2: 5.8,
    3: 11.2,
    4: 10.3,
    5: 10.3,
    6: 18.3,
    7: 10.3,
    8: 6.3,
    9: 10.3,
    10: 9.4,
    11: 10.3,
    12: 7.2,
    13: 4.0,
    14: 4.0,
    15: 7.2,
    16: 5.4,
    17: 5.4,
}
print("Tino, 4 Nov, by hour: rain mm, ERA5 wind and gust, Mactan airport wind m/s")
for h in range(0, 18):
    k = int((pd.Timestamp("2025-11-04") + pd.Timedelta(hours=h) - ph).total_seconds() // 3600)
    print(h, e["rain"][k], e["wind"][k], e["gust"][k], met[h])
