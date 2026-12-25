import sys, os

os.environ["BATCH"] = "build/batch2"
sys.path.insert(0, "scripts")
from lab import *

T = {0: dict(block=1), 1: dict(block=8, lease=7200), 2: dict(block=8, lease=7200, bundle=2, disc=0.99)}
S = range(9201, 9261)
C = [(l, k) for k in (0, 3, 6) for l in (0.08, 0.6, 0.8, 0.9, 0.95, 0.99, 1)]


def show(name, st, **kw):
    o, _ = run([job(st, s, tuned=T, loss=l, ndead=k, **kw) for l, k in C for s in S], workers=2)
    o = o.reshape(len(C), len(S), -1)
    r = {m: (100 * o[:, :, COL[f"hands{m}"]] / TOT_WET).mean(1) for m in (60, 120, 180)}
    v = [" ".join(f"{x:5.1f}" for x in r[120][i * 7 : i * 7 + 7]) for i in range(3)]
    print(
        name.ljust(32),
        f"{np.mean([r[m] for m in r]):5.1f}  ",
        " | ".join(v),
        "  180m 0 lost:",
        " ".join(f"{x:5.1f}" for x in r[180][:7]),
        flush=True,
    )


print(" " * 32, "  avg    loss 8,60,80,90,95,99,100% at 120 min: none lost | 3 lost | 6 lost")
show("zones", 0)
show("nearest", 1)
show("bidding", 2)
for dz in (0.02, 0.04, 0.06):
    for pr in (3, 6, 12):
        for h in (0.6, 0.7):
            show(
                f"careful dead {dz} prior {pr} home {h}",
                3,
                block=8,
                lease=7200,
                bundle=2,
                disc=0.99,
                home=h,
                trust0=0.15,
                trust1=0.3,
                prior=pr,
                deadat=dz,
            )
