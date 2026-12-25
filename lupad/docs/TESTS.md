# What is tested, and what is not

Lupad 0.3, 26 December 2026. Planner: `core/lupad.c`, md5 `34d9c6cd1cf07bf81254a922d18dbaaf`. **No real drone has flown one of these files yet.**

How fast it finds the water is in [TYPHOONS.md](TYPHOONS.md). This page is about whether it works and whether it is safe.

## Results

| Question | How it was tested | Result |
|---|---|---|
| Does the planner keep its safety rules? | 300 random operations with 1 to 12 drones, wind, tired batteries, lost drones and lost contact. In four of ten the weather changes by the hour and the night falls (`sim/mass.py`): 9,470 Lupad flights. Each flight is judged every 8 m of the way, and its way straight home from every 60 m | 0 inside the airport circle, 0 under 20 m from ground or roofs, 0 through a mapped building, tower or power line, on the way home too. 0 empty batteries in the air, 0 take-offs at night or in too much wind. Lowest battery at landing 17% |
| Does the shipped app do the same? | 20,029 flights through the WebAssembly inside the page, with streets closed at random, drones held back by the wind, and take-off spots that crews picked themselves. Every bend and every climb of the planned path must be in the file (`npm test`, more flights on request) | 128,862 km, 0 broken rules |
| Does a finished DJI file match the real map? | 2,783 files, half of them film flights, read back with only the raw height map and the raw street map (`test/outside_check.py`) | 19,573 km. Lowest 23 m above ground or roofs, way home never under 31 m. 0 through any of 850 mapped buildings and towers of 20 m or more. 54,146 times over a mapped power line, always with 17 m or more to spare. No take-off spot closer than 47 m to a line. Over 120 m on 0.20% of the way, at worst 167 m beside a cliff. The app warns about every one of the 192 files that clearly do so |
| Is every value in a DJI file one that DJI allows? | All 2,783 of those files against DJI's own published tables, sample files and rules for points that lie close together (`test/dji_spec.py`) | 5.2 million values, 0 that DJI does not allow. No two points closer than 3 m, no turn longer than its leg |
| Does a real autopilot fly the film files? | 20 files on ArduPilot's own flight code, wind 0 to 10 m/s, a Matrice 30T and a Mini 4 Pro built from the maker's numbers (`sim/autopilot/`) | All 20 finished, within 4 m of every one of 1,525 squares. 38% battery or more left at landing. 99.2% of the street pieces are in the picture, 98.5% on the worst flight |
| And the odd ones? | 14 files with small squares (50 to 110 m), short legs, other jobs and take-off spots picked by chance, wind 1 to 8 m/s | All 14 finished, within 4 m of every one of 842 squares. 99.7% of the street pieces are in the picture |
| And with a worn battery? | All 20 of the files on a battery that lost 38% of its capacity | All 20 came home by themselves and landed on the take-off spot, 11 of them before the route was done, with 7% left at least. 94.5% of the streets are in the picture |
| Does a whole operation hold together? | 4 operations with the app's own code on every phone and ArduPilot in every drone. Clocks up to 40 s apart, 15% of messages lost, one drone lost each time. The second person of each crew taps water on the square that the phone shows, misses one in ten, and taps the drone's real place every five minutes (`sim/swarm.ts`) | 38 flights, 34 finished, 4 lost on purpose. All phones ended with the same map. All 383 flooded squares that were filmed are on it. 422 live taps: 90% on the right square, the rest one square off, and the film put them right. 2,489 messages, 374 parts lost |
| Does the film jump to the right street? | The real clock of the flights above against the app (`test/film_clock.ts`) | Going by the length of the film it is 13 s off at worst on a full flight and 16 s on an odd one, with the drone's own .SRT file 1.3 s. During the flight the phone shows the right square or its neighbour 97 times in 100, on the odd ones 59. With a tap every five minutes it is 100 and 95 |
| Does the app warn when two routes meet? | 2,874 pairs of routes, compared point by point (`test/cross.test.ts`) | 103 close pairs, 0 without a warning |
| Do the phones agree? | 200,021 merges in random order with lost, doubled and late messages (`test/log.test.ts`) | 0 disagreements. 3,000 damaged codes, 3,000 refused. 3,000 messages with lost parts, all read once the part came again |
| And when crews act at the same moment? | 200 operations with 2 to 4 crews and a command post, each on its own phone with its own clock. Crews put down own take-off spots, lose drones and undo marks while the command post changes the wind and meddles with their plans. 8% of the message parts get lost (`test/crews.test.ts`, and `test/crews.py` in a browser) | 2,755 flights, 13,017 swaps, 7,216 parts lost, 0 faults. In the end every phone holds the same map |
| Does the app work for a person? | A script clicks through the whole job in Chrome at phone size with the network off: live marks, calling water in, film in two files, playing it back, joining by a picture of the QR code, photos by GPS, reports, reload, lost drone, own take-off spot, water on the road, a Mini held back by the wind, sunset (`test/film.py`, `test/journey.py`, `test/more.py`, `test/roads.py`) | All steps passed |

