# Drones that think for themselves

Today a phone on the ground plans every flight, and the drone flies that file from start to end. Swarm research goes the other way: a computer on every drone, a camera that knows water, a radio between them, and nobody in charge. Would that find the flooded streets sooner?

This is the answer from the replays of Typhoon Tino. **It is a simulation. No drone has flown any of this, and nothing of it is in the app.**

## The short answer

- **With a person at the film: yes.** In nine towns that these drones had never seen, the command post knows 85 of 100 flooded streets after 1:17 instead of 1:56. All nine are faster, by 11 to 51%.
- **With nobody at the film: only as good as the eye.** With an eye that learned water from another flood, the swarm loses to today's Lupad. At least two of five streets that it reports as flooded are dry, and it never finds the last 7 of 100.
- **An eye that has learned the town itself changes that.** Then the swarm needs nobody to know 85 of 100 after 1:13. It finds 98 of 100 in the end, and 6 of 100 that it reports are dry. This is the best case: the lessons and the test come from the same flood.
- **Fifty photos make the difference.** A small network taught on a flood in China finds 44 of 47 flooded streets in Houston and sees water on 12 of 206 dry ones. With 50 photos of Houston among its lessons, six of them with a flooded street, it is 46 of 47 and 1 of 206. So the next thing to get is no bigger swarm. It is photos of Cebu from above, on a dry day and after a downpour.
- **Over the whole of Metro Cebu, the leash counts more than the brain.** From one car park, today's files reach 84 of 100 flooded streets. If the drones may fly on where the remote has no signal, they reach all of them, with a brain or without. That is a permit, not a computer. With crews in four places the brain does add something on the first evening: 67 of 100 by 5 p.m. instead of 57.

## The exam

The rules stand at the end of this page. They were written down, and committed, before the first run. Nine towns, 100 replays each, the same streets, cars, batteries, weather and kind of bad luck for everybody. Times in hours and minutes, as the geometric mean of the nine towns.

