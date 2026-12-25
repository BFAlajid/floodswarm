# The first simulation: 12 drones and no central brain

Twelve drones map the flooded streets of Cebu City while the phone signal is down. No drone is in charge. Each keeps its own map and shares it with every drone in radio range.

**Simulation, not live flood information.** The flood is Project NOAH's 100-year hazard map, not a record of a typhoon. No drone has flown.

![The page after 25 minutes of a mission](page.png)

Open `page/index.html` in a browser to play with it. It works offline.

## The question and the answer

Does a swarm that decides for itself find more flooded streets than drones with fixed zones? The test was written down before the race: flooded street pieces that ground crews know about after 120 minutes, 100 runs for every setup, the same random numbers for every strategy, 95% intervals.

It was judged at four levels of radio loss (8, 30, 60 and 90% of the messages) and three of crashes (0, 3 and 6 drones), so 12 setups:

| Strategy | Finds more than fixed zones | Tie | Finds less |
| --- | --- | --- | --- |
| Nearest gap | 7 of 12 | 0 | 5 |
| Bidding | 7 of 12 | 2 | 3 |
| Careful bidding | 8 of 12 | 3 | 1, by 1.3 points |

- **With crashes the idea holds.** Careful bidding wins all 8 setups in which drones are lost.
- **With no crash fixed zones are as good**, and simpler. That is why [Lupad](../lupad/), the tool that came out of this, starts from fixed zones and hands a zone over only when a drone is gone.

`DECISIONS.md` lists every choice behind these numbers, and the mistakes that were found and fixed.

## What is here

| Folder | Holds |
| --- | --- |
| `core/` | `swarm.c` is the whole swarm. `batch.c` runs thousands of missions. `test.c` checks physics and honesty. `same.mjs` proves that the browser build flies the same missions as the native one |
| `page/` | The page: `index.html` and `data.js` (engine, map and results packed together) |
| `scripts/` | Data preparation, tuning, the race, the backtests and the check against the Tino reports, in Python |
| `data/` | The map files, the typed-out Tino reports and the tuned settings |
| `results/` | The verdict, setup by setup. The scripts write the rest |

## Run it

You need gcc, clang with the wasm32 target, wasm-ld, Node and Python 3 with numpy and pandas.

```sh
sh build.sh                         # native batch runner, tests, browser engine
./build/test                        # all checks
node core/same.mjs                  # browser build = native build
python3 scripts/race.py             # the race, about 1 minute on 2 cores
python3 scripts/verdict.py          # holds, ties or falls apart, setup by setup
python3 scripts/real_radio.py       # two radio settings measured on real drones in Zurich
python3 scripts/ablation.py         # which half of careful bidding does the work
python3 scripts/other_maps.py       # the same race on two other parts of Metro Cebu
python3 scripts/sweeps.py           # one assumption at a time, about 1 hour
python3 scripts/second_opinion.py   # a separate simulator checks the first one
```

To build the map files from scratch you also need osmium, shapely, pyogrio, geopandas, rasterio and pyproj:

1. `scripts/clip_osm.py` cuts Metro Cebu out of Geofabrik's `philippines-latest.osm.pbf`.
2. `scripts/load_osm.py` reads streets and rivers.
3. `scripts/build_pieces.py` cuts streets into 50 m pieces and gives each its flood level.
4. `scripts/build_map.py` clips to the study box and writes `data/cebu_map.bin`.

Data licences are in [LICENSES.md](../LICENSES.md).
