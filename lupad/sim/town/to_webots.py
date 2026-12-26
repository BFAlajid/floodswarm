"""Writes the 3D town as a world that Webots opens: talisay.wbt with its shapes and pictures beside it.

python3 to_webots.py <folder> <flights folder: flights.json> <flown folder: name.bin of every drone> [names]
In the world four drones fly their flown tracks again (controller replay), each with a camera that looks straight down."""

import json, shutil, sys
from pathlib import Path
import cv2, numpy as np
import pictures as X
import sky
from town import ROOFS, WALLS, Mesh, Town
from drone import EYE_AT, drone

HERE = Path(__file__).resolve().parent


def obj(path, m, flip=False):
    """A plain OBJ file. Corners that agree are written once."""
    n = (
        m.n
        if m.n is not None
        else np.repeat(np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]), 3, 0)
    )
    n = n / np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
    if m.n is None:
        v, uv, f = m.v[m.f.ravel()], m.uv[m.f.ravel()], np.arange(len(m.f) * 3).reshape(-1, 3)
    else:
        v, uv, f = m.v, m.uv, m.f
    f = f + 1
    with open(path, "w") as o:
        o.write("".join("v %.2f %.2f %.2f\n" % tuple(x) for x in v.tolist()))
        o.write("".join("vt %.4f %.4f\n" % tuple(x) for x in uv.tolist()))
        o.write("".join("vn %.3f %.3f %.3f\n" % tuple(x) for x in n.tolist()))
        o.write("".join("f %d/%d/%d %d/%d/%d %d/%d/%d\n" % (a, a, a, b, b, b, c, c, c) for a, b, c in f.tolist()))


def part(m, keep):
    f = m.f[keep]
    u, i = np.unique(f, return_inverse=True)
    return Mesh(m.v[u], i.reshape(-1, 3).astype("u4"), m.uv[u], m.c[u], None if m.n is None else m.n[u])


rgb = lambda c: " ".join(f"{(x / 255) ** 1.0:.3f}" for x in c)


def appearance(colour, rough, tex=None, metal=0.0, clear=0.0, scale=None):
    t = f' baseColorMap ImageTexture {{ url [ "{tex}" ] }}' if tex else ""
    s = f" textureTransform TextureTransform {{ scale {scale} {scale} }}" if scale else ""
    c = f" transparency {clear}" if clear else ""
    return f"appearance PBRAppearance {{ baseColor {rgb(colour)} roughness {rough} metalness {metal}{t}{s}{c} }}"


def trees(town, near, far, low=True):
    """Every tree near a place in one shape per green, few triangles each."""
    kinds = X.tree_shapes(low=low)
    r = np.random.default_rng(2)
    V, F, C, n = [], [], [], 0
    for x, y, z, s, palm, _ in town.trees:
        if np.hypot(x - near[0], y - near[1]) > far:
            continue
        v, f, c = kinds[5 + r.integers(3) if palm else r.integers(5)]
        a = r.random() * 6.28
        w = r.uniform(0.85, 1.15)
        V.append(
            np.c_[
                (v[:, 0] * np.cos(a) - v[:, 1] * np.sin(a)) * s * w + x,
                (v[:, 0] * np.sin(a) + v[:, 1] * np.cos(a)) * s * w + y,
                v[:, 2] * s + z - 0.1,
            ]
        )
        F.append(f + n)
        C.append(np.clip(c * r.uniform(0.8, 1.2), 0, 255))
        n += len(v)
    v = np.concatenate(V).astype("f4")
    return Mesh(v, np.concatenate(F).astype("u4"), np.zeros((len(v), 2), "f4"), np.concatenate(C).astype("u1"))


