"""Packs the 3D town, the flown tracks and what the drones saw for the web page.

python3 to_page.py <out folder> <flights folder> <flown folder> [names]"""

import base64, gzip, json, struct, sys
from pathlib import Path
import cv2, numpy as np, shapely, shapely.ops
from shapely import LineString, box
import pictures as X
from drone import EYE_AT, drone
from town import ROOFS, WALLS, WIDE, Town, noise

MID = (-350.0, 1700.0)  # so that every place fits into 16 bits at 10 cm
CORE = (-760, -620, 676, 816)  # drawn sharply: the coast that the flood reached


def paint(town, area, k, roads=True):
    """The ground seen from above, k metres to a pixel, with streets, yards and mud. North is at the top."""
    x0, y0, x1, y1 = area
    W, H = round((x1 - x0) / k), round((y1 - y0) / k)
    base = town.paint(2.0)
    w = town.window
    u, v = np.meshgrid((np.arange(W) + 0.5) * k + x0, y1 - (np.arange(H) + 0.5) * k)
    im = cv2.remap(
        base,
        ((u - w[0]) / 2 - 0.5).astype("f4"),
        ((w[3] - v) / 2 - 0.5).astype("f4"),
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    ).astype("f4")
    fine = noise((H, W), int(H * k / 1.1), 11) * 0.5 + noise((H, W), int(H * k / 3.7), 12) * 0.5
    im += (fine[..., None] - 0.5) * 26
    px = lambda p: np.round(np.c_[(np.asarray(p)[:, 0] - x0) / k, (y1 - np.asarray(p)[:, 1]) / k] * 16 - 8).astype("i4")
    if roads:
        frame = box(x0 - 20, y0 - 20, x1 + 20, y1 + 20)
        for big, colour in ((False, (158, 153, 142)), (True, (92, 92, 92))):
            lines = [LineString(p) for kind, _, _, p in town.map["roads"] if (WIDE.get(kind, 4) > 6.5) == big]
            wide = [WIDE.get(kind, 4) for kind, _, _, _ in town.map["roads"] if (WIDE.get(kind, 4) > 6.5) == big]
            mask, edge = np.zeros((H, W), "u1"), np.zeros((H, W), "u1")
            for l, m in zip(lines, wide):
                if not l.intersects(frame):
                    continue
                for extra, im_ in ((0.9, edge), (0, mask)):
                    p = l.buffer(m / 2 + extra, quad_segs=4)
                    cv2.fillPoly(im_, [px(p.exterior.coords)], 255, cv2.LINE_AA, 4)
                    if p.interiors:
                        cv2.fillPoly(im_, [px(r.coords) for r in p.interiors], 0, cv2.LINE_AA, 4)
            a = edge[..., None].astype("f4") / 255 * 0.55
            im = im * (1 - a) + np.array([132, 128, 118], "f4") * a
            a = mask[..., None].astype("f4") / 255
            im = im * (1 - a) + (np.array(colour, "f4") + (fine[..., None] - 0.5) * 22) * a
        if k < 0.6:  # the middle line of the main roads
            for kind, _, _, p in town.map["roads"]:
                if kind in ("trunk", "primary", "secondary"):
                    l = LineString(p)
                    for s in np.arange(1, l.length - 3, 9):
                        q = shapely.ops.substring(l, s, s + 3.6) if hasattr(shapely, "ops") else l
                        cv2.polylines(im, [px(q.coords)], False, (196, 194, 184), 1, cv2.LINE_AA, 4)
    # houses keep the ground beside them dark: light comes from everywhere but there
    near = np.zeros((H, W), "u1")
    for p in town.polys:
        b = p.bounds
        if b[2] > x0 - 9 and b[0] < x1 + 9 and b[3] > y0 - 9 and b[1] < y1 + 9:
            cv2.fillPoly(near, [px(p.exterior.coords)], 255, cv2.LINE_AA, 4)
    for r, a in ((1.4, 0.34), (4.5, 0.26)):
        im *= 1 - a * cv2.GaussianBlur(near, (0, 0), max(0.6, r / k))[..., None].astype("f4") / 255
    return np.clip(im, 0, 255).astype("u1")


