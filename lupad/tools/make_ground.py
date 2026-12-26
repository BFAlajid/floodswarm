"""The ground of the replays: the raw height map, every 30 m, in quarter metres. python3 tools/make_ground.py
The planner knows a coarser map (40 m). What it gets wrong about hills between remote and drone shows up in the replay. docs/SOURCES.md says where the height map comes from."""

import gzip, json, os, struct
from pathlib import Path
import numpy as np, rasterio
from pyproj import Transformer
from rasterio.merge import merge

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(os.environ.get("SOURCES", ROOT / "sources"))
dem, tr = merge(
    [rasterio.open(p) for p in sorted((SRC / "dem").glob("Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif"))]
)
dem = dem[0]


def height(lon, lat):
    c, r = ~tr * (np.asarray(lon), np.asarray(lat))
    c, r = c - 0.5, r - 0.5
    i, j = np.floor(c).astype(int), np.floor(r).astype(int)
    a, b = c - i, r - j
    return (dem[j, i] * (1 - a) + dem[j, i + 1] * a) * (1 - b) + (dem[j + 1, i] * (1 - a) + dem[j + 1, i + 1] * a) * b


(ROOT / "data/ground").mkdir(exist_ok=True)
for area in ("north", "south", "city", "mactan", "danao", "carcar"):
    b = gzip.decompress((ROOT / f"data/areas/{area}.bin").read_bytes())
    h = json.loads(b[4 : 4 + struct.unpack("<I", b[:4])[0]])
    x, y = np.meshgrid(h["box"][0] + (np.arange(400) + 0.5) * 30, h["box"][1] + (np.arange(467) + 0.5) * 30)
    z = height(*Transformer.from_crs(32600 + h["zone"], 4326, always_xy=True).transform(x, y))
    out = ROOT / f"data/ground/{area}.bin.gz"
    out.write_bytes(gzip.compress(np.clip(np.round(z * 4), 0, 65535).astype("<u2").tobytes(), 9, mtime=0))
    print(area, f"{z.min():.0f} to {z.max():.0f} m,", out.stat().st_size // 1024, "KB")
