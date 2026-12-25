"""Satellite test: do EOS-RS flood pixels fall inside NOAH flood areas more than chance?

usage: python3 -I tino_satellite.py   (run from the project root)
"""

import glob, json
import numpy as np, pandas as pd, rasterio, shapely, pyogrio
from rasterio.features import rasterize
from rasterio.windows import from_bounds
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling

b = pd.read_pickle("work/bgy.pkl").to_crs(32651)
b = b[b.adm3_name.isin(["Cebu City (Capital)", "Mandaue City", "City of Talisay", "Consolacion", "Liloan"])]
x0, y0, x1, y1 = b.total_bounds
res = 30.0
W, H = int((x1 - x0) // res) + 1, int((y1 - y0) // res) + 1
tr = from_origin(x0, y1, res, res)
r = rasterio.open(glob.glob("raw/eos/*.tif")[0])
sat = np.zeros((H, W), np.uint8)
reproject(
    rasterio.band(r, 4),
    sat,
    src_transform=r.transform,
    src_crs=r.crs,
    dst_transform=tr,
    dst_crs="EPSG:32651",
    resampling=Resampling.nearest,
)
sat = sat > 0
city = rasterize(((g, i + 1) for i, g in enumerate(b.geometry)), (H, W), transform=tr, fill=0, dtype="int32")
lev = {}
for yr in (25, 100):
    d = pyogrio.read_dataframe(f"raw/noah{yr}/Cebu/PH072200000_FH_{yr}yr.shp").to_crs(32651)
    L = np.zeros((H, W), np.uint8)
    for v in (1, 2, 3):
        L[rasterize([(g, 1) for g in d[d.Var == v].geometry], (H, W), transform=tr, fill=0, dtype="uint8") > 0] = v
    lev[yr] = L
lev["all"] = np.maximum(lev[25], lev[100])
land = city > 0
name = np.r_[[""], b.adm3_name.values][city]
out = {}
for nm, L in lev.items():
    for area in ("all five", *sorted(b.adm3_name.unique())):
        k = land if area == "all five" else (name == area)
        f = sat & k
        base = (L[k] > 0).mean()
        hit = (L[f] > 0).mean() if f.any() else np.nan
        det = sat[k & (L > 0)].mean()
        fa = sat[k & (L == 0)].mean()
        out[f"{nm}|{area}"] = dict(
            sat_pixels=int(f.sum()),
            sat_km2=round(float(f.sum()) * res * res / 1e6, 2),
            noah_share_of_land=round(float(base), 3),
            noah_share_of_sat=round(float(hit), 3),
            lift=round(float(hit / base), 2) if base else None,
            sat_share_of_noah_wet=round(float(det), 4),
            sat_share_of_noah_dry=round(float(fa), 4),
        )
        print(nm, area, out[f"{nm}|{area}"])
json.dump(out, open("work/tino_satellite.json", "w"), indent=1)
np.savez_compressed("work/sat_grid.npz", sat=sat, L100=lev[100], L25=lev[25], land=land, tr=np.array([x0, y1, res]))