class Pack:
    def __init__(self):
        self.head, self.data, self.n = {}, [], 0

    def add(self, name, a):
        """Whole numbers go in as steps from the number 1 to 9 places before, whichever packs best. world.js adds them up again."""
        a = np.ascontiguousarray(a)
        step = 0
        if a.dtype.kind in "iu" and a.size > 200:
            flat, best = a.ravel(), len(gzip.compress(a.tobytes(), 6))
            for s in (1, 2, 3, 4, 6, 9):
                d = flat.copy()
                d[s:] -= flat[:-s]
                n = len(gzip.compress(d.tobytes(), 6))
                if n < 0.97 * best:
                    step, best, a = s, n, d
        pad = -self.n % 4
        if pad:
            self.data.append(b"\0" * pad)
            self.n += pad
        t = {
            "int16": "i2",
            "uint16": "u2",
            "uint8": "u1",
            "int8": "i1",
            "float32": "f4",
            "uint32": "u4",
            "int32": "i4",
        }[a.dtype.name]
        self.head[name] = [t, self.n, a.size, step]
        b = a.tobytes()
        self.data.append(b)
        self.n += len(b)

    def write(self, path, **more):
        h = json.dumps(dict(arrays=self.head, **more), separators=(",", ":"), ensure_ascii=False).encode()
        h += b" " * (-(len(h) + 4) % 4)
        z = gzip.compress(struct.pack("<I", len(h)) + h + b"".join(self.data), 9, mtime=0)
        Path(path).write_text(
            json.dumps(
                dict(
                    about="The town, packed: gzip, then base64. to_page.py wrote it, world.js reads it.",
                    gz=base64.b64encode(z).decode(),
                )
            )
        )


def place(v):
    return np.round((np.asarray(v, float) - [MID[0], MID[1], 0]) * 10).astype("i2")


def tracks(flown, names, hz=5):
    """The flights as Webots logged them, on one clock that starts 3 s before the first take-off."""
    L = [np.fromfile(Path(flown) / f"{n}.bin", "f4").reshape(-1, 13).astype(float) for n in names]
    up = [np.flatnonzero(b[:, 3] > b[0, 3] + 0.3)[0] for b in L]
    t0 = min(b[i, 0] for b, i in zip(L, up)) - 3
    out = []
    for b in L:
        down = np.flatnonzero(b[:, 3] > b[0, 3] + 0.3)[-1]
        t = np.arange(t0, min(b[-1, 0], b[down, 0] + 6), 1 / hz)
        q = b[:, 4:8].copy()
        q[1:] *= np.sign(np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)))[:, None]
        g = lambda a: np.interp(t, b[:, 0], a)
        Q = np.c_[[g(q[:, i]) for i in range(4)]].T
        Q /= np.linalg.norm(Q, axis=1, keepdims=True)
        used = np.interp(t, b[:, 0], np.cumsum(b[:, 12]) * 0.04 / 3600)
        used -= used[0]
        out.append(
            dict(
                t=t - t0,
                p=np.c_[g(b[:, 1]), g(b[:, 2]), g(b[:, 3])],
                q=Q,
                wind=np.c_[g(b[:, 10]), g(b[:, 11])],
                power=g(b[:, 12]),
                used=used,
            )
        )
    return out


