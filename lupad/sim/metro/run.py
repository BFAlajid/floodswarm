"""Typhoon Tino over all of Metro Cebu, with every crew leaving by car from one place, or from a few: how soon would the command post have known the flooded streets?
python3 sim/metro/run.py [seconds]        eight replays for every line, about a minute each on one core. Stop and go on at will: what is done stays in build/metro/runs.
Writes sim/metro/results.json. For every seed: share known by 5 p.m. of the first day, by 5 p.m. of the next day, ever; minutes of daylight until 50, 85 and 99 of 100 are known (-1: never); flights; broken rules."""

import gzip, hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build/metro"
H = 901  # steps of two minutes in the clock of this build
FIRST, SECOND = 180, 840  # minutes of daylight: 2 to 5 p.m., and with 6 a.m. to 5 p.m. of the next day
# metres on the map: the Provincial Capitol, a college in Talisay, a chapel square in Consolacion, the coast road of Talisay
PLACES = [(36063, 30001), (28641, 23586), (43094, 37699), (29683, 21204)]
HALL = dict(hallx=PLACES[0][0], hally=PLACES[0][1])
base = lambda n: HALL | {f"b{i}{c}": PLACES[i][k] for i in range(1, n) for k, c in enumerate("xy")}
SEEDS = range(101, 109)
LINES = {f"tino {d} {b}": ("tino", dict(drones=d, **base(b))) for d, b in ((12, 1), (24, 1), (48, 1), (12, 4))}
LINES |= {f"tino {d} {b}": ("tino", dict(drones=d, **base(b))) for d, b in ((24, 2), (24, 4), (48, 4))}
LINES |= {
    "tino 4 1": ("tino", dict(drones=4, **HALL)),
    "tino 24 0": ("tino", dict(drones=24)),  # every crew already stands at its first take-off spot
    "morning 24 1": ("morning", dict(drones=24, **HALL)),  # nobody flies before 7 a.m. of the next day
    "morning 24 4": ("morning", dict(drones=24, **base(4))),
    "tino told 24 1": ("tino", dict(drones=24, told=1, **HALL)),  # somebody knows every closed road at the start
    "tino told 24 4": ("tino", dict(drones=24, told=1, **base(4))),
}


def ready():
    """The program and the map as plain files."""
    OUT.mkdir(parents=True, exist_ok=True)
    for f in ("metro.raw", "metro_tino.bin", "metro_morning.bin"):
        if not (OUT / f).exists():
            (OUT / f).write_bytes(gzip.decompress((HERE / f"data/{f}.gz").read_bytes()))
    exe, src = OUT / "century", [ROOT / "core/century.c", ROOT / "core/lupad.c"]
    if not exe.exists() or (all(s.exists() for s in src) and exe.stat().st_mtime < max(s.stat().st_mtime for s in src)):
        flags = "-O3 -march=native -fno-math-errno -ffp-contract=off -DMETRO -DH=901 -mcmodel=large".split()
        subprocess.check_call(["gcc", *flags, "-o", str(exe), str(src[0]), "-lm"])
    return exe


def one(exe, flood, seed, o):
    """One replay, as the numbers of core/century.c."""
    o = dict(mix=0, airport=1, hours=58, info=1) | o
    a = [str(OUT / "metro.raw"), str(OUT / f"metro_{flood}.bin"), str(seed), "1"] + [f"{k}={o[k]}" for k in sorted(o)]
    key = OUT / "runs" / hashlib.md5((" ".join([flood, *a[2:]]) + MAP).encode()).hexdigest()
    if not key.exists():
        key.parent.mkdir(exist_ok=True)
        t = subprocess.run([str(exe), *a], capture_output=True, text=True, check=True).stdout
        key.with_suffix(".tmp").write_text(t)
        key.with_suffix(".tmp").rename(key)
    v = key.read_text().strip().split(",")
    n = 8 + 3 * (H + 1)
    h = np.cumsum(np.array(v[8:n], float).reshape(3, H + 1)[2])  # when the command post hears of it
    known = lambda minutes: round(100 * float(h[minutes // 2 - 1] / h[-1]), 1)

    def after(q):
        t = h[-1] * q
        if t > h[-2]:
            return -1
        i = int(np.searchsorted(h, t))
        a = h[i - 1] if i else 0
        return round(2 * (i + (t - a) / max(1e-9, h[i] - a)))

    ever = round(100 * float(h[-2] / h[-1]), 1)
    return [round(100 * float(v[n]), 1), known(SECOND), ever, *map(after, (0.5, 0.85, 0.99)), float(v[3]), float(v[5])]


if __name__ == "__main__":
    stop = time.time() + float(sys.argv[1]) if len(sys.argv) > 1 else float("inf")
    exe = ready()
    MAP = hashlib.md5((OUT / "metro.raw").read_bytes()).hexdigest()
    jobs = [(k, s) for s in SEEDS for k in LINES]
    go = lambda j: one(exe, LINES[j[0]][0], j[1], LINES[j[0]][1]) if time.time() < stop else None
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        done = {j: r for j, r in zip(jobs, ex.map(go, jobs)) if r}
    print(f"{len(done)} of {len(jobs)} replays")
    if len(done) == len(jobs):
        out = {k: {str(s): done[k, s] for s in SEEDS} for k in LINES}
        (HERE / "results.json").write_text(json.dumps(out, indent=0))
        for k, v in out.items():
            a = np.array(list(v.values()))
            print(
                f"{k:16s} {a[:, 0].mean():3.0f}% {a[:, 1].mean():3.0f}% {a[:, 2].mean():3.0f}%, {a[:, 7].sum():.0f} broken rules"
            )
