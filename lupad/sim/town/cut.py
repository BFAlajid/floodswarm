"""Cuts everything the maps know about the coast of Talisay into one small file, so that anybody can build the 3D town without the big downloads.

python3 cut.py <houses and land .json.gz> <streets .pkl> <dem folder> <flood map .tif> <out.npz>
(docs/SOURCES.md says where the big files come from. Without them: talisay.npz, which this script made, is in this folder)

Out of it come houses, streets, land use, water and coast (OpenStreetMap, ODbL), the ground (Copernicus GLO-30) and the flood of 4 November 2025
(EOS-RS, contains modified Copernicus Sentinel data 2025). Metres east and north of ORIGIN, on ArduPilot's own ruler, so that a flight file and the town agree.
"""

import glob, gzip, json, pickle, sys
import numpy as np, rasterio
from rasterio.merge import merge
from shapely import LineString, box, clip_by_rect, make_valid, Polygon

ORIGIN = (123.8382, 10.2385)  # lon, lat: the estate at the coast that the flood reached
K = 111318.84502145034  # metres in a degree of latitude, as ArduPilot counts them
WINDOW = (-2600, -1300, 1900, 4700)  # west, south, east, north
FAR = 14000
C = np.cos(np.radians(ORIGIN[1]))


def local(p):
    p = np.asarray(p, float)
    return np.c_[(p[:, 0] - ORIGIN[0]) * K * C, (p[:, 1] - ORIGIN[1]) * K]


def lonlat(x, y):
    return ORIGIN[0] + np.asarray(x) / (K * C), ORIGIN[1] + np.asarray(y) / K


def heights(dem, tr, x, y):
    lon, lat = lonlat(x, y)
    c, r = ~tr * (lon, lat)
    c, r = c - 0.5, r - 0.5
    i, j = np.floor(c).astype(int), np.floor(r).astype(int)
    a, b = c - i, r - j
    return (dem[j, i] * (1 - a) + dem[j, i + 1] * a) * (1 - b) + (dem[j + 1, i] * (1 - a) + dem[j + 1, i + 1] * a) * b


def rings(g):
    return [
        [np.round(np.array(r.coords), 2).tolist() for r in (p.exterior, *p.interiors)]
        for p in getattr(g, "geoms", [g])
        if p.geom_type == "Polygon" and p.area > 1
    ]


def main(houses, streets, dem, flood, out):
    w = WINDOW
    d, s = json.load(gzip.open(houses)), pickle.load(open(streets, "rb"))
    H, land, trees = [], [], []
    for t, p in d["ways"] + [(t, m[0][1]) for t, m in d["relations"] if m]:
        q = local(np.array(p) / 1e6)
        if q[:, 0].max() < w[0] or q[:, 0].min() > w[2] or q[:, 1].max() < w[1] or q[:, 1].min() > w[3]:
            continue
        if "building" in t:
            if len(q) > 3 and t["building"] != "no":
                c = q[:-1].mean(0)
                if w[0] < c[0] < w[2] and w[1] < c[1] < w[3]:
                    H.append((t["building"], t.get("building:levels"), np.round(q[:-1], 2).tolist()))
        elif t.get("natural") == "tree_row":
            trees.append(np.round(q, 1).tolist())
        elif len(q) > 3:
            kind = next((t[k] for k in ("natural", "landuse", "leisure") if k in t), None)
            g = clip_by_rect(make_valid(Polygon(q)), *w)
            if kind and kind != "coastline" and not g.is_empty:
                land += [(kind, r) for r in rings(g)]
    roads = []
    for r in s["streets"]:
        g = clip_by_rect(LineString(local(r["pts"])), *w) if len(r["pts"]) > 1 else None
        if g is not None and not g.is_empty:
            roads += [
                (r["kind"], r["name"], bool(r["bridge"]), np.round(np.array(l.coords), 2).tolist())
                for l in getattr(g, "geoms", [g])
                if l.geom_type == "LineString"
            ]
    rivers = []
    for r in s["rivers"]:
        g = clip_by_rect(LineString(local(r["pts"])), *w)
        if not g.is_empty:
            rivers += [(r["kind"], np.round(np.array(l.coords), 2).tolist()) for l in getattr(g, "geoms", [g])]
    big = box(*w).buffer(3000)
    coast = [
        np.round(np.array(l.coords), 1).tolist() for c in s["coast"] if (l := LineString(local(c))).intersects(big)
    ]
    dem, tr = merge(
        [rasterio.open(f) for f in sorted(glob.glob(dem + "/Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif"))]
    )
    x, y = np.meshgrid(np.arange(w[0], w[2] + 1, 20.0), np.arange(w[1], w[3] + 1, 20.0))
    fx, fy = np.meshgrid(np.arange(-FAR, FAR + 1, 100.0), np.arange(-FAR, FAR + 1, 100.0))
    with rasterio.open(flood) as f:
        px, py = np.meshgrid(np.arange(w[0] + 5, w[2], 10.0), np.arange(w[1] + 5, w[3], 10.0))
        lon, lat = lonlat(px, py)
        c, r = ~f.transform * (lon, lat)
        c, r = np.floor(c).astype(int), np.floor(r).astype(int)
        win = rasterio.windows.Window(c.min(), r.min(), np.ptp(c) + 1, np.ptp(r) + 1)
        wet = f.read(4, window=win)[r - r.min(), c - c.min()] > 0
    np.savez_compressed(
        out,
        near=np.round(heights(dem[0], tr, x, y) * 10).astype("i2"),
        far=np.round(heights(dem[0], tr, fx, fy)).astype("i2"),
        wet=np.packbits(wet),
        shape=wet.shape,
        map=np.frombuffer(
            json.dumps(
                dict(
                    houses=H,
                    land=land,
                    tree_rows=trees,
                    roads=roads,
                    rivers=rivers,
                    coast=coast,
                    origin=ORIGIN,
                    window=w,
                    far=FAR,
                ),
                separators=(",", ":"),
            ).encode(),
            "u1",
        ),
    )
    print(
        len(H),
        "houses,",
        len(roads),
        "street lines,",
        len(land),
        "pieces of land,",
        len(trees),
        "rows of trees,",
        len(coast),
        "coast lines,",
        f"{wet.mean() * 100:.1f}% of the window under water on the satellite's map",
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
