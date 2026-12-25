"""Water depth on every 50 m street piece, hour by hour, from one flood run. Then the big file goes."""

import sys, os, numpy as np


def load(p):
    f = open(p, "rb")
    W, H, a0, b0, nh, _ = np.frombuffer(f.read(24), "i4")
    a = np.frombuffer(f.read(), "u2").reshape(nh + 1, H, W)
    return a, a0, b0


def at(a, a0, b0, M):
    """Depth in the 30 m square of each street piece."""
    j = ((M[:, 0] - 560010) // 30).astype(int) - a0
    i = ((1180020 - M[:, 1]) // 30).astype(int) - b0
    ok = (i >= 0) & (j >= 0) & (i < a.shape[-2]) & (j < a.shape[-1])
    i = np.clip(i, 0, a.shape[-2] - 1)
    j = np.clip(j, 0, a.shape[-1] - 1)
    return a[..., i, j], ok


i, box = sys.argv[1], int(sys.argv[2])
M = np.load("data/pieces.npz")["M"]
B = [(581000, 1125500, 593000, 1139500), (601000, 1145000, 613000, 1159000)][box]
k = np.where((M[:, 0] >= B[0]) & (M[:, 0] < B[2]) & (M[:, 1] >= B[1]) & (M[:, 1] < B[3]))[0]
a, a0, b0 = load(f"out/{i}_{box}.bin")
d, ok = at(a, a0, b0, M[k])
d[:, ~ok] = 0
np.savez_compressed(f"street/{i}_{box}.npz", piece=k.astype("i4"), depth=d)
os.remove(f"out/{i}_{box}.bin")
w = (d >= 15).mean(1) * 100
print(
    i,
    box,
    "streets",
    len(k),
    "flooded at the worst %.1f%%" % w[-1],
    "by hour",
    " ".join(f"{x:.1f}" for x in w[:-1:4]),
    flush=True,
)
