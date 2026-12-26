# Licences and credits

## Code

MIT, © 2026 Basil Francis Alajid. The text is in [LICENSE](LICENSE). It covers everything in this repository that is not listed below. Use it, change it, sell it, and keep the notice.

## Data in this repository

The maps mix several sources, and the strictest licence wins: whoever passes these files on, changed or not, does so under the Open Database License 1.0 and keeps the credits.

| Files | Made from | Licence |
| --- | --- | --- |
| `lupad/data/areas/`, `lupad/dist/`, `simulation/data/*_map.*`, `simulation/page/data.js` | Streets, buildings, power lines, take-off spots: © OpenStreetMap contributors | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| | Flood hazard levels: Project NOAH, University of the Philippines | ODbL 1.0 |
| | Heights: Copernicus GLO-30, © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved | [Copernicus DEM licence](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) |
| | Barangay outlines: PSA and NAMRIA, by way of OCHA's Humanitarian Data Exchange | CC BY-IGO |
| `lupad/data/ground/` | Heights only: Copernicus GLO-30, credit as above | Copernicus DEM licence |
| `lupad/sim/century/floods/` | One yes or no for every OpenStreetMap street piece, from the flood map of typhoon Tino by the Earth Observatory of Singapore Remote Sensing Lab (EOS-RS), or from calculated floods | ODbL 1.0 as a whole. The EOS-RS map is CC BY |
| | Wind, rain and daylight: ERA5, Copernicus Climate Change Service, by way of [Open-Meteo](https://open-meteo.com) | CC BY 4.0 |
| `lupad/sim/town/talisay.npz`, `lupad/sim/view/houses.npz`, `lupad/sim/page/town.json` and the pictures beside it | Houses, streets, land, coast: © OpenStreetMap contributors. Heights: Copernicus GLO-30, credit as above. Flood: EOS-RS, contains modified Copernicus Sentinel data 2025. House heights, roofs, colours and most trees are made up | ODbL 1.0 as a whole |
| `lupad/sim/century/storms.csv`, `rain/` | Tracks: NOAA IBTrACS. Station rain: NOAA GHCN-Daily. Record rain at Mactan: PAGASA. Hourly rain: ERA5 | Public domain, facts with credit, CC BY 4.0 |
| `simulation/data/tino_reports.csv` | Barangays named in NDRRMC situation report no. 14 and in SunStar and Inquirer reports on typhoon Tino | Facts, with credit |

## Parts of other projects inside `lupad/dist/`

React, React DOM and Scheduler (MIT, © Meta Platforms, Inc. and affiliates), fflate (MIT, © Arjun Barrett), jsQR (Apache 2.0, Cosmo Wolfe), qrcode-generator (MIT, © Kazuhiko Arase) and the Overpass typeface (SIL OFL 1.1, © The Overpass Project Authors). Their full notices are inside the page itself.

## What the simulation loads or needs, and does not contain

The 3D page loads three.js (MIT, © three.js authors) and fflate from jsDelivr and the Barlow typeface (SIL OFL 1.1, © The Barlow Project Authors) from Google Fonts. The flights in 3D need Webots (Apache 2.0, © Cyberbotics Ltd.) and ArduPilot (GPL 3.0), which run as programs of their own. The drone's body, its controller, the houses, roofs, trees and the sky are this project's own work.

## Names

DJI, Matrice, Mavic, Litchi, ArduPilot, Webots, Blender, QGroundControl and other names belong to their owners. This project has no tie to any of them, nor to Project NOAH, EOS-RS, PAGASA or any disaster office.
