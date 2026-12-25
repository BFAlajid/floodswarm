"""Try planner settings on practice seeds. python3 sim/tune.py"""

import subprocess, sys, itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

R = Path(__file__).resolve().parent.parent


def run(area, first, n, **kw):
    o = subprocess.run(
        [str(R / "build/batch"), str(R / f"build/{area}.raw"), str(first), str(n)]
        + [f"{k}={v}" for k, v in kw.items()],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return np.array([[float(x) for x in l.split(",")] for l in o.splitlines()])


K, P, O = slice(8, 16), slice(16, 20), 20  # known every half hour, command post every hour, then OUT


def many(jobs):
    with ThreadPoolExecutor(2) as ex:
        return list(ex.map(lambda j: run(**j), jobs))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    cases = [("north", 500), ("south", 2000), ("city", 2000), ("north", 2000), ("city", 500)]
    base = many([dict(area=a, first=920001, n=n, range=r) for a, r in cases])
    show = lambda t, d, m: print(
        f"{t:34s}",
        " ".join(f"{(x[x[:, 1] == m][:, K].mean(0)[[1, 3, 5, 7]] * 100).round(1)}" for x in d),
        f"mean {np.mean([x[x[:, 1] == m][:, K].mean() for x in d]) * 100:.2f}  post {np.mean([x[x[:, 1] == m][:, P].mean() for x in d]) * 100:.2f}",
        flush=True,
    )
    print("cases:", cases, "| shares known at 1, 2, 3, 4 h")
    show("planner (now)", base, 0)
    show("same slices, no sharing", base, 1)
    show("every pilot alone", base, 2)
    show("paper slices flown by eye", base, 3)
    for kw in [
        dict(fresh=1),
        dict(fresh=0.6),
        dict(fresh=0.35),
        dict(fresh=0.2),
        dict(fresh=0.05),
        dict(stale=0.02),
        dict(stale=0.1),
    ]:
        show(str(kw), many([dict(area=a, first=920001, n=n, range=r, modes=1, **kw) for a, r in cases]), 0)
