"""Thousands of random flights, each checked against the rules a pilot has to keep.   python3 test/core_test.py [flights per area]"""

import sys, time

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "tools"))
from core import *
from pyproj import Transformer

N = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
rng = np.random.default_rng(11)
num("nd").value = 1
total = bad = 0
t0 = time.time()
worst = {}


def fail(why, *a):
    global bad
    bad += 1
    print("FAIL", why, *a) if bad < 20 else None


# Mactan airport as others publish it: PilotNav, SkyVector, SKYbrary, and the data sheet of the airport authority itself. Nothing may fly within 10 km of any of them without written leave.
ARPS = [(10.3093, 123.9797), (10.3075, 123.9795), (10.30889, 123.98111), (10.31333, 123.98278)]
utm = Transformer.from_crs(4326, 32651, always_xy=True)
for a in ("north", "south", "city", "mactan", "danao", "carcar"):
    h = load(a)
    ns = num("ns").value
    o = h["airport"]
    for lat, lon in ARPS:  # the planner adds 400 m to the circle, and a way home may use 100 of them
        x, y = utm.transform(lon, lat)
        if np.hypot(h["box"][0] + o["x"] - x, h["box"][1] + o["y"] - y) + 10000 > o["r"] + 300:
            fail("the airport circle is not where the airport is", a)
    high = samples = 0
    for i in range(N):
        if i % 60 == 0:
            size, air = float(rng.choice([60, 80, 100, 120])), int(rng.integers(2))
            agl = float(rng.choice([70, 85, 95, 105, 115]))
            n = setup(size=size, airport=air, wx=rng.uniform(-7, 7), wy=rng.uniform(-7, 7), agl=agl)
            ok = np.flatnonzero(OKS[:ns])
            if not len(ok) and not air:  # every street of this map lies inside the circle
                if (WHY[:n] == 0).any():
                    fail("a square is open and no spot is", a)
                n = setup(size=size, airport=1, wx=rng.uniform(-7, 7), wy=rng.uniform(-7, 7), agl=agl)
                ok = np.flatnonzero(OKS[:ns])
                air = 1
            px, py = SP[:ns].T
            far = np.hypot(px - G[6], py - G[7]) >= G[8]
            if not air and (~far & (OKS[:ns] == 1)).any():
                fail("spot inside the airport circle")
        SKIP[:n] = rng.random(n) < rng.choice([0, 0.3, 0.8, 0.97])
        SLICE[:n] = rng.integers(0, 2, n) if rng.random() < 0.3 else 0
        reach, use, cap = (
            float(rng.choice([300, 500, 1000, 2000, 4000])),
            float(rng.uniform(400, 2200)),
            float(rng.choice([0, 0, 30, 99, 200])),
        )
        away = float(rng.choice([1, 1, 0.1, 0]))
        film = int(rng.integers(2))
        drone(
            0,
            film=film,
            speed=float(rng.uniform(5, 15)),
            up=float(rng.uniform(2, 6)),
            down=float(rng.uniform(1.5, 5)),
            use=use,
            range=reach,
            agl=agl,
            stop=0 if film else float(rng.choice([0, 0, 1, 2])),
            cap=cap,
        )
        G[14] = rng.integers(2)
        s0 = int(rng.choice(ok)) if rng.random() < 0.8 else -1
        T = L.plan_next(0, s0, away, int(rng.random() < 0.15))
        m, s = num("nR").value, num("plan_spot").value
        if T <= 0:
            continue
        total += 1
        r = R[:m]
        if T > use + 1e-6:
            fail("over the battery plan", T, use)
        if len(set(r.tolist())) != m:
            fail("a square twice")
        if SKIP[r].any() or WHY[r].any():
            fail("a square already done or not allowed")
        if away == 0 and (SLICE[r] != 0).any():
            fail("left its own slice")
        w = W3[: num("nW").value]
        kept = (
            np.flatnonzero(KEEP[: len(w)]) if film else np.arange(len(w))
        )  # a film flight sends only its bends to the drone
        if cap and len(kept) > cap:
            fail("too many points for the app", m, cap)
        if film:  # and the points left out must lie on the lines between them
            if kept[0] != 0 or kept[-1] != len(w) - 1:
                fail("film path does not start and end at the spot")
            for e, f in zip(kept[:-1], kept[1:]):
                d = w[f, :2] - w[e, :2]
                l = np.hypot(*d)
                v = w[e + 1 : f]
                if len(v) and (
                    l < 1
                    or (abs((v[:, 0] - w[e, 0]) * d[1] - (v[:, 1] - w[e, 1]) * d[0]) / l).max() > 4.01
                    or abs(w[e, 2] + (w[f, 2] - w[e, 2]) * (((v[:, :2] - w[e, :2]) @ d) / l**2) - v[:, 2]).max() > 1.51
                ):
                    fail("a bend is missing", a, i)
        if not OKS[s]:
            fail("take-off spot not allowed")
        if G[14] == 0 and s0 >= 0 and s != s0:
            fail("moved without leave")
        if np.hypot(QX[r] - SP[s, 0], QY[r] - SP[s, 1]).max() > reach + 1:
            fail("out of range")
        if w[:, 2].min() < SG[s] + 4.9:
            fail("below the take-off height", a, i, w[:, 2].min() - SG[s])
        if num("nW").value >= MAXW or (w[:, 3] == 1).sum() != m:
            fail("path does not hold every square")
        if (np.diff(RT[:m]) < 0).any() or RT[m - 1] > T:
            fail("times out of order")
        OUT[:] = 0
        L.check(s)
        o = dict(zip(O_, OUT))
        samples += num("plan_dist", C.c_double).value / 40
        high += o["BADHIGH"]
        for k, v in (
            ("BADAIR", "inside the airport circle"),
            ("BADTOWER", "through a tall building"),
            ("BADLOW", "under 20 m above ground or roofs"),
            ("BADHOME", "way home too low, or through the airport circle"),
            ("BADLINK", "behind a hill, out of sight of the remote"),
        ):
            if o[k]:
                fail(v, a, i)
        k = np.linspace(0, len(w) - 1, 12).astype(int)
        hh = num("plan_home", C.c_double).value  # straight home from anywhere on the path, at the planned height
        for j in k:
            q = np.linspace(0, 1, 40)[:, None]
            p = w[j, :2] * (1 - q) + SP[s] * q
            hi = HI[np.clip(p[:, 1] // 100, 0, 139).astype(int), np.clip(p[:, 0] // 100, 0, 119).astype(int)].max()
            if hh < hi + 20:
                fail("way home too low", a, i, hh, hi)
    worst[a] = f"{high:.0f} of {samples:.0f} path samples higher than the 120 m cap allows"
print(f"{total} flights checked in {time.time() - t0:.0f} s, {bad} rule breaks")
[print(" ", k, v) for k, v in worst.items()]
sys.exit(bad > 0)