## What the planner is worth

Average over the same random operations, with every kind of fleet and reach. Share of the streets known, all streets counted by how likely water is there:

| Way of working | known to the crews after 1 h | 2 h | 3 h | 4 h | known to the command post after 1 h | 2 h | 3 h | 4 h |
|---|---|---|---|---|---|---|---|---|
| Every pilot alone, nearest street first | 10% | 15% | 19% | 21% | 6% | 10% | 13% | 15% |
| Parts drawn on paper, flown nearest street first | 22% | 34% | 40% | 45% | 13% | 22% | 27% | 32% |
| The same parts and routes, crews keep their news to themselves | 28% | 43% | 50% | 54% | 16% | 28% | 35% | 40% |
| Lupad | 33% | 46% | 54% | 58% | 30% | 44% | 52% | 57% |

Only the last row uses live marks and calls. The other three look at the film after landing and hand their news over at the next contact.

## Faults found on the way to 0.3

All of these were in version 0.2, which had passed its own tests.

- **The replay was too kind.** Cars drove in straight lines and through flood water. All batteries charged at once, although the usual charger fills one after the other. Batteries lasted as long as at the maker's best speed, not at the speed flown. The wind at 100 m was the wind on the ground. Night was not in the clock. For Talisay the times of 0.2 were 23 minutes too good for half of the streets, and 2 hours 42 for the last ones. TYPHOONS.md has the new ones.
- **Routes could cross power lines too low.** 0.2 knew the towers and not the wires between them. The first repair was wrong in two ways, and only reading 1,400 finished files against the raw maps showed it. It took the foot of a tower from the smoothed height map, so seven files passed 11 to 22 m below a wire. And it climbed over wires that hang across a valley, up to 304 m above the ground. Now a route passes 20 m over a wire where that keeps it near the legal height, far below where the wire hangs high, and nowhere else.
- **Small drones were sent up in too much wind.** At 100 m it blows about 1.4 times as hard as on the ground.
- **Crews were sent to spots that the water had cut off.** The planner now knows the streets, and the app has a button for "Water on the road".
- **A take-off could fall after sunset** when the drive ended in the dark. Now the crew waits.
- **Crews waited beside the car for a full battery and drove afterwards.** Now they drive first. The app says when the next battery is full.
- **Two drones were tied to their halves of the town,** and one half can be the dry one. Now two drones choose freely while they are in touch.
- **The way home could come closer to the airport circle than the rule allows.** Three of 16,424 flights in the city, by 3 to 5 m of a 400 m margin, each behind a detour round a tower. Found by the random operations, fixed, and the same operations flown again.

### The last round: several phones at once

A fresh reading of the app and a new test with several phones found these on the last day. Every one of them was in 0.2 as well.

- **The random numbers of the app's tests repeated themselves** after about ten thousand, so the tests flew the same operations again and again, and their big numbers meant little. They have a proper generator now. The planner's own big run was never affected.
- **A lost text could spoil a later one.** All messages carried the same mark, so parts of two different messages were put together when they had the same number of parts.
- **Two phones that changed the set-up at the same moment:** one change won and the other was gone. A lost drone could come back into the plan, and one crew's own take-off spot could take the place of another crew's. Every part of the set-up now has its own time, and every phone its own places for spots.
- **The command post could plan over a drone in the air.** What happened in the air now wins over any plan, then the word of the drone's own crew. Everybody else can only look at that drone, unless the command post takes it over on purpose.
- **"Only what is new" left out news from third parties** when it was older than the last talk. And it was one time for everybody. Now a phone remembers for each of the others what they have had.
- **Water marked after the message was copied** fell off the list when the crew tapped "They have it".
- **"Undo" could wipe out what somebody else had seen later.**
- **The tap on the map that says where the drone really is** led to another tab, so it could not be used.
- **A practice run could get out:** its code opened as a real operation on another phone, and its files looked like real ones. Now other phones refuse it, and every line of every file says that it is made up.
- **The printed sheet still gave the maker's wind limit,** not Lupad's lower one.

