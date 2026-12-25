# Lupad: which streets are under water?

[![tests](https://github.com/BFAlajid/floodswarm/actions/workflows/tests.yml/badge.svg)](https://github.com/BFAlajid/floodswarm/actions/workflows/tests.yml)

After a typhoon the phone signal is gone, and somebody still has to find out which streets are flooded. Lupad ("fly" in Cebuano) plans flights for the drones that a disaster office already owns. It tells each crew where to stand, keeps the crews' maps in agreement with no signal, and turns what the drones see into the table that the office files.

It is one HTML file with the maps of Metro Cebu inside. No internet, no account, no server.

**Everything here is tested in simulation. No real drone has flown it yet, and it shows no live flood information.**

> **Known fault, found on 26 December 2026: the numbers below are too good.** The planner does not know that a hill between the remote and the drone cuts the signal. Held against the 30 m height map, about one square in seven of the Tino replays lies behind a hill, and 33 to 56 of every 100 flights would lose the signal for ten seconds or more and come home early. Mandaue, which is flat, is hardly touched. The fix is being built, and every replay will be run again.

![A practice run in Lupad: four drones over Talisay City, streets marked dry or flooded](lupad/docs/lupad-talisay.png)

## Does it work?

Typhoon Tino flooded Metro Cebu on 4 November 2025, and a satellite mapped the water. The replay hides that map from the planner. It gives it the real streets, that day's wind, rain and nightfall, cars that cannot drive through water, slow chargers, lost drones and lost contact. Then it measures how long the command post waits for the news.

![Typhoon Tino in eight towns: 19 of 24 targets met](lupad/docs/tino.png)

- **With four Matrice 30T a town, and twelve in Cebu City, half of the flooded streets are known within 23 to 66 minutes, and 88 to 99 of every 100 before dark on the first day.**
- **Mandaue fails all three targets.** Four drones are too few for it. The app's own forecast says so before the first take-off.
- **A small drone cannot help on that afternoon.** At flying height the wind blew at 10.5 m/s, too hard for a Mini 4 Pro.
- **It takes two permits from CAAP for granted:** to fly 2 km from the pilot, and to fly near the airport. Nearly all of Mandaue and most of the flooded streets of Consolacion and Cebu City lie inside the airport circle, where Lupad plans nothing without that leave.
- The planner was tuned on four towns. The other four were kept for an exam whose rules were [written down first](lupad/sim/century/EXAM.md). It is one storm and one satellite, so a second real flood map would be worth more than anything else here.

[TYPHOONS.md](lupad/docs/TYPHOONS.md) has every table, 41 older storms, and how far to trust them. [TESTS.md](lupad/docs/TESTS.md) says what is proven, what is not, and which faults the tests found.

## Try it

1. Download [`lupad/dist/lupad.html`](lupad/dist/lupad.html) with the button "Download raw file".
2. Open it in Chrome on a laptop or an Android phone.
3. Press "Watch a practice run".

## What is in here

| Folder | What |
|---|---|
| [`lupad/`](lupad/) | The tool. A planner in C, compiled to WebAssembly for the app and to native code for the tests, so that both run the same code. The app is TypeScript and React |
| [`lupad/sim/`](lupad/sim/) | The replays, thousands of random operations, and flights on ArduPilot's own flight code |
| [`simulation/`](simulation/) | Where it started: 12 drones that map a flooded city with no central brain, and the test of whether that beats fixed zones. It does when drones crash, and not otherwise |

Built with C, WebAssembly, TypeScript, React, Python, ArduPilot's simulator and Playwright, on open data only: OpenStreetMap, Project NOAH, Copernicus, EOS-RS, ERA5 and IBTrACS. It cost ₱0. Built with Claude.

## If you want to fly with it

Do the [field test](lupad/docs/FIELD-TEST.md) first, over an open field. The pilot checks every route and stays responsible. In the Philippines, flights over people, near airports, at night or out of sight need leave from CAAP. If a real controller accepts or refuses a file from Lupad, please open an issue: that is the most useful news this project can get.

## Licence

The code has no open-source licence yet, so all rights stay with the author. The maps are under the Open Database License. Credits and details: [LICENSES.md](LICENSES.md).
