"""For every storm: when could the first drone go up, and what was still under water then?"""

import numpy as np, pandas as pd, os, sys
import water

rows = pd.read_pickle("rows.pkl")
d = pd.read_csv("storms.csv", parse_dates=["wettest_day_ends_ph"]).set_index("id")
P = np.load("data/pieces.npz")
town = P["town"]
z = np.load("data/pieces_town.npz", allow_pickle=True)


def sun(t):  # sunrise and sunset at Talisay, hours, good to a few minutes
    n = t.timetuple().tm_yday
    b = 2 * np.pi * (n - 81) / 364
    eq = 9.87 * np.sin(2 * b) - 7.53 * np.cos(b) - 1.5 * np.sin(b)
    dec = np.radians(23.45) * np.sin(2 * np.pi * (284 + n) / 365)
    ha = (
        np.degrees(
            np.arccos(
                (np.sin(np.radians(-0.83)) - np.sin(np.radians(10.25)) * np.sin(dec))
                / (np.cos(np.radians(10.25)) * np.cos(dec))
            )
        )
        / 15
    )
    noon = 12 - eq / 60 + (120 - 123.85) / 15
    return noon - ha, noon + ha


def first(i, box, pick, calm=8.0, dry=2.5):
    k, D = water.street(i, box)
    D = D[:-1]
    m = pick(town[k])
    D = D[:, m]
    share = (D >= 0.15).mean(1)
    t0 = d.loc[i, "wettest_day_ends_ph"] - pd.Timedelta(hours=26)
    e = rows[("ERA" if box == 0 else "NERA", i)]
    ph = e["t0"] + pd.Timedelta(hours=8)
    f = d.loc[i, "factor"]
    peak = int(share.argmax())
    for h in range(peak, len(share) - 1):
        t = t0 + pd.Timedelta(hours=h + 1)
        r, st = sun(t)
        x = int((t - ph).total_seconds() // 3600)  # depth[h] is the water at the end of hour h
        if x + 1 >= len(e["wind"]):
            break
        if t.hour + 1e-6 < r or t.hour > st - 1.5:
            continue
        if max(e["wind"][x], e["wind"][x - 1] * 0.8) <= calm and e["rain"][x] * f <= dry:
            return dict(
                t=t,
                h=h,
                wait=h - peak,
                wind=float(e["wind"][x : x + 4].mean()),
                dir=float(e["dir"][x]),
                light=st - t.hour,
                peak=share[peak],
                now=share[h],
                n=int((D[h] >= 0.15).sum()),
                peak_t=t0 + pd.Timedelta(hours=peak + 1),
                gust=float(e["gust"].max()),
            )
    return dict(
        t=None,
        h=None,
        peak=share[peak],
        now=0,
        n=0,
        peak_t=t0 + pd.Timedelta(hours=peak + 1),
        wait=None,
        wind=None,
        dir=None,
        light=None,
        gust=float(e["gust"].max()),
    )


if __name__ == "__main__":
    for i in d.index:
        if os.path.exists(f"street/{i}_0.npz"):
            r = first(i, 0, lambda t: t == "City of Talisay")
            print(
                i,
                d.loc[i, "name"],
                d.loc[i, "year"],
                d.loc[i, "set"],
                f"rain {d.loc[i, 'used24']:.0f} mm | worst {r['peak_t']:%d %b %H:%M} {100 * r['peak']:.1f}% of streets | first take-off",
                f"{r['t']:%d %b %H:%M}" if r["t"] is not None else "never",
                f"after {r['wait']} h, {100 * r['now']:.1f}% still under water, {r['n']} pieces, wind {r['wind']}, light left {r['light']:.1f} h"
                if r["t"] is not None
                else "",
            )
