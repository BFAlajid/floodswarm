"""Does the line of sight sum agree with a camera? The same moments of two flights, once as rays, once as pictures of the camera in Webots,
where the streets are painted white and the houses red. python3 check_camera.py <flown folder>"""

import json, math, shutil, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from shapely import LineString

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "town"), str(HERE)]
import to_webots as TW
from town import WIDE, Town
import see

flown = Path(sys.argv[1]).resolve()
names = ["d1-1", "d4-1"]
out = Path("/tmp/ids")
a = Town()
# 1. a world in which only the kind of thing has a colour
paint = {
    "asphalt": (255, 255, 255),
    "concrete": (255, 255, 255),
    "walls": (255, 0, 0),
    "roofs": (255, 0, 0),
    "slabs": (255, 0, 0),
}
S = []
for d in ("worlds/shapes", "controllers"):
    (out / d).mkdir(parents=True, exist_ok=True)
m = a.meshes()
glow = lambda c: (
    f"appearance PBRAppearance {{ baseColor 0 0 0 roughness 1 metalness 0 emissiveColor {c[0] / 255} {c[1] / 255} {c[2] / 255} }}"
)
for k in ("ground", "asphalt", "concrete", "walls", "roofs", "slabs"):
    TW.obj(out / f"worlds/shapes/{k}.obj", m[k])
    S.append(
        f'Shape {{ {glow(paint.get(k, (0, 0, 60)))} geometry Mesh {{ url [ "shapes/{k}.obj" ] }} castShadows FALSE }}'
    )
L = [np.fromfile(flown / f"{n}.bin", "f4").reshape(-1, 13).astype(float) for n in names]
t0 = min(b[np.flatnonzero(b[:, 3] > b[0, 3] + 0.3)[0], 0] for b in L) - 3
R = []
for i, n in enumerate(names):
    (out / f"worlds/{n}.bin").write_bytes((flown / f"{n}.bin").read_bytes())
    b = L[i][0]
    R.append(
        f'DEF D{i} Pose {{ translation {b[1]} {b[2]} {b[3]} children [ DEF E{i} Pose {{ children [ Camera {{ name "eye{i}" width 1280 height 960 fieldOfView 1.2484 near 0.3 far 6000 antiAliasing FALSE }} ] }} ] }}'
    )
(out / "worlds/talisay.wbt").write_text(
    '#VRML_SIM R2027a utf8\nWorldInfo { basicTimeStep 40 coordinateSystem "ENU" }\nDEF VIEW Viewpoint { position 0 0 300 }\nBackground { skyColor [ 0 0 0 ] luminosity 0 }\n'
    + "\n".join(S)
    + '\nRobot { name "replay" supervisor TRUE controller "replay" controllerArgs [ '
    + " ".join(f'"{n}"' for n in names)
    + " ] children [ "
    + "\n".join(R)
    + ' DEF FILM Pose { children [ Camera { name "film" width 64 height 64 } ] } ] }\n'
)
shutil.copytree(HERE.parent / "webots/controllers/replay", out / "controllers/replay", dirs_exist_ok=True)
T = [[t for t in np.arange(12, 930, 17.0)] for _ in names]
json.dump(
    [dict(t=float(t), eye=i, name=f"{i}_{int(t)}.png") for i in range(2) for t in T[i]], open(out / "views.json", "w")
)
subprocess.run(
    ["sh", str(HERE.parent / "webots/shots.sh"), str(out), str(out / "views.json"), str(out / "shots")],
    check=True,
    stdout=subprocess.DEVNULL,
    cwd=HERE.parent / "webots",
)
# 2. the same moments as rays
CELL = see.CELL
x0, y0, x1, y1 = a.window
roof = np.zeros((int((y1 - y0) / CELL), int((x1 - x0) / CELL)), "u1")
for i in np.argsort(a.top):
    p = np.array(a.polys[i].exterior.coords)
    g = np.median(a.height(p[:, 0], p[:, 1]))
    cv2.fillPoly(
        roof,
        [np.round((p - [x0, y0]) / CELL * 16 - 8).astype("i4")],
        int(np.clip((0.5 * (a.top[i] + a.eaves[i]) - g) * 10, 1, 250)),
        cv2.LINE_8,
        4,
    )
pts = []
for kind, _, bridge, line in a.map["roads"]:
    l, w = LineString(line), WIDE.get(kind, 4) * 0.33
    for s in np.arange(1, l.length - 1, 2.5):
        p, q = np.array(l.interpolate(s).coords[0]), np.array(l.interpolate(s + 0.5).coords[0])
        n = (q - p)[::-1] * [-1, 1] / max(1e-6, np.hypot(*(q - p)))
        pts += [p, p + n * w, p - n * w]
pts = np.array(pts)
pts = pts[(pts > [x0 + 5, y0 + 5]).all(1) & (pts < [x1 - 5, y1 - 5]).all(1)]
gz = a.height(pts[:, 0], pts[:, 1])
P = np.ascontiguousarray((pts - [x0, y0]).astype("f4"))
F = 640 / math.tan(1.2484 / 2)
tally = np.zeros((2, 2), int)
for i in range(2):
    for t in T[i]:
        b = L[i]
        k = int(np.searchsorted(b[:, 0], t + t0))
        q = b[k, 4:8]
        yaw = math.atan2(2 * (q[3] * q[2] + q[0] * q[1]), 1 - 2 * (q[1] ** 2 + q[2] ** 2))
        c = b[k, 1:4]
        im = cv2.imread(str(out / f"shots/{i}_{int(t)}.png"))
        d = pts - c[:2]
        h = c[2] - gz
        on, side = d @ [math.cos(yaw), math.sin(yaw)], d @ [-math.sin(yaw), math.cos(yaw)]
        u, v = 640 - F * side / h, 480 - F * on / h
        near = (u > 6) & (u < 1274) & (v > 6) & (v < 954) & (h > 40)
        j = np.flatnonzero(near)
        if not len(j):
            continue
        ground = np.median(gz[j])
        tr = np.array(
            [[0, *(c[:2] - [x0, y0]), c[2] - ground, yaw], [1, *(c[:2] - [x0, y0]), c[2] - ground, yaw]], "f4"
        )
        o = np.zeros((len(j), 3), "f4")
        s = np.ascontiguousarray(P[j])
        see.L.look(roof, roof.shape[1], roof.shape[0], CELL, tr, 2, s, len(s), 2.0, 2.0, 0.15, 25.0, o)
        ray = o[:, 1] > 0
        px = im[v[j].astype(int), u[j].astype(int)].astype(int)
        white, red = px.min(1) > 128, (px[:, 2] > 128) & (px[:, 1] < 100)
        ok = white | red
        for r, w in zip(ray[ok], white[ok]):
            tally[int(r), int(w)] += 1
n = tally.sum()
print(f"{sum(len(x) for x in T)} pictures, {n} points of streets in them")
print(
    f"camera sees {tally[:, 1].sum() / n * 100:.1f}% of them, the rays say {tally[1].sum() / n * 100:.1f}%; the two agree on {np.trace(tally) / n * 100:.1f}%"
)
print(tally)
