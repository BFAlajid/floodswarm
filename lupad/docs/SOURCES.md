# The big open files

The app, the planner, the replays, the 3D town, the check of what houses hide and `npm test` need nothing but this repository. Only these steps need more: building an area pack, holding finished files against the raw maps, flying them on ArduPilot, alone or with Webots, making the floods again, and cutting another town out for the 3D view. All of it is free.

Put the files in one folder and name it in the variable `SOURCES`. Without that the scripts look in `lupad/sources/`.

| In the folder | What it is | From |
| --- | --- | --- |
| `dem/Copernicus_DSM_COG_10_N10_00_E123_00_DEM.tif` and `..._E124_...` | Heights every 30 m, Copernicus GLO-30. Also for `tools/make_ground.py` | AWS Open Data, bucket `copernicus-dem-30m` |
| `raw/places.json` | Buildings, masts, power lines and open ground from OpenStreetMap | `tools/extract_places.py` on Geofabrik's `philippines-latest.osm.pbf` |
| `raw/cebu-3d.json.gz` | House outlines with their heights, land use, trees, water and coast of Metro Cebu from OpenStreetMap. For `sim/town/cut.py` and the houses of `sim/view/` | `sim/town/clip_3d.py` on the same `.osm.pbf` |
| `raw/noah5`, `raw/noah25`, `raw/noah100` | Flood hazard maps of Cebu province | Project NOAH |
| `raw/eos` | Flood map of typhoon Tino, 4 November 2025 | EOS-RS, [Big Ten Academic Alliance Geoportal](https://geo.btaa.org/resources/39b6270c-53f6-4279-aa37-bfb64f6a3dc9) |
| `work/osm.pkl`, `work/pieces.npz`, `work/bgy.pkl`, `work/noah_*yr_parts.pkl` | Streets in 50 m pieces with their flood level, and barangays | the scripts in `simulation/scripts/` |
| `dji-docs` | DJI's tables of every field in a flight file | [github.com/dji-sdk/Cloud-API-Doc](https://github.com/dji-sdk/Cloud-API-Doc) |
| `dji-sample/kmz/<name>/wpmz` | Sample flight files, unpacked | the sample apps in [github.com/dji-sdk/Mobile-SDK-Android-V5](https://github.com/dji-sdk/Mobile-SDK-Android-V5) |
| `ardupilot` | ArduPilot with its simulator built (`./waf configure --board sitl && ./waf copter`) | [github.com/ArduPilot/ardupilot](https://github.com/ArduPilot/ardupilot) |

Webots R2027a, a free download, goes to `/usr/local/webots` or wherever `WEBOTS_HOME` says: [github.com/cyberbotics/webots](https://github.com/cyberbotics/webots/releases/tag/R2027a).

Python needs numpy and pandas for the replays, and numpy, scipy, shapely, opencv, mapbox_earcut and pyproj for the 3D town. The other steps also use rasterio, pyproj, shapely, geopandas, pyogrio, scipy, osmium and pymavlink. The browser tests use Playwright.
