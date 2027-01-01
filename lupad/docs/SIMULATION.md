# A second simulator, and a town to fly over

![A drone over Talisay's coast under the water of 4 November 2025. The houses stand where they really stand](talisay-3d.jpg)

Until version 0.4.1 every flight was checked with ArduPilot's own simple physics, over a map without houses. That left two questions open. Does a drone with a body of its own fly these files as well? And does a street count as seen when a drone passes over it, or do houses hide it?

This part answers both. [Webots](https://github.com/cyberbotics/webots), a free robot simulator, moves the drones. ArduPilot, the autopilot of real drones, flies them, one autopilot for each. They fly the files that Lupad exports, with nothing changed on the way. Below them lies the coast of Talisay in 3D.

**No real drone has flown any of this.**

## What came out

<!-- table: webots -->
| Where | Came home | Wind on the ground, m/s | Wind up there, m/s | Minutes, planned | Minutes, flown | Battery used, planned 60% | Farthest from a square |
|---|---|---|---|---|---|---|---|
| Talisay | 8 of 8 | 7.5 | 10.3, gusts to 14.4 | 19.2 to 19.4 | 15.5 to 16.2 | 51 to 55% | 3.9 m |
| Liloan to Compostela | 4 of 4 | 0 | none | 22.7 to 22.9 | 22.6 to 22.7 | 57% | 4.1 m |
| Cebu City | 4 of 4 | 4 | 5.6, gusts to 8.3 | 20.9 to 21.1 | 20.1 to 20.5 | 57% | 3.9 m |
| Talisay to Naga | 4 of 4 | 6 | 8.4, gusts to 11.9 | 19.8 to 20.1 | 17.5 to 18.3 | 56 to 57% | 4.0 m |
| Talisay to Naga | 4 of 4 | 8 | 11.1, gusts to 15.3 | 19.1 | 14.7 to 15.0 | 51 to 53% | 4.0 m |
| Cebu City, between its towers | 4 of 4 | 5 | 7.1, gusts to 9.9 | 20.2 to 20.6 | 18.8 to 19.5 | 56 to 57% | 3.9 m |
| Lapu-Lapu | 4 of 4 | 5 | 7.0, gusts to 9.8 | 20.4 to 20.5 | 19.1 to 19.3 | 56 to 57% | 3.9 m |
<!-- end -->

Every flight came home by itself: 32 of them, 337 km, 9.7 hours in the air. All numbers come from the simulator's own record of where the body was, not from what the autopilot believed. The last two lines were flown with version 0.5, the others with 0.4.

- **The two physics agree on the time to within 2%.** The four first flights over Talisay take 15.5 to 16.1 minutes in Webots and 15.7 to 16.3 in ArduPilot's own physics. Lupad had planned 19.2 to 19.4. In wind it leaves time to spare. In still air the plan is right to within a minute.
- **They do not agree on the battery.** Webots uses 52 to 55% of it on those four, ArduPilot's own physics 43 to 45%. The body in Webots knows drag, gusts, wind that grows with height, and what rotors need at speed. It is fitted to three numbers of the maker: 36 minutes of hovering, 41 minutes at 10 m/s, 23 m/s at most. Lupad plans with 60%, so both fit.
- **Wind is the limit, not the battery.** Lupad keeps a Matrice down when it blows more than 8 m/s on the ground, which is 11 up there. In the four flights at exactly that limit the drones lean 33 to 35 degrees when they fly straight against it, and 36 is all they may. In still air it is 11. The limit is in the right place, and nobody should raise it.
- **Between towers they keep their distance.** The four flights over the middle of Cebu City come within 100 m of 50 buildings of 40 m or more, and cross some of them. The closest is 20 m away, measured to the circle on the map, which is a little wider and higher than the building. The maps of 0.4 knew 13 of the 50.

## Do houses hide the streets?

Hardly. The camera looks straight down, so only a wall between the drone and the street can be in the way.

`sim/view/see.py` takes every flight that Lupad plans for eight towns, 362 of them, and the outlines of 109,683 houses. For every fifth of a second and every two metres of street it draws a line up to the camera. A roof that reaches above the line hides the street.

| Street pieces of 50 m with houses on both sides or close by | 17,106 |
|---|---|
| Of their surface, in the picture for a second or more | 99.0% |
| Of their surface, really visible for a second or more | **98.3%** |
| The same, if every house were a storey higher | 97.7% |
| Pieces of which at least half can be seen | 99.1% |
| Pieces of which nothing can be seen | 0.08% |
| Narrow paths alone | 97.0% |

A second way to count gives the same answer. For 108 moments of two flights the camera in Webots took a picture, with every street painted white and every house red. On 38,723 points of streets the picture and the sum agree in 98.9% (`sim/view/check_camera.py`).

### Trees hide more than houses

The open map has no trees. Meta's canopy map does: the height of every tree, worked out by an AI from satellite photos. With it, and with 976,000 houses and their heights from Google's Open Buildings, `sim/metro/view.py` asks the same question again, for all 66,489 street pieces of the eight towns and the same 362 flights:

| | houses alone | houses and trees |
|---|---|---|
| Of the surface, in the picture for a second or more | 98.9% | 98.9% |
| Of the surface, really visible | 98.1% | **74.8%** |
| Pieces of which a quarter or more can be seen | 99.6% | 90.5% |
| Pieces of which nothing can be seen | 0.2% | 3.8% |

**A quarter of the streets' surface lies under crowns.** The flooded ones do better, because they lie in the plain: 84% of their surface is open to the sky, and [3 of every 100 pieces lie almost wholly under trees](../sim/metro/README.md#what-trees-hide). A drone passes over those and sees leaves. The app does not say so yet, and the replays count them as seen. It is [the next thing to do](ROADMAP.md).

## What it found wrong

**The first take-off spot can stand in the water.** The replays take for granted that every crew stands at its first spot when the clock starts. In the 3D town, the first spot of drone 1 lies in the flood. Held against the satellite's map, 46 of 742 take-off spots in the eight towns stand beside a street under water. The hazard map does not help much: it warns of 19 of the 46, and of 118 dry ones too.

[What that costs is in the replays](TYPHOONS.md#if-the-first-spot-stands-in-the-water). In half of the towns it is next to nothing. In Talisay on the next morning the crews that find out on the spot are locked in, and 39 of every 100 flooded streets are known by the evening instead of 92.

One question to the barangay, "is it dry there?", costs nothing and saves nearly all of it. Since 0.4.2 the app asks it before the first drive. One tap on "No, there is water" marks the street, rules the spot out for every crew and plans another one.

## What is real in the 3D town, and what is made up

| Real | Made up |
|---|---|
| Outline and place of 5,210 houses, the streets, the coast (OpenStreetMap) | How high the houses are. The map knows it for 1 in 100 |
| Where the water stood on 4 November 2025 (EOS-RS, from the radar satellite Sentinel-1). 1,648 of the houses stand in it | How deep it was. The satellite saw where, not how deep. The town has 1.15 m |
| The hills (Copernicus GLO-30) | Roofs, colours, most trees |
| The flight files, and ArduPilot | The gusts |
| Weight, size, top speed and flight times of a DJI Matrice 30T | How the drone looks |

In parts of the town the map has no houses yet. There the picture shows empty land, and those streets are left out of the 98%.

## What it does not prove

- The satellite positioning is the simulator's: good to centimetres. A real one is off by a metre or two.
- No rain on the lens, no spray, no dusk.
- No radio in this run. The hills that cut the signal are in the [replays](TYPHOONS.md#hills-the-fault-in-03).
- A Matrice 30T has DJI's autopilot, not ArduPilot. It gets the same route in a DJI file, and no simulator here flies those. [They are checked in other ways](TESTS.md).

## Look at it

**In the browser.** Download [`sim/page/talisay.html`](../sim/page/talisay.html) with "Download raw file" and open it. It is one file of 6.9 MB and needs no internet. Follow a drone, look through its camera, or watch from above how the map fills up. The switch at the top left changes between two flights of the simulator: **drones with a brain of their own** ([BRAIN.md](BRAIN.md#four-brains-four-autopilots)) and **Lupad's files**. With the brains you see the route that each one has in mind, what its eye says, red when it is wrong, who hears whom, and what every drone knows of the others. On an RTX 5060 it is ready after 2 seconds, once the files are on the machine, and draws a picture of 2552 x 949 in 5 thousandths of a second. On a slow computer it leaves out the mirror in the water, then pixels. "What is real" shows how your own device copes.

**In Webots.** Open `world/worlds/talisay.wbt` (made with `to_webots.py`, below). Keys 1 to 4 follow a drone.

**In Blender**, for the finest pictures. `to_blender.py` writes the town and all four flights as one file, 25 MB, with a camera behind every drone, one under it and one far above. Open it, press F12 for a picture, or render the animation on your graphics card.

## Run it

Everything here is free. Webots R2027a is a [download of 163 MB](https://github.com/cyberbotics/webots/releases/tag/R2027a) for Linux and 279 MB for Windows.

```
pip install numpy scipy shapely opencv-python-headless mapbox_earcut pyproj pymavlink

# the flights: Lupad's files, ArduPilot and Webots (ARDUPILOT is a folder with a built SITL, see docs/SOURCES.md)
node sim/webots/flights.ts sim/webots/flights "Talisay City" 7.5 2          # for Cebu City or Lapu-Lapu add: city clear, or: mactan clear
ARDUPILOT=~/ardupilot python3 sim/webots/fly.py sim/webots/flights out d1-1,d2-1,d3-1,d4-1
python3 sim/webots/compare.py sim/webots/flights out

# the town with the flown drones: as a world for Webots, as the page, as a file for Blender (pip install bpy)
python3 sim/town/to_webots.py world sim/webots/flights out
python3 sim/town/to_page.py sim/page sim/webots/flights out
python3 sim/town/to_blender.py out talisay.blend

# four drones with a brain, and what went on in them, for the page
ARDUPILOT=~/ardupilot python3 sim/webots/brain.py four town=talisay
python3 sim/town/minds.py four

# the film, 47 seconds. An hour without a graphics card (pip install playwright, and ffmpeg)
python3 sim/page/film.py film.mp4

# the page as one file that opens with a double click
cd sim/page && npm install && node build.mjs && cd ../..

# what the camera sees between the houses, and the tests
python3 sim/view/see.py
python3 test/town_test.py ; python3 test/page3d.py
```

| Where | What |
|---|---|
| `sim/town/talisay.npz` | Houses, streets, coast, heights and flood of a window of 4.5 x 6 km, 460 KB. `cut.py` made it from the big open files |
| `sim/town/town.py` | Builds the 3D town from that file in ten seconds |
| `sim/webots/flights/` | The eight flights over Talisay, for the autopilot and as a real Matrice 30T would get them (.kmz) |
| `sim/webots/protos/LupadQuad.proto` | The drone's body: four rotors, 3.77 kg |
| `sim/webots/controllers/lupad_drone` | Sensors to ArduPilot, motor signals back, drag, wind, gusts and battery |
| `sim/webots/controllers/replay` | Shows flown tracks again in the 3D town |
| `sim/webots/results/` | The numbers of the table above, flight by flight |
| `sim/webots/brain.py`, `brain_judge.py` | The same simulator with drones that think for themselves: four brains, four autopilots. [BRAIN.md](BRAIN.md#four-brains-four-autopilots) has the results |
| `sim/page/` | The 3D page (three.js), the same as one file, and the film. `serve.py` serves it while you change it |
| `sim/town/minds.py` | Packs a flight with brains for the page: routes in mind, looks, messages, who knew what when |
| `sim/view/` | The line of sight check |
