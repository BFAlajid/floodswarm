# Lupad 0.5

Lupad ("fly" in Cebuano) plans disaster flights for the drones an office already owns, keeps the crews' maps in agreement with no signal, and turns what the drones see into the table a disaster office files. Working title. Work in progress. **No real drone has flown it yet.**

Replayed on typhoon Tino, with the flood map of a satellite, that day's wind, rain and nightfall, and cars that cannot drive through water: with four Matrice 30T a town, and twelve in Cebu City, the command post knows half of the flooded streets within 21 to 69 minutes, and 83 to 99 of every 100 before dark. The replay hides the flood map from the planner, but part of the planner's tuning used it, in four of the eight towns. The times take for granted that every drone has its own car and crew at its first take-off spot, that this spot is dry, that the gusts of that afternoon let a Matrice up, and two permits from CAAP: to fly 2 km from the pilot, and in Mandaue, Consolacion, Liloan and Cebu City to fly near the airport. [TYPHOONS.md](docs/TYPHOONS.md) has every town, what fails, and how far to trust it. [sim/metro](sim/metro/README.md) asks what happens when all cars leave from one place and have all 13 cities and towns of Metro Cebu to look after.

## Try it

Download `dist/lupad.html` and open it in Chrome on a laptop or an Android phone. It is one file, 3.5 MB, with the maps of all 13 cities and towns inside. It needs no internet, no account and no server. Press "Watch a practice run" first. Any Chrome from 2020 on will do. It also runs in WebKit, the engine of the iPhone. Nobody has tried a real one.

**For phones in the field, put it on a website.** The folder `dist/` is a complete one, and any host that serves files will do. A phone that has opened it once has everything: it starts with no signal, Chrome can put it on the home screen, and the work stays on the phone. With no signal it can also hand itself on to the next phone, as one file. A downloaded file is second best there. Android most likely lets it store nothing. Then the work lives only as long as the tab, and a line on top of the screen says so. A laptop keeps the work either way. On an iPhone only the website version runs, and it has to go on the home screen: Safari [throws away](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/) what a page stored after seven days of use without a visit.

