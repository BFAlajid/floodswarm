"""A camera drone of our own design, the size of a DJI Matrice 30T: 668 mm from motor to motor, rotors of 16 inches. Nose along x, up is z, metres."""

import numpy as np
from town import Mesh

ARM = 0.2362
DARK, GREY, LIGHT, GLASS = (38, 40, 44), (70, 73, 78), (150, 153, 158), (12, 14, 20)


def solid(v, f, col):
    v, f = np.asarray(v, float), np.asarray(f)
    return v, f, np.tile(np.array(col, float), (len(v), 1))


def blob(size, at=(0, 0, 0), e=0.35, n=20, col=DARK):
    """A box with round edges: e from 0.1 (sharp) to 1 (egg)."""
    p = lambda x: np.sign(x) * np.abs(x) ** e
    u, w = np.linspace(-np.pi, np.pi, 2 * n + 1), np.linspace(-np.pi / 2, np.pi / 2, n + 1)
    U, W = np.meshgrid(u, w)
    v = (
        np.dstack(
            [
                p(np.cos(W)) * p(np.cos(U)) * size[0] / 2,
                p(np.cos(W)) * p(np.sin(U)) * size[1] / 2,
                p(np.sin(W)) * size[2] / 2,
            ]
        ).reshape(-1, 3)
        + at
    )
    m = 2 * n + 1
    i = np.arange(n * m).reshape(n, m)[:, :-1].ravel()
    return solid(v, np.r_[np.c_[i, i + 1, i + m + 1], np.c_[i, i + m + 1, i + m]], col)


def tube(a, b, ra, rb, n=14, col=DARK, flat=1.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0])
    s /= np.linalg.norm(s)
    t = np.cross(s, d)
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = lambda c, r: c + (np.cos(w)[:, None] * s + np.sin(w)[:, None] * t * flat) * r
    v = np.r_[ring(a, ra), ring(b, rb), [a], [b]]
    i, j = np.arange(n), (np.arange(n) + 1) % n
    return solid(
        v,
        np.r_[
            np.c_[i, j, n + j],
            np.c_[i, n + j, n + i],
            np.c_[0 * i + 2 * n, j, i],
            np.c_[0 * i + 2 * n + 1, n + i, n + j],
        ],
        col,
    )


def blade(l=0.203, turn=0.0):
    """One rotor with two blades, flat with a little twist."""
    r = np.linspace(0.012, l, 14)
    c = 0.034 * np.clip(np.sin(np.clip(r / l, 0, 1) * 2.6 + 0.35), 0.18, 1) * (1 - 0.35 * r / l)
    tw = np.radians(20 - 14 * r / l)
    V, F = [], []
    for s in (1, -1):
        a = np.c_[r, c * 0.4, c * 0.4 * np.sin(tw)] * [s, s, 1]
        b = np.c_[r, -c * 0.6, -c * 0.6 * np.sin(tw)] * [s, s, 1]
        n = len(V) * 28
        V.append(np.r_[a, b])
        i = np.arange(13)
        F.append(np.r_[np.c_[i, i + 14, i + 15], np.c_[i, i + 15, i + 1]] + n)
    v = np.concatenate(V)
    k = np.cos(turn), np.sin(turn)
    v = np.c_[v[:, 0] * k[0] - v[:, 1] * k[1], v[:, 0] * k[1] + v[:, 1] * k[0], v[:, 2]]
    return solid(v, np.concatenate(F), (26, 27, 30))


def join(parts):
    V, F, C, n = [], [], [], 0
    for v, f, c in parts:
        V.append(v)
        F.append(f + n)
        C.append(c)
        n += len(v)
    v = np.concatenate(V).astype("f4")
    return Mesh(
        v, np.concatenate(F).astype("u4"), np.zeros((len(v), 2), "f4"), np.clip(np.concatenate(C), 0, 255).astype("u1")
    )


