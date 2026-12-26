"""What the camera really sees of the streets, with Google's houses and heights and Meta's trees instead of the houses of the open map, and how near the flights come to tall buildings.
python3 sim/metro/view.py        after houses.py and trees.py. The flights are those of sim/view/flights, every flight that the app plans for eight towns.

One height map of half a metre: roofs from the outlines with their own height, trees where no roof is. A tree hides like a wall, and a street under a crown counts as unseen."""

import ctypes as C, glob, json, subprocess, sys
from pathlib import Path
import cv2, numpy as np

ROOT = Path(__file__).resolve().parents[2]
IN = ROOT / "build/metro"
sys.path[:0] = [str(ROOT / "sim/view"), str(ROOT / "tools")]
import see

W, H, K = 12000, 14000, 2  # a map of the app, two pixels a metre
src = (ROOT / "sim/view/see.c").read_text().replace("z * .1f", "z * .5f")  # heights in half metres
(IN / "see_half.c").write_text(src)
lib = IN / "see_half.so"
subprocess.check_call(
    ["gcc", *"-O3 -march=native -ffast-math -shared -fPIC -o".split(), str(lib), str(IN / "see_half.c"), "-lm"]
)
look = C.CDLL(str(lib)).look
look.argtypes = see.L.look.argtypes
z = np.load(IN / "houses.npz")
X, Y, corners, first, high = z["x"], z["y"], z["c"], z["first"], z["h"].copy()
high[high < 2.5] = 2.8  # lower than a storey: the pixels missed the house


def trees(x0, y0):
    out = np.zeros((H, W), "u1")  # row 0 is the south
    for f in glob.glob(str(IN / "trees/*.npy")):
        a, b = map(int, Path(f).stem.split("_"))
        i0, i1, j0, j1 = max(y0, b), min(y0 + H, b + 5000), max(x0, a), min(x0 + W, a + 5000)
        if i1 > i0 and j1 > j0:
            out[i0 - y0 : i1 - y0, j0 - x0 : j1 - x0] = np.load(f, mmap_mode="r")[::-1][
                i0 - b : i1 - b, j0 - a : j1 - a
            ]
    out[(out == 255) | (out < 3)] = 0
    return np.minimum(out, 63)


def ground(box, with_trees):
    """Heights in half metres, and where they are a tree."""
    im = np.zeros((H * K, W * K), "u1")
    k = np.flatnonzero((X > box[0] - 50) & (X < box[0] + W + 50) & (Y > box[1] - 50) & (Y < box[1] + H + 50))
    for q in k[np.argsort(high[k])]:
        c = np.round((corners[first[q] : first[q + 1]] - box) * K * 16 - 8).astype("i4")
        cv2.fillPoly(im, [c], int(min(127, high[q]) * 2), cv2.LINE_8, 4)
    crown = np.zeros(im.shape, bool)
    if with_trees:
        t = trees(int(box[0]), int(box[1]))
        for a in range(0, H, 500):
            q = np.repeat(np.repeat(t[a : a + 500], K, 0), K, 1)
            v = im[a * K : (a + 500) * K]
            f = (v == 0) & (q > 0)
            crown[a * K : (a + 500) * K] = f
            v[f] = q[f] * 2
    return im, crown


files = sorted(glob.glob(str(ROOT / "sim/view/flights/*.json")), key=lambda f: json.load(open(f))["area"])
for with_trees in (False, True):
    seen, shown, last = [], [], None
    for f in files:
        d = json.load(open(f))
        P, c, m, box = see.pieces(d["area"], d["town"], [q for g in d["flights"] for q in g["squares"]])
        if last != d["area"]:
            im = crown = None
            im, crown = ground(box, with_trees)
            last = d["area"]
        s, of = see.samples(P, c)
        j = np.clip((s[:, 1] * K).astype(int), 0, H * K - 1)
        i = np.clip((s[:, 0] * K).astype(int), 0, W * K - 1)
        under = crown[j, i]
        ok = (im[j, i] == 0) | under  # points inside a house are no street
        t = np.zeros((len(s), 3), "f4")
        for g in d["flights"]:
            one, track = np.zeros((len(s), 3), "f4"), see.track(g["points"])
            look(im, W * K, H * K, 1 / K, track, len(track), s, len(s), see.LONG, see.SHORT, see.EYE, 100.0, one)
            t += one
        n = np.bincount(of[ok], minlength=len(P))
        share = lambda v: (np.bincount(of[ok], v[ok], len(P)) / np.maximum(n, 1))[n > 5]
        shown.append(share(t[:, 0] >= 1))
        seen.append(share((t[:, 1] >= 1) & ~under))
        print(f"  {d['town']:13s} {len(d['flights'])} flights, {100 * seen[-1].mean():.1f}% seen", flush=True)
    a, b = np.concatenate(seen), np.concatenate(shown)
    print(
        f"{'houses and trees' if with_trees else 'houses alone'}: {len(a)} street pieces, {100 * b.mean():.1f}% of the surface in the picture, {100 * a.mean():.1f}% really seen. "
        f"Seen by a quarter or more: {100 * (a >= 0.25).mean():.1f}% of the pieces. Nothing seen: {100 * (a < 0.05).mean():.1f}%",
        flush=True,
    )

# ---- how near do the same flights come to a building of 40 m or more? Every 3 m, the highest value within 8 m ----
R = np.load(IN / "height2m.npy", mmap_mode="r")
X0, Y1 = 556880 - 3.5, 1177848 - 7.0
room = []
for f in files:
    d = json.load(open(f))
    for g in d["flights"]:
        p = np.array(g["points"], float)
        q = [
            a + (b - a) * np.linspace(0, 1, max(1, int(np.hypot(*(b - a)[:2]) / 3)), endpoint=False)[:, None]
            for a, b in zip(p, p[1:])
        ]
        q = np.concatenate(q)
        i, j = ((Y1 - (q[:, 1] + d["box"][1])) / 2).astype(int), ((q[:, 0] + d["box"][0] - X0) / 2).astype(int)
        top = np.zeros(len(q))
        for a in range(-4, 5, 2):
            for b in range(-4, 5, 2):
                v = R[np.clip(i + a, 0, R.shape[0] - 1), np.clip(j + b, 0, R.shape[1] - 1)].astype(float)
                top = np.maximum(top, np.where(v == 255, 0, v / 2))
        s = top >= 40
        room.append((q[s, 2] - top[s]).min() if s.any() else 99)
room = np.array(room)
print(
    f"{len(room)} flights: {(room < 20).sum()} less than 20 m above or beside a tall building, {(room < 0).sum()} into one"
)
