# Lupad 0.3

Lupad ("fly" in Cebuano) plans disaster flights for the drones an office already owns, keeps the crews' maps in agreement with no signal, and turns what the drones see into the table a disaster office files. Working title. Work in progress. **No real drone has flown it yet.**

Replayed on typhoon Tino, with the flood map of a satellite that the planner never saw, that day's wind, rain and nightfall, and cars that cannot drive through water: with four Matrice 30T a town, and twelve in Cebu City, the command post knows half of the flooded streets within 23 to 66 minutes, and 88 to 99 of every 100 before dark. [TYPHOONS.md](docs/TYPHOONS.md) has all eight towns, what fails, and how far to trust it.

## Try it

Download `dist/lupad.html` and open it in Chrome on a laptop or an Android phone. It is one file, 2.5 MB, with the maps inside. It needs no internet, no account and no server. Press "Watch a practice run" first.

## What it does

1. **Plan.** Pick the town, the job (flood, roads, damage, or search a drawn area), the drones and today's wind. Lupad cuts the town into parts and plans each drone's flight for one battery. It tells how long until 50, 85 and 99 of every 100 flooded streets are known, how many by sunset, which drones must stay down in this wind, and how much the crews will never see because the water cuts their roads.
2. **Drive.** The crew's way is on the map. Lupad knows the streets and keeps off the ones that somebody marked as flooded. A crew that stands in front of water taps "Water on the road", and every next plan goes round it.
3. **Fly.** Save a flight file for each drone. DJI Pilot 2 and DJI Fly (.kmz, written the way free tools write the files they already fly), Litchi (.csv), Mission Planner (.waypoints), QGroundControl (.plan), Google Earth and GPS apps (.kml, .gpx), or a printed sheet with a map and turns. The drone films all the way and never stops. Stopping for photos is a choice.
4. **Mark, while it flies.** The phone shows the street under the drone. The second person of the crew taps when there is water. Another street on the controller? Tap the square where the drone is, and the clock is right again.
5. **Call it in.** Water that the command post has not heard of sits on top of the screen as one message for a text, a chat or the radio. No signal for 15 minutes: the app says so.
6. **Play it back.** After the landing the film runs at four times the speed, the map follows, one tap marks what was missed.
7. **Share.** Phones swap news by QR code, text or file, in any order. Each remembers what the others have had, so the next code holds only what is new. A whole flight with every square marked is about 260 bytes: two radio messages. A crew runs its own drone from its own phone, and nothing that anybody else plans can change a flight in the air. The command post can take a drone over when a crew's phone is gone.
8. **Report.** Kilometres by depth, a table by barangay, the NDRRMC incident columns, and maps for GIS and Google Earth.

When a battery is swapped, the next flight is planned from what everybody has seen so far. Water lies next to water, so the streets around it come first.

## Safety rules inside the planner

- 95 to 115 m above the ground. Over the legal 120 m only on a short stretch, to clear a cliff or a power line, and the app says so before take-off, because that needs CAAP's permit.
- At least 20 m above the highest ground or roof on the planner's height map, 35 m where the hill allows it. Never below the take-off height.
- 20 m above every mapped power line, or far below one that hangs high over a valley. Where neither works, no route crosses it. Almost none has its height on the map, so a line counts as hanging between towers of 50 m. Small lines are not on the map at all.
- Round every building or tower that is too tall to pass over, with 30 m to spare.
- At least 400 m outside the 10 km airport circle, unless someone ticks that they hold a clearance. The straight way home may use 100 m of them.
- The plan uses 60% of the time that a good battery lasts at the speed flown, less in wind.
- Wind at flying height counts as 1.4 times the wind on the ground. A drone stays down above two thirds of the maker's limit, or when it could not make headway up there.
- No take-off after sunset.
- A return height that clears hills, mapped towers and power lines from every point of the route, and a battery level at which to turn back.
- Three height layers, so that neighbours do not fly at the same height, and a warning when two routes still come within 50 m of each other.
- No news from the others for ten minutes: stay in your own part. A drone is lost: the drones that are left take over its part.

The pilot decides. The height map is 30 m satellite data. It does not know small wires, trees or new buildings.

## Change it

```
npm install
npm run build        # dist/index.html, dist/lupad.html
npm test             # shared log and planner tests. Node 22.18 or newer, no browser, no compiler
```

| Where | What |
|---|---|
| `core/lupad.c` | The planner and the operation simulator. Compiled to `build/lupad.wasm` (included) by `tools/build_core.sh`, which needs clang with wasm-ld |
| `src/drones.ts` | One line for each drone model. Add yours here |
| `src/jobs.ts` | One entry for each job: levels, colours, which streets matter |
| `src/files.ts` | Flight file formats |
| `src/film.ts` | Which second of a film shows which street |
| `src/log.ts` | Shared log: marks, flights, merging, codes |
| `src/plan.ts`, `src/store.ts` | From a set-up to flights, and every action in the app |
| `src/app.tsx`, `src/map.ts`, `src/sheet.ts`, `src/report.ts` | Screens, map, pilot's sheet, reports |
| `data/areas/*.bin` | Area packs. `tools/make_area.py` and then `tools/fill_stops.py` build a new 12 x 14 km area from open data. `around.bin` is the faded map beyond the areas |
| `sim/` | `century/` replays 42 storms. `mass.py` flies random operations by the thousand. `swarm.ts` runs one whole operation with the app's own code on several phones and ArduPilot in every drone. `autopilot/` flies the exported files |
| `docs/` | [TYPHOONS.md](docs/TYPHOONS.md) how fast it finds the water, [TESTS.md](docs/TESTS.md) what is proven and what is not, [FIELD-TEST.md](docs/FIELD-TEST.md) the first flight, [ROADMAP.md](docs/ROADMAP.md) what comes next, [SOURCES.md](docs/SOURCES.md) the big open files |

Data: OpenStreetMap contributors (ODbL), Project NOAH flood maps (ODbL), Copernicus GLO-30 heights (ESA), barangays from PSA and NAMRIA by way of OCHA. For the replays also NOAA IBTrACS and GHCN-Daily, ERA5 by way of Open-Meteo, PAGASA's Mactan extremes, and the EOS-RS flood map of typhoon Tino.
