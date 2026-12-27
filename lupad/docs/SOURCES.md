# The big open files

The app, the planner, the replays, the 3D town, the page of Metro Cebu, the check of what houses hide and `npm test` need nothing but this repository. Only these steps need more: building an area pack, holding finished files against the raw maps, flying them on ArduPilot, alone or with Webots, making the floods again, cutting another town out for the 3D view, and making the map and the page of [all of Metro Cebu](../sim/metro/README.md) again. All of it is free.

Put the files in one folder and name it in the variable `SOURCES`. Without that the scripts look in `lupad/sources/`.

| In the folder | What it is | From |
| --- | --- | --- |
| `dem/Copernicus_DSM_COG_10_N10_00_E123_00_DEM.tif` and `..._E124_...` | Heights every 30 m, Copernicus GLO-30. Also for `tools/make_ground.py` | AWS Open Data, bucket `copernicus-dem-30m` |
| `raw/places.json` | Buildings, masts, power lines and open ground from OpenStreetMap | `tools/extract_places.py` on Geofabrik's `philippines-latest.osm.pbf` |
| `raw/cebu-3d.json.gz` | House outlines with their heights, land use, trees, water and coast of Metro Cebu from OpenStreetMap. For `sim/town/cut.py` and the houses of `sim/view/` | `sim/town/clip_3d.py` on the same `.osm.pbf` |
| `raw/noah5`, `raw/noah25`, `raw/noah100` | Flood hazard maps of Cebu province | Project NOAH |
| `raw/eos` | Flood map of typhoon Tino, 4 November 2025 | EOS-RS, [Big Ten Academic Alliance Geoportal](https://geo.btaa.org/resources/39b6270c-53f6-4279-aa37-bfb64f6a3dc9) |
| `work/osm.pkl`, `work/pieces.npz`, `work/bgy.pkl`, `work/noah_*yr_parts.pkl` | Streets in 50 m pieces with their flood level, and barangays | the scripts in `simulation/scripts/` |
| `raw/metro-osm.json.gz` | Streets, coast, rivers, places and houses of all 13 cities and towns from OpenStreetMap. For `sim/metro/`, and through `sim/metro/for_the_app.py` for the maps Mactan, Danao and Carcar | `sim/metro/clip.py` on Geofabrik's `philippines-latest.osm.pbf` |
| `raw/admin/phl_admin3.shp` and `phl_admin4.shp` | Borders of the towns and barangays, PSA and NAMRIA | [OCHA's Humanitarian Data Exchange](https://data.humdata.org/dataset/cod-ab-phl) |
| `google/33a9_buildings.csv.gz` and `33ab_...` | Every house that Google's AI found on satellite photos: Open Buildings v3 | [sites.research.google/gr/open-buildings](https://sites.research.google/gr/open-buildings/) |
| `google/heights-2023.bin` | Heights of buildings in 2023, worked out by an AI from satellite photos: Open Buildings 2.5D Temporal. The 2 m overview of the 22 tiles over Metro Cebu, packed as `sim/metro/houses.py` says at the top | [sites.research.google/gr/open-buildings/temporal](https://sites.research.google/gr/open-buildings/temporal/) |
| `meta/1323211131.tif`, `...133`, `1323300002`, `...020` | Height of the trees, 1.2 m a pixel, worked out by an AI from satellite photos: CHMv2 of Meta and the World Resources Institute | [AWS Open Data](https://registry.opendata.aws/dataforgood-fb-forestsv2/) |
| `photos/val.zip` and `test.zip` | 898 drone photos of Houston after Hurricane Harvey with every class painted: FloodNet-Supervised v1.0. Only for `sim/brain/spotter` | [github.com/BinaLab/FloodNet-Supervised_v1.0](https://github.com/BinaLab/FloodNet-Supervised_v1.0), 5.0 GB |
| `photos/UAVflood.zip` | 412 drone photos of floods in Jiujiang, China, painted the same way | [Science Data Bank](https://doi.org/10.57760/sciencedb.j00001.01622), 1.6 GB |
| `dji-docs` | DJI's tables of every field in a flight file | [github.com/dji-sdk/Cloud-API-Doc](https://github.com/dji-sdk/Cloud-API-Doc) |
| `dji-sample/kmz/<name>/wpmz` | Sample flight files, unpacked | the sample apps in [github.com/dji-sdk/Mobile-SDK-Android-V5](https://github.com/dji-sdk/Mobile-SDK-Android-V5) |
| `ardupilot` | ArduPilot with its simulator built (`./waf configure --board sitl && ./waf copter`) | [github.com/ArduPilot/ardupilot](https://github.com/ArduPilot/ardupilot) |

Webots R2027a, a free download, goes to `/usr/local/webots` or wherever `WEBOTS_HOME` says: [github.com/cyberbotics/webots](https://github.com/cyberbotics/webots/releases/tag/R2027a).

Nothing here comes out of Google Maps. Its [terms](https://www.google.com/help/terms_maps.html) allow looking at it, not copying from it, so it was only looked at: for the usual driving times, and to see whether trees and towers of the open maps are really there.

Python needs numpy and pandas for the replays, and numpy, scipy, shapely, opencv, mapbox_earcut and pyproj for the 3D town. The other steps also use rasterio, pyproj, shapely, geopandas, pyogrio, scipy, numba, osmium and pymavlink. The browser tests use Playwright.
