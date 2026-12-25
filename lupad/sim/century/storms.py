"""Every storm on record since 1925 whose centre passed near Metro Cebu. Source: NOAA IBTrACS v04r01."""

import netCDF4, numpy as np, pandas as pd, sys

LAT, LON = 10.30, 123.87  # between Talisay and Liloan
d = netCDF4.Dataset("data/IBTrACS.ALL.v04r01.nc")
S = lambda v, i: b"".join(np.ma.filled(v[i], b" ")).decode("latin1").strip()
season = np.ma.filled(d["season"][:], 0)
lat = d["lat"][:]
lon = d["lon"][:]
t = d["time"][:]
main = np.array([S(d["track_type"], i) for i in range(len(season))])


def km(a, b):
    return (
        6371
        * 2
        * np.arcsin(
            np.sqrt(
                np.sin(np.radians(a - LAT) / 2) ** 2
                + np.cos(np.radians(a)) * np.cos(np.radians(LAT)) * np.sin(np.radians(b - LON) / 2) ** 2
            )
        )
    )


winds = [v for v in d.variables if v.endswith("_wind")]
press = [v for v in d.variables if v.endswith("_pres")]
rows = []
for i in np.where(season >= 1925)[0]:
    la, lo, tt = np.ma.filled(lat[i], np.nan), np.ma.filled(lon[i], np.nan), np.ma.filled(t[i], np.nan)
    k = np.isfinite(la) & np.isfinite(tt)
    if k.sum() < 2 or not ((la[k] > 5) & (la[k] < 16) & (lo[k] > 117) & (lo[k] < 131)).any():
        continue
    la, lo, tt = la[k], lo[k], tt[k]
    tf = np.arange(tt[0], tt[-1], 1 / 24)
    y, x = np.interp(tf, tt, la), np.interp(tf, tt, lo)
    r = km(y, x)
    j = r.argmin()
    if r[j] > 300:
        continue
    w = {}
    near = np.abs(tt - tf[j]) <= 0.3
    for v in winds:
        a = np.ma.filled(d[v][i].astype(float), np.nan)[k]
        if np.isfinite(a[near]).any():
            w[v[:-5]] = np.nanmax(a[near])
    p = {}
    for v in press:
        a = np.ma.filled(d[v][i].astype(float), np.nan)[k]
        if np.isfinite(a[near]).any():
            p[v[:-5]] = np.nanmin(a[near])
    when = pd.Timestamp("1858-11-17") + pd.Timedelta(days=float(tf[j]))
    rows.append(
        dict(
            sid=S(d["sid"], i),
            name=S(d["name"], i),
            season=int(season[i]),
            type=main[i],
            km=round(float(r[j])),
            utc=when.round("h"),
            wind=max(w.values()) if w else np.nan,
            who=max(w, key=w.get) if w else "",
            pres=min(p.values()) if p else np.nan,
            side="N" if y[j] > LAT else "S",
            speed=round(
                float(
                    km(y[j], x[j]) * 0
                    + np.hypot(
                        (y[min(j + 3, len(y) - 1)] - y[max(j - 3, 0)]) * 111,
                        (x[min(j + 3, len(x) - 1)] - x[max(j - 3, 0)]) * 109,
                    )
                    / max(1, min(j + 3, len(y) - 1) - max(j - 3, 0))
                )
            ),
        )
    )
b = pd.DataFrame(rows).sort_values("utc")
b.to_csv("near_all.csv", index=False)
print(len(b), "storms within 300 km since 1925;", b.type.value_counts().to_dict())
for r0 in (50, 75, 100, 150, 200):
    print(
        r0,
        "km:",
        (b.km <= r0).sum(),
        " typhoon-strength (>=64 kt):",
        ((b.km <= r0) & (b.wind >= 64)).sum(),
        " no wind on record:",
        ((b.km <= r0) & b.wind.isna()).sum(),
        " since 1940:",
        ((b.km <= r0) & (b.wind >= 64) & (b.season >= 1940)).sum(),
    )
pd.set_option("display.width", 220, "display.max_rows", 400)
print(b[(b.km <= 100) & ((b.wind >= 64) | b.wind.isna())].drop(columns=["type"]).to_string(index=False))
