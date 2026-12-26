"""The town and the flown drones in Blender, for finer pictures than a browser draws. Needs pip install bpy (or a Blender of version 5).

python3 to_blender.py <flown folder> <out.blend> [names]                 everything as a file to open in Blender: the flights are its animation,
                                                                       and it has a camera behind every drone, one under it, and one far above
python3 to_blender.py <flown folder> <out.jpg> at=655 [names]           one picture, that many seconds after the first take-off
Options: samples=64 size=1920x1080 follow=1 (1 to 4: which drone) view=behind (behind, under, above)"""

import sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
import blender as B
from to_page import tracks
from town import Town

COLOURS = [(236, 120, 28), (60, 150, 230), (226, 70, 127), (90, 190, 90)]
FPS, HZ = 30, 5
WIDE = 2 * np.degrees(
    np.arctan(np.tan(np.radians(42)) * 0.8716)
)  # across a 16:9 film picture of the drone's wide camera


def quaternion(q):
    return Quaternion((q[3], q[0], q[1], q[2]))


def behind(p, yaw, back=5.6, up=2.7, ahead=15.0, down=8.2):
    """Where the camera behind a drone is, and where it looks."""
    n = np.c_[np.cos(yaw), np.sin(yaw), 0 * yaw]
    return p - n * back + [0, 0, up], p + n * ahead - [0, 0, down]


def yaws(q, r=8):
    """The heading, smoothed over 1.6 s each way so that the camera does not shake."""
    x, y, z, w = q.T
    a = np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    k = 1 - np.abs(np.arange(-r, r + 1)) / (r + 1)
    s = lambda v: np.convolve(np.pad(v, r, mode="edge"), k, "valid")
    return a, np.arctan2(s(np.sin(a)), s(np.cos(a)))


def look(at, to):
    """The turn of a camera at one place that looks at another, for every moment."""
    d = to - at
    return [Vector(v).to_track_quat("-Z", "Y") for v in d]


def straight_down(yaw):
    """The turn of the drone's own camera: straight down, the top of the picture where the nose points."""
    return [Quaternion((0, 0, 1), a - np.pi / 2) for a in yaw]


def film(o, places=None, turns=None):
    """Writes a whole flight into an object as key frames, HZ of them a second."""
    o.rotation_mode = "QUATERNION"
    a = bpy.data.actions.new(o.name)
    slot = a.slots.new(id_type="OBJECT", name=o.name)
    bag = a.layers.new("flight").strips.new(type="KEYFRAME").channelbag(slot, ensure=True)
    o.animation_data_create()
    o.animation_data.action, o.animation_data.action_slot = a, slot
    for path, v in (("location", places), ("rotation_quaternion", turns)):
        if v is None:
            continue
        v = np.array([tuple(q) for q in v])
        if path != "location":
            v[1:] *= np.cumprod(np.where((v[1:] * v[:-1]).sum(1) < 0, -1, 1))[:, None]  # the short way round
        v = np.round(v * 4096) / 4096  # a quarter of a millimetre. Round numbers pack better
        for i in range(v.shape[1]):
            f = bag.fcurves.new(path, index=i)
            f.keyframe_points.add(len(v))
            f.keyframe_points.foreach_set("co", np.c_[1 + np.arange(len(v)) * FPS / HZ, v[:, i]].ravel())
            f.keyframe_points.foreach_set("interpolation", np.ones(len(v), int))  # straight lines between them
            f.update()


def eye_turns(q):
    """The camera under the drone looks straight down however the body leans: its turn against the body."""
    out = []
    for a in q:
        R = np.array(quaternion(a).to_matrix())
        nose = R[:, 0] * [1, 1, 0] / np.linalg.norm(R[:2, 0])
        down = np.array([0, 0, -1.0])
        out.append(Matrix((R.T @ np.c_[down, np.cross(nose, down), nose]).tolist()).to_quaternion())
    return out


def main(flown, out, names, at=None, samples=64, size=(1920, 1080), follow=1, view="behind"):
    town = Town()
    tr = tracks(flown, names, HZ)
    s = B.start(samples, size)
    T = tr[follow - 1]
    i = 0 if at is None else min(len(T["t"]) - 1, round(at * HZ))
    B.scene(town, town.meshes(), near=None if at is None else T["p"][i, :2], far=2600)
    B.sky(30, 225, 0.13)
    M = {}
    for n, t in zip(names, tr):
        k = min(i, len(t["t"]) - 1)
        M[n] = Matrix.Translation(t["p"][k]) @ quaternion(t["q"][k]).to_matrix().to_4x4()
    ships = B.fleet(M, dict(zip(names, COLOURS)))
    cams = {}
    for n, t in zip(names, tr):
        yaw, calm = yaws(t["q"])
        a, b = behind(t["p"], calm)
        cams[n, "behind"] = (a, look(a, b), 52)
        cams[n, "under"] = (t["p"] - [0, 0, 0.3], straight_down(yaw), WIDE)
    high = np.array([[-560.0, 740 - 2720, 3060.0]])
    cams["all", "above"] = (high, look(high, np.array([[-560.0, 800.0, 0.0]])), 72)
    for (n, w), (a, turn, fov) in cams.items():
        k = min(i, len(a) - 1)
        c = B.camera(a[k], (0, 0, 0), fov, f"{w} {n}")
        c.rotation_mode = "QUATERNION"
        c.rotation_quaternion = turn[k]
        if w == "under":  # it hangs on the drone's own camera, which looks straight down all the time
            bpy.context.view_layer.update()
            here = c.matrix_world.copy()
            c.parent = ships[n][1]
            c.matrix_parent_inverse.identity()
            c.matrix_basis = ships[n][1].matrix_world.inverted() @ here
        elif at is None and len(a) > 1:
            film(c, a, turn)
    s.camera = bpy.data.objects[f"{view} all" if view == "above" else f"{view} {names[follow - 1]}"]
    if at is None:
        for n, t in zip(names, tr):
            film(ships[n][0], t["p"], [quaternion(q) for q in t["q"]])
            film(ships[n][1], turns=eye_turns(t["q"]))
        s.render.fps, s.frame_start, s.frame_end = FPS, 1, 1 + (max(len(t["t"]) for t in tr) - 1) * FPS // HZ
        s.frame_set(1 + 641 * FPS)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
        print(out, f"{Path(out).stat().st_size / 1e6:.0f} MB, {s.frame_end} frames")
    else:
        s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 93
        s.render.filepath = str(Path(out).resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    opt = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    flown, out, *names = [a for a in sys.argv[1:] if "=" not in a]
    main(
        flown,
        out,
        names[0].split(",") if names else ["d1-1", "d2-1", "d3-1", "d4-1"],
        float(opt["at"]) if "at" in opt else None,
        int(opt.get("samples", 64)),
        tuple(int(x) for x in opt.get("size", "1920x1080").split("x")),
        int(opt.get("follow", 1)),
        opt.get("view", "behind"),
    )
