"""A second, separate simulator for fixed zones, written from the rules and not from the C code.

It uses continuous time and no radio. If the C core counts flying time, batteries and turns correctly,
both must land close to each other. Only the slices, speeds and launch delays are read from the C core.
"""

import ctypes, struct, sys, math
import numpy as np

L = ctypes.CDLL("work/swarm.so")
L.map_ptr.restype = ctypes.c_void_p
L.par.restype = ctypes.POINTER(ctypes.c_double)
L.view.restype = ctypes.c_void_p
raw = open("data/cebu_map.bin", "rb").read()
ctypes.memmove(L.map_ptr(), raw, len(raw))
NC = L.map_load()
a = np.frombuffer(raw[20 : 20 + 5 * NC], "u1").reshape(5, NC).astype(int)
P = np.c_[(a[0] + 0.5) * 100, (a[1] + 0.5) * 100]
wet = a[3]
TW = wet.sum()
SITES = np.array([[1750, 1550], [4950, 2850], [6950, 8450], [10350, 5650]], float)


def arr(what, i, n, t):
    return np.ctypeslib.as_array(ctypes.cast(L.view(0, what, i), ctypes.POINTER(t)), (n,)).copy()


rows = []
for seed in range(1, 11):
    L.defaults(0, 0)
    p = L.par(0)
    p[1] = seed
    p[3] = 1.0
    L.sim_init(0)
    zone = arr(11, 0, NC, ctypes.c_int)
    rng_seed = seed
    # speeds and launch delays: watch the C core launch each drone, and time its first straight metres
    L.sim_step(0, 10800)
    c_hands = [arr(10, 1, 361, ctypes.c_int)[m] / TW for m in (60, 120, 180)]
    L.sim_init(0)
    x0 = arr(0, 0, 12, ctypes.c_double)
    up = np.full(12, -1)
    v = np.zeros(12)
    lx, ly = arr(0, 0, 12, ctypes.c_double), arr(1, 0, 12, ctypes.c_double)
    for t in range(1, 400):
        L.sim_step(0, 1)
        st = arr(2, 0, 12, ctypes.c_int)
        x, y = arr(0, 0, 12, ctypes.c_double), arr(1, 0, 12, ctypes.c_double)
        v = np.maximum(v, np.hypot(x - lx, y - ly))
        lx, ly = x, y
        for i in range(12):
            if up[i] < 0 and st[i] == 1:
                up[i] = t
    ground = {}  # square -> time a crew first has it
    for i in range(12):
        own = np.flatnonzero(zone == i)
        d_home = np.sqrt(((P[own][:, None] - SITES) ** 2).sum(2))
        near = d_home.min(1)
        left = np.ones(len(own), bool)
        t, pos = float(up[i]), SITES[i % 4].copy()
        while t < 10800:
            batt, hd, got = 1500.0, None, []
            while True:  # one flight
                k = np.flatnonzero(left & (2 * near / v[i] + 130 <= 1500))
                if not len(k):
                    break
                q = P[own[k]] - pos
                d = np.hypot(q[:, 0], q[:, 1])
                turn = 0 if hd is None else 2 * (1 - (q @ hd) / np.maximum(d, 1e-9))
                j = int(np.argmin(d + v[i] * turn))
                lost = 0 if hd is None else float(turn[j])
                fly = max(0.0, d[j] - 14) / v[i]  # a square is caught about 14 m early
                if fly + lost + near[k[j]] / v[i] + 122 > batt:
                    break
                hd = q[j] / d[j] if d[j] > 1e-6 else hd
                pos = pos + (0 if hd is None else hd * max(0.0, d[j] - 14))
                t += fly + lost
                batt -= fly + lost
                left[k[j]] = False
                got.append(own[k[j]])
            s = np.hypot(*(SITES - pos).T)
            g = int(s.argmin())
            t += s[g] / v[i]
            pos = SITES[g].copy()
            for c in got:
                ground.setdefault(c, t)
            if not got and not (left & (2 * near / v[i] + 130 <= 1500)).any():
                break
            t += 300
    mine = [sum(wet[c] for c, q in ground.items() if q <= m * 60) / TW for m in (60, 120, 180)]
    rows.append(c_hands + mine)
    print(
        "seed",
        seed,
        "C core",
        *(f"{100 * q:.1f}" for q in c_hands),
        "| second simulator",
        *(f"{100 * q:.1f}" for q in mine),
    )
r = 100 * np.array(rows).mean(0)
print("average: C core", r[:3].round(1), "second simulator", r[3:].round(1), "difference", (r[3:] - r[:3]).round(1))
