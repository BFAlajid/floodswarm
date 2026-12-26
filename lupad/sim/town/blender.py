"""Puts the town into Blender (as a Python package: pip install bpy). Used by to_blender.py."""

import os
import bpy, cv2, numpy as np
from mathutils import Matrix, Vector
from pathlib import Path
from pictures import sheet_texture, tree_shapes, wall_texture

HAZE, AIR = 9000.0, (196, 203, 208)  # metres until two thirds are lost in the haze, and its colour
TMP = Path(os.environ.get("TOWN_TMP", "/tmp/town"))


def srgb(c):
    c = np.asarray(c, "f4") / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def put(name, m, mat, smooth=False):
    """One mesh of town.py as a Blender object."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(m.v))
    me.vertices.foreach_set("co", m.v.astype("f4").ravel())
    n = len(m.f)
    me.loops.add(n * 3)
    me.loops.foreach_set("vertex_index", m.f.astype("i4").ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype="i4"))
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    me.uv_layers.new(name="uv").data.foreach_set("uv", m.uv[m.f.ravel()].astype("f4").ravel())
    c = me.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.c_[srgb(m.c), np.ones(len(m.c), "f4")].astype("f4").ravel())
    me.update()
    me.validate()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


class Nodes:
    """A short way to write materials."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new("ShaderNodeOutputMaterial")

    def __call__(self, kind, links=None, **props):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (links or {}).items():
            s = n.inputs[k]
            if hasattr(v, "is_output") or isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, s)
            else:
                s.default_value = v
        return n

    def end(self, shader, haze=True):
        """The finished material. Far things fade into the air of a day with rain."""
        if haze:
            d = self("CameraData").outputs["View Distance"]
            for operation, by in (("MULTIPLY", 1 / HAZE), ("POWER", 2), ("MULTIPLY", -1)):
                d = self("Math", {0: d, 1: by}, operation=operation).outputs[0]
            f = self("Math", {0: d}, operation="EXPONENT").outputs[0]
            air = self("Emission", {"Color": (*srgb(AIR), 1), "Strength": 0.92})
            shader = self("MixShader", {0: f, 1: air.outputs[0], 2: shader}).outputs[0]
        self.t.links.new(shader, self.out.inputs["Surface"])
        return self.m


