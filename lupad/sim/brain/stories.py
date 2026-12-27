"""The stories for the page: one afternoon in a few towns, the same storm and the same kind of luck, once with Lupad and once with drones that think.
python3 stories.py <out folder> <town> ...        Writes <town>.json. Takes, of the seeds 5001 to 5040, the one whose times lie closest to the middle for both."""

import json, os, struct, subprocess, sys
from pathlib import Path
import numpy as np
from extra import RUNNERS
from race import go
from replay import ROOT, TOWNS, pct, ready

END = 180 * 60
# name on the page: the runner. Nobody checks: with the eye that was measured
SHOW = {"lupad": "lupad", "long": "long", "silent": "silent", "alone": "alone good"}
exe = ROOT / "build/tale"
src = [ROOT / "sim/brain/tale.c", ROOT / "core/brain.c", ROOT / "core/century.c"]
if not exe.exists() or exe.stat().st_mtime < max(s.stat().st_mtime for s in src):
    flags = "-O3 -march=x86-64-v3 -static -w -fno-math-errno -ffp-contract=off".split()
    subprocess.check_call(
        [
            "gcc",
            *flags,
            "-I",
            str(ROOT / "core"),
            '-DLUPAD="../sim/brain/tale.c"',
            "-o",
            str(exe),
            str(ROOT / "core/century.c"),
            "-lm",
        ]
    )


def tell(town, name, seed):
    a, f = ready(town, "tino")
    o = dict(mix=0, drones=12 if town == "cebu" else 4, airport=1, hours=58) | RUNNERS[name]
    t = Path(f"/tmp/tale_{town}_{name.replace(' ', '_')}.txt")
    subprocess.run(
        [str(exe), str(a), str(f), str(seed), "1"] + [f"{k}={v}" for k, v in o.items()],
        env=dict(os.environ, TALE=str(t)),
        capture_output=True,
        check=True,
    )
    return t.read_text().splitlines()


def story(lines, nd):
    """tracks: per drone, flights as [seconds, x, y, ...]. routes: per drone [seconds, squares ...]. talks: per pair, seconds. heard, wrong: seconds per square"""
    s = dict(tracks=[[] for _ in range(nd)], routes=[[] for _ in range(nd)], talks={}, lost=[])
    for l in lines:
        k, *v = l.split()
        if k == "F":
            c, t0, secs, lost, cut, n = map(float, v[:6])
            if t0 > END:
                continue
            p = np.array(v[6:], float).reshape(-1, 4)
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
            t = t0 + 20 + (secs - 55) * d / max(1, d[-1])
            if cut or lost:  # the rest of the way is a straight line home
                t = t0 + 20 + d / 11
            q = (
                [int(t0), *p[0, :2]]
                + [x for a, b in zip(t, p) for x in (a, *b[:2])]
                + ([] if lost else [t0 + secs, *p[0, :2]])
            )
            s["tracks"][int(c)].append([int(round(x)) for x in q])
            s["routes"][int(c)].append([int(t0), "p", *[int(x) for x in p[:, :2].ravel()]])
        elif k == "U" and float(v[1]) < END:
            s["tracks"][int(v[0])].append([int(float(x)) for x in v[1:4]])
        elif k == "P" and s["tracks"][int(v[0])] and float(v[1]) < END + 1500:
            s["tracks"][int(v[0])][-1] += [int(float(x)) for x in v[1:4]]
        elif k == "R" and float(v[1]) < END:
            s["routes"][int(v[0])].append([int(float(v[1])), *map(int, v[3:])])
        elif k == "T" and float(v[2]) < END:
            a, b = sorted(map(int, v[:2]))
            s["talks"].setdefault(f"{a},{b}", []).append(int(float(v[2])))
        elif k == "X" and float(v[1]) < END:
            s["lost"].append([int(v[0]), int(float(v[1]))])
        elif k == "K":
            q = np.array(v[1:], float).reshape(-1, 8)
            s["heard"] = [int(min(x, 1e6)) for x in q[:, 4]]
            sq = q
        elif k == "C":
            s["wrong"] = {i: int(float(x)) for i, x in enumerate(v[1:]) if float(x) < END}
    return s, sq


def flooded(town, n):
    """1 for every street piece of the job that was under water."""
    a, f = (x.read_bytes() for x in ready(town, "tino"))
    npc, no, ns = struct.unpack("<3i", a[:12])
    at = 24 + 18 * npc + 6 * 120 * 140 + 16 * no + 13 * ns
    nr = struct.unpack("<i", a[at : at + 4])[0]
    ro = np.frombuffer(a, "<i4", nr, at + 4 + 17 * nr)
    hours = struct.unpack("<3i", f[:12])[2]
    wp = np.frombuffer(f, "u1", nr, 28 + 16 * hours)
    w = np.zeros(n, "u1")
    w[ro[ro >= 0]] = wp[ro >= 0]
    return w


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for town in sys.argv[2:]:
        nd = 12 if town == "cebu" else 4
        # the seed nearest to the middle: minutes to 50 and 85 of 100, against their medians
        far = np.zeros(40)
        for n in ("lupad", "long"):
            t = np.array(
                [
                    [min(400, pct(list(go(town, 1, seed, **RUNNERS[n]).values())[0]["h"][2], q)) for q in (0.5, 0.85)]
                    for seed in range(5001, 5041)
                ]
            )
            far += np.abs(np.log(np.maximum(t, 1) / np.median(t, 0))).sum(1)
        seed = 5001 + int(far.argmin())
        a, _ = ready(town, "tino")
        b = a.read_bytes()
        npc, no, ns = struct.unpack("<3i", b[:12])
        pc = np.frombuffer(b, "<f4", 4 * npc, 24).reshape(-1, 4)
        pk = np.frombuffer(b, "u1", npc, 24 + 17 * npc)
        res = dict(town=TOWNS[town][1], seed=seed, drones=nd, stories={})
        for n, run in SHOW.items():
            res["stories"][n], sq = story(tell(town, run, seed), nd)
        nq = len(sq)
        at = {(int(x // 120), int(y // 120)): i for i, (x, y) in enumerate(sq[:, :2])}
        mid = (pc[:, :2] + pc[:, 2:]) / 2
        res["squares"] = [int(round(x)) for x in sq[:, :2].ravel()]
        res["shut"] = [
            int(w > 0) for w in sq[:, 7]
        ]  # a drone may not fly there: airport, towers. They count for nobody
        fl = flooded(town, npc)
        keep = pk < 4
        res["streets"] = [
            [int(round(x)) for x in p] + [at.get((int(m[0] // 120), int(m[1] // 120)), -1), int(w)]
            for p, m, w in zip(pc[keep], mid[keep], fl[keep])
        ]
        (out / f"{town}.json").write_text(json.dumps(res, separators=(",", ":")))
        print(town, "seed", seed, (out / f"{town}.json").stat().st_size)
