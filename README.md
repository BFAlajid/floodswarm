# Lupad: which streets are under water?

[![tests](https://github.com/BFAlajid/floodswarm/actions/workflows/tests.yml/badge.svg)](https://github.com/BFAlajid/floodswarm/actions/workflows/tests.yml)

After a typhoon the phone signal is gone, and somebody still has to find out which streets are flooded. Lupad ("fly" in Cebuano) plans flights for the drones that a disaster office already owns. It tells each crew where to stand, keeps the crews' maps in agreement with no signal, and turns what the drones see into the table that the office files.

It is one HTML file with the maps of all 13 cities and towns of Metro Cebu inside. No internet, no account, no server.

**Everything here is tested in simulation. No real drone has flown it yet, and it shows no live flood information.**

![A practice run in Lupad: four drones over Talisay City, streets marked dry or flooded](lupad/docs/lupad-talisay.png)

## Does it work?

Typhoon Tino flooded Metro Cebu on 4 November 2025, and a satellite mapped the water. That map [came out two days later](https://sentinel-asia.org/EO/2025/article20251104PH.html). The replay hides that map from the planner. It gives it the real streets, that day's wind, rain and nightfall, cars that cannot drive through water, slow chargers, hills that cut the signal, lost drones and lost contact. Then it measures how long the command post waits for the news.

![Typhoon Tino in eight towns: 14 of 24 targets met](lupad/docs/tino.png)

**What the replay says**

- **With four Matrice 30T a town, and twelve in Cebu City, half of the flooded streets are known within 21 to 69 minutes, and 83 to 99 of every 100 before dark on the first day.** That meets 14 of 24 targets, all set before the first run. The last street in 100 is what it misses most.
- **Mandaue fails all three targets.** It needs eight drones, not four. The app says so before the first take-off. For the other seven towns its forecast is too dark.
- **One Matrice 30T** knows half of the flooded streets of Talisay, Compostela or Liloan after 38 to 79 minutes, and 58 to 80 of every 100 before dark.
- **One Mini 4 Pro** cannot fly that afternoon. At flying height the wind comes to 10.5 m/s. That is calculated, 1.4 times the 7.5 m/s that a weather record has for the ground. It starts the next morning and knows 55 to 87 of every 100 by that evening.

**What it takes for granted**

- Leave from CAAP to fly 2 km from the pilot. In and around Mandaue, Consolacion, Liloan and Cebu City also leave to fly near the airport, because Lupad plans nothing inside the 10 km circle without it.
- A car with two people for every drone, at its first take-off spot when the clock starts.
- That this first spot is dry. 46 of the 742 spots in the eight towns stand beside a street that was under water. In [60 runs where such a spot is of no use](lupad/docs/TYPHOONS.md#if-the-first-spot-stands-in-the-water), 11 of the 24 targets are met that afternoon when the crew finds out there, 14 when somebody asked first, and 15 when every spot counts as dry. The 14 of 24 above is the same planner over 100 runs.
- An afternoon whose gusts a Matrice 30 may fly in. The airport names no gust after 7 in the morning. A weather model says 16 to 18 m/s, which is too much. If nobody flies before 7 the next day, the same drones meet [20 of the 24 targets](lupad/docs/TYPHOONS.md#if-nobody-dares-to-fly-that-afternoon) from there, because the wind has dropped: 85 of every 100 flooded streets are known by 8:52.
- That somebody looks from the road at the streets beside towers and power lines. No drone may fly there, and they are not in these numbers: 11 of every 100 flooded ones in Cebu City, 3 in Mandaue, fewer than 1 in the other six towns. Lupad lists them.

**How far to trust it**

- The planner was tuned on four towns. The other four were kept for an exam whose rules were [written down first](lupad/sim/century/EXAM.md).
- It is one storm and one satellite map. [If a third of that map is wrong](lupad/docs/TYPHOONS.md#if-the-flood-map-is-wrong), 5 of the 12 targets in the practice towns hold, not 9. A second real flood map would be worth more than anything else here.
- **The versions before this one said more than was true.** 0.3 said 19 of 24, because its replay did not know that [a hill cuts the signal](lupad/docs/TYPHOONS.md#hills-the-fault-in-03). 0.4 said 17, because its cars [crossed water where no road is](lupad/docs/TYPHOONS.md#the-cars-of-04-crossed-the-water). 0.5 first said 15, because its cars could still do that on the way to 26 take-off spots. All three faults came out in tests that were made to find some. Expect that there is another one.
- [A quarter of the streets' surface lies under trees](lupad/docs/SIMULATION.md#trees-hide-more-than-houses), and 3 of every 100 flooded streets almost wholly. The replays count a street as seen when a drone has passed over it, and the app does not warn yet.

**Would drones with a brain of their own do better?** [In the replays, yes](lupad/docs/BRAIN.md): with a computer, an eye for water and a radio on every drone, 85 of 100 flooded streets are known after 1:17 instead of 1:56, over nine towns. But only while a person still looks at the film, or when the eye has learned the town itself. With an eye taught on another flood and nobody looking, the swarm is worse than Lupad is today. None of it is in the app.

[TYPHOONS.md](lupad/docs/TYPHOONS.md) has every table, 41 older storms whose floods are calculated, and how far to trust them. [TESTS.md](lupad/docs/TESTS.md) says what is proven, what is not, and which faults the tests found.

## All of Metro Cebu, from one car park

![Metro Cebu in 3D on the evening of 4 November 2025. The crews are on the road, the flooded streets that they know are blue](lupad/sim/metro/metro.jpg)

The tables above let every crew wait beside its first take-off spot. This replay does not. One office, 13 cities and towns, 257 km of flooded streets, and every crew leaves by car from the Provincial Capitol at 2 p.m.

| Drones | Cars leave from | known by 5 p.m. | by 5 p.m. the next day | ever |
|---|---|---|---|---|
| 24 | the Capitol | 24% | 81% | 84% |
| 48 | the Capitol | 34% | 83% | 84% |
| **12** | **four places** | **42%** | 85% | 92% |
| 48 | four places | 68% | 98% | over 99% |

- **Where the crews wait matters more than how many drones there are.** The water cuts the roads. From one place 16 of every 100 flooded streets stay out of reach, with 24 drones or with 48.
- **A phone call is worth more than 24 drones.** Crews that hear from the start which roads are closed know 44% by the first evening, not 24%.

[The replay, its page and what is guessed in it](lupad/sim/metro/README.md). The page shows the same storm with Lupad's files and with a brain on every drone. To look at it: download the repository, run `python3 -m http.server -d lupad/sim/metro/site`, and open http://localhost:8000.

## See it fly

![A drone over the flooded coast of Talisay, in the 3D simulation](lupad/docs/talisay-3d.jpg)

**To fly along:** download [`talisay.html`](lupad/sim/page/talisay.html) with the button "Download raw file" and open it. It is one file of 6.9 MB and needs no internet. A switch changes between drones that [think for themselves](lupad/docs/BRAIN.md) and drones that fly Lupad's files.

It shows the coast of Talisay with 5,210 houses where they really stand and the water where a satellite saw it on 4 November 2025. [Webots](https://github.com/cyberbotics/webots), a free robot simulator, moves the drones. ArduPilot, the autopilot of real drones, flies them, from the files that Lupad exports.

- **32 flights over seven towns, in six winds. All 32 came home,** after 337 km and 9.7 hours in the air, and passed within 4.1 m of every one of 2,701 squares. Four of them flew between the towers of Cebu City, and none came closer than 20 m to a building on the map.
- **Do houses hide the streets? Hardly.** 98% of the street between them is in view, because the camera looks straight down. Trees do: held against a canopy map worked out by an AI, 75% is left.
- **It also found a fault.** The first take-off spot of a crew can stand in the water, and nobody asked. Now the app asks before the first drive.

[SIMULATION.md](lupad/docs/SIMULATION.md) has the numbers, what is real in the picture and what is made up, and how to run it all yourself, in Webots or in Blender. It costs nothing.

## Try it

1. Download [`lupad/dist/lupad.html`](lupad/dist/lupad.html) with the button "Download raw file".
2. Open it in Chrome on a laptop or an Android phone. Any Chrome from 2020 on will do.
3. Press "Watch a practice run".

Phones in the field are better off with the website version, the folder [`lupad/dist/`](lupad/dist/) on any host: it starts with no signal, keeps the work, and shows the crew where it stands.

## What is in here

| Folder | What |
|---|---|
| [`lupad/`](lupad/) | The tool. A planner in C, compiled to WebAssembly for the app and to native code for the tests, so that both run the same code. The app is TypeScript and React |
| [`lupad/sim/`](lupad/sim/) | The replays, thousands of random operations, flights on ArduPilot's own flight code, the 3D town with Webots, and all of Metro Cebu in 3D |
| [`simulation/`](simulation/) | Where it started: 12 drones that map a flooded city with no central brain, and the test of whether that beats fixed zones. It does when drones crash, and not otherwise |

Built with C, WebAssembly, TypeScript, React, Python, ArduPilot's simulator, Webots, three.js, Blender and Playwright, on open data only: OpenStreetMap, Project NOAH, Copernicus, EOS-RS, ERA5, IBTrACS, Google Open Buildings and the canopy map of Meta and WRI. It cost ₱0. Built with Claude.

## If you want to fly with it

Do the [field test](lupad/docs/FIELD-TEST.md) first, over an open field. The pilot checks every route and stays responsible. In the Philippines, flights over people, near airports, at night or out of sight need leave from CAAP. If a real controller accepts or refuses a file from Lupad, please open an issue: that is the most useful news this project can get.

## Licence

The code is under the [MIT licence](LICENSE). The maps are not: they are made from OpenStreetMap and other open data, and stay under the Open Database License. Credits and details: [LICENSES.md](LICENSES.md).
