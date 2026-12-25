"""The raw height map: Copernicus GLO-30, one value every 30 m. docs/SOURCES.md says where the two tiles come from."""

import os
from pathlib import Path
import numpy as np, rasterio
from pyproj import Transformer
from rasterio.merge import merge

SRC = Path(os.environ.get("SOURCES", Path(__file__).resolve().parent.parent / "sources"))
DEM = [str(p) for p in sorted((SRC / "dem").glob("Copernicus_DSM_COG_10_N10_00_E12[34]_00_DEM.tif"))]
back = Transformer.from_crs(32651, 4326, always_xy=True)
m, tr = merge([rasterio.open(f) for f in DEM])


def exact(x, y):
    """Metres above the sea at one point (UTM zone 51N), blended between the four values around it. 0 beyond the map."""
    lo, la = back.transform(x, y)
    c, r = ~tr * (lo, la)
    c, r = c - 0.5, r - 0.5
    i, j = int(np.floor(c)), int(np.floor(r))
    a, b = c - i, r - j
    d = m[0]
    if not (0 <= j < d.shape[0] - 1 and 0 <= i < d.shape[1] - 1):
        return 0.0
    return float((d[j, i] * (1 - a) + d[j, i + 1] * a) * (1 - b) + (d[j + 1, i] * (1 - a) + d[j + 1, i + 1] * a) * b)