**What goes in each car:** the drone with three batteries (a Matrice 30 flies on pairs), its charger and power for it ([525 W](https://store.dji.com/product/matrice-30-intelligent-battery-station) for a Matrice 30), a phone with Lupad on it, a USB-C cable that carries data, a card reader for the phone, two memory cards for the drone, one for the flight files with `lupad.html` on it for a phone that has an older version, a power bank, the printed sheet and the permits. Two people.

## What it does

1. **Plan.** Pick the town, the job (flood, roads, damage, or search a drawn area), the drones and today's wind. Say where the cars start if they all leave from one place. Lupad cuts the town into parts and plans each drone's flight for one battery. It tells how long until 50, 85 and 99 of every 100 flooded streets are known, how many by sunset, which drones must stay down in this wind, and how much the crews will never see because the water cuts their roads.
2. **Drive.** Before the first drive Lupad asks whether the take-off spot is dry. Somebody who lives there knows, the map does not. One tap marks it as water for every crew and plans another one. The crew's way is on the map. Lupad knows the streets and keeps off the ones that somebody marked as flooded. A crew that stands in front of water taps "Water on the road", and every next plan goes round it. A take-off spot full of people or fallen trees is marked for every crew with one tap. "Where am I" puts the crew on the map with the phone's own satellite receiver, which needs no signal. A phone needs the website version for that, because Android does not give its place to a downloaded file. The place stays on the phone.
3. **Fly.** Save a flight file for each drone. DJI Pilot 2 and DJI Fly (.kmz, written the way free tools write the files they already fly), Litchi (.csv), Mission Planner (.waypoints), QGroundControl (.plan), Google Earth and GPS apps (.kml, .gpx), or a printed sheet with a map and turns. The drone films all the way and never stops. Stopping for photos is a choice.
4. **Mark, while it flies.** The phone shows the street under the drone. The second person of the crew taps when there is water. Another street on the controller? Tap the square where the drone is, and the clock is right again.
5. **Call it in.** Water that the command post has not heard of sits on top of the screen as one message for a text, a chat or the radio. No signal for 15 minutes: the app says so.
6. **Play it back.** After the landing the film runs at four times the speed, the map follows, one tap marks what was missed.
7. **Share.** Phones swap news by QR code, text or file, in any order. Each remembers what the others have had, so the next code holds only what is new. A whole flight with every square marked is about 260 bytes: two radio messages. The check sum in a code catches damage. It is not a signature: it cannot tell who sent the code. A phone whose clock is wrong is told, and every phone shows Philippine time. A crew runs its own drone from its own phone, and nothing that anybody else plans can change a flight in the air. The command post can take a drone over when a crew's phone is gone.
8. **Report.** Kilometres by depth, a table by barangay, the NDRRMC incident columns, and maps for GIS and Google Earth.

When a battery is swapped, the next flight is planned from what everybody has seen so far. Water lies next to water, so the streets around it come first.

## Safety rules inside the planner

- 95 to 115 m above the ground. Over the legal 120 m only on a short stretch, to clear a cliff or a power line, and the app says so before take-off, because that needs CAAP's permit.
- At least 20 m above the highest ground or roof on the planner's height map, 35 m where the hill allows it. Never below the take-off height.
- 20 m above every mapped power line, or far below one that hangs high over a valley. Where neither works, no route crosses it. Almost none has its height on the map, so a line counts as hanging between towers of 50 m. Small lines are not on the map at all.
- Round every building or tower that is too tall to pass over, with 30 m to spare. The open map knows the height of few. The rest comes from Google's height map of 2023, worked out by an AI from satellite photos: 394 buildings of 40 m or more, each taken a little higher and wider than Google says.
- Never behind a hill. The remote loses a drone there, and the drone comes home. The line from the pilot's hands to every square of the route keeps 5 m above the ground of a 40 m height map. A crew that loses the signal all the same ticks it after the landing, and no flight goes there from that spot again.
- At least 600 m outside the 10 km airport circle, unless someone ticks that they hold a clearance. The straight way home may use 100 m of them. The reference points that others publish for this airport lie up to 740 m apart, and nothing flies within 10 km of any.
- The plan uses 60% of the time that a good battery lasts at the speed flown, less in wind.
- Wind at flying height counts as 1.4 times the wind on the ground. A drone stays down above two thirds of the maker's limit, or when it could not make headway up there.
- No take-off after sunset.
- Every height counts from the take-off pin. With "Where am I" switched on, Lupad says how far the crew is from it, warns from 30 m on, and plans the flight afresh from where the crew stands.
- A return height that clears hills, mapped towers and power lines from every point of the route, and a battery level at which to turn back.
- Three height layers, so that neighbours do not fly at the same height, and a warning when two routes still come within 50 m of each other.
- No news from the others for ten minutes: stay in your own part. A drone is lost: the drones that are left take over its part.

The pilot decides. The height map is 30 m satellite data. Small wires, trees and whatever was built after 2023 are on no map here.

## Change it

```
npm install
npm run build        # dist/index.html, dist/lupad.html
npm test             # shared log and planner tests. Node 22.18 or newer, no browser, no compiler
```

[TESTS.md](docs/TESTS.md) has the rest, with the app in a browser, in the Chrome of old phones and in WebKit.

| Where | What |
|---|---|
| `core/lupad.c` | The planner and the operation simulator. Compiled to `build/lupad.wasm` (included) by `tools/build_core.sh`, which needs clang with wasm-ld |
| `core/brain.c` | Drones that think for themselves, for the replays only. Not in the app. [BRAIN.md](docs/BRAIN.md) |
| `src/drones.ts` | One line for each drone model. Add yours here |
| `src/jobs.ts` | One entry for each job: levels, colours, which streets matter |
| `src/files.ts` | Flight file formats |
| `src/film.ts` | Which second of a film shows which street |
| `src/log.ts` | Shared log: marks, flights, merging, codes |
| `src/check.ts` | What a message from another phone has to look like before it gets in |
| `src/plan.ts`, `src/store.ts` | From a set-up to flights, and every action in the app |
| `src/app.tsx`, `src/map.ts`, `src/sheet.ts`, `src/report.ts` | Screens, map, pilot's sheet, reports |
| `data/areas/*.bin` | Area packs. `tools/make_area.py`, `tools/add_towers.py` and `tools/fill_stops.py`, in this order, build a new 12 x 14 km area from open data. `around.bin` is the faded map beyond the areas |
| `data/towers.csv` | Buildings of 40 m or more as circles. `tools/find_towers.py` made them from Google's height map |
| `data/ground/*.bin.gz` | A finer height map for the replays only, so that the planner is judged by more than it knows. `tools/make_ground.py` |
| `sim/` | `webots/` flies the exported files in the robot simulator Webots, over the 3D Talisay of `town/`, with ArduPilot in every drone. `view/` measures what houses hide from the camera. `page/` shows it all in a browser. `century/` replays 42 storms. `metro/` replays Tino over all of Metro Cebu at once, with a 3D page. `brain/` races drones with a brain of their own against Lupad, and trains an eye for them. `mass.py` flies random operations by the thousand. `swarm.ts` runs one whole operation with the app's own code on several phones and ArduPilot in every drone. `autopilot/` flies the exported files |
| `docs/` | [TYPHOONS.md](docs/TYPHOONS.md) how fast it finds the water, [SIMULATION.md](docs/SIMULATION.md) the flights in 3D, [BRAIN.md](docs/BRAIN.md) what a computer on every drone would change, [TESTS.md](docs/TESTS.md) what is proven and what is not, [FIELD-TEST.md](docs/FIELD-TEST.md) the first flight, [ROADMAP.md](docs/ROADMAP.md) what comes next, [SOURCES.md](docs/SOURCES.md) the big open files |

Data: OpenStreetMap contributors (ODbL), Project NOAH flood maps (ODbL), Copernicus GLO-30 heights (ESA), tall buildings from Google Open Buildings 2.5D Temporal (CC BY 4.0), barangays from PSA and NAMRIA by way of OCHA. For the replays also NOAA IBTrACS and GHCN-Daily, ERA5 by way of Open-Meteo, PAGASA's Mactan extremes, and the EOS-RS flood map of typhoon Tino.
