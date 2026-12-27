"""The drones with a brain of their own against Lupad: same towns, same flood, same bad luck.
python3 race.py <runs> <towns or practice / exam / all> <name=value ...> [-- <name=value ...> ...]        every group of settings behind a -- is one runner"""

import hashlib, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "sim/century"))
from replay import H, WORK, evening, ever, hm, ready, times

EXE = Path(os.environ.get("EXE", ROOT / "build/brain"))
PRACTICE = ["talisay", "minglanilla", "naga", "compostela"]
EXAM = ["consolacion", "liloan", "mandaue", "cebu"]
NEW = ["lapulapu", "cordova", "danao", "sanfernando", "carcar"]
SUMS = "wrong1 wrong2 missed1 missed2 called1 called2 loops turns looks km left landed elsewhere alone close flat lost flew flooded".split()


code_ = {}


def job(town, runs=40, first=5001, flood="tino", exe=EXE, **o):
    """What to start for one replay, and the file for what it says."""
    a, f = ready(town, flood)
    o = dict(dict(mix=0, drones=12 if town == "cebu" else 4, airport=1, hours=58), **o)
    args = [str(exe), str(a), str(f), str(first), str(runs)] + [f"{k}={v}" for k, v in sorted(o.items())]
    if (exe, town, flood) not in code_:
        code_[exe, town, flood] = hashlib.md5(Path(exe).read_bytes() + a.read_bytes() + f.read_bytes()).hexdigest()
    return args, WORK / ("brain_" + hashlib.md5((" ".join(args[1:]) + code_[exe, town, flood]).encode()).hexdigest())


def add(rs):
    """Several runs of the same storm as one."""
    out = {}
    for i in rs[0]:
        v = [r[i] for r in rs]
        out[i] = {
            k: (
                sum(x[k] for x in v)
                if k in ("h", "whole", "bad")
                else x0
                if k in ("n", "near")
                else float(np.mean([x[k] for x in v]))
            )
            for k, x0 in v[0].items()
        }
    return out


def go(town, runs=40, first=5001, flood="tino", exe=EXE, **o):
    """One replay. Adds to what replay.run() gives: wrong and missed calls of the command post, second looks, and so on, for an average operation."""
    args, key = job(town, runs, first, flood, exe, **o)
    if not key.exists():
        r = subprocess.run(args, capture_output=True, text=True, check=True)
        key.with_suffix(".tmp").write_text(r.stdout + "#" + r.stderr)
        key.with_suffix(".tmp").rename(key)
    csv, err = key.read_text().split("#", 1)
    out = {}
    for l in csv.splitlines():
        v = l.split(",")
        n = 8 + 3 * (H + 1)
        out[int(v[0])] = dict(
            n=int(v[1]),
            near=float(v[2]),
            flights=float(v[3]),
            twice=float(v[4]),
            bad=float(v[5]),
            quiet=float(v[7]),
            h=np.array(v[8:n], float).reshape(3, H + 1),
            dusk=float(v[n]),
            whole=np.array(v[n + 1 :], float),
        )
    for l in err.splitlines():
        if l.startswith("B "):
            v = l.split()
            out[int(v[1])].update(zip(SUMS, map(float, v[2:])))
    return out


def many(jobs):
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        return list(ex.map(lambda j: go(j[0], **j[1]), jobs))


def score(rs):
    """One number for tuning: the geometric mean of p50, p85 and p99 over the towns, in minutes. What is never known counts as twelve hours."""
    return float(np.exp(np.mean([np.log(min(720, x)) for r in rs for x in times(r)])))


def line(r):
    t = times(r)
    v = list(r.values())
    s = f"{hm(t[0]):>5} {hm(t[1]):>5} {hm(t[2]):>5} {100 * evening(r):4.0f}% {100 * ever(r):4.0f}% {np.mean([x['flights'] for x in v]):4.0f}"
    if "wrong1" in v[0]:
        c = sum(x["called2"] for x in v)
        s += (
            f"  wrong {100 * sum(x['wrong2'] for x in v) / max(1, c):4.1f}% missed {100 * sum(x['missed2'] for x in v) / sum(x['flooded'] for x in v):4.1f}%  again {np.mean([x['loops'] for x in v]):4.0f} turns {np.mean([x['turns'] for x in v]):4.0f} left {np.mean([x['left'] / max(1, x['landed']) for x in v]):.2f}"
            + (
                f" elsewhere {np.mean([x['elsewhere'] for x in v]):.0f}, {np.mean([x['alone'] for x in v]):.2f} alone"
                if any(x["elsewhere"] for x in v)
                else ""
            )
        )
        s += f"  close {100 * sum(x['close'] for x in v) / max(1, sum(x['flew'] for x in v)):.1f}%"
    b = sum(x["bad"] for x in v)
    return s + (f"  BROKEN RULES {b:.0f}" if b else "")


if __name__ == "__main__":
    runs, towns, quiet = int(sys.argv[1]), sys.argv[2], sys.argv[3] == "score"
    towns = dict(practice=PRACTICE, exam=EXAM, new=NEW, all=PRACTICE + EXAM + NEW).get(towns) or towns.split(",")
    groups, g = [], []
    for x in sys.argv[3 + quiet :] + ["--"]:
        if x == "--":
            groups.append(g)
            g = []
        else:
            g.append(x.split("="))
    jobs = [(t, dict(runs=runs, **dict(g))) for t in towns for g in groups]
    res = many(jobs)
    i = 0
    for t in towns:
        for g in groups:
            quiet or print(f"{t:12}", line(res[i]), " ", " ".join("=".join(x) for x in g))
            i += 1
    if len(towns) > 1:
        for j, g in enumerate(groups):
            print(f"score {score(res[j :: len(groups)]):6.1f}  ", " ".join("=".join(x) for x in g))
