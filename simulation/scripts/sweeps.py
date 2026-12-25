"""Backtests: change one assumption at a time and run the race again.

usage: python3 scripts/sweeps.py [name ...]
Each test: 4 strategies x 100 seeds x 6 conditions (8, 60 and 90% loss; 0 and 3 drones lost).
Output: results/sweep_<name>.csv, one row per mission.
"""

import os, sys, json, time

sys.path.insert(0, "scripts")
from lab import *
import pandas as pd

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
COND = [(0.08, 0), (0.08, 3), (0.6, 0), (0.6, 3), (0.9, 0), (0.9, 3)]
ONE = SITES[2:4]
TWO = SITES[2:6]


def twelve():
    # one launch point per drone: the middle of each fixed slice, found by spreading 12 points over the street squares
    import struct

    b = open("data/cebu_map.bin", "rb").read()
    NC = struct.unpack("<I", b[12:16])[0]
    a = np.frombuffer(b[20 : 20 + 5 * NC], "u1").reshape(5, NC)
    p = np.c_[(a[0] + 0.5) * 100, (a[1] + 0.5) * 100]
    g = np.random.default_rng(3)
    c = p[g.choice(NC, 12, False)]
    for _ in range(60):
        k = ((p[:, None] - c) ** 2).sum(2).argmin(1)
        c = np.array([p[k == i].mean(0) for i in range(12)])
    c = np.array([p[((p - q) ** 2).sum(1).argmin()] for q in c])
    return c.ravel().tolist(), p


TWELVE, SQ = twelve()


def four_random(seed):
    g = np.random.default_rng(1000 + seed)
    while True:
        c = SQ[g.choice(len(SQ), 4, False)]
        d = np.sqrt(((c[:, None] - c) ** 2).sum(2))[np.triu_indices(4, 1)]
        if d.min() > 2500:
            return c.ravel().tolist()


T = {
    "launch": [
        ("1 point", dict(sites=ONE)),
        ("2 points", dict(sites=TWO)),
        ("4 points", {}),
        ("4 random", dict(sites=four_random)),
        ("12 points", dict(sites=TWELVE)),
    ],
    "drones": [(v, dict(nd=v)) for v in (4, 6, 8, 12, 16, 24, 36, 48)],
    "loss": [(v, dict(loss=v)) for v in (0, 0.08, 0.3, 0.6, 0.8, 0.9, 0.95, 0.99, 1)],
    "range": [(v, dict(range=v)) for v in (300, 600, 1200, 2400, 5000, 10000)],
    "interval": [(v, dict(interval=v)) for v in (1, 2, 5, 15, 30, 60)],
    "battery": [(v, dict(endur=v * 60)) for v in (15, 20, 25, 35, 45)],
    "swap": [(v, dict(swap=v * 60)) for v in (1, 5, 15, 30)],
    "speed": [(v, dict(speed=v)) for v in (8, 10, 12, 15, 18)],
    "turn": [(v, dict(turn=v)) for v in (0, 1, 2, 4)],
    "mailbox": [(v, dict(mailbox=v)) for v in (0, 1)],
    "death_time": [
        ("at launch", dict(die0=1, die1=60)),
        ("first hour", {}),
        ("second hour", dict(die0=3600, die1=7200)),
    ],
    "block": [(v, dict(block=v)) for v in (2, 4, 6, 8, 10)],
}


def test(name):
    """Fly one test. ONLY=3 in the environment redoes that strategy alone and keeps the other rows already on disk."""
    keys, rows, only, path = [], [], os.environ.get("ONLY"), f"results/sweep_{name}.csv"
    for val, kw in T[name]:
        for st in (int(only),) if only else (0, 1, 2, 3):
            for l, k in COND:
                if name == "loss" and l != 0.08:
                    continue
                for s in range(1, 101):
                    q = dict(loss=l, ndead=k)
                    q.update(kw)
                    if callable(q.get("sites")):
                        q["sites"] = q["sites"](s)
                    if name == "drones":
                        q["ndead"] = round(q["nd"] * k / 12)  # keep the same share lost
                    rows.append(job(st, s, tuned=tuned, **q))
                    keys.append((val, LABEL[st], q["loss"], k, s))
    o, _ = run(rows)
    d = pd.DataFrame(keys, columns=[name, "strategy", "radio_loss", "drones_lost", "seed"])
    for c in ("found", "hands", "held", "hands_hard"):
        for m in (30, 60, 120, 180):
            d[f"{c}_{m}"] = np.round(100 * o[:, COL[f"{c}{m}"]] / (TOT_HARD if "hard" in c else TOT_WET), 3)
    for c in ("visits", "wasted", "t80_hands", "agree_end"):
        d[c] = o[:, COL[c]].astype(int)
    if only:
        old = pd.read_csv(path)
        old = old[old.strategy != LABEL[int(only)]]
        d[name] = d[name].astype(old[name].dtype)
        d = pd.concat([old, d])
        d["_"] = d[name].map(
            {(old[name].dtype.type(v) if d[name].dtype.kind in "if" else v): i for i, (v, _) in enumerate(T[name])}
        )
        assert d["_"].notna().all()
        d = d.sort_values(["_", "strategy", "radio_loss", "drones_lost", "seed"], kind="stable").drop(columns="_")
    d.to_csv(path, index=False)
    return d


if __name__ == "__main__":
    n = 0
    for name in sys.argv[1:] or list(T):
        t = time.time()
        d = test(name)
        n += len(d)
        print(
            f"\n{name}: {len(d)} missions, {time.time() - t:.0f} s   (% of flooded pieces known on the ground at 120 min)"
        )
        print(
            d.pivot_table(
                index=[name],
                columns=["radio_loss", "drones_lost", "strategy"] if name != "loss" else ["drones_lost", "strategy"],
                values="hands_120",
            )
            .round(1)
            .to_string()
        )
        print("over 0.5 m only")
        print(
            d.pivot_table(
                index=[name],
                columns=["radio_loss", "drones_lost", "strategy"] if name != "loss" else ["drones_lost", "strategy"],
                values="hands_hard_120",
            )
            .round(1)
            .to_string(),
            flush=True,
        )
    print("\ntotal", n)