def squares(town, f, tr):
    """Every square of a flight: middle, second at which the drone was over it, share of its streets under water."""
    import math

    K, lon0, lat0 = 111318.84502145034, *town.origin
    from pyproj import Transformer

    T = Transformer.from_crs(32651, 4326, always_xy=True)
    q = np.array(f["squares"]) + np.array(f["box"][:2])
    lon, lat = T.transform(q[:, 0], q[:, 1])
    x, y = (lon - lon0) * K * math.cos(math.radians(lat0)), (lat - lat0) * K
    d = np.hypot(tr["p"][:, 0][None] - x[:, None], tr["p"][:, 1][None] - y[:, None])
    i = d.argmin(1)
    street = [LineString(p) for kind, _, _, p in town.map["roads"] if WIDE.get(kind, 4) > 3.9]
    t = shapely.STRtree(street)
    wet = np.zeros(len(x))
    for j in range(len(x)):
        b = box(x[j] - 60, y[j] - 60, x[j] + 60, y[j] + 60)
        P = []
        for k in t.query(b):
            l = street[k].intersection(b)
            if l.length > 1:
                P += [l.interpolate(s).coords[0] for s in np.arange(0, l.length, 4)]
        if P:
            P = np.array(P)
            wet[j] = (town.flooded(P[:, 0], P[:, 1]) > 0.15).mean()
    return np.c_[x, y], tr["t"][i], d.min(1), wet


