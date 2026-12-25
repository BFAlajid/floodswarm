"""Second tuning round for careful bidding only, on practice seeds that the race never uses.

18 conditions: six radios (8, 60, 90 and 100% loss at the standard rate, plus the two settings measured in Zurich) x 0, 3, 6 crashes.
Goal: flooded street pieces known on the ground, averaged over 60, 120 and 180 minutes. Wide search on 12 seeds, best ones again on 40 fresh seeds.
"""

import sys, json, itertools, time

sys.path.insert(0, "scripts")
from lab import *

tuned = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
RADIO = {
    "5s 8%": dict(loss=0.08),
    "5s 60%": dict(loss=0.6),
    "5s 90%": dict(loss=0.9),
    "LongFast": dict(interval=30, range=1274, loss=0.08),
    "ShortFast": dict(interval=15, range=786, loss=0.4143),
    "dead": dict(loss=1),
}
BASE3 = {**tuned[3], "mailbox": 1, "pace": 5}
COND = [(r, k) for r in RADIO for k in (0, 3, 6)]


def table(o, nc, ns):
    h = np.mean([100 * o[:, COL[f"hands{m}"]] / TOT_WET for m in (60, 120, 180)], 0)
    return h.reshape(nc, len(COND), ns).mean(2)


def trial(combos, seeds):
    rows = [
        job(3, s, tuned=tuned, ndead=k, **{**BASE3, **RADIO[r], **c}) for c in combos for r, k in COND for s in seeds
    ]
    o, _ = run(rows)
    return table(o, len(combos), len(seeds))


if __name__ == "__main__":
    # A list of finished blocks in every message was also tried. It was worth 0.06 points once drones copy the crew's map, so it was dropped.
    grid = [
        dict(home=h, trust0=a, trust1=b, deadat=min(0.03, a))
        for h in (0.7, 0.8, 0.85, 0.9, 0.95)
        for a in (0.01, 0.03, 0.06)
        for b in (0.2, 0.3, 0.4, 0.5, 0.7)
    ]
    t = time.time()
    w = trial(grid, range(9501, 9513))
    g = w.mean(1)
    top = np.argsort(-g)[:10]
    print(len(grid), "settings", round(time.time() - t), "s; best", round(g.max(), 2), "worst", round(g.min(), 2))
    best = [grid[i] for i in top] + [
        dict(home=0.8, trust0=0.03, trust1=0.3, deadat=0.03),
        dict(home=1, trust0=0.01, trust1=0.02, deadat=0.01),
    ]
    f = trial(best, range(9601, 9641))
    zones, _ = run([job(0, s, tuned=tuned, ndead=k, **RADIO[r]) for r, k in COND for s in range(9601, 9641)])
    z = table(zones, 1, 40)[0]
    print("condition".ljust(60), *(f"{r}/{k}".rjust(11) for r, k in COND))
    print("fixed zones".ljust(52), f"{z.mean():6.2f} ", *(f"{v:11.1f}" for v in z))
    for c, r in sorted(zip(best, f), key=lambda q: -q[1].mean()):
        print(json.dumps(c).replace('"', "").ljust(52)[:78], f"{r.mean():6.2f} ", *(f"{v:+11.1f}" for v in r - z))