### And once more, with random numbers that had never been used

Every test got a seed, and new seeds found what the old ones had missed. The last three came in with the repairs. The others were in 0.2 as well.

- **A flight file could lose a climb.** Two points of a route less than 3 m apart became one, and the height of the second was gone. One of 1,388 files passed 3 m below a wire because of it. The planner's own check never saw it, because the planned path was right. Now a test compares every file with the planned path.
- **A crew could pick a take-off spot right under a power line.** 5 of 1,399 files did. Now a spot needs 45 m to every mapped line and 15 m to everything tall.
- **The app said nothing when a route itself goes over 120 m.** It warned only about the way home. Now it says for how many metres and how high, before take-off.
- **Buildings of 25 to 40 m were on the map and not in the planner.** They matter where the ground is steep.
- **A flight over the one square above the take-off spot had one point.** DJI wants two.
- **A drone that is higher than the return height comes home at the height it has.** The check for wires on the way home did not count that.
- **Points of a route could lie closer together than DJI allows.** Now they are 3 m apart or more: a steep climb starts a little earlier, a descent ends a little later.
- **The test of whole operations had lost its water.** After a change in the app the simulated crews flew over a dry town, and every check still passed. Now an operation without water fails.

The faults that led to 0.2 are in the history of the plan: the film showed the wrong street by up to 277 s, some routes sank below their take-off height, one of 30 crossing routes got no warning, and the first simulator let crews know about marks before they were made.

## What the real tools do

Checked against three open tools whose files have been on real drones: [HOT DroneTM](https://github.com/hotosm/drone-tm), [YMapper](https://github.com/YarosMallorca/DJI-Mapper) and [dji-mission-planner](https://github.com/PedroMMGoncalves/dji-mission-planner).

- No flight log found so far shows a DJI drone taking a photo while it flies past a point. So photo files stop at every photo. A film needs no stop, which is why film is the default.
- DJI Pilot 2 files start the recording at the first point and stop it at the last. In DJI Fly and Litchi the crew presses record.
- At most 110 points a flight for DJI Fly. Its RC 2 controller is reported to struggle above about 120. A film flight has about 70 points, a photo flight one for every square.

## Not tested

- **No DJI controller has opened a file from Lupad.** DJI's flight software is closed. The files follow DJI's published format, its sample files and the tools above. No other program that reads such files has tried them either: the check against DJI's tables is Lupad's own.
- **Nobody has marked water on a live picture with this app.** The replays assume that a person catches 90% and that the film gives the rest.
- **The real pace of a DJI drone.** The clock is fitted to ArduPilot. DJI rounds its corners in its own way.
- **One unexplained stop.** On the way to 0.2 ArduPilot's simulator once quit with a floating point error in the middle of a flight. The same file flew to the end on the next try. The cause was not found. It has not come back in the 184 flights flown since.
- The .SRT reader knows the three spellings that DJI is known to use. It has read files made for the test, not one from a drone.
- Small wires, trees and new buildings are not on the map. The height map is 30 m satellite data measured between 2011 and 2015.
- No real phone yet. The app ran in desktop Chrome at phone size. No iPhone, no real camera reading a QR code, no real radio.
- People judge the film. Nothing here recognises water.

## Do it again

```
npm test                                             # planner, shared log, several phones, after npm install
python3 test/core_test.py 3000                       # rules, against the C library
python3 sim/mass.py 1000 ; python3 sim/analyse.py    # the big run. Stop and restart at will
node test/make_many.ts <folder> 1600                 # finished DJI files
python3 test/outside_check.py <folder>               # against the raw maps, see docs/SOURCES.md
python3 test/dji_spec.py <folder>                    # against DJI's tables
node test/make_flights.ts <flights>                  # 20 film flights. Add "photo" for stops
node test/make_odd.ts <flights> 14                   # small squares, short legs, hills
python3 sim/autopilot/fly.py <flights> <out> 2 25    # needs ArduPilot's simulator, ARDUPILOT=<folder>
python3 sim/autopilot/judge.py <flights> <out>
node test/film_clock.ts <flights> <out>
node sim/swarm.ts build/swarm/north north 2000 5 2   # one whole operation
python3 test/film.py <out> ; python3 test/crews.py <out>   # the app in a browser, needs Playwright
```
