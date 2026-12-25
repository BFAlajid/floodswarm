import sys, os, json

os.environ["BATCH"] = "build/batch3"
sys.path.insert(0, "scripts")
from lab import *

T = {int(k): v for k, v in json.load(open("data/tuned.json"))["best"].items()}
S = range(9301, 9317)
C = [(l, k) for k in (0, 3, 6) for l in (0.08, 0.6, 0.9)]


def show(name, st, **kw):
    o, _ = run([job(st, s, tuned=T, loss=l, ndead=k, **kw) for l, k in C for s in S], workers=2)
    g = lambda c, m, t: 100 * o[:, COL[f"{c}{m}"]].mean() / t
    a = [g("hands", m, TOT_WET) for m in (60, 120, 180)]
    h = [g("hands_hard", m, TOT_HARD) for m in (60, 120, 180)]
    print(
        name.ljust(40),
        "all flooded 1/2/3h",
        " ".join(f"{x:5.1f}" for x in a),
        f"avg {np.mean(a):5.1f}",
        "| over 0.5 m",
        " ".join(f"{x:5.1f}" for x in h),
        f"avg {np.mean(h):5.1f}",
        flush=True,
    )


which = sys.argv[1:] or ["0", "1", "2", "3"]
if "0" in which:
    show("zones", 0)
    for n in (100, 150, 250):
        for r in (150, 400, 1500):
            show(f"zones near {n} river {r}", 0, near=n, river=r)
if "1" in which:
    show("nearest", 1)
    for r in (150, 400, 1500):
        show(f"nearest near 150 river {r}", 1, near=150, river=r)
if "3" in which:
    show("careful", 3)
    for b in (4, 6, 8):
        for n in (100, 150, 250):
            for r in (2, 5):
                show(f"careful block {b} near {n} river {r}", 3, block=b, near=n, river=r)
