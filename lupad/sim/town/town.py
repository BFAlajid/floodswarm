"""The coast of Talisay in 3D, from talisay.npz (made by cut.py). Every other script here builds on this one.

What is real: every house's outline and place, every street, the coast, the river, the hills, and which ground was under water on 4 November 2025.
What is made up: how high the houses are (the map knows it for 1 in 100), their roofs and colours, how deep the water stood, and the trees in the yards.

town = Town(); town.meshes: name -> Mesh with corners, triangles, texture places and a colour per corner. x east, y north, z up, metres.
"""

import json
from dataclasses import dataclass
from pathlib import Path
import cv2, numpy as np, shapely
from mapbox_earcut import triangulate_float64
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from shapely import LineString, Polygon, STRtree, box

HERE = Path(__file__).resolve().parent
DEPTH = 1.15  # metres of water on the flooded ground. Made up: the satellite saw where, not how deep
WIDE = dict(
    trunk=15,
    primary=12,
    secondary=10,
    tertiary=8,
    trunk_link=7,
    primary_link=7,
    unclassified=5.5,
    residential=5,
    living_street=4.5,
    service=3.8,
)
ROOFS = np.array(
    [
        [168, 166, 160],
        [142, 84, 62],
        [156, 60, 48],
        [92, 116, 92],
        [82, 104, 134],
        [178, 110, 78],
        [205, 200, 190],
        [120, 112, 104],
    ],
    "u1",
)
ROOFP = np.array([0.26, 0.17, 0.15, 0.11, 0.1, 0.1, 0.06, 0.05])
WALLS = np.array(
    [
        [226, 220, 206],
        [214, 200, 172],
        [196, 196, 190],
        [186, 204, 188],
        [186, 198, 212],
        [222, 190, 172],
        [168, 162, 152],
        [236, 232, 224],
    ],
    "u1",
)
WALLP = np.array([0.24, 0.17, 0.14, 0.09, 0.08, 0.08, 0.1, 0.1])


@dataclass
class Mesh:
    v: np.ndarray  # corners, n x 3
    f: np.ndarray  # triangles, m x 3
    uv: np.ndarray  # places on the texture, n x 2
    c: np.ndarray  # colour of every corner, n x 3
    n: np.ndarray | None = None  # normals; none for flat faces


class Bag:
    """Collects loose triangles with flat faces."""

    def __init__(self):
        self.v, self.uv, self.c = [], [], []

    def tri(self, p, uv, col):
        self.v += p
        self.uv += uv
        self.c += [col] * 3

    def quad(self, a, b, c, d, uv, col):
        self.tri([a, b, c], [uv[0], uv[1], uv[2]], col)
        self.tri([a, c, d], [uv[0], uv[2], uv[3]], col)

    def mesh(self):
        n = len(self.v)
        return Mesh(
            np.array(self.v, "f4").reshape(n, 3),
            np.arange(n, dtype="u4").reshape(-1, 3),
            np.array(self.uv, "f4").reshape(n, 2),
            np.array(self.c, "u1").reshape(n, 3),
        )


def earcut(p: Polygon):
    rs = [np.array(r.coords)[:-1] for r in (p.exterior, *p.interiors)]
    v = np.concatenate(rs)
    return v, triangulate_float64(v, np.cumsum([len(r) for r in rs]).astype("u4")).reshape(-1, 3)


def noise(shape, cells, seed):
    r = np.random.default_rng(seed).random((cells + 3, int(cells * shape[1] / shape[0]) + 3)).astype("f4")
    return cv2.resize(r, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC)


step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