def image(name, rgb):
    TMP.mkdir(parents=True, exist_ok=True)
    p = str(TMP / f"{name}.png" if rgb.shape[0] < 600 else TMP / f"{name}.jpg")
    cv2.imwrite(p, rgb[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
    return bpy.data.images.load(p)


def materials(town):
    M = {}

    def plain(name, tex, rough, scale=None, tint=True, spec=0.3, metal=0.0):
        k = Nodes(name)
        t = k("TexImage", image=image(name, tex), interpolation="Cubic" if name in ("ground", "far") else "Linear")
        if scale:
            uv = k("UVMap", uv_map="uv")
            t = k(
                "TexImage",
                {"Vector": k("Mapping", {"Vector": uv.outputs[0], "Scale": scale}).outputs[0]},
                image=t.image,
            )
        col = t.outputs["Color"]
        if tint:
            col = k(
                "Mix",
                {6: k("VertexColor", layer_name="tint").outputs["Color"], 7: col, 0: 1.0},
                data_type="RGBA",
                blend_type="MULTIPLY",
            ).outputs[2]
        b = k("BsdfPrincipled", {"Base Color": col, "Roughness": rough, "Specular IOR Level": spec, "Metallic": metal})
        M[name] = k.end(b.outputs[0])

    plain("ground", town.paint(), 0.95, tint=False, spec=0.15)
    plain("far", town.paint_far(), 0.95, tint=False, spec=0.1)
    plain("walls", wall_texture(), 0.85)
    plain("roofs", sheet_texture(), 0.5, scale=(0.5, 0.5, 1), spec=0.45)
    for name, rough in (("asphalt", 0.75), ("concrete", 0.88), ("slabs", 0.9)):
        k = Nodes(name)
        g = k("TexCoord").outputs["Object"]
        n = k("TexNoise", {"Vector": g, "Scale": 0.35, "Detail": 6.0})
        ramp = k("MapRange", {"Value": n.outputs[0], 1: 0.3, 2: 0.7, 3: 0.72, 4: 1.12})
        c = k(
            "Mix",
            {6: k("VertexColor", layer_name="tint").outputs["Color"], 7: ramp.outputs[0], 0: 1.0},
            data_type="RGBA",
            blend_type="MULTIPLY",
        )
        M[name] = k.end(
            k("BsdfPrincipled", {"Base Color": c.outputs[2], "Roughness": rough, "Specular IOR Level": 0.3}).outputs[0]
        )

    def water(name, colour, rough, wave, scale, strength, alpha=1.0, into=None):
        k = Nodes(name)
        g = k("TexCoord").outputs["Object"]
        a = k("TexNoise", {"Vector": g, "Scale": scale, "Detail": 4.0, "Roughness": 0.6})
        big = k("TexNoise", {"Vector": g, "Scale": 0.012, "Detail": 3.0})
        c = k("Mix", {6: (*srgb(colour), 1), 7: (*(srgb(colour) * 0.72), 1), 0: big.outputs[0]}, data_type="RGBA")
        base = c.outputs[2]
        if into:  # brown water that loses itself in the sea
            base = k(
                "Mix",
                {6: (*srgb(into), 1), 7: base, 0: k("VertexColor", layer_name="tint").outputs["Color"]},
                data_type="RGBA",
            ).outputs[2]
        bump = k("Bump", {"Height": a.outputs[0], "Strength": strength, "Distance": wave})
        b = k(
            "BsdfPrincipled",
            {
                "Base Color": base,
                "Roughness": rough,
                "IOR": 1.33,
                "Specular IOR Level": 0.5,
                "Normal": bump.outputs[0],
                "Alpha": alpha,
            },
        )
        M[name] = k.end(b.outputs[0])

    water("flood", (122, 97, 68), 0.08, 0.05, 1.1, 0.35, 0.95, into=(70, 84, 80))
    water("river", (122, 100, 72), 0.12, 0.08, 0.8, 0.5)
    water("sea", (70, 84, 80), 0.16, 0.35, 0.16, 0.7)
    return M


def plant(town, near=None, far=1e9):
    """All trees as one instance per tree. near: (x, y), only those within far metres."""
    k = Nodes("leaf")
    c = k("VertexColor", layer_name="tint").outputs["Color"]
    i = k("ObjectInfo")
    hue = k(
        "HueSaturation",
        {
            "Color": c,
            "Hue": k("MapRange", {"Value": i.outputs["Random"], 3: 0.47, 4: 0.53}).outputs[0],
            "Value": k("MapRange", {"Value": i.outputs["Random"], 3: 0.75, 4: 1.25}).outputs[0],
        },
    )
    m = k.end(
        k("BsdfPrincipled", {"Base Color": hue.outputs[0], "Roughness": 0.8, "Specular IOR Level": 0.2}).outputs[0]
    )
    from town import Mesh

    kinds = []
    for j, (v, f, col) in enumerate(tree_shapes()):
        o = put(
            f"tree{j}",
            Mesh(v.astype("f4"), f.astype("u4"), np.zeros((len(v), 2), "f4"), col.astype("u1")),
            m,
            smooth=j < 5,
        )
        o.hide_render = True
        kinds.append(o.data)
        o.hide_viewport = True
    r = np.random.default_rng(2)
    t = town.trees
    if near is not None:
        t = t[np.hypot(t[:, 0] - near[0], t[:, 1] - near[1]) < far]
    col = bpy.data.collections.new("trees")
    bpy.context.scene.collection.children.link(col)
    for x, y, z, s, palm, _ in t:
        o = bpy.data.objects.new("t", kinds[5 + r.integers(3) if palm else r.integers(5)])
        o.matrix_world = (
            Matrix.Translation((x, y, z - 0.1))
            @ Matrix.Rotation(r.random() * 6.28, 4, "Z")
            @ Matrix.Diagonal((s * r.uniform(0.85, 1.15), s * r.uniform(0.85, 1.15), s, 1))
        )
        col.objects.link(o)
    return len(t)


def start(samples=48, size=(1920, 1080), threads=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.04
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transparent_max_bounces = (
        5,
        2,
        2,
        6,
    )
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = size
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    if threads:
        s.render.threads_mode, s.render.threads = "FIXED", threads
    return s


def sky(sun_height=28, sun_from=215, strength=0.16, haze=0.0):
    """A hazy afternoon after the rain."""
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    n = w.node_tree
    n.nodes.clear()
    out, bg = n.nodes.new("ShaderNodeOutputWorld"), n.nodes.new("ShaderNodeBackground")
    tex = n.nodes.new("ShaderNodeTexSky")
    kinds = tex.bl_rna.properties["sky_type"].enum_items.keys()
    tex.sky_type = next(k for k in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE") if k in kinds)
    tex.sun_elevation, tex.sun_rotation = np.radians(sun_height), np.radians(sun_from)
    tex.sun_disc = False
    for k, v in dict(air_density=1.4, dust_density=4.0, aerosol_density=4.0, ozone_density=1.2).items():
        if hasattr(tex, k):
            setattr(tex, k, v)
    mix = n.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[0].default_value = 0.45
    mix.inputs[7].default_value = (3.2, 3.3, 3.4, 1)
    n.links.new(tex.outputs[0], mix.inputs[6])
    n.links.new(mix.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = strength
    n.links.new(bg.outputs[0], out.inputs[0])
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.angle, l.color = 3.4, np.radians(1.6), (1, 0.93, 0.83)
    o = bpy.data.objects.new("sun", l)
    a, e = np.radians(sun_from), np.radians(sun_height)
    d = Vector((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)))
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def camera(at, to, fov=45, name="cam"):
    c = bpy.data.objects.get(name) or bpy.data.objects.new(name, bpy.data.cameras.new(name))
    if c.name not in bpy.context.collection.objects:
        bpy.context.collection.objects.link(c)
    c.data.angle = np.radians(fov)
    c.data.clip_start, c.data.clip_end = 0.3, 40000
    c.location = at
    c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = c
    return c


def scene(town, meshes, trees=True, near=None, far=1e9):
    M = materials(town)
    for k, m in meshes.items():
        put(k, m, M[k], smooth=k in ("ground", "far", "flood", "river"))
    from town import Mesh

    R = 15000.0
    q = np.array([[-R, -R, 0], [R, -R, 0], [R, R, 0], [-R, R, 0]], "f4")
    put("sea", Mesh(q, np.array([[0, 1, 2], [0, 2, 3]], "u4"), q[:, :2], np.full((4, 3), 255, "u1")), M["sea"])
    return plant(town, near, far) if trees else 0


def fleet(poses, colours, blur=True):
    """Drones at their places. poses: name -> 4 x 4 matrix (body to world). Returns name -> (body, camera) so that a film can move them."""
    from drone import EYE_AT, drone

    k = Nodes("paint")
    paint = k.end(
        k(
            "BsdfPrincipled",
            {
                "Base Color": k("VertexColor", layer_name="tint").outputs["Color"],
                "Roughness": 0.38,
                "Specular IOR Level": 0.5,
                "Coat Weight": 0.15,
            },
        ).outputs[0],
        haze=False,
    )
    k = Nodes("lamp")
    lamp = k.end(
        k("Emission", {"Color": k("VertexColor", layer_name="tint").outputs["Color"], "Strength": 14.0}).outputs[0],
        haze=False,
    )
    k = Nodes("disc")
    see = k("BsdfTransparent")
    disc = k.end(
        k(
            "MixShader",
            {
                0: 0.16,
                1: see.outputs[0],
                2: k("BsdfPrincipled", {"Base Color": (0.05, 0.05, 0.055, 1), "Roughness": 0.4}).outputs[0],
            },
        ).outputs[0],
        haze=False,
    )
    out = {}
    for name, m in poses.items():
        root = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(root)
        root.matrix_world = Matrix(m)
        eye = None
        for part, mesh in drone(colours[name]).items():
            o = put(
                f"{name} {part}", mesh, {"lamps": lamp, "discs": disc}.get(part, paint), smooth=part not in ("discs",)
            )
            o.parent = root
            if part == "frame":
                o.data.set_sharp_from_angle(angle=np.radians(38)) if hasattr(o.data, "set_sharp_from_angle") else None
            if part == "eye":
                o.location = EYE_AT
                eye = o
                # the camera looks straight down however the drone leans
                R = np.array(m)[:3, :3]
                nose = R[:, 0] * [1, 1, 0]
                nose /= max(1e-6, np.linalg.norm(nose))
                down = np.array([0, 0, -1.0])
                W = np.c_[down, np.cross(nose, down), nose]
                o.rotation_mode = "QUATERNION"
                o.rotation_quaternion = Matrix((R.T @ W).tolist()).to_quaternion()
        out[name] = (root, eye)
    return out
