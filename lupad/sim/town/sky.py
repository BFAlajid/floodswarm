"""A sky with broken cloud after rain, made from noise: six pictures for Webots and a small light map (.hdr) of the same sky."""

import cv2, numpy as np
from scipy.ndimage import map_coordinates
from pathlib import Path

SUN = np.array([-0.52, -0.58, 0.62])  # where the light comes from
SUN = SUN / np.linalg.norm(SUN)


def fbm(p, seed=0, octaves=6):
    """Smooth noise at points of a plane, 0 to 1."""
    r = np.random.default_rng(seed)
    out, a, f, s = np.zeros(len(p), "f4"), 0.5, 1.0, 0.0
    for _ in range(octaves):
        g = r.random((256, 256), "f4")
        q = p * f + r.random(2) * 100
        out += a * map_coordinates(g, q.T % 256, order=1, mode="grid-wrap")
        s += a
        a *= 0.5
        f *= 2.03
    return out / s


def sky(d):
    """Colour (0 to 1, linear enough) of the sky in the directions d, n x 3, z up."""
    z = np.clip(d[:, 2], 0, 1)
    top, low = np.array([0.36, 0.5, 0.66]), np.array([0.77, 0.81, 0.83])
    c = low + (top - low) * (z[:, None] ** 0.55)
    p = d[:, :2] / np.maximum(0.06, d[:, 2:3] + 0.12)
    n = fbm(p * 1.1, 3) * 0.7 + fbm(p * 3.4, 4) * 0.3
    k = np.clip((n - 0.43) / 0.2, 0, 1)
    k = k * k * (3 - 2 * k) * np.clip(z * 6, 0, 1)
    sh = np.clip((fbm(p * 1.1 + SUN[:2] * 0.18, 3) - 0.4) / 0.3, 0, 1)
    white = np.array([0.95, 0.95, 0.94]) * (1 - 0.34 * sh[:, None])
    c = c * (1 - 0.88 * k[:, None]) + white * 0.88 * k[:, None]
    g = np.clip(d @ SUN, 0, 1)
    c = c + np.array([1, 0.94, 0.82]) * (0.22 * g[:, None] ** 12 + 0.1 * g[:, None] ** 3)
    ground = np.array([0.42, 0.42, 0.38])
    b = np.clip(-d[:, 2:3] * 14, 0, 1)
    return np.clip(c * (1 - b) + ground * b, 0, 1.4)


FACES = dict(
    front=((1, 0, 0), (0, -1, 0)),
    back=((-1, 0, 0), (0, 1, 0)),
    left=((0, 1, 0), (1, 0, 0)),
    right=((0, -1, 0), (-1, 0, 0)),
)


def face(name, n):
    u, v = np.meshgrid((np.arange(n) + 0.5) / n * 2 - 1, 1 - (np.arange(n) + 0.5) / n * 2)
    if name in FACES:
        f, r = (np.array(x, float) for x in FACES[name])
        d = f + u[..., None] * r + v[..., None] * [0, 0, 1]
    elif name == "top":
        d = np.dstack([-v, -u, np.ones_like(u)])
    else:
        d = np.dstack([v, -u, -np.ones_like(u)])
    d = d.reshape(-1, 3)
    return d / np.linalg.norm(d, axis=1, keepdims=True)


def write(folder, n=1024):
    folder = Path(folder)
    for f in (*FACES, "top", "bottom"):
        im = sky(face(f, n)).reshape(n, n, 3)
        cv2.imwrite(
            str(folder / f"sky_{f}.jpg"),
            np.clip(im[..., ::-1] * 255, 0, 255).astype("u1"),
            [cv2.IMWRITE_JPEG_QUALITY, 92],
        )
        s = cv2.resize(im.astype("f4"), (128, 128), interpolation=cv2.INTER_AREA)
        s = cv2.GaussianBlur(s, (0, 0), 18, borderType=cv2.BORDER_REPLICATE)
        cv2.imwrite(str(folder / f"light_{f}.hdr"), s[..., ::-1])


if __name__ == "__main__":
    import sys

    write(sys.argv[1])