All numbers on this page belong to the planner of 27 December 2026, `core/lupad.c` with the md5 `85ac5086a2c025262fe0e382e32645d7`. Since a change of 31 December neither Lupad nor the brain [sends a crew where no road goes](TYPHOONS.md#the-cars-of-04-crossed-the-water). The exam runs once, so nothing here was run again but Lupad's replays of [all of Metro Cebu](#all-of-metro-cebu) without the long leash, which came out the same, and Lupad's last streets stand earlier here than in [TYPHOONS.md](TYPHOONS.md).

<!-- table: runners -->
| Runner | Half of the flooded streets | 85 of 100 | 99 of 100 | Targets met | The one number |
|---|---|---|---|---|---|
| 1. Lupad 0.5.1 | 0:42 | 1:56 | 4:38 | 11 of 27 | **111** |
| 2. Lupad on a long leash | 0:44 | 1:43 | 4:01 | 15 of 27 | **103** (-7%) |
| 3. The phone changes the route in the air | 0:33 | 1:45 | 4:49 | 12 of 27 | **100** (-9%) |
| 4. A brain on every drone, short leash | 0:30 | 1:25 | 4:35 | 14 of 27 | **89** (-20%) |
| 5. A brain on every drone, long leash | 0:29 | 1:17 | 4:00 | 16 of 27 | **81** (-26%) |
| 6. The same, nobody looks. Eyes as published, 94 and 2 | 0:28 | 1:32 | never | 13 of 27 | **123** (+11%) |
| 6. The same, nobody looks. Eyes as assumed, 80 and 8 | 0:50 | 10:38 | never | 6 of 27 | **285** (+158%) |
<!-- end -->

By the rules only runners 4 and 5 beat Lupad. The phone that changes the route in the air stays just under the bar of 10%, and so does the long leash alone. The targets are the old ones: 50 of 100 within one hour, 85 within two, 99 within four.

<!-- table: towns -->
| Town | Lupad: 50, 85, 99 of 100 | before dark | Brain, long leash: 50, 85, 99 | before dark | Time to 85 |
|---|---|---|---|---|---|
| Consolacion | 0:46 2:01 4:41 | 83% | 0:22 0:59 3:17 | 94% | -51% |
| Liloan | 0:25 1:27 3:55 | 90% | 0:16 0:57 3:25 | 94% | -34% |
| Mandaue | 1:09 2:42 5:38 | 89% | 0:52 2:06 4:47 | 94% | -22% |
| Cebu City, 12 drones | 0:34 1:27 4:34 | 97% | 0:24 1:10 4:32 | 98% | -20% |
| Lapu-Lapu | 1:55 4:53 8:30 | 66% | 1:29 4:21 6:43 | 78% | -11% |
| Cordova | 0:11 0:30 0:57 | 100% | 0:13 0:23 0:46 | 100% | -23% |
| Danao | 0:23 1:21 8:07 | 90% | 0:17 0:40 6:49 | 92% | -51% |
| San Fernando | 1:17 4:48 6:38 | 72% | 1:01 2:35 4:50 | 93% | -46% |
| Carcar | 1:05 2:06 4:53 | 96% | 0:30 1:26 6:17 | 96% | -32% |
<!-- end -->

What does the work? Without the radio a third of the gain is gone, and with routes that stay as they were at take-off a quarter. A radio that reaches 1.5 km does as well as one that reaches 5.

<!-- table: parts -->
| Runner | Half of the flooded streets | 85 of 100 | 99 of 100 | Targets met | The one number |
|---|---|---|---|---|---|
| Everything on | 0:29 | 1:17 | 4:00 | 16 of 27 | **81** (-26%) |
| The radio reaches 1.5 km, not 5 | 0:30 | 1:18 | 4:01 | 17 of 27 | **82** (-25%) |
| No radio between the drones | 0:33 | 1:30 | 4:11 | 16 of 27 | **91** (-18%) |
| No route changes in the air | 0:31 | 1:29 | 4:18 | 15 of 27 | **89** (-19%) |
<!-- end -->

627,000 flights with a brain in all these replays broke no safety rule. In about one of 100 flights of runner 5 a drone came within 50 m of another one at nearly the same height. They know each other's routes, and they fly in three layers, but nothing in here makes one drone get out of the way of another.

## The eye

A drone that decides alone needs an eye that knows water. Published networks find the flooded road in 92 to 96 of 100 photos and invent one in 1 to 2 of 100, but [they were tested on the flood they learned from](https://github.com/JavierMinambres/FloodNet). [Others found](https://doi.org/10.3390/rs18060938) that networks taught with these photos of Houston do far worse on other floods. The next flood in Cebu is one that no network has seen. So I trained a small one on one flood and tested it on another.

- **Houston, 2017:** 898 of the photos of [FloodNet](https://github.com/BinaLab/FloodNet-Supervised_v1.0), Hurricane Harvey.
- **Jiujiang, China:** 412 [photos of floods on the Yangtze](https://doi.org/10.57760/sciencedb.j00001.01622). Tin roofs, narrow lanes, brown water. It looks far more like Cebu.

The network has 3.3 million weights and learned for 24 minutes on two processor cores. It paints water on the photo. The drone knows from its map where the streets are, so only those pixels count. A street is called flooded when 15% of it is painted. That limit was set before the first test.

<!-- table: eyes -->
| Learned on | Tested on | Finds the flooded street | Sees water on a dry street |
|---|---|---|---|
| Houston | other photos of the same flood | 47 of 47 | 3 of 206 |
| Jiujiang | Houston, a flood it never saw | 91 of 99 | 26 of 416 |
| Jiujiang, a second time | the same | 91 of 99 | 46 of 416 |
| Houston | Jiujiang, a flood it never saw | cannot be counted | 68 of 201 |
| Jiujiang | the half of Houston's photos that no network here learned from | 44 of 47 | 12 of 206 |
| Jiujiang and 50 photos of Houston without any water | the same half | 38 of 47 | 0 of 206 |
| Jiujiang and 50 photos of the flood in Houston, 6 of them with a flooded street | the same half | 46 of 47 | 1 of 206 |
<!-- end -->

- **What the 50 photos do.** They show the eye how the place looks. With six flooded streets among them, nearly all mistakes are gone.
- **A dry day alone is not enough.** 50 photos without any water end the false alarms, but the eye then loses six flooded streets that it found before. On four of them the water is brown, on two it mirrors a white sky. Cebu's floods are brown.
- **It is the best case.** The 50 photos come from the same flights as the photos of the test, a few days after the same storm. In Cebu the lessons would be from an earlier flood. How much of this is left then, nobody has measured.
- **What cannot be counted.** Twelve photos of Jiujiang have streets marked as flooded. I looked at all of them: the mark sits mostly on the dry end of a street that leads into the water. So they say nothing about finding.
- **My mistake.** In the first round I taught these dry ends as water. That network saw water on 66 of 416 dry streets in Houston. The table shows the rounds after, with those marks left out.
- **Luck.** Two trainings that differ in little more than the dice give 26 and 46. So take 6 to 11 of 100 as the answer, not 6.

Then the drones flew the exam again with these eyes. They kept believing the published numbers, as they would in the field. Only the last ones know their own.

<!-- table: measured -->
| Runner | Half of the flooded streets | 85 of 100 | 99 of 100 | Targets met | The one number |
|---|---|---|---|---|---|
| Lupad 0.5.1 | 0:42 | 1:56 | 4:38 | 11 of 27 | **111** |
| Brain, long leash. Eyes as measured: 92 and 6 | 0:26 | 1:13 | 3:47 | 17 of 27 | **76** (-31%) |
| Brain, long leash. Bad eyes: 50 and 34 | 0:36 | 1:23 | 4:13 | 15 of 27 | **91** (-18%) |
| Nobody looks. The worst eyes I trained: 94 and 15.5 | 0:29 | 1:39 | never | 13 of 27 | **127** (+15%) |
| Nobody looks. Eyes as measured: 92 and 6 | 0:29 | 1:53 | never | 12 of 27 | **133** (+21%) |
| Nobody looks. Eyes that learned the town itself: 98 and 0.5 | 0:25 | 1:13 | never | 14 of 27 | **110** (-0%) |
<!-- end -->

Even a bad eye steers the drones well enough, as long as a person looks at the film. When nobody looks, 69 of 100 streets that the swarm reports as flooded are dry with the worst of my eyes, 40 with the measured one, and 6 with the one that learned the town. Of the flooded ones it misses 4, 7 and 2 of 100 for good. So by the rules of the exam none of the three beats Lupad, because none ever gets to 99 of 100. But the last one is as quick to 85 as the swarm with a person.

The bad eye is the network from Houston in China. That it sees water on every third dry street there is measured, that it misses every second flooded one is a guess.

## All of Metro Cebu

24 drones, eight replays, every crew leaving from the Provincial Capitol or from four places.

<!-- table: metro -->
| 24 drones over all of Metro Cebu | Known by 5 p.m. | by 5 p.m. of the next day | ever |
|---|---|---|---|
| Lupad, all from the Capitol | 24% | 81% | 84% |
| Brain, short leash | 29% | 80% | 84% |
| Lupad on a long leash | 27% | 97% | over 99% |
| Brain, long leash | 28% | 97% | over 99% |
| Brain, long leash, lands where the car will be | 29% | 98% | over 99% |
| Lupad, from four places | 55% | 93% | 99% |
| Lupad on a long leash, from four places | 57% | 97% | over 99% |
| Brain, long leash, from four places | 67% | 97% | over 99% |
<!-- end -->

Three hours of daylight are too few for 24 drones, with a brain or without. What helps most by 5 p.m. is where the crews start. The leash finds the last streets. Beside it, the brain is worth ten points on the first evening from four places, and one from the Capitol.

With fewer drones and with more, Lupad first and then **the brain on the long leash**:

<!-- table: fleets -->
| Drones | Cars leave from | 5 p.m., first day | 5 p.m., second day | ever |
|---|---|---|---|---|
| 12 | the Capitol | 17%, **24%** | 70%, **92%** | 81%, **98%** |
| 12 | four places | 42%, **51%** | 85%, **93%** | 92%, **98%** |
| 24 | the Capitol | 24%, **28%** | 81%, **97%** | 84%, **over 99%** |
| 24 | four places | 55%, **67%** | 93%, **97%** | 99%, **over 99%** |
| 48 | the Capitol | 34%, **36%** | 83%, **over 99%** | 84%, **over 99%** |
| 48 | four places | 68%, **80%** | 98%, **99%** | over 99%, **over 99%** |
<!-- end -->

[The page of Metro Cebu](../sim/metro/README.md) shows all twelve in 3D, one replay for each line, with the route that every drone has in mind.

## Four brains, four autopilots

A replay moves dots. So the same program also flew in Webots, the robot simulator, with ArduPilot's own flight code in every drone. There each drone is three programs: a body, an autopilot, and a brain with a memory of its own. The brains know about each other only what comes in by radio. The body carries 240 g and 40 W more. [The page of Talisay](SIMULATION.md#look-at-it) shows that flight in 3D: what each eye said, who heard whom, and what every one of the four knew.

<!-- table: webots -->
| Where | Came home | Messages that arrived | Squares flown | of them twice | Times each drone thought its route over | and another one came out | Squares each knew in the end | Minutes | Battery used, planned 75% | Farthest from a square | Nearest building |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Talisay, radio half gone at 5 km | 4 of 4 | 4,421 of 5,550 | 324 | 0 | 40 to 42 | 14 to 22 | 324 324 324 324 | 18.5 to 18.9 | 72.6 to 73.1% | 9.1 m | 67 m |
| Liloan, radio half gone at 1.5 km | 4 of 4 | 668 of 5,994 | 347 | 0 | 41 to 48 | 19 to 24 | 212 305 305 274 | 19.6 to 20.7 | 72.9 to 74.8% | 11.8 m | 34 m |
<!-- end -->

- **No square was flown twice,** not even when nine of ten messages were lost. The drones had told each other their first routes on the ground, and that was enough to keep them apart.
- **21 to 43 bytes a second** is all that a drone sends. Two kinds of message: where I am going, and what I have seen. Each fits in one packet of 222 bytes, which is what a cheap LoRa radio carries.
- **The battery is as planned.** They land with 25 to 27% left. The replay allows for 25%.
- The quick simulator is on the careful side: for the same first flight over Talisay it expects 218 to 302 squares. In Webots the four drones flew 324.

## How it works

`core/brain.c` holds all of it, on top of the planner in `core/lupad.c`.

1. **A map of its own.** Every drone keeps a list of looks for each drone, its own and those it heard of. When two of them meet, each hands over what the other lacks, also about third drones. So a gap in the radio costs time and no news. The idea of planning together over a bad radio, in pairs, is from [RACER](https://arxiv.org/abs/2209.08533) (IEEE T-RO 2023).
2. **Looks can be wrong.** Every look moves a chance. Half of the mistakes come back on a second look at the same place, because a brown road stays brown. A square in doubt gets a second look when that settles more than flying on. This comes from [the search with three real drones by Tabib and others](https://arxiv.org/abs/2410.08507) (2025). Without a person this is used, with one it is not, because the film settles it.
3. **Everybody says where it goes.** Squares on somebody else's route are left alone until 20 minutes after that route should have ended. That is a simple form of the bundles and bids of Choi, Brunet and How (IEEE T-RO 2009).
4. **The route is worked out again in the air,** about 40 times a flight, from where the drone is, with the wind it feels and the charge it really has. In a third to half of the cases another one comes out. That is why it may use 75% of the battery. A file made before the flight has to stop at 60%.
5. **The safety rules are Lupad's.** Heights, towers, wires, the airport circle and the straight way home are checked for every new route. If no new route is sound, the old one stands.

**Tried and dropped,** because it did not help on the practice towns: landing where the car will be, so that the crew drives while the drone flies (in one of seven cases the car did not get there); parts of the town that follow the crews.

## How far to trust it

- **It is the same storm and the same satellite map** as in all the other replays. [What that means](TYPHOONS.md#how-far-to-trust-this).
- **A person at the screen misses nothing here,** with Lupad and with the brains alike.
- **Nobody may fly this way.** In sight of the pilot, or with a permit from CAAP. The long leash and the swarm both need one.
- **A Matrice 30T cannot run this as it is.** It would need DJI's payload kit and its approval, or another drone. ArduPilot drones take such a computer today.
- The radio follows a formula: half of the messages at 5 km in the open, less behind hills. Measured flights with LoRa reach [2.2 to 6 km](https://www.mdpi.com/2624-831x/5/3/23), depending on the place. The table above says that 1.5 km would do.
- 40 W and 240 g stand for a computer like DJI's Manifold 3 (33 W at most, 120 g, not made for the Matrice 30), a radio and a mount.
- The photos show floods in Houston and Jiujiang. None shows Cebu.

## Run it yourself

```
gcc -O3 -march=native -fno-math-errno -ffp-contract=off -DLUPAD='"brain.c"' -o build/brain core/century.c -lm
python3 sim/brain/race.py 20 practice brain=0 -- brain=1 person=2 hit=.8 false=.08 free=1 range=9000 fresh=.6
python3 sim/brain/exam.py run      # an hour or two on four cores. What is done stays done
python3 sim/brain/extra.py run     # measured eyes and Metro Cebu, about as long again
python3 test/brain_test.py         # one minute
python3 sim/brain/stories.py site cebu liloan danao && cp sim/brain/page/index.html site/ && python3 -m http.server -d site     # watch it: two maps side by side, today's Lupad and the brains
python3 sim/webots/brain.py /tmp/four town=talisay && python3 sim/webots/brain_judge.py /tmp/four      # needs Webots and ArduPilot, docs/SIMULATION.md
```

The network: `sim/brain/spotter`. `shrink.py` makes the photos small, `train.py` learns, `look.py` tests, `counts.json` has the counts. The photos and the weights are not in here, so the three photos on the page to watch stay empty.

## The rules of the exam, written down before the first run

Written on 27 December 2026, before any of these runners had seen an exam town. The commit of this file is older than the results.

**The question.** Today a phone on the ground plans every flight, and the drone flies that file. Would drones with a computer, a camera that knows water, and a radio of their own find the flooded streets sooner?

**The runners.**

1. **Lupad 0.5.1**, as it is.
2. **Lupad on a long leash.** The same files, but a drone may fly on where its remote has no signal, as far as the battery goes. Shows what the reach alone is worth.
3. **The phone changes the route in the air.** People mark the water on the screen, the phone plans again, the drone stands still for 10 seconds for every new route. No new hardware.
4. **A brain on every drone, short leash.** 2 km at most and never behind a hill, as today.
5. **A brain on every drone, long leash.** As far as the battery goes.
6. **The same, and nobody looks at anything.** What the drone says is what the command post gets.

**What a brain costs.** 15% of the flying time, for 40 watts and 240 grams more.

**How well it sees.** Runners 4 and 5 find the water in 80 of 100 flooded squares and see water in 8 of 100 dry ones. Half of their mistakes come back on a second look at the same place. Published networks do better, 94 and 2, on the same flood that they learned from. Cebu's next flood is one they have never seen. Runner 6 gets both pairs of numbers.

**Who checks.** With runners 3, 4 and 5 a person looks at the picture of every hit while the drone flies, as soon as there is a signal, and at the whole film after the landing. With runner 1 and 2 a person marks the water, as in every test before.

**The radio.** Half of the messages get through at 5 km in the open. A hill in the way costs what physics says.

**The towns.** Everything was tuned on Talisay, Minglanilla, Naga and Compostela. The exam is Consolacion, Liloan, Mandaue, Cebu City (12 drones), Lapu-Lapu, Cordova, Danao, San Fernando and Carcar. Typhoon Tino as the satellites saw it, 100 replays for each town with the seeds 5001 to 5100. Every runner gets the same streets, cars, batteries, weather and kind of bad luck. Then all of Metro Cebu, 24 drones, eight replays with the seeds 101 to 108.

**What counts.** The time until the command post knows 50, 85 and 99 of 100 flooded streets. One number for each runner: the geometric mean of these three over the nine towns. What is never known counts as twelve hours.

**When a runner wins.** Its number is at least 10% lower, and it is not more than 10% slower to 85 of 100 in more than two of the nine towns.

**A broken safety rule** ends the exam for that runner until the fault is found. Then everything runs again.

The exam runs once. No tuning afterwards.