def labels(town):
    """Names of barangays, and of the water, for the view from far."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    import math

    import core
    from pyproj import Transformer

    h = core.load("south")
    k = h["pieces"]
    P = core.RC[:k]
    mid = np.c_[(P[:, 0] + P[:, 2]) / 2, (P[:, 1] + P[:, 3]) / 2] + h["box"][:2]
    T = Transformer.from_crs(32651, 4326, always_xy=True)
    out = []
    for i, (name, place_) in enumerate(h["barangays"]):
        m = mid[h["bg"] == i]
        if len(m) < 20 or place_ != "Talisay City":
            continue
        lon, lat = T.transform(*np.median(m, axis=0))
        x, y = (
            (lon - town.origin[0]) * 111318.845 * math.cos(math.radians(town.origin[1])),
            (lat - town.origin[1]) * 111318.845,
        )
        w = town.window
        if w[0] + 100 < x < w[2] - 100 and w[1] < y < w[3] - 100:
            out.append([name, round(x), round(y), 0])
    return out + [["Mananga River", -190, 420, 1], ["Cebu Strait", 500, -900, 1]]


def main(out, flights, flown, names):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    a = Town()
    m = a.meshes()
    P = Pack()
    jpg = lambda n, im, q: cv2.imwrite(
        str(out / n), im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_PROGRESSIVE, 1]
    )
    webp = lambda n, im, q: cv2.imwrite(str(out / n), im[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, q])
    webp("ground.webp", paint(a, a.window, 2.0), 62)
    webp("ground-big.webp", paint(a, a.window, 1.0), 65)  # the big ones come later, and only to computers
    k = (CORE[2] - CORE[0]) / 4096
    core = paint(a, CORE, k)
    webp("core-big.webp", core, 66)
    webp("core.webp", cv2.resize(core, (2048, 2048), interpolation=cv2.INTER_AREA), 62)
    webp("far.webp", a.paint_far(), 70)
    jpg("wall.jpg", X.wall_texture(), 88)
    jpg("sheet.jpg", X.sheet_texture(), 85)
    for name, table in (("walls", WALLS), ("roofs", ROOFS), ("slabs", None)):
        g = m[name]
        P.add(name + "P", place(g.v))
        P.add(name + "U", np.round(np.clip(g.uv - g.uv.min(0) if name == "slabs" else g.uv, 0, 1000) * 64).astype("u2"))
        if table is not None:
            c = np.argmin(np.abs(g.c[::3].astype(int)[:, None] - table[None].astype(int)).sum(2), 1)
            P.add(name + "C", c.astype("u1"))
    P.add("ground", np.round(a.g[::2, ::2] * 20).astype("i2"))
    P.add("far", np.round(a.far).astype("i2"))

    f = m["far"]
    P.add("farZ", np.round(f.v[:, 2] * 10).astype("i2"))
    for name in ("flood", "river"):
        g = m[name]
        P.add(name + "P", place(g.v))
        P.add(name + "F", g.f.astype("u2") if len(g.v) < 65536 else g.f)
    P.add("floodA", m["flood"].c[:, 0])
    v = m["flood"].v
    deep = np.where(a.height(v[:, 0], v[:, 1], a.plume) < 1, 9, v[:, 2] - a.height(v[:, 0], v[:, 1]))
    P.add("floodD", np.round(np.clip(deep, 0, 1.5) * 170).astype("u1"))
    n = 0
    shapes = []
    for low in (True,):
        for v, f, c in X.tree_shapes(low=low):
            shapes.append([n, len(f) * 3])
            P.add(f"tree{len(shapes) - 1}P", np.round(v[f.ravel()] * 8000).clip(-32000, 32000).astype("i2"))
            P.add(f"tree{len(shapes) - 1}C", np.round(c[f.ravel()]).clip(0, 255).astype("u1"))
    for part, g in drone((255, 0, 255), 0.75).items():
        P.add(f"d_{part}P", np.round(g.v[g.f.ravel()] * 20000).astype("i2"))
        P.add(f"d_{part}C", g.c[g.f.ravel()])
    t = a.trees
    P.add("treesP", place(t[:, :3]))
    P.add("treesS", np.round(t[:, 3] * 10).astype("u1"))
    P.add("treesK", (t[:, 4] + 2 * t[:, 5]).astype("u1"))
    F = {f["name"]: f for f in json.load(open(Path(flights) / "flights.json"))}
    tr = tracks(flown, names)
    drones = []
    for i, (n, r) in enumerate(zip(names, tr)):
        P.add(f"t{i}P", np.round((r["p"] - [MID[0], MID[1], 0]) * 100).astype("i4"))
        P.add(f"t{i}Q", np.round(r["q"] * 32000).astype("i2"))
        P.add(f"t{i}W", np.round(r["wind"] * 5).clip(-127, 127).astype("i1"))
        P.add(f"t{i}E", np.round(r["power"]).astype("u2"))
        P.add(f"t{i}B", np.round(r["used"] / 263.2 * 1000).astype("u2"))
        xy, at, d, wet = squares(a, F[n], r)
        j = json.load(open(Path(flown) / f"{n}.json"))
        drones.append(
            dict(
                name=n,
                spot=F[n]["spot"]["name"],
                x=float(r["p"][0, 0]),
                y=float(r["p"][0, 1]),
                z=float(r["p"][0, 2]),
                secs=j["secs"],
                used=j["used"],
                plan=F[n]["secs"],
                km=round(F[n]["metres"] / 1000, 1),
                squares=[
                    [round(float(p[0])), round(float(p[1])), round(float(s), 1), round(float(w), 2)]
                    for p, s, w in zip(xy, at, wet)
                ],
            )
        )
        print(
            n,
            F[n]["spot"]["name"],
            len(xy),
            "squares, passed within",
            f"{d.max():.1f} m at most;",
            int((wet > 0.05).sum()),
            "with water",
        )

    P.write(
        out / "town.json",
        mid=MID,
        window=a.window,
        core=CORE,
        far=a.map["far"],
        origin=a.origin,
        hz=5,
        drones=drones,
        depth=a.depth,
        wind=F[names[0]]["wind"],
        roofs=ROOFS.tolist(),
        walls=WALLS.tolist(),
        houses=len(a.polys),
        wet=int((a.flooded(*np.array([p.centroid.coords[0] for p in a.polys]).T) > 0.3).sum()),
        trees=dict(all=len(t), made=int(t[:, 5].sum())),
        eye=EYE_AT.tolist(),
        labels=labels(a),
    )
    print({f.name: f"{f.stat().st_size / 1024:.0f} KB" for f in sorted(out.iterdir())})


if __name__ == "__main__":
    main(
        sys.argv[1],
        sys.argv[2],
        sys.argv[3],
        sys.argv[4].split(",") if len(sys.argv) > 4 else ["d1-1", "d2-1", "d3-1", "d4-1"],
    )
