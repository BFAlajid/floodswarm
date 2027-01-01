# What is tested, and what is not

Lupad 0.5.1, 27 December 2026. Planner: `core/lupad.c`, md5 `93401b70790ed349f6c95d8aa4f8d3d4` since 31 December 2026, `85ac5086a2c025262fe0e382e32645d7` before. **No real drone has flown one of these files yet.**

0.5 has three new maps, 394 tall buildings that the maps did not have before, a wider circle round the airport, and roads that hang together. All tests of the planner, the flight files and the app ran again on it, over all six maps. The last eight flights in Webots are from 0.5 too. The other flights in the simulators and the four whole operations are from 0.4: how a flight is laid out and written down has not changed since.

How fast it finds the water is in [TYPHOONS.md](TYPHOONS.md). This page is about whether it works and whether it is safe.

## Results

| Question | How it was tested | Result |
|---|---|---|
| Does the planner keep its safety rules? | 900 random operations with 1 to 12 drones, wind, tired batteries, lost drones and lost contact. In four of ten the weather changes by the hour and the night falls (`sim/mass.py`): 28,241 Lupad flights over all six maps, on Mactan with leave to fly near the airport. Each flight is judged every 8 m of the way, and its way straight home from every 60 m | 0 inside the airport circle, 0 under 20 m from ground or roofs, 0 through a mapped building, tower or power line, on the way home too. 0 planned behind a hill, and 23 (0.1%) that a finer map says would lose the signal. 0 empty batteries in the air, 0 take-offs at night or in too much wind. Lowest battery at landing 17% |
| Does the shipped app do the same? | 20,000 flights through the WebAssembly inside the page, with streets closed at random, drones held back by the wind, and take-off spots that crews picked themselves. Every bend and every climb of the planned path must be in the file (`npm test`, more flights on request) | 120,412 km, 0 broken rules |
| Does a finished DJI file match the real map? | 2,704 files over all six maps, half of them film flights, read back with only the raw height map, the raw street map, Google's tall buildings and the airport as others publish it (`test/outside_check.py`) | 16,943 km. Lowest 24 m above ground or roofs, way home never under 33 m. 0 through any of 2,089 buildings and towers of 20 m or more. 32,361 times over a mapped power line, always with 16 m or more to spare. No take-off spot closer than 50 m to a line. Without clearance never nearer than 10.18 km to any published reference point of the airport. 14 would lose the signal behind a hill for five seconds or more. Over 120 m on 0.15% of the way, at worst 186 m beside a cliff. The app warns about every one of the 92 files that clearly do so |
| Is every value in a DJI file one that DJI allows? | All 2,704 of those files against DJI's own published tables, sample files and rules for points that lie close together (`test/dji_spec.py`) | 4.4 million values, 0 that DJI does not allow. No two points closer than 3 m, no turn longer than its leg |
| Does a real autopilot fly the film files? | 20 files on ArduPilot's own flight code, wind 0 to 10 m/s, a Matrice 30T and a Mini 4 Pro built from the maker's numbers (`sim/autopilot/`) | All 20 finished, within 4 m of every one of 1,575 squares. 39% battery or more left at landing. 99.0% of the street pieces are in the picture, 97.7% on the worst flight |
| And the odd ones? | 14 files with small squares (50 to 110 m), short legs, other jobs and take-off spots picked by chance, wind 1 to 8 m/s | All 14 finished, within 4 m of every one of 797 squares. 99.8% of the street pieces are in the picture |
| And with a worn battery? | All 20 of the files on a battery that lost 38% of its capacity | All 20 came home by themselves and landed on the take-off spot, 10 of them before the route was done, with 7% left at least. 93.8% of the streets are in the picture |
| Does a second simulator agree? | 32 flights over seven towns, from the exported files: Webots moves a body fitted to the maker's numbers of a Matrice 30T, ArduPilot flies it, wind 0 to 8 m/s on the ground with gusts. Four of them between the towers of Cebu City ([SIMULATION.md](SIMULATION.md)) | All 32 came home by themselves and landed on the take-off spot, after 337 km and 9.7 hours in the air. 2,701 squares, each passed within 4.1 m. No building on the map closer than 20 m. 51 to 57% of the battery used, and Lupad plans with 60%. None took longer than planned |
| Do houses and trees hide the streets? | 362 planned flights in eight towns, a line from every two metres of street to the camera. Once with the 109,683 houses of the open map (`sim/view/see.py`), checked against 108 camera pictures from the 3D town. Once with 976,000 houses and the trees that an AI found on satellite photos (`sim/metro/view.py`) | Houses hide next to nothing: 98.3% and 98.1% of the street is really in view. **Trees hide a quarter: 74.8% is left.** Of 4 street pieces in 100 nothing can be seen. [More on that](SIMULATION.md#trees-hide-more-than-houses) |
| Do the flights keep clear of buildings that the open map does not know? | The same 362 flights against Google's height map of 2023, every 3 m, the highest value within 8 m (`sim/metro/view.py`) | None less than 20 m above or beside a building of 40 m or more. Of the flights of 0.4.2 it was 22, and 6 went into one |
| Does a whole operation hold together? | 4 operations with the app's own code on every phone and ArduPilot in every drone. Clocks up to 40 s apart, 15% of messages lost, one drone lost each time. The second person of each crew taps water on the square that the phone shows, misses one in ten, and taps the drone's real place every five minutes (`sim/swarm.ts`) | 38 flights, 34 finished, 4 lost on purpose. All phones ended with the same map. All 376 flooded squares that were filmed are on it. 378 live taps: 87% on the right square, 47 one square off and 1 further, and the film put them right. 2,419 messages, 349 parts lost |
| Does the film jump to the right street? | The real clock of the flights above against the app (`test/film_clock.ts`) | Going by the length of the film it is 11 s off at worst on a full flight and 16 s on an odd one, with the drone's own .SRT file 1.3 s. During the flight the phone shows the right square or its neighbour 97 times in 100, on the odd ones 54. With a tap every five minutes it is 100 and 95 |
| Does the app warn when two routes meet? | 2,111 pairs of routes, compared point by point (`test/cross.test.ts`) | 69 close pairs, 0 without a warning |
| Do the phones agree? | 200,023 merges in random order with lost, doubled and late messages (`test/log.test.ts`) | 0 disagreements. 3,000 damaged codes, 3,000 refused. 3,000 messages with lost parts, all read once the part came again |
| And when a message makes no sense? | 3,000 messages with a right check sum and wrong content: a value of the set-up replaced, or bytes changed (`test/odd.test.ts`). The planner has to plan flights with whatever gets in. 200 that got in were opened in the page as well: every tab, flights planned, the page loaded again | 2,478 refused with a sentence that a crew understands, 522 harmless. Nothing broke |
| And when crews act at the same moment? | 200 operations with 2 to 4 crews and a command post, each on its own phone with its own clock. Crews put down own take-off spots, find others of no use, lose the signal, lose drones and undo marks while the command post changes the wind and meddles with their plans. Clocks jump, by seconds or by up to two hours. 8% of the message parts get lost (`test/crews.test.ts`, and `test/crews.py` in a browser) | 2,734 flights, 914 clocks that jumped, 13,297 swaps, 7,415 parts lost, 0 faults. In the end every phone holds the same map |
| And when all cars leave from one place? | 48 first flights from places picked at random on all six maps (`test/base.test.ts`) | Every first drive starts there, runs along streets that hang together, keeps off closed ones, and the forecast counts it. The other phones hear of the place |
| Does every drive follow a road? | 199 take-off spots on all six maps, among them the 26 that no road of their map reaches. Only the streets around the spot are left to film (`test/drives.test.ts`) | 169 drives and 192 first flights, none in a straight line where no road leads and none from a street that hangs together with nothing |
| Is the work still there when the phone closes the page? | The page without any storage, which is how Android opens a downloaded file, and with a full one: loaded again, also a tenth of a second after a tap, while a crew goes on tapping, opened twice, left with Back, and with another operation in the second tab (`test/keep.py`). The website version with the network gone, with a new version arriving in the middle of the work, and inside Messenger's browser going by its name (`test/install.py`) | Nothing was lost without a warning on top of the screen and a button that saves a file. The website version opens with no signal from the second time on, and changes to a new version only once nobody uses the old one |
| What if something goes wrong around the drones? | A drone is called off after the crews have joined, or breaks on the ground. A phone's clock is 2 and 26 hours off, and is set right in the middle of a flight. A crew stands 20 m and 140 m from its pin. A phone is set to the time zone of Tokyo or Los Angeles. The phone cannot play the film. The work goes on the next day (`test/field.py`) | Every crew keeps its own drone. The wrong clock, the wrong place and the film are each named on the screen, with the way out. All phones show the same times |
| Does the app work for a person? | A script clicks through the whole job in Chrome at phone size with the network off: live marks, calling water in, film in two files, playing it back, joining by a picture of the QR code, photos by GPS, reports, reload, lost drone, own take-off spot, water on the road, a Mini held back by the wind, sunset (`test/film.py`, `test/journey.py`, `test/more.py`, `test/roads.py`) | All steps passed |
| Does it run on an old phone, and on an iPhone? | From opening the page to a flooded street in the report: in Chrome 80, 88, 91, 92, 106 and 119 (`test/old_chrome.mjs`) and in WebKit 2.52, the engine under every browser on an iPhone (`test/webkit.py`) | All steps passed in all seven. An older browser says that it is too old |
| What if a part of the screen breaks? | A made-up fault in one tab (`test/field.py`) | The other tabs go on, the work can be saved as a file, and the tab comes back |
| Does it fit a small phone and a wet thumb? | Every tab with everything folded out, at 260 pixels (a phone zoomed to 150%), 320, 390, and on its side (`test/small.py`) | Nothing sticks out. Whatever can be tapped is 36 pixels high or more |
| Is it quick enough on a cheap phone? | Chrome's own brake, 4 times slower than the computer of these tests, four drones over a town (`test/speed.py`) | With all six maps inside it opens in 1.8 s, with the three of 0.4 it was 1.7. It plans the first four flights in 0.3 s and never freezes for longer than 0.5 s |
| What if every drone had a brain of its own? | An exam in nine towns, 100 replays each, two flights of four brains with four autopilots in Webots, and a water spotter tested on a flood it never saw ([BRAIN.md](BRAIN.md)). `test/brain_test.py` guards the program | A third faster to 85 of 100 with a person at the film. Without one it is as good as its eye: worse than Lupad when the eye learned from another flood. Not in the app |

## What the planner is worth

Average over the same random operations, with every kind of fleet and reach. Share of the streets known, all streets counted by how likely water is there. These are lower than for 0.4, and that is no worse planner. Its cars cannot cross water any more: flown over the three old maps with the same random numbers, 0.5 knows as much as 0.4 after one hour and 4 points less after four. The three new maps, which are spread out, bring the average down by another 3.

| Way of working | known to the crews after 1 h | 2 h | 3 h | 4 h | known to the command post after 1 h | 2 h | 3 h | 4 h |
|---|---|---|---|---|---|---|---|---|
| Every pilot alone, nearest street first | 9% | 14% | 17% | 19% | 6% | 9% | 12% | 13% |
| Parts drawn on paper, flown nearest street first | 19% | 29% | 35% | 38% | 10% | 17% | 22% | 26% |
| The same parts and routes, crews keep their news to themselves | 25% | 38% | 44% | 47% | 13% | 22% | 28% | 33% |
| Lupad | 29% | 40% | 47% | 51% | 25% | 38% | 46% | 50% |

Only the last row uses live marks and calls. The other three look at the film after landing and hand their news over at the next contact.

## Faults found since 0.2

### 0.5.1, found an hour after 0.5 went up

- **A page without storage could forget the whole flight when it was loaded again.** A file downloaded to an Android phone most likely is such a page, and there the tab's own name holds the work. The app wrote it half a second after the last change, and every further change put that off again: a tap, the clock, the forecast. What a page writes into that name while it is closing never reaches the next page: 0 of 72 tries. So 7 of 39 test runs came back to an empty map. The same test had passed every time before, and failed on GitHub's slower computer. Now the work is written half a second after the first change, however many follow, and after a twentieth of a second where there is no storage. On a page with storage a reload lost nothing, but a phone that went dead while its crew was tapping could have lost the last taps. It had been there since 0.3.

### 0.5, found when the map grew to all of Metro Cebu

- **Cars crossed water that no road crosses.** Some streets on the open map touch no other street. To get there the planner counted the straight line two and a half times, also across a flood, and so did every replay. 64 of the 792 take-off spots of 0.4 lay on such bits. It came out in the first replay of [the whole of Metro Cebu](../sim/metro/README.md): 126 of 423 arrivals had no drive. Now a loose bit gets a joint to its nearest street, up to 250 m long, and what lies farther off is an island. 0.5 still had some of it. 26 of its 1,423 take-off spots stand beside a street that no road of their map reaches, on islands and on lanes that leave the map. Tried around every spot in turn, 23 of 1,423 first flights began beside such a street, and 12 of 1,302 drives were a straight line. Now both counts are 0, and `test/drives.test.ts` looks for them. Half of the flooded streets are known as fast as before. The last ones are not, and [the numbers of 0.4 were too good](TYPHOONS.md#the-cars-of-04-crossed-the-water): 17 targets met of 24, where 14 are true.
- **The maps did not know most tall buildings.** The open map has the height of few. In Google's height map of 2023, worked out by an AI from satellite photos, 171 buildings of 60 m or more stand on the three maps of 0.4, and 69 of them were unknown to Lupad. 6 of its 362 planned flights over eight towns went into one, 22 passed closer than 20 m. Now 394 buildings of 40 m or more are on the maps, each a little higher and wider than Google says.
- **The three new maps had the airport 12 km off.** This never left the workshop. The middle of the circle was the average of all runways on the open map, and the bigger map has an airstrip in Toledo. The check that was meant to catch it took its airport from the same list, so it agreed. It showed on a picture. Now every map is held against the reference points that four others publish.
- **Those points lie up to 740 m apart.** One of them, on the data sheet of the airport authority, is 456 m from the middle of Lupad's circle, and the circle had 400 m to spare. It is 200 m wider now.
- **Where every street lies inside the airport circle, the app gave the wrong reason** for planning nothing: water on the roads, and that leave to fly 2 km would solve it. Now it names the clearance that is missing.
- **Two sums were wrong on these pages.** The flights in the line about houses were 362 and not 367. And "what trees hide" stood under "not tested", because no open map had them. Meta's canopy map does.

### Found last, and the worst: hills

**Version 0.3 sent drones behind hills, where the remote loses them and they come home.** It stood on GitHub for an hour and a half. Every test had passed, because every test took a reach of 2 km for granted, hill or no hill. Held against the raw 30 m height map, 38% of 1,381 random flights would have lost the signal for five seconds or more. In a replay that knows this, 43 of 68 flights of 0.3 over Talisay come home early. Now the planner works out for every take-off spot what a remote can see from there, and the replay looks on a finer map than the planner has. One replay of Tino in all eight towns takes 683 flights with 0.3, and 435 of them come home early. With 0.4 it takes 429, and in every second replay one of them does. [TYPHOONS.md](TYPHOONS.md#hills-the-fault-in-03) has both versions side by side.

Two more came out of the same search. Both were in 0.2 too.

- **In sight of the pilot and with a clearance for the airport circle, 60% of the streets in the city area were left out.** The short list of take-off stops for a short reach had been made only for the ground outside the circle. The list is gone. Every spot counts at every reach, and that finds more water than the list did.
- **A take-off spot of no use was forgotten.** People, trees, a fence: the crew went elsewhere, and the next plan could send somebody there again. Now one tap tells every phone.

### On the way to 0.3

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

### The last look: what a phone does to a web page

All of these were in 0.2 too. The simulations could not find them, because a simulated phone never forgets.

- **Where a page may store nothing, the whole operation was gone after a reload, and the app said nothing.** An Android phone is such a place for a downloaded file, going by [Chromium's own notes](https://chromium.googlesource.com/chromium/src/+/HEAD/android_webview/docs/cors-and-webview-api.md): it opens under an address of its own kind that counts as a stranger. Nobody has tried it on a real phone. A phone that is full is another. Now the tab itself holds the work as long as it is open, a line on top says that it is not safe, and one tap saves a file. And `dist/` is now a website that a phone can install, which has storage like any other.
- **The file opened twice on one phone** made two apps with one memory. The one that wrote last won, and the marks of the other were gone. Now both tabs know the same, and two different operations never write over each other.
- **The last half second before the phone put the page to sleep was not stored.**
- **The screen went dark in the middle of a flight.** Now it stays on while a drone is in the air, or the app says that the phone does not allow it.
- **After a reload the app opened on the Plan tab,** and had forgotten by how many seconds the crew had corrected the running flight.

### After that: what goes wrong around the drones

Found by asking what a tired crew does, not what a drone does. Most of these had been there since 0.2.

- **The command post took a drone off the list after the crews had joined,** and every crew behind it turned into the next one without a word. A crew with a Mini 4 Pro would have got the flights of a Mavic 3 Enterprise. Now a drone that others know of keeps its place and is out of action.
- **A drone that broke on the ground could not be taken out.** Only one in the air could be lost. Its part of the town went on waiting for it.
- **A phone that showed the wrong time joined without a word** when nobody had flown yet, and that is when crews join. A phone that ran empty and has had no signal since can be hours off. Now every code says when it was made, and a line on top of the screen says which clock is ahead.
- **A crew could not see where it stood.** Every height of a flight counts from the take-off pin, and the app only said so. Now the phone's own satellite receiver, which needs no signal, puts the crew on the map. Lupad says how far the pin is, warns from 30 m on, and plans the flight afresh from where the crew stands. Its place stays on the phone. A downloaded file on Android may not ask for it, the website version may.
- **A film in H.265 opened as a black picture** where the phone or laptop cannot play it. Now the app says so, and the pilot's sheet asks for H.264.
- **Open and closed streets looked nearly alike to a person who cannot tell red from green,** about one man in twelve. On the night map deep water looked like shallow water to everybody. The new colours are picked by calculation, for full sight and for the three kinds of colour blindness.
- **The incident table gave the time of the last look at a barangay,** dry streets included. Now it is the time when the water was first seen there, and the remarks say when it was seen last.
- **The report gave a false reason for streets that cannot be flown.** "Nearly all of it inside the airport circle", also in Talisay, where there is none. They lie beside power lines and towers or on ground too steep. And no list named the streets that nobody had seen. Now the street list does, with the reason.
- **Flooded streets beside towers and power lines were missing from every percentage,** and nothing said so: 5.7 of every 100 in Cebu City. [Now it does](TYPHOONS.md#streets-that-no-drone-may-look-at), in the app's forecast too. None of the 17 targets hangs on it.
- **The replay looked at the mean wind and said nothing about gusts.** [TYPHOONS.md](TYPHOONS.md#if-nobody-dares-to-fly-that-afternoon) has both records of that afternoon and what happens when nobody flies before the next morning.
- **The steps for DJI Fly left out the hard part.** They named the folder on the controller and not how a crew gets there. Now they do, for each kind of screen, and the Plan tab says to try it before the storm.
- Smaller ones: more than 255 flights of one drone would have been mixed up, times of yesterday looked like times of today, and nothing said how to look at the same streets again the next day.

### And the phones themselves

Every test until now had run in the newest Chrome. These had been there since 0.1.

- **The map never loaded in Chrome 114 and older.** Until the summer of 2023 Chrome [refused to start a program of more than 4 KB](https://developer.chrome.com/blog/chrome-115-beta) in the way the app did it. The page stood at "Loading" for ever, and in Chrome 91 and older it stayed blank. That is every phone that has had no update since, and every phone with Android 6, [whose last Chrome is 106](https://groups.google.com/a/chromium.org/g/chromium-dev/c/z_RvoPoIeoM). Now it runs from Chrome 80 on, which is from 2020.
- **One fault in one part of the screen would have blanked the whole page,** and after a reload again. None is known. If it comes, the other tabs now go on, and the work can still be saved.
- **An iPhone would have thrown the app away before the storm.** Safari [deletes what a page stored](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/) after seven days of use without a visit. A phone made ready in May has nothing left in November. Pages on the home screen are exempt, and now the app asks for that.

### 0.4.2, found in the 3D town

- **A crew could be sent to a first spot that stands in the water,** and neither the app nor the replays said a word. 46 of 736 spots stand beside a street that Tino flooded. Now the app asks before the first drive whether it is dry there, and one tap rules the spot out for every crew. [What it costs when nobody asks](TYPHOONS.md#if-the-first-spot-stands-in-the-water).
- The first version of that tap could send the crew straight back, when somebody had picked the wet spot by hand. The random operations with several phones found it.

### 0.4.1, the round after that

Found by trying what nobody had tried. The first one is bad, the others are small.

- **A phone whose clock was set right went silent.** Lupad tells a crew when its clock is wrong. "What is new" goes by the time, so after a clock that was two hours ahead was put right, everything the crew marked looked older than its last message. For two hours "Call it in" showed nothing and no code held it, not even the last one of the day. The network does the same to a phone that finds a signal again. It had been there since 0.2, and it came out because one whole operation in the simulator ended with two different maps. Now the phone notices, and sends some news twice rather than none. On the phone that opens an operation the time would even have stood still at zero, so times now count from a day earlier. And a drone in the air stays where it is on the map.
- **A phone set to another time zone named other take-off times than the rest.** The screens went by the phone's own zone, the report by Philippine time. Now every time is Philippine time, and such a phone says that its zone is another one.
- **Nobody checked whether a message from another phone made sense.** The check sum catches damage, not nonsense. Of 3,000 made-up messages two stopped the map or the planner, and because a phone keeps its work, that would have come back at every start. Lupad itself has never sent such a message. Now each one passes a check at the door (`src/check.ts`).
- **Nearly half of the refusals were sentences for programmers,** like "undefined is not iterable". Now they say what to do.
- **A phone with an older Lupad was told to update, with no signal.** Now it is told how: the other phone passes on `lupad.html` by Bluetooth or cable. An installed Lupad had no such file. Now it puts one together from its parts, with no network, and the test finds it the same to the last byte.
- **One swipe from the edge of the map closed Lupad.** On a phone that is the Back gesture, and crews drag the map all the time. With a downloaded file on Android the work would have been gone. Now the first Back in the middle of the work stays and says so, and the second one leaves.
- **A long code broke on its way through Telegram,** every time it was sent. Up to version 13.1 Telegram for Android [took two underscores for formatting and removed them](https://bugs.telegram.org/c/24165), and about every second code of a long operation held two pairs. Codes have no underscore any more.
- **A link opened in Messenger looks fine and saves no flight files.** The browser inside such apps [drops files that a page makes](https://proandroiddev.com/blob-downloads-not-working-in-android-web-view-heres-the-real-fix-243144a2a426), without a word. Now Lupad says so and offers Chrome. Nobody has tried it in the real Messenger.
- **Chrome's page translation could have broken the screen,** as it does with many pages of this kind. Now the page asks not to be translated.
- **DJI Fly would have ignored a flight file with "(1)" in its name.** A phone adds that when the practice file lies in the same folder. The steps say it now.
- **Only the first page of the printed sheet named its drone.** Loose pages of four crews would have got mixed up. Now every page has the name and the headings.
- **The link to the take-off spot was 20 pixels high,** too little for a wet thumb. And at 260 pixels the last tab was cut off.

The faults that led to 0.2 are in the history of the plan: the film showed the wrong street by up to 277 s, some routes sank below their take-off height, one of 30 crossing routes got no warning, and the first simulator let crews know about marks before they were made.

## What the real tools do

Checked against three open tools whose files have been on real drones: [HOT DroneTM](https://github.com/hotosm/drone-tm), [YMapper](https://github.com/YarosMallorca/DJI-Mapper) and [dji-mission-planner](https://github.com/PedroMMGoncalves/dji-mission-planner).

- No flight log found so far shows a DJI drone taking a photo while it flies past a point. So photo files stop at every photo. A film needs no stop, which is why film is the default.
- DJI Pilot 2 files start the recording at the first point and stop it at the last. In DJI Fly and Litchi the crew presses record.
- At most 110 points a flight for DJI Fly. Its RC 2 controller is reported to struggle above about 120. A film flight has about 70 points, a photo flight one for every square.

## Not tested

- **No DJI controller has opened a file from Lupad.** DJI's flight software is closed. The files follow DJI's published format, its sample files and the tools above. No other program that reads such files has tried them either: the check against DJI's tables is Lupad's own.
- **How long a crew needs to get a file into DJI Fly.** That app has no import. The file goes over a cable into a folder that Android 11 and later hide. The steps in Lupad follow [HOT's guide](https://docs.drone.hotosm.org/manuals/alternative-transfer/). DJI Pilot 2, Litchi and Mission Planner import files.
- **Nobody has marked water on a live picture with this app.** The replays assume that a person catches 90% and that the film gives the rest.
- **The signal itself.** The replay knows hills from a height map. DJI promises [1.5 to 3 km in cities](https://enterprise.dji.com/matrice-30/specs), so 2 km over a town is at the edge of that. Trees and houses beside the pilot are not on any map. With a remote that reaches 3 km in the open, not 8, 98 of the 2,704 files above would lose it for five seconds or more. TYPHOONS.md says what it costs when every tenth or every fourth flight comes home early.
- **The real pace of a DJI drone.** The clock is fitted to ArduPilot. DJI rounds its corners in its own way.
- **One unexplained stop.** On the way to 0.2 ArduPilot's simulator once quit with a floating point error in the middle of a flight. The same file flew to the end on the next try. The cause was not found. It has not come back in the 276 flights flown since.
- The .SRT reader knows the three spellings that DJI is known to use. It has read files made for the test, not one from a drone.
- **What a crew does about trees.** A quarter of the streets' surface lies under crowns. The app does not know that yet and does not tell the crew where a flight shows nothing but leaves. The replays count such a street as seen when a drone has passed over it.
- Small wires and trees are not on the map, nor is any building that was finished after 2023. The ground comes from 30 m satellite data measured between 2011 and 2015.
- No real phone yet. The app ran in Chrome and WebKit on a computer, at phone size, also under the kind of address that Android gives a downloaded file. No real camera reading a QR code, no real radio.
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
python3 sim/webots/fly.py sim/webots/flights <out> d1-1,d2-1,d3-1,d4-1   # the same in Webots, see SIMULATION.md
python3 sim/view/see.py ; python3 test/town_test.py  # what houses hide, and the 3D town
python3 sim/metro/view.py                            # what trees hide. After sim/metro/houses.py and trees.py
python3 test/metro_page.py                           # the page of all Metro Cebu
python3 test/page3d.py                               # the 3D page on a computer and on a phone
node sim/swarm.ts build/swarm/north north 2000 5 2   # one whole operation
python3 test/film.py <out> ; python3 test/crews.py <out>   # the app in a browser, needs Playwright
python3 test/keep.py <out> ; python3 test/install.py       # closed, full, opened twice, installed
python3 test/field.py <out>                          # broken drone, wrong clock, zone or place, next day
python3 test/small.py ; node test/odd.test.ts 3000   # small screens, messages that make no sense
node test/old_chrome.mjs ; python3 test/webkit.py    # old phones, and the engine of the iPhone
python3 test/buttons.py <out> ; python3 test/speed.py  # every other button, and a slow phone
python3 test/brain_test.py                           # drones that think for themselves, see BRAIN.md
```
