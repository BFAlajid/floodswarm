"""The exam of docs/BRAIN.md: runs once, and what is done stays done, so it can be stopped and started again.
python3 exam.py [run]        without run it only prints what is there. Writes results.json."""

import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from race import EXAM, NEW, PRACTICE, add, ever, evening, go, job, times

HERE = Path(__file__).resolve().parent
SEES = {"hit": 0.8, "false": 0.08}
BRAIN = dict(brain=1, person=2, **SEES)
LONG = dict(free=1, range=9000, fresh=0.6)
RUNNERS = {
    "lupad": dict(brain=0),
    "leash": dict(brain=0, range=9000, hills=0, signal=0),
    "phone": {
        "brain": 1,
        "hit": 0.9,
        "false": 0,
        "person": 2,
        "weight": 1,
        "spare": 0.34,
        "radio": 0,
        "pause": 10,
        "every": 20,
        "fresh": 0.5,
    },
    "short": dict(BRAIN, fresh=0.5),
    "long": dict(BRAIN, **LONG),
    "alone": dict(BRAIN, **LONG, person=0),
    "alone94": {**BRAIN, **LONG, "person": 0, "hit": 0.94, "false": 0.02},
    # the brain with one part switched off
    "silent": dict(BRAIN, **LONG, radio=0),
    "fixed": dict(BRAIN, **LONG, air=0),
    "weak": dict(BRAIN, **LONG, radio=1500),
}
TOWNS = EXAM + NEW
KEEP = "wrong1 wrong2 missed1 missed2 called1 called2 turns looks km left landed close flat lost flew flooded".split()


def parts(name, town):  # 100 replays in ten pieces, so that several computers can share the work
    return [dict(town=town, runs=10, first=5001 + 10 * i, **RUNNERS[name]) for i in range(10)]


def one(j):
    name, town = j
    r = add([go(**p) for p in parts(name, town)])
    v = list(r.values())[0]
    d = dict(
        t=[x if np.isfinite(x) else -1 for x in times(r)],
        evening=evening(r),
        ever=ever(r),
        flights=v["flights"],
        bad=v["bad"],
        pieces=v["n"],
    )
    return d | {k: v[k] for k in KEEP if k in v}


def number(res, name, towns=TOWNS):
    return float(np.exp(np.mean([np.log(min(720, x) if x > 0 else 720) for t in towns for x in res[name][t]["t"]])))


if __name__ == "__main__":
    f = HERE / "results.json"
    if (
        "list" in sys.argv
    ):  # what is still to do, for another computer: file for the answer, seconds, program, arguments
        for n in RUNNERS:
            for t in TOWNS + PRACTICE * (n in ("lupad", "leash", "phone", "short", "long")):
                for p in parts(n, t):
                    a, k = job(**p)
                    if not k.exists():
                        print(
                            k.name, 60 if t == "cebu" else 30, *(Path(x).name if "/" in x else x for x in a), sep="\t"
                        )
        raise SystemExit
    if "run" in sys.argv:
        jobs = [(n, t) for n in RUNNERS for t in TOWNS]
        res = {}
        with ThreadPoolExecutor(2) as ex:
            for (n, t), r in zip(jobs, ex.map(one, jobs)):
                res.setdefault(n, {})[t] = r
        f.write_text(json.dumps(res, indent=0))
    res = json.loads(f.read_text())
    hm = lambda m: "never" if m < 0 else f"{round(m) // 60}:{round(m) % 60:02d}"
    for n in RUNNERS:
        print(f"\n{n}: {number(res, n):.1f}")
        for t in TOWNS:
            r, b = res[n][t], res["lupad"][t]
            print(
                f"  {t:12}",
                *(f"{hm(x):>6}" for x in r["t"]),
                f"{100 * r['evening']:4.0f}% {100 * r['ever']:4.0f}%  p85 {('%+.0f%%' % (100 * (r['t'][1] / b['t'][1] - 1))) if r['t'][1] > 0 and b['t'][1] > 0 else '-':>6}  bad {r['bad']:.0f}",
                f"wrong {100 * r['wrong2'] / max(1, r['called2']):.0f}% missed {100 * r['missed2'] / r['flooded']:.0f}% close {100 * r['close'] / max(1, r['flew']):.1f}%"
                if "wrong2" in r
                else "",
            )
