"""What came after the exam: the same runners with the eyes that were measured on real photos, and all of Metro Cebu.
python3 extra.py [list | run]"""

import hashlib, json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from exam import BRAIN, LONG, RUNNERS, TOWNS, number, one, parts
from race import job
from replay import ROOT

HERE = Path(__file__).resolve().parent
HOME = {
    "hit2": 0.94,
    "false2": 0.02,
}  # what the drone believes about its eyes: the numbers from the flood it learned on
# measured, sim/brain/spotter: taught on the flood in China, tested in Houston, 91 of 99 and 26 of 416. WORST: the first
# network, with a wrong label in its lessons, 92 of 99 and 66 of 416
GOOD, WORST = {"hit": 0.92, "false": 0.0625}, {"hit": 0.94, "false": 0.155}
# the same network after 50 photos of the flood in Houston itself, 46 of 47 and 1 of 206. The drones know these numbers
LOCAL = {"hit": 0.98, "false": 0.005, "hit2": 0.98, "false2": 0.005}
# a bad eye: 68 of 201 is what the network from Houston sees in China. That it misses every second one is a guess
POOR = {"hit": 0.5, "false": 0.34}
RUNNERS |= {
    "eyes good": {**BRAIN, **LONG, **GOOD, **HOME},
    "eyes poor": {**BRAIN, **LONG, **POOR, **HOME},
    "alone good": {**BRAIN, **LONG, **GOOD, **HOME, "person": 0},
    "alone worst": {**BRAIN, **LONG, **WORST, **HOME, "person": 0},
    "alone local": {**BRAIN, **LONG, **LOCAL, "person": 0},
}
EXTRA = ["eyes good", "eyes poor", "alone good", "alone worst", "alone local"]
# all of Metro Cebu: 24 drones, from the Provincial Capitol, or from four places
PLACES = [(36063, 30001), (28641, 23586), (43094, 37699), (29683, 21204)]
ONE = dict(drones=24, hallx=PLACES[0][0], hally=PLACES[0][1])
FOUR = ONE | {f"b{i}{c}": PLACES[i][k] for i in range(1, 4) for k, c in enumerate("xy")}
METRO = {
    "metro lupad 1": dict(ONE, brain=0),
    "metro leash 1": ONE | RUNNERS["leash"],
    "metro short 1": ONE | RUNNERS["short"],
    "metro long 1": ONE | RUNNERS["long"],
    "metro silent 1": ONE | RUNNERS["silent"],
    "metro car 1": ONE | RUNNERS["long"] | dict(meet=1),
    "metro lupad 4": dict(FOUR, brain=0),
    "metro leash 4": FOUR | RUNNERS["leash"],
    "metro long 4": FOUR | RUNNERS["long"],
} | {f"metro long {d} {n}": dict(o, drones=d) | RUNNERS["long"] for d in (12, 48) for n, o in ((1, ONE), (4, FOUR))}
SEEDS = range(101, 109)
RAW, FLOOD, PROGRAM = ROOT / "build/metro/metro.raw", ROOT / "build/metro/metro_tino.bin", ROOT / "build/metro_brain"
H = 901


def metro(name, seed):
    o = dict(mix=0, airport=1, hours=58) | METRO[name]
    a = [str(PROGRAM), str(RAW), str(FLOOD), str(seed), "1"] + [f"{k}={v}" for k, v in sorted(o.items())]
    return a, ROOT / "build/replay" / (
        "metro_" + hashlib.md5((name + str(seed) + hashlib.md5(PROGRAM.read_bytes()).hexdigest()).encode()).hexdigest()
    )


def read(name, seed):
    a, k = metro(name, seed)
    if not k.exists():
        r = subprocess.run(a, capture_output=True, text=True, check=True)
        k.write_text(r.stdout + "#" + r.stderr)
    v = k.read_text().split("#")[0].strip().split(",")
    n = 8 + 3 * (H + 1)
    h = np.cumsum(np.array(v[8:n], float).reshape(3, H + 1)[2])
    return [
        round(100 * float(v[n]), 1),
        round(100 * float(h[419] / h[-1]), 1),
        round(100 * float(h[-2] / h[-1]), 1),
        float(v[3]),
        float(v[5]),
    ]


if __name__ == "__main__":
    if "list" in sys.argv:
        for n in EXTRA:
            for t in TOWNS:
                for p in parts(n, t):
                    a, k = job(**p)
                    k.exists() or print(
                        k.name, 60 if t == "cebu" else 30, *(Path(x).name if "/" in x else x for x in a), sep="\t"
                    )
        for s in SEEDS:
            for n in METRO:
                a, k = metro(n, s)
                k.exists() or print(k.name, 100, *(Path(x).name if "/" in x else x for x in a), sep="\t")
        raise SystemExit
    f = HERE / "extra.json"
    if "run" in sys.argv:
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda j: read(*j), [(n, s) for n in METRO for s in SEEDS]))
        f.write_text(
            json.dumps(
                {n: {t: one((n, t)) for t in TOWNS} for n in EXTRA}
                | {n: {str(s): read(n, s) for s in SEEDS} for n in METRO},
                indent=0,
            )
        )
    r = json.loads(f.read_text())
    for n in EXTRA:
        v = [r[n][t] for t in TOWNS]
        print(
            f"{n:12} {number(r, n):6.1f}  wrong {100 * sum(x['wrong2'] for x in v) / max(1, sum(x['called2'] for x in v)):.0f}% missed {100 * sum(x['missed2'] for x in v) / sum(x['flooded'] for x in v):.0f}%  bad {sum(x['bad'] for x in v):.0f}"
        )
    for n in METRO:
        a = np.array(list(r[n].values()))
        print(
            f"{n:16} by 5 p.m. {a[:, 0].mean():3.0f}%, next day 5 p.m. {a[:, 1].mean():3.0f}%, ever {a[:, 2].mean():3.0f}%, {a[:, 3].mean():.0f} flights, broken rules {a[:, 4].sum():.0f}"
        )
