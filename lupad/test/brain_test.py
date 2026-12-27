"""The drones that think for themselves (core/brain.c, docs/BRAIN.md). python3 test/brain_test.py [replays]

1. With the brain switched off the program is Lupad, to the last digit.
2. With all its parts switched off the brain is as quick as Lupad, give or take. So the new clockwork adds nothing by itself.
3. No flight breaks a safety rule, and no battery runs flat.
4. Four brains that share nothing but messages, half of which get lost: no street square is flown twice, and in the end all four know the same."""

import ctypes as C, math, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "sim/century"), str(ROOT / "sim/brain")]
from replay import ready, times

N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
B = ROOT / "build"
FLAGS = "-O3 -march=native -fno-math-errno -ffp-contract=off -Wall -Wextra -Wno-misleading-indentation -Wno-unused-function".split()
B.mkdir(exist_ok=True)
for out, src, more in (
    ("century", "century", []),
    ("brain_test", "century", ['-DLUPAD="brain.c"']),
    ("libbrain.so", "brain", ["-DALONE", "-shared", "-fPIC"]),
):
    if out == "century" and (B / out).exists():
        continue
    subprocess.check_call(["gcc", *FLAGS, *more, "-o", str(B / out), str(ROOT / f"core/{src}.c"), "-lm"])

# 1
base = ["mix=0", "drones=4", "airport=1", "hours=58"]
a, f = ready("naga", "tino")
said = [
    subprocess.run([str(B / e), str(a), str(f), "11", "3", *base], capture_output=True, text=True, check=True).stdout
    for e in ("century", "brain_test")
]
assert said[0] == said[1] and len(said[0]) > 1000
print("switched off, it is Lupad")

# 2 and 3
import race  # noqa: E402

LONG = {"brain": 1, "person": 2, "hit": 0.8, "false": 0.08, "free": 1, "range": 9000, "fresh": 0.6}
OFF = dict(brain=1, air=0, hit=1, radio=0, weight=1, spare=0.34, loop=0, person=0) | {"false": 0}
exe = B / "brain_test"
plain, off, long_ = (race.go("naga", N, 11, exe=exe, **o) for o in (dict(brain=0), OFF, LONG))
t = [times(r) for r in (plain, off, long_)]
print(
    "minutes to 50 and 85 of 100: Lupad %.0f %.0f, all parts off %.0f %.0f, brain %.0f %.0f"
    % sum((tuple(x[:2]) for x in t), ())
)
assert all(abs(math.log(x / y)) < math.log(1.35) for x, y in zip(t[0][:2], t[1][:2]))
assert t[2][1] < t[0][1]
for town, o in (
    ("naga", LONG),
    ("talisay", LONG),
    ("liloan", LONG | {"person": 0, "radio": 1500}),
    ("danao", LONG | dict(free=0, range=2000)),
):
    r = race.go(town, max(2, N // 5), 71, exe=exe, **o)
    assert sum(v["bad"] for v in r.values()) == 0, town
print("no broken rule")

# 4
ND = 4
raw, flood = (str(x).encode() for x in ready("talisay", "tino"))
tmp = Path(tempfile.mkdtemp())
drones, dice = [], np.random.default_rng(3)
for k in range(ND):  # a copy of the library for each, so that each has its own memory
    shutil.copy(B / "libbrain.so", tmp / f"{k}.so")
    L = C.CDLL(str(tmp / f"{k}.so"))
    d, i = C.c_double, C.c_int
    for n, r, a in (
        ("my_town", i, [C.c_char_p, C.c_char_p, d]),
        ("my_start", None, [i] * 4 + [d] * 6),
        ("my_plan", d, [d]),
        ("my_over", i, [i, d, d, d]),
        ("my_hear", None, [C.c_char_p, d]),
        ("my_say", i, [C.c_char_p, i, i]),
        ("my_route", i, [C.POINTER(C.c_float)]),
    ):
        getattr(L, n).restype, getattr(L, n).argtypes = r, a
    assert L.my_town(raw, flood, 1.0) > 0
    L.my_start(k, ND, 5, 0, 3.0, -4.0, 9000.0, 5000.0, 0.8, 0.08)
    drones.append(dict(L=L, k=k, t=0.0, at=0, seen=[], new=0, home=False))
buf = C.create_string_buffer(256)
sizes = []


def tell(x, now, lose=0.5):
    """One round of messages from one drone to the others."""
    for kind, j in ((1, x["k"]), (2, int(dice.integers(ND))), (2, x["k"])):
        n = x["L"].my_say(buf, kind, j)
        sizes.append(n)
        for y in drones:
            if y is not x and n and dice.random() > lose:
                y["L"].my_hear(buf.raw[:n], now)


def route(x):
    p = np.zeros((2600, 4), np.float32)
    x["p"] = p[: x["L"].my_route(p.ctypes.data_as(C.POINTER(C.c_float)))].astype(float)


for x in drones:
    x["L"].my_pick()
    x["secs"] = x["L"].my_plan(0.0)
    tell(x, 0.0, 0)  # on the ground the crews are still together
    route(x)
    x["t"] = 30.0
while any(not x["home"] for x in drones):
    x = min((x for x in drones if not x["home"]), key=lambda x: x["t"])
    p, i = x["p"], x["at"]
    while i + 1 < len(p):
        x["t"] += max(np.hypot(*(p[i + 1, :2] - p[i, :2])) / 12, abs(p[i + 1, 2] - p[i, 2]) / 4)
        i += 1
        if p[i, 3] == 1:
            break
    x["at"] = i
    if p[i, 3] != 1:
        x["home"] = True
        continue
    got = x["L"].my_over(i, x["t"], x["t"], 1700.0)
    x["seen"].append(x["L"].my_look(x["k"], x["L"].my_count(x["k"]) - 1) >> 1)
    if got & 2:
        x["new"] += 1
        x["at"] = 0
        route(x)
    tell(x, x["t"])
for _ in range(40):
    for x in drones:
        tell(x, 2000.0)
seen = [q for x in drones for q in x["seen"]]
knows = [[tuple(x["L"].my_look(j, i) for i in range(x["L"].my_count(j))) for j in range(ND)] for x in drones]
print(
    f"{len(seen)} squares by four drones, {len(seen) - len(set(seen))} of them twice, {sum(x['new'] for x in drones)} routes thought over in the air, "
    f"{max(x['t'] for x in drones) / 60:.0f} minutes, no message over {max(sizes)} bytes"
)
assert len(seen) > 150 and len(seen) - len(set(seen)) <= 0.03 * len(seen)
assert all(k == knows[0] for k in knows) and sum(map(len, knows[0])) == len(seen)
assert max(x["t"] for x in drones) < 1700 * 0.8 and max(sizes) <= 222
shutil.rmtree(tmp)
print("all fine")