class Town:
    CELL = 10.0  # the ground is shaped on a grid of 10 m and drawn on one of 20 m

    def __init__(self, src=HERE / "talisay.npz", depth=DEPTH, seed=7):
        z = np.load(src)
        self.map = m = json.loads(z["map"].tobytes())
        self.origin, self.window, self.depth, self.seed = tuple(m["origin"]), tuple(m["window"]), depth, seed
        self.near, self.far = z["near"] / 10.0, z["far"].astype(float)
        self.wet = np.unpackbits(z["wet"])[: np.prod(z["shape"])].reshape(z["shape"]).astype(float)
        self._ground()
        self._houses()

    # ---------- ground, coast, flood ----------
    def _ground(self):
        w, k = self.window, self.CELL
        self.gx, self.gy = np.arange(w[0], w[2] + 1, k), np.arange(w[1], w[3] + 1, k)
        X, Y = np.meshgrid(self.gx, self.gy)
        g = map_coordinates(self.near, [(Y - w[1]) / 20, (X - w[0]) / 20], order=1, mode="nearest")
        flat = gaussian_filter(g, 4)
        slope = gaussian_filter(np.hypot(*np.gradient(flat, k)), 3)
        hill = step(slope, 0.05, 0.13)
        g = (
            flat * (1 - hill) + gaussian_filter(g, 1.2) * hill
        )  # the radar map counts roofs as ground; in the flat town that is smoothed away
        # sea or land: the coast lines and the frame cut the window into pieces
        big = box(w[0] - 2500, w[1] - 2500, w[2] + 2500, w[3] + 2500)
        lines = [LineString(c) for c in self.map["coast"]]
        parts = shapely.get_parts(shapely.polygonize([shapely.node(shapely.union_all([*lines, big.exterior]))]))
        fx = np.arange(-self.map["far"], self.map["far"] + 1, 100.0)
        F = np.meshgrid(fx, fx)
        inside = lambda p: self.far[shapely.contains_xy(p, *F)]
        land = [p for p in parts if (h := inside(p)).size and h.mean() > 0.7 or not h.size and p.area < 2e4]
        self.land = shapely.union_all(land)
        L = shapely.contains_xy(self.land, X, Y)
        shore = gaussian_filter(np.where(L, distance_transform_edt(L), -distance_transform_edt(~L)) * k, 0.8)
        g = np.where(
            shore > 0, np.maximum(g, 1.0) * (1 - np.exp(-np.maximum(shore, 0) / 14)), np.maximum(shore * 0.12, -4)
        )
        # the river above its mouth: the map has its middle line, the banks are made up, 26 m for a river and 7 m for a stream
        self.stream = np.full(g.shape, -50.0)
        for kind, half in (("stream", 3.5), ("river", 15.0)):
            run = [LineString(r) for k_, r in self.map["rivers"] if k_ == kind]
            if run:
                d = shapely.distance(shapely.points(X, Y), shapely.union_all(run))
                bed = gaussian_filter(np.minimum(g, 60 + 0 * g), 2) - 0.9
                in_ = (d < half + 9) & (shore > 4) & (hill < 0.6)
                cut = 1 - step(d, half - 2, half + 8)
                g = np.where(in_, g * (1 - cut) + (bed - 1.6) * cut, g)
                self.stream = np.where(
                    in_ & (d < half + 7), np.maximum(self.stream, np.maximum(bed, 0.05)), self.stream
                )
        # the flood: the satellite's squares of 30 m, softened at the edges
        wet = np.pad(self.wet, ((0, 1), (0, 1)), mode="edge")
        F = gaussian_filter(wet, 1.5)
        near_sea = 1 - np.exp(-np.maximum(shore, 0) / 30)
        level = (gaussian_filter(np.maximum(g, 0.9), 7) + 0.3) * near_sea + 0.06
        rate = np.clip((F - 0.42) / 0.33, -0.5, 1)
        spill = gaussian_filter(np.where(shore > 0, F, 0), 5) * 2.2  # the brown water runs out into the sea
        plume = np.clip(spill, 0, 1) * np.exp(np.minimum(shore, 0) / 60)
        inland = step(
            gaussian_filter(L.astype(float), 11), 0.38, 0.6
        )  # a river mouth between two banks carries the mud
        plume = np.maximum(plume, inland * (shore <= 0) * 0.97)
        self.water = np.where(shore > 0, np.where(F > 0.02, level, -50.0), np.where(plume > 0.02, 0.06, -50.0))
        self.plume = np.where(shore > 0, 1.0, plume)
        F = np.where(shore > 0, F, 0)
        blend = step(F, 0.03, 0.42)
        self.dry = g
        self.g = g * (1 - blend) + (level - rate * self.depth) * blend
        self.F = F

    def height(self, x, y, of=None):
        w, k = self.window, self.CELL
        return map_coordinates(
            self.g if of is None else of,
            [(np.asarray(y, float) - w[1]) / k, (np.asarray(x, float) - w[0]) / k],
            order=1,
            mode="nearest",
        )

    def flooded(self, x, y):
        """Metres of water at a place, 0 on dry ground."""
        return np.maximum(0, self.height(x, y, self.water) - self.height(x, y)) * (self.height(x, y, self.F) > 0.3)

    # ---------- houses ----------
    def _houses(self):
        """Outline, foot, eaves, ridge and colours of every house."""
        polys, tags = [], []
        for kind, levels, ring in self.map["houses"]:
            p = Polygon(ring)
            if not p.is_valid:
                p = p.buffer(0)
            if p.geom_type != "Polygon" or p.area < 6:
                continue
            polys.append(shapely.remove_repeated_points(shapely.orient_polygons(shapely.simplify(p, 0.15)), 0.05))
            tags.append((kind, levels))
        self.polys, self.tags = np.array(polys, object), tags
        t = STRtree(self.polys)
        a, b = t.query(self.polys, "dwithin", 0.25)
        root = np.arange(len(polys))  # houses that share walls belong to one row: same height, same roof

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i

        for i, j in zip(a, b):
            if i < j:
                root[find(j)] = find(i)
        self.row = np.array([find(i) for i in range(len(polys))])
        area = shapely.area(self.polys)
        self.foot = np.zeros(len(polys))
        self.eaves = np.zeros(len(polys))
        self.look = np.zeros((len(polys), 3), int)  # storeys, roof colour, wall colour
        for i, p in enumerate(polys):
            r = np.random.default_rng((self.seed, int(self.row[i])))
            u, a = r.random(4), area[i]
            kind, lv = tags[i]
            if lv:
                n = max(1, round(float(lv)))
            elif a < 48:
                n = 2 if u[0] < 0.7 else 1
            elif a < 130:
                n = 2 if u[0] < 0.42 else 1
            elif a < 420:
                n = 3 if u[0] < 0.1 else 2 if u[0] < 0.6 else 1
            else:
                n = 2
            h = n * 2.9 if a < 700 or lv or kind == "school" else 5.5 + 2.5 * u[1]
            if kind == "church":
                h = 8.5
            xy = np.array(p.exterior.coords)[:-1]
            z = self.height(xy[:, 0], xy[:, 1])
            self.foot[i] = z.min() - 0.4
            self.eaves[i] = np.median(z) + h
            own = np.random.default_rng((self.seed, 99, i)).random()
            wall = u[3] if own < 0.55 else own * 7 % 1
            self.look[i] = (
                n,
                np.searchsorted(np.cumsum(ROOFP), u[2] * 0.9999),
                np.searchsorted(np.cumsum(WALLP), wall * 0.9999),
            )
        self.tree = t

    def _build(self):
        walls, roofs, flats = Bag(), Bag(), Bag()
        T = np.tan(np.radians(21))
        self.top = self.eaves.copy()  # the highest point of every house
        for i, p in enumerate(self.polys):
            ring = np.array(p.exterior.coords)[:-1]
            n, rc, wc = self.look[i]
            z0, z1 = self.foot[i], self.eaves[i]
            storey = max(2.7, (z1 - z0) / max(1, round((z1 - z0) / 2.95)))
            R, W = ROOFS[rc], WALLS[wc]
            box_ = p.minimum_rotated_rectangle
            square = box_.area > 0 and p.area / box_.area > 0.86 and not p.interiors
            if square and len(ring) != 4:
                ring = np.array(shapely.orient_polygons(box_).exterior.coords)[:-1]
            m = len(ring)
            for k in range(m):
                a, b = ring[k], ring[(k + 1) % m]
                l = np.hypot(*(b - a))
                bays = max(1, round(l / 3.1))
                v = (z1 - z0) / storey
                walls.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), [(0, 0), (bays, 0), (bays, v), (0, v)], W)
            if square:
                e = [np.hypot(*(ring[(k + 1) % 4] - ring[k])) for k in range(4)]
                s = 0 if e[0] + e[2] >= e[1] + e[3] else 1  # the ridge runs along the longer side
                shared = [
                    self._touch(i, (ring[k] + ring[(k + 1) % 4]) / 2, ring[(k + 1) % 4] - ring[k]) for k in range(4)
                ]
                if shared[s] or shared[s + 2]:  # row houses: along the row
                    s = 1 - s
                q = np.roll(ring, -s, axis=0)
                sh = np.roll(shared, -s)
                half = np.hypot(*(q[2] - q[1])) / 2
                rise = min(half * (T if p.area < 500 else 0.12), 3.2)
                t0 = rise / half
                r0, r1 = (q[3] + q[0]) / 2, (q[1] + q[2]) / 2
                along = (r1 - r0) / max(1e-6, np.hypot(*(r1 - r0)))
                for a, b, r in ((q[1], q[2], r1), (q[3], q[0], r0)):
                    walls.tri([(*a, z1), (*b, z1), (*r, z1 + rise)], [(0.02, 0.02), (0.1, 0.02), (0.06, 0.08)], W)
                g0, g1 = 0.0 if sh[3] else 0.35, 0.0 if sh[1] else 0.35
                o = 0.0 if p.area < 48 and (sh[0] or sh[2]) else 0.45
                A, B = r0 - along * g0, r1 + along * g1
                L = np.hypot(*(B - A))
                S = (half + o) * np.hypot(1, t0)
                for a, b, x, y in ((q[0], q[1], A, B), (q[2], q[3], B, A)):
                    mid = (a + b) / 2 - (r0 + r1) / 2
                    out = mid - along * (mid @ along)
                    out = out / max(1e-6, np.hypot(*out)) * (half + o)
                    zo = z1 - o * t0 + 0.06
                    roofs.quad(
                        (*(x + out), zo),
                        (*(y + out), zo),
                        (*y, z1 + rise + 0.06),
                        (*x, z1 + rise + 0.06),
                        [(0, 0), (L, 0), (L, S), (0, S)],
                        R,
                    )
                self.top[i] = z1 + rise
            else:
                d = min(2.4, 0.42 * np.sqrt(p.area))
                top = p.buffer(-d, join_style="mitre") if p.area < 700 and not p.interiors else Polygon()
                ins = (
                    np.array(top.exterior.coords)[:-1]
                    if top.geom_type == "Polygon" and not top.is_empty
                    else np.zeros((0, 2))
                )
                if len(ins) == m:  # a hipped roof with a flat middle
                    ins = np.array(shapely.orient_polygons(top).exterior.coords)[:-1]
                    ins = np.roll(ins, -int(np.argmin(np.hypot(*(ins - ring[0]).T))), axis=0)
                    rise = d * T
                    for k in range(m):
                        a, b, c, e = ring[k], ring[(k + 1) % m], ins[(k + 1) % m], ins[k]
                        l = np.hypot(*(b - a))
                        roofs.quad(
                            (*a, z1),
                            (*b, z1),
                            (*c, z1 + rise),
                            (*e, z1 + rise),
                            [(0, 0), (l, 0), (l - d, d), (d, d)],
                            R,
                        )
                    v, f = earcut(Polygon(ins))
                    self.top[i] = z1 + rise
                    for t in f:
                        roofs.tri([(*v[j], z1 + rise) for j in t], [tuple(v[j]) for j in t], R)
                else:
                    v, f = earcut(p)
                    col = R if p.area > 700 else np.array([176, 172, 164], "u1")
                    for t in f:
                        (roofs if p.area > 700 else flats).tri(
                            [(*v[j], z1) for j in t], [tuple(v[j] / (1 if p.area > 700 else 6)) for j in t], col
                        )
        return dict(walls=walls.mesh(), roofs=roofs.mesh(), slabs=flats.mesh())

    def _touch(self, i, mid, edge):
        out = np.array([edge[1], -edge[0]]) / max(1e-6, np.hypot(*edge))
        j = self.tree.query(shapely.Point(mid + out * 0.35), "within")
        return any(k != i for k in j)

    # ---------- streets, water, trees ----------
    def _ribbons(self):
        groups = dict(asphalt=[], concrete=[])
        for kind, _, _, pts in self.map["roads"]:
            groups[
                "asphalt"
                if kind in ("trunk", "primary", "secondary", "tertiary", "trunk_link", "primary_link")
                else "concrete"
            ].append(LineString(pts).buffer(WIDE.get(kind, 4) / 2, cap_style="round", join_style="round", quad_segs=3))
        out, w = {}, self.window
        main = shapely.union_all(groups["asphalt"])
        self.paved = shapely.union_all([main, *groups["concrete"]])
        for name, lift in (("asphalt", 0.17), ("concrete", 0.12)):
            u = main if name == "asphalt" else shapely.union_all(groups[name])
            u = shapely.simplify(u, 0.12)
            V, F, n = [], [], 0
            parts = shapely.get_parts(u)
            t = STRtree(parts)
            for x in np.arange(w[0], w[2], 250.0):
                for y in np.arange(w[1], w[3], 250.0):
                    for j in t.query(box(x, y, x + 250, y + 250)):
                        for p in shapely.get_parts(shapely.clip_by_rect(parts[j], x, y, x + 250, y + 250)):
                            if p.geom_type != "Polygon" or p.area < 0.5:
                                continue
                            v, f = earcut(shapely.segmentize(p, 9))
                            V.append(np.c_[v, self.height(v[:, 0], v[:, 1]) + lift])
                            F.append(f + n)
                            n += len(v)
            v = np.concatenate(V)
            f = np.concatenate(F).astype("u4")
            a, b, c = (v[f[:, k], :2] for k in range(3))
            turn = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0] < 0
            f[turn] = f[turn][:, ::-1]
            col = np.tile(np.array([[96, 95, 94]] if name == "asphalt" else [[168, 164, 154]], "u1"), (len(v), 1))
            out[name] = Mesh(
                v.astype("f4"), f, (v[:, :2] / 8).astype("f4"), col, np.tile(np.array([[0, 0, 1]], "f4"), (len(v), 1))
            )
        return out

    def grid(self, z, keep=None, every=1, lift=0.0):
        gx, gy, z = self.gx[::every], self.gy[::every], z[::every, ::every] + lift
        ny, nx = z.shape
        X, Y = np.meshgrid(gx, gy)
        i = np.arange(ny * nx).reshape(ny, nx)
        a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        ok = (
            np.ones(len(a), bool)
            if keep is None
            else (
                keep[::every, ::every][:-1, :-1]
                | keep[::every, ::every][1:, 1:]
                | keep[::every, ::every][:-1, 1:]
                | keep[::every, ::every][1:, :-1]
            ).ravel()
        )
        f = np.concatenate([np.c_[a, b, c][ok], np.c_[a, c, d][ok]]).astype("u4")
        dy, dx = np.gradient(z, gy, gx)
        n = np.dstack([-dx, -dy, np.ones_like(z)]).reshape(-1, 3)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        w = self.window
        uv = np.c_[(X.ravel() - w[0]) / (w[2] - w[0]), (Y.ravel() - w[1]) / (w[3] - w[1])]
        v = np.c_[X.ravel(), Y.ravel(), z.ravel()]
        used = np.unique(f)
        new = np.zeros(len(v), "u4")
        new[used] = np.arange(len(used))
        return Mesh(
            v[used].astype("f4"),
            new[f],
            uv[used].astype("f4"),
            np.full((len(used), 3), 255, "u1"),
            n[used].astype("f4"),
        )

    def _far(self):
        R, w = self.map["far"], self.window
        ax = np.arange(-R, R + 1, 100.0)
        X, Y = np.meshgrid(ax, ax)
        z = gaussian_filter(self.far, 0.5)
        parts = shapely.contains_xy(self.land, X, Y)
        inbox = (X > w[0] - 2400) & (X < w[2] + 2400) & (Y > w[1] - 2400) & (Y < w[3] + 2400)
        z = np.where(z < 0.6, -6.0, z)
        z = np.where(inbox & ~parts, -6.0, z) - 1.6
        n = len(ax)
        i = np.arange(n * n).reshape(n, n)
        a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        hole = ((X > w[0] + 90) & (X < w[2] - 190) & (Y > w[1] + 90) & (Y < w[3] - 190))[:-1, :-1].ravel()
        f = np.concatenate([np.c_[a, b, c][~hole], np.c_[a, c, d][~hole]]).astype("u4")
        dy, dx = np.gradient(z, 100.0)
        nn = np.dstack([-dx, -dy, np.ones_like(z)]).reshape(-1, 3)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        return Mesh(
            np.c_[X.ravel(), Y.ravel(), z.ravel()].astype("f4"),
            f,
            np.c_[(X.ravel() + R) / (2 * R), (Y.ravel() + R) / (2 * R)].astype("f4"),
            np.full((n * n, 3), 255, "u1"),
            nn.astype("f4"),
        )

    def _trees(self, each=0.0009):
        """Places of trees: the map's woods and rows of trees are real, the ones in yards are made up. x, y, z, size, kind."""
        r = np.random.default_rng(self.seed)
        w = self.window
        out = []
        for kind, ring in self.map["land"]:
            if kind in ("forest", "wood", "scrub"):
                p = Polygon(ring[0], ring[1:]).buffer(0)
                n = int(p.area * 0.0045)
                b = p.bounds
                q = np.c_[r.uniform(b[0], b[2], n * 3), r.uniform(b[1], b[3], n * 3)]
                out.append(q[shapely.contains_xy(p, *q.T)][:n])
        for l in self.map["tree_rows"]:
            g = LineString(l)
            out.append(np.array([g.interpolate(s).coords[0] for s in np.arange(2, g.length, 9)]).reshape(-1, 2))
        real = sum(len(o) for o in out)
        n = int((w[2] - w[0]) * (w[3] - w[1]) * each * 2.2)
        q = np.c_[r.uniform(w[0], w[2], n), r.uniform(w[1], w[3], n)]
        clump = map_coordinates(noise((600, 450), 26, 5), [(q[:, 1] - w[1]) / 10.01, (q[:, 0] - w[0]) / 10.01], order=1)
        q = q[clump + r.normal(0, 0.12, n) > 0.52]
        out.append(q)
        q = np.concatenate(out)
        made = np.arange(len(q)) >= real
        ok = (self.height(q[:, 0], q[:, 1]) > 0.6) & (
            self.height(q[:, 0], q[:, 1]) - self.height(q[:, 0], q[:, 1], self.dry) > -0.2 * 9
        )
        pts = shapely.points(q)
        ok &= ~np.isin(np.arange(len(q)), self.tree.query(pts, "dwithin", 1.6)[0])
        ok &= shapely.distance(pts, self.paved) > 1.4
        q, made = q[ok], made[ok]
        size = np.clip(r.lognormal(np.log(6.2), 0.3, len(q)), 3.2, 12)
        palm = r.random(len(q)) < np.where(self.height(q[:, 0], q[:, 1]) < 14, 0.42, 0.14)
        self.trees = np.c_[q, self.height(q[:, 0], q[:, 1]), np.where(palm, size * 1.25, size), palm, made]
        return self.trees

    def paint(self, k=2.0):
        """The picture that lies on the ground: k metres to a pixel, north at the top."""
        w = self.window
        W, H = int((w[2] - w[0]) / k), int((w[3] - w[1]) / k)
        px = lambda p: np.round(np.c_[(np.asarray(p)[:, 0] - w[0]) / k, (w[3] - np.asarray(p)[:, 1]) / k] * 16).astype(
            "i4"
        )
        x, y = np.meshgrid(np.arange(W) * k + w[0] + k / 2, w[3] - np.arange(H) * k - k / 2)
        big = noise((H, W), 14, 1) * 0.5 + noise((H, W), 60, 2) * 0.3 + noise((H, W), 260, 3) * 0.2
        fine = noise((H, W), 900, 4)
        soil, grass = np.array([142, 134, 116], "f4"), np.array([92, 106, 68], "f4")
        t = step(big + (fine - 0.5) * 0.12, 0.4, 0.62)[..., None]
        im = soil * (1 - t) + grass * t
        tint = dict(
            residential=((186, 178, 160), 0.45),
            forest=((86, 110, 66), 0.8),
            wood=((86, 110, 66), 0.8),
            scrub=((120, 132, 86), 0.7),
            grass=((130, 152, 92), 0.8),
            farmland=((150, 160, 104), 0.75),
            industrial=((176, 174, 168), 0.7),
            retail=((184, 180, 172), 0.7),
            commercial=((184, 180, 172), 0.7),
            pitch=((112, 146, 98), 0.8),
            park=((124, 150, 92), 0.8),
            swimming_pool=((96, 170, 196), 1),
            golf_course=((112, 150, 88), 0.9),
            cemetery=((150, 162, 122), 0.7),
            beach=((214, 202, 170), 0.9),
            quarry=((190, 176, 148), 0.9),
            grassland=((136, 150, 96), 0.8),
            water=((110, 116, 100), 1),
            wetland=((112, 126, 92), 0.8),
            greenfield=((144, 156, 104), 0.8),
            construction=((196, 178, 146), 0.8),
            brownfield=((180, 164, 134), 0.8),
        )
        order = sorted((q for q in self.map["land"] if q[0] in tint), key=lambda q: -Polygon(q[1][0]).area)
        for kind, r in order:
            mask = np.zeros((H, W), "u1")
            cv2.fillPoly(mask, [px(q) for q in r], 255, cv2.LINE_AA, 4)
            y0, y1, x0, x1 = (
                (*np.flatnonzero(mask.any(1))[[0, -1]], *np.flatnonzero(mask.any(0))[[0, -1]])
                if mask.any()
                else (0, 0, 0, 0)
            )
            s = np.s_[y0 : y1 + 1, x0 : x1 + 1]
            c, a = tint[kind]
            m = mask[s][..., None].astype("f4") / 255 * a
            im[s] = im[s] * (1 - m) + (np.array(c, "f4") + (big[s][..., None] - 0.5) * 34) * m
        yard = np.zeros((H, W), "u1")
        cv2.fillPoly(yard, [px(np.array(p.exterior.coords)) for p in self.polys], 255, cv2.LINE_AA, 4)
        yard = cv2.GaussianBlur(yard, (0, 0), 3.2)[..., None].astype("f4") / 255
        im = im * (1 - 0.55 * yard) + np.array([150, 144, 134], "f4") * 0.55 * yard
        shore = self.height(x.ravel(), y.ravel(), self.dry).reshape(H, W)
        s = step(-shore, -1.1, -0.5)[..., None]
        im = im * (1 - s) + np.array([206, 194, 162], "f4") * s
        s = step(-shore, -0.1, 0.5)[..., None]
        im = im * (1 - s) + np.array([150, 150, 128], "f4") * s
        f = self.height(x.ravel(), y.ravel(), self.F).reshape(H, W)
        mud = (step(f, 0.12, 0.45) * 0.75)[..., None]
        im = im * (1 - mud) + np.array([128, 108, 82], "f4") * mud
        im += (fine[..., None] - 0.5) * 16
        return np.clip(im, 0, 255).astype("u1")

    def paint_far(self):
        z = self.far[::-1]
        n = noise(z.shape, 40, 8) * 0.6 + noise(z.shape, 140, 9) * 0.4
        low, high, town = np.array([106, 116, 84], "f4"), np.array([66, 86, 58], "f4"), np.array([128, 124, 112], "f4")
        t = step(z, 15, 160)[..., None]
        im = low * (1 - t) + high * t
        k = ((1 - step(z, 18, 70)) * 0.7)[..., None]
        im = im * (1 - k) + town * k + (n[..., None] - 0.5) * 60
        s = (z < 0.6)[..., None]
        im = np.where(s, np.array([104, 116, 112], "f4"), im)
        return cv2.resize(np.clip(im, 0, 255).astype("u1"), None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)

    def meshes(self):
        out = dict(ground=self.grid(self.g, every=2), far=self._far(), **self._ribbons(), **self._build())
        out["river"] = self.grid(np.where(self.stream > -9, self.stream, self.g - 3), keep=self.stream > -9)
        wet = (self.F > 0.2) | ((self.plume < 1) & (self.plume > 0.03))
        f = out["flood"] = self.grid(np.where(self.water > -9, self.water, self.g - 3), keep=wet)
        a = np.clip(self.height(f.v[:, 0], f.v[:, 1], self.plume), 0, 1)
        f.c = np.repeat(np.round(a * 255).astype("u1")[:, None], 3, 1)  # how much brown: 0 is sea
        self._trees()
        return out


if __name__ == "__main__":
    import time

    t = time.time()
    a = Town()
    m = a.meshes()
    print(
        f"{time.time() - t:.1f} s,",
        {k: (len(v.v), len(v.f)) for k, v in m.items()},
        "trees",
        len(a.trees),
        "made up",
        int(a.trees[:, 5].sum()),
    )
    print(
        "houses",
        len(a.polys),
        "rows",
        len(set(a.row)),
        "standing in water",
        int((a.flooded(*np.array([p.centroid.coords[0] for p in a.polys]).T) > 0.3).sum()),
    )
    cv2.imwrite("/tmp/ground.jpg", a.paint()[..., ::-1])
    cv2.imwrite("/tmp/far.jpg", a.paint_far()[..., ::-1])
