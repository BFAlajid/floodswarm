"""Give every strategy its best settings before the race.

Uses practice seeds from 9001 up, which are never used in the race itself.
Goal: flooded street pieces known on the ground, averaged over 60, 120 and 180 minutes
and over all 12 radio and drone-loss conditions. Two rounds: a wide search on 8 seeds,
then the best 10 settings again on 40 fresh seeds.
"""

import sys, json, itertools, time

sys.path.insert(0, "scripts")
from lab import *

COND = [(l, k) for l in (0.08, 0.3, 0.6, 0.9) for k in (0, 3, 6)]


def goal(o):
    return float(100 * np.mean([o[:, COL[f"hands{m}"]] for m in (60, 120, 180)]) / TOT_WET)


def trial(st, combos, seeds):
    rows = [job(st, s, loss=l, ndead=k, **c) for c in combos for s in seeds for l, k in COND]
    o, _ = run(rows)
    n = len(seeds) * len(COND)
    return sorted(((round(goal(o[i * n : (i + 1) * n]), 2), c) for i, c in enumerate(combos)), key=lambda q: -q[0])


def grid(**g):
    return [dict(zip(g, v)) for v in itertools.product(*g.values())]


GRIDS = {
    ZONES: grid(block=[1, 2, 3, 4, 5, 6, 8, 10, 12, 14]),
    NEAREST: grid(block=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12], lease=[120, 600, 1800, 7200]),
    BIDDING: grid(block=[4, 5, 6, 7, 8, 9, 10, 12], lease=[600, 7200], bundle=[1, 2, 4], disc=[0.95, 0.98, 0.99]),
    CAREFUL: grid(
        block=[8],
        lease=[7200],
        bundle=[2],
        disc=[0.99],
        home=[0.4, 0.5, 0.6, 0.65, 0.7, 0.8],
        trust0=[0.05, 0.1, 0.15],
        trust1=[0.3, 0.4, 0.5],
    ),
}
if __name__ == "__main__":
    best, log = {}, {}
    for st in map(int, sys.argv[1:] or "0123"):
        t = time.time()
        a = trial(st, GRIDS[st], range(9001, 9009))
        b = trial(st, [c for _, c in a[:10]], range(9101, 9141))
        best[st] = b[0][1]
        log[LABEL[st]] = dict(wide=a, fine=b)
        print(LABEL[st], round(time.time() - t), "s\n  wide", a[:5], "worst", a[-1], "\n  fine", b[:6], flush=True)
        json.dump(dict(best=best, log=log), open(f"work/tuned_{''.join(sys.argv[1:]) or 'all'}.json", "w"), indent=1)