def main(out, flights, flown, names, near=(-200, 300), far=1100.0, film=(1920, 1080)):
    out = Path(out)
    W, M, P = out / "worlds", out / "worlds/shapes", out / "worlds/pictures"
    for d in (W, M, P):
        d.mkdir(parents=True, exist_ok=True)
    a = Town()
    m = a.meshes()
    cv2.imwrite(str(P / "ground.jpg"), a.paint()[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(str(P / "far.jpg"), a.paint_far()[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(str(P / "wall.png"), X.wall_texture()[..., ::-1])
    cv2.imwrite(str(P / "sheet.png"), X.sheet_texture()[..., ::-1])
    sky.write(P)
    S = []

    def shape(name, mesh, look, shadow=True):
        obj(M / f"{name}.obj", mesh)
        S.append(
            f'Shape {{ {look} geometry Mesh {{ url [ "shapes/{name}.obj" ] }} castShadows {"TRUE" if shadow else "FALSE"} }}'
        )

    shape("ground", m["ground"], appearance((255, 255, 255), 1, "pictures/ground.jpg"), False)
    shape("far", m["far"], appearance((255, 255, 255), 1, "pictures/far.jpg"), False)
    shape("asphalt", m["asphalt"], appearance((96, 95, 94), 0.9), False)
    shape("concrete", m["concrete"], appearance((168, 164, 154), 0.95), False)
    shape("slabs", m["slabs"], appearance((176, 172, 164), 0.95))
    for name, table, tex, sc in (
        ("walls", WALLS, "pictures/wall.png", None),
        ("roofs", ROOFS, "pictures/sheet.png", None),
    ):
        c = m[name].c[m[name].f[:, 0]].astype(int)
        which = np.argmin(np.abs(c[:, None] - table[None].astype(int)).sum(2), 1)
        for k in range(len(table)):
            if (which == k).any():
                q = part(m[name], which == k)
                if name == "roofs":
                    q.uv = q.uv / 2
                shape(f"{name}{k}", q, appearance(table[k], 0.85 if name == "walls" else 0.55, tex))
    fl = m["flood"]
    tri = fl.c[fl.f].mean((1, 2)) > 60
    shape("flood", part(fl, tri), appearance((112, 88, 62), 0.12, clear=0.06), False)
    shape("river", m["river"], appearance((104, 84, 60), 0.15), False)
    t = trees(a, near, far)
    shape("trees", t, appearance((70, 86, 50), 0.95))
    S.append(
        f"Pose {{ translation 0 0 -0.45 children [ Shape {{ {appearance((62, 76, 74), 0.2)} geometry Plane {{ size 30000 30000 }} castShadows FALSE }} ] }}"
    )
    cols = ((236, 120, 28), (60, 150, 230), (226, 70, 130), (90, 190, 90))
    robots = []
    for i, n in enumerate(names):
        parts = drone(cols[i % 4], 0.6)
        obj(M / f"frame{i}.obj", parts["frame"])
        shutil.copy(Path(flown) / f"{n}.bin", W / f"{n}.bin")
        b = np.fromfile(W / f"{n}.bin", "f4").reshape(-1, 13)[0]
        body = parts["frame"]
        paint = np.abs(body.c.astype(int) - np.array(cols[i % 4])).sum(1) < 6
        k = paint[body.f[:, 0]]
        obj(M / f"frame{i}.obj", part(body, ~k))
        obj(M / f"shell{i}.obj", part(body, k))
        obj(M / f"eye{i}.obj", parts["eye"])
        obj(M / f"discs{i}.obj", parts["discs"])
        robots.append(
            f"""DEF D{i} Pose {{ translation {b[1]:.2f} {b[2]:.2f} {b[3]:.2f} children [
      Shape {{ {appearance((40, 42, 46), 0.45)} geometry Mesh {{ url [ "shapes/frame{i}.obj" ] }} }}
      Shape {{ {appearance(cols[i % 4], 0.4)} geometry Mesh {{ url [ "shapes/shell{i}.obj" ] }} }}
      Shape {{ {appearance((70, 72, 76), 0.8, clear=0.8)} geometry Mesh {{ url [ "shapes/discs{i}.obj" ] }} castShadows FALSE }}
      DEF E{i} Pose {{ translation {EYE_AT[0]} {EYE_AT[1]} {EYE_AT[2]} children [
        Shape {{ {appearance((34, 36, 40), 0.4)} geometry Mesh {{ url [ "shapes/eye{i}.obj" ] }} }}
        Camera {{ name "eye{i}" translation 0.05 0 0 width 640 height 480 fieldOfView 1.2484 near 0.3 far 6000 antiAliasing TRUE }} ] }}
    ] }}"""
        )
    world = f"""#VRML_SIM R2027a utf8
# Talisay, Cebu, under the water of 4 November 2025. Houses, streets and coast: OpenStreetMap (ODbL). Flood: EOS-RS, contains modified Copernicus Sentinel data 2025.
# Heights, roofs, colours, the depth of the water and the trees in the yards are made up.
WorldInfo {{
  info [ "Four drones fly Lupad's files again, as ArduPilot flew them in Webots' own physics." "Keys while the 3D view is active: 1 to 4 follow a drone, 0 stays put, + and - change the speed." ]
  title "Lupad over Talisay" basicTimeStep 40 FPS 25 coordinateSystem "ENU" optimalThreadCount 4
}}
DEF VIEW Viewpoint {{ orientation -0.14 0.12 0.98 1.42 position -150 -520 150 fieldOfView 0.85 near 1 far 40000 }}
Background {{
  skyColor [ 0.72 0.77 0.8 ] luminosity 0.8
  {" ".join(f'{k}Url [ "pictures/sky_{k}.jpg" ] {k}IrradianceUrl [ "pictures/light_{k}.hdr" ]' for k in ("back", "bottom", "front", "left", "right", "top"))}
}}
DirectionalLight {{ direction {" ".join(f"{-v:.3f}" for v in sky.SUN)} intensity 9 color 1 0.94 0.84 ambientIntensity 0 castShadows TRUE }}
Fog {{ color 0.76 0.8 0.82 fogType "EXPONENTIAL" visibilityRange 11000 }}
{chr(10).join(S)}
Robot {{
  name "replay" supervisor TRUE controller "replay" controllerArgs [ {" ".join('"' + n + '"' for n in names)} ]
  children [
    {chr(10).join(robots)}
    DEF FILM Pose {{ translation 0 0 200 children [ Camera {{ name "film" width {film[0]} height {film[1]} fieldOfView 0.85 near 0.5 far 40000 antiAliasing TRUE }} ] }}
  ]
}}
"""
    (W / "talisay.wbt").write_text(world)
    shutil.copytree(HERE.parent / "webots/controllers/replay", out / "controllers/replay", dirs_exist_ok=True)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print("world with", len(S), "shapes,", len(t.f), "tree triangles,", round(size / 1e6, 1), "MB")
    return a, m


if __name__ == "__main__":
    main(
        sys.argv[1],
        sys.argv[2],
        sys.argv[3],
        sys.argv[4].split(",") if len(sys.argv) > 4 else ["d1-1", "d2-1", "d3-1", "d4-1"],
    )