def drone(colour=(240, 140, 30), fine=1.0):
    """name -> Mesh: the airframe, the camera (turns on its own, looks along +x until turned), the lamps, and the four discs of the turning rotors."""
    n = max(6, int(16 * fine))
    P = [
        blob((0.37, 0.165, 0.092), (0, 0, 0.02), 0.42, n, DARK),
        blob((0.25, 0.135, 0.05), (-0.015, 0, 0.062), 0.45, n, colour),
        blob((0.09, 0.12, 0.062), (0.15, 0, 0.02), 0.6, n, GREY),
        blob((0.13, 0.118, 0.06), (-0.135, 0, 0.034), 0.3, n, GREY),
        tube((0.196, 0.028, 0.03), (0.2, 0.028, 0.03), 0.011, 0.011, 12, GLASS),
        tube((0.196, -0.028, 0.03), (0.2, -0.028, 0.03), 0.011, 0.011, 12, GLASS),
        tube((-0.08, 0, 0.08), (-0.08, 0, 0.115), 0.024, 0.02, 14, LIGHT),
    ]
    for x, y in ((1, -1), (-1, 1), (1, 1), (-1, -1)):
        a, m = (x * 0.12, y * 0.062, 0.03), (x * ARM, y * ARM, 0.036)
        P += [
            tube(a, m, 0.021, 0.0145, 12, DARK, 0.8),
            tube((x * 0.105, y * 0.055, 0.03), (x * 0.135, y * 0.082, 0.032), 0.027, 0.025, 12, GREY, 0.85),
            tube((m[0], m[1], 0.022), (m[0], m[1], 0.07), 0.0235, 0.0235, 16, GREY),
            tube((m[0], m[1], 0.07), (m[0], m[1], 0.086), 0.009, 0.009, 10, LIGHT),
            tube((m[0], m[1], 0.025), (m[0] * 1.02, m[1] * 1.02, -0.118), 0.0095, 0.0065, 10, DARK),
            blob((0.026, 0.026, 0.016), (m[0] * 1.02, m[1] * 1.02, -0.118), 0.9, 6, (20, 20, 22)),
        ]
    eye = [
        blob((0.075, 0.098, 0.07), (0, 0, 0), 0.5, n, (30, 32, 36)),
        tube((0.034, 0.02, 0.006), (0.043, 0.02, 0.006), 0.0165, 0.0155, 16, GLASS),
        tube((0.034, -0.02, 0.012), (0.042, -0.02, 0.012), 0.011, 0.0105, 14, GLASS),
        tube((0.034, -0.02, -0.014), (0.042, -0.02, -0.014), 0.011, 0.0105, 14, (60, 24, 24)),
    ]
    yoke = [
        tube((0.15, 0, -0.018), (0.16, 0, -0.045), 0.016, 0.012, 12, GREY),
        tube((0.16, -0.062, -0.062), (0.16, 0.062, -0.062), 0.009, 0.009, 10, GREY),
    ]
    lamps = [
        blob(
            (0.016, 0.016, 0.01),
            (x * ARM * 1.06, y * ARM * 1.06, 0.03),
            1,
            6,
            (255, 60, 40) if x > 0 else (70, 255, 90),
        )
        for x in (1, -1)
        for y in (1, -1)
    ]
    d = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    disc = []
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        v = np.r_[
            np.c_[np.cos(d) * 0.203 + x * ARM, np.sin(d) * 0.203 + y * ARM, 0 * d + 0.088], [[x * ARM, y * ARM, 0.088]]
        ]
        i = np.arange(40)
        disc.append(solid(v, np.c_[i, (i + 1) % 40, 0 * i + 40], (90, 92, 96)))
    blades = []
    for k, (x, y) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        v, f, c = blade(turn=0.7 + 1.1 * k)
        blades.append((v + [x * ARM, y * ARM, 0.087], f, c))
    return dict(frame=join(P + yoke), eye=join(eye), lamps=join(lamps), discs=join(disc), blades=join(blades))


EYE_AT = np.array([0.16, 0, -0.062])
