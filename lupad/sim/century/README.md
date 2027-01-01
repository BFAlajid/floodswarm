# The replays

[docs/TYPHOONS.md](../../docs/TYPHOONS.md) has the results. This folder has what made them.

## Run them

Everything needed is in the repository: the towns (`data/areas/`), the floods with the weather of every hour (`floods/`) and the program (`core/century.c`). You need gcc and Python 3 with numpy.

```
sh tools/build_core.sh                        # builds build/century, among others
cd sim/century
python3 replay.py talisay tino 100 mix=0      # four Matrice 30T over Talisay, typhoon Tino, 100 runs, half a minute
python3 replay.py talisay tino 100 mix=2      # two Matrice 30T and two Mini 4 Pro
python3 replay.py talisay morning 100 mix=0   # nobody flies before 7 a.m. of the next day
python3 replay.py talisay wrong 5 mix=0       # a third of the flood map is wrong, in twenty ways
python3 tables.py tino                        # one table of docs/TYPHOONS.md, written to results/
python3 report.py                             # fills the tables of docs/TYPHOONS.md and docs/SIMULATION.md from results/
```

The tables are `tino exam_final after forecast better pitch fullday reach fleet worse calmer steps storms kinds again barangays cars circle hills dawn luck wrongmap small wetspots`. All of them take about four hours on two processor cores. `forecast` needs Node, `cars` needs scipy. `exam` was run once and will not run again: `results/exam.json` holds what came out.

Settings for `replay.py`, all optional:

| Setting | Meaning |
|---|---|
| `drones=4` | 1 to 12 |
| `mix=0` | 0 all Matrice 30T, 1 all Mini 4 Pro, 2 half and half |
| `range=2000` | metres from the pilot |
| `airport=1` | written leave to fly inside the 10 km circle of Mactan airport |
| `wind=6` | this wind at flying height all day, and no night |
| `calm=.75` | the wind of the record times this |
| `wind0=11.3 rain0=2.6` | most wind up there and most rain for the Matrice, `wind1`, `rain1` for the Mini |
| `sync=.7 find=15` | share of the time in contact, and minutes to drive to a place with signal, 0 for never |
| `lose=.02 live=.9 call=90` | flights that lose the drone, water caught on the live picture, seconds to call it in |
| `drive=5 pack=420` | metres a second by car, seconds to set up or pack |
| `b0=3 h0=1` | batteries and chargers of the Matrice, `b1`, `h1` for the Mini |
| `hallx= hally=` | all crews start here, in metres inside the area |
| `debris=.05 badspot=.2 early=.1` | street pieces closed by trees and poles, take-off spots of no use, flights that lose their remote for another reason than a hill |
| `wetspot=1` | take-off spots beside a flooded street are of no use: 1 a crew finds out when it stands there, 2 everybody knows from the start |
| `hills=0 signal=0` | the planner does not know what a hill hides (0.3), the replay does not cut the signal |
| `blind=1 w0= w1= near= learn=0` | the planner without some of what it knows, see `STEPS` in `tables.py` |

## Make the floods again

Needs about 2 minutes of one processor core for each storm, and files that are too big to include. Put them in `sim/century/data/`.

| Step | Script | Needs |
|---|---|---|
| 1. Storms near Cebu | `storms.py` writes `near_all.csv` | IBTrACS v04r01 from NOAA. `near_all2.csv` has the storms of 2024 to 2026 added by hand from the last-3-years file |
| 2. Rain and wind | `weather.py` fetches the hours, `rain.py` writes `storms.csv` | ERA5 hourly values from Open-Meteo, station days from GHCN-Daily and PAGASA |
| 3. Ground | `terrain.py`, `catch.cpp`, `breach.cpp` | Copernicus GLO-30 tiles N10 E123 and E124, rivers from OpenStreetMap |
| 4. Water | `flood.c`, run by `jobs.sh` | the files of steps 2 and 3. `rain/` holds the hourly rain of every storm |
| 5. Water on the street | `extract.py`, `water.py` | street pieces of the first simulation |
| 6. First take-off, weather, floods for the replay | `takeoff.py`, `floods.py` | all of the above, and the EOS-RS flood map for `floods.py tino` |
