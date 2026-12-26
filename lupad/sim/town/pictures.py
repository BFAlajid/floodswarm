"""Pictures for walls and roofs, and the shapes of trees. Made here from nothing, so that no file of anybody else is needed."""

import cv2, numpy as np


def wall_texture(n=256):
    """One bay of a wall, a storey high: plaster, a window with its frame, streaks of rain."""
    r = np.random.default_rng(3)
    im = np.full((n, n, 3), 236, "f4") + cv2.GaussianBlur(r.normal(0, 26, (n, n, 1)).astype("f4"), (0, 0), 3)[..., None]
    streak = cv2.GaussianBlur(r.normal(0, 60, (1, n)).astype("f4"), (0, 0), 5)
    im -= np.clip(streak, 0, 30)[..., None] * np.linspace(1, 0.1, n)[:, None, None]
    im[int(n * 0.93) :] *= 0.8
    x0, x1, y0, y1 = int(n * 0.3), int(n * 0.7), int(n * 0.24), int(n * 0.62)
    im[y0 - 7 : y1 + 7, x0 - 7 : x1 + 7] = 205
    im[y0:y1, x0:x1] = (52, 58, 62)
    im[y0:y1, x0:x1] += np.linspace(34, 0, y1 - y0)[:, None, None]
    for x in np.linspace(x0, x1, 4)[1:-1]:
        im[y0:y1, int(x) - 2 : int(x) + 2] = 190
    im[y0 - 14 : y0 - 6, x0 - 14 : x1 + 14] = 150
    return np.clip(im, 0, 255).astype("u1")


def sheet_texture(n=256):
    """Two metres of corrugated iron: waves across, laps and rust along."""
    r = np.random.default_rng(4)
    x = np.arange(n) / n
    im = np.repeat((222 + 26 * np.sin(2 * np.pi * x * 10))[None, :, None], n, 0).astype("f4")
    im = im * (0.93 + 0.07 * cv2.resize(r.random((5, 3), "f4"), (n, n))[..., None])
    im[:3] *= 0.75
    rust = cv2.GaussianBlur(r.random((n, n)).astype("f4"), (0, 0), 9)
    rust = np.clip((rust - rust.mean()) / rust.std() - 0.7, 0, 1.2)[..., None]
    im = im * (1 - rust * 0.16 * np.array([0.4, 1, 1.5]))
    return np.clip(np.repeat(im, 3, 2) if im.shape[2] == 1 else im, 0, 255).astype("u1")


def ico(sub=1):
    t = (1 + 5**0.5) / 2
    v = np.array(
        [
            [-1, t, 0],
            [1, t, 0],
            [-1, -t, 0],
            [1, -t, 0],
            [0, -1, t],
            [0, 1, t],
            [0, -1, -t],
            [0, 1, -t],
            [t, 0, -1],
            [t, 0, 1],
            [-t, 0, -1],
            [-t, 0, 1],
        ],
        float,
    )
    f = np.array(
        [
            [0, 11, 5],
            [0, 5, 1],
            [0, 1, 7],
            [0, 7, 10],
            [0, 10, 11],
            [1, 5, 9],
            [5, 11, 4],
            [11, 10, 2],
            [10, 7, 6],
            [7, 1, 8],
            [3, 9, 4],
            [3, 4, 2],
            [3, 2, 6],
            [3, 6, 8],
            [3, 8, 9],
            [4, 9, 5],
            [2, 4, 11],
            [6, 2, 10],
            [8, 6, 7],
            [9, 8, 1],
        ]
    )
    v /= np.linalg.norm(v[0])
    for _ in range(sub):
        e = {}
        V = v.tolist()

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in e:
                m = (np.array(V[a]) + V[b]) / 2
                V.append((m / np.linalg.norm(m)).tolist())
                e[k] = len(V) - 1
            return e[k]

        f = np.array(
            [
                x
                for a, b, c in f
                for x in (
                    (a, mid(a, b), mid(c, a)),
                    (b, mid(b, c), mid(a, b)),
                    (c, mid(c, a), mid(b, c)),
                    (mid(a, b), mid(b, c), mid(c, a)),
                )
            ]
        )
        v = np.array(V)
    return v, f


def tree_shapes(seed=1, low=False):
    """Five leafy trees and three palms, one metre high, made of few triangles. Returns [(corners, triangles, colours)]."""
    r = np.random.default_rng(seed)
    out = []
    base, bf = ico(0 if low else 1)

    def trunk(h, w, top=0.6):
        a = np.linspace(0, 2 * np.pi, 5, endpoint=False)
        v = np.r_[
            np.c_[np.cos(a) * w, np.sin(a) * w, 0 * a], np.c_[np.cos(a) * w * top, np.sin(a) * w * top, 0 * a + h]
        ]
        f = [x for i in range(5) for x in ((i, (i + 1) % 5, 5 + (i + 1) % 5), (i, 5 + (i + 1) % 5, 5 + i))]
        return v, np.array(f), np.tile([104, 86, 66], (10, 1))

    for k in range(5):
        V, F, C = [list(x) for x in zip(trunk(0.42, 0.035))]
        n = len(V[0])
        for b in range(r.integers(4, 7)):
            s = r.uniform(0.2, 0.34)
            at = np.array([r.normal(0, 0.17), r.normal(0, 0.17), r.uniform(0.5, 0.8)])
            v = base * s * r.uniform(0.75, 1.2, 3) * (1 + r.normal(0, 0.09, (len(base), 1))) + at
            V.append(v)
            F.append(bf + n)
            n += len(v)
            g = np.array([62, 76, 44]) * r.uniform(0.8, 1.25) * r.uniform(0.94, 1.06, 3)
            C.append(np.clip(g * (0.72 + 0.4 * (v[:, 2:] - 0.3)), 0, 255))
        v = np.concatenate(V)
        out.append((v / v[:, 2].max(), np.concatenate(F), np.concatenate(C)))
    for k in range(3):
        v, f, c = trunk(0.84, 0.018, 0.75)
        lean = r.normal(0, 0.08, 2)
        v[5:, :2] += lean
        V, F, C, n = [v], [f], [c], len(v)
        for a in np.linspace(0, 2 * np.pi, 11, endpoint=False) + r.random():
            l, droop = r.uniform(0.3, 0.4), r.uniform(0.12, 0.3)
            d, s = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
            t = np.array([0, 0.45, 1.0])
            mid = np.c_[lean + d * (t * l)[:, None], 0.84 + 0.12 * np.sin(t * 2.2) - droop * t**2]
            w = np.array([0.012, 0.05, 0.006])
            p = np.r_[
                np.c_[mid[:, :2] + s * w[:, None], mid[:, 2] - w * 0.6],
                mid,
                np.c_[mid[:, :2] - s * w[:, None], mid[:, 2] - w * 0.6],
            ]
            q = np.array([[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [3, 4, 7], [3, 7, 6], [4, 5, 8], [4, 8, 7]])
            V.append(p)
            F.append(q + n)
            n += 9
            C.append(np.tile(np.array([82, 98, 54]) * r.uniform(0.8, 1.2), (9, 1)))
        out.append((np.concatenate(V), np.concatenate(F), np.clip(np.concatenate(C), 0, 255)))
    return out
