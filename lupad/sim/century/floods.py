"""Writes the floods for the replays, with the weather of every hour, to floods/<town>_<name>.bin.gz.   python3 floods.py tino <towns ...>      python3 floods.py storms <towns ...>
tino: the satellite map of 4 November 2025. storms: the calculated floods, in three kinds: as calculated, harder (with patches of water where the hazard map says dry), and anytime (every street that was wet at some point).
Needs the big files listed in README.md. The replays themselves do not."""

import gzip, os, struct, sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
import takeoff as T

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "tools"))
from core import *
from replay import HERE, TOWNS

P = T.P
tree = cKDTree(P["M"])
HOURS = 60
WET = 0.15  # hours of weather after the first take-off, and metres of water that count as flooded
BOX = {"south": 0, "city": 0, "north": 1}
NAME = {"talisay": "City of Talisay", "naga": "City of Naga", "mandaue": "Mandaue City", "cebu": "Cebu City (Capital)"}
SHEAR = 1.4  # wind at 105 m against wind at 10 m: the usual power law, exponent 1/7
OFF = 0.38  # harder: this share of the flooded streets lies where the NOAH map says dry, as the satellite saw it in Talisay


def town(name):
    """Every street piece of the area: which piece of the flood files it is, its flood level, class and middle, and whether it belongs to the town."""
    h = load(TOWNS[name][0])
    n = h["pieces"]
    x0, y0 = h["box"][:2]
    mid = np.c_[(RC[:n, 0] + RC[:n, 2]) / 2, (RC[:n, 1] + RC[:n, 3]) / 2]
    return (
        tree.query(mid + [x0, y0])[1],
        h["level"].copy(),
        RK[:n].copy(),
        mid,
        np.array([b[1] == TOWNS[name][1] for b in h["barangays"]])[h["bg"]],
    )


def sky(i, box, t0):
    """Hour by hour from the first take-off: wind at flying height to the east and to the north, daylight, rain."""
    e = T.rows[("NERA" if box else "ERA", i)]
    ph = e["t0"] + pd.Timedelta(hours=8)
    f = T.d.loc[i, "factor"]
    out = []
    for h in range(HOURS):
        t = t0 + pd.Timedelta(hours=h)
        x = min(int((t - ph).total_seconds() // 3600), len(e["wind"]) - 1)
        up, down = T.sun(t)
        to = np.radians((e["dir"][x] + 180) % 360)
        w = e["wind"][x] * SHEAR
        o = t.hour + t.minute / 60
        out.append((w * np.sin(to), w * np.cos(to), float(up <= o + 0.5 and o + 0.75 <= down), e["rain"][x] * f))
    return np.array(out, "<f4").tobytes()


def record(i, r, box, wet):
    return (
        struct.pack("<ifff", i, r["wind"], (r["dir"] + 180) % 360, r["light"])
        + sky(i, box, r["t"])
        + wet.astype("u1").tobytes()
    )


def save(name, tag, recs, n):
    (HERE / "floods").mkdir(exist_ok=True)
    (HERE / f"floods/{name}_{tag}.bin.gz").write_bytes(
        gzip.compress(struct.pack("<iii", len(recs), -n, HOURS) + b"".join(recs), 9, mtime=0)
    )


def tino(name):
    g, lev, cls, mid, mine = town(name)
    box = BOX[TOWNS[name][0]]
    adm = NAME.get(name, TOWNS[name][1])
    adm = (
        adm if (P["town"][T.water.street(324, box)[0]] == adm).any() else "City of Talisay"
    )  # no calculated flood there: the storm and the hour of the neighbour
    r = T.first(324, box, lambda x: x == adm)
    w = P["sat"][g] & ~T.water.bridge[g]
    k = mine & (cls < 4)
    save(name, "tino", [record(324, r, box, w)], len(g))
    print(
        f"{name}: {(w & k).sum()} of {k.sum()} pieces under water, {100 * (lev[w & k] == 0).mean():.0f}% of them where the NOAH map says dry. First take-off {r['t']:%d %b %H:%M}, wind near the ground {r['wind']:.1f} m/s, {r['light']:.1f} h of light",
        flush=True,
    )


def harder(w, lev, cls, mid, mine, seed):
    r = np.random.default_rng(seed)
    w = w.copy()
    o = np.flatnonzero(mine)
    dry = o[(lev[o] == 0) & (cls[o] < 4)]
    t = cKDTree(mid[o])
    for _ in range(5000):
        k = w[o] & (cls[o] < 4)
        off = (k & (lev[o] == 0)).sum()
        if off >= OFF * max(1, k.sum()):
            break
        near = o[t.query_ball_point(mid[r.choice(dry)], r.uniform(50, 160))]
        w[near[lev[near] == 0]] = True
    return w


def storms(name, least=30):
    g, lev, cls, mid, mine = town(name)
    box = BOX[TOWNS[name][0]]
    k = mine & (cls < 4)
    out = {"calculated": [], "harder": [], "anytime": []}
    for i in T.d.index:
        if not os.path.exists(f"street/{i}_{box}.npz"):
            continue
        r = T.first(i, box, lambda x: x == NAME.get(name, TOWNS[name][1]))
        if r["t"] is None:
            continue
        q, D = T.water.street(i, box)
        at = np.full(len(P["M"]), -1)
        at[q] = np.arange(len(q))
        j = at[g]
        for kind, d in (("calculated", D[r["h"]]), ("anytime", D[-1])):
            w = np.where(j >= 0, d[np.maximum(j, 0)], 0) >= WET
            if (w & k).sum() < least:
                continue
            out[kind].append(record(i, r, box, w))
            if kind == "calculated":
                out["harder"].append(record(i, r, box, harder(w, lev, cls, mid, mine, i)))
    for kind, recs in out.items():
        save(name, kind, recs, len(g))
        print(f"{name}, {kind}: {len(recs)} storms", flush=True)


if __name__ == "__main__":
    for n in sys.argv[2:]:
        {"tino": tino, "storms": storms}[sys.argv[1]](n)
