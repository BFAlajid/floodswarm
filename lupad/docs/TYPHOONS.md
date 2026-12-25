# How soon does the office know which streets are under water?

This page answers that with one real flood map, typhoon Tino over Metro Cebu on 4 November 2025, and with 41 older storms whose floods are calculated. Everything here is a computer replay. **No drone has flown.**

## What is measured

The clock starts when the first drone takes off. It stops for a 50 m piece of street when the command post knows that the piece has 15 cm of water or more. It stands still at night. It keeps running while wind or rain holds the drones on the ground by day. Driveways and alleys are left out.

- p50: half of the flooded pieces are known. p85: 85 of every 100. p99: all but one in 100. "never": not by the end of the next day.
- **Targets, fixed before the first run,** for a town the size of Talisay with four drones: p50 within 1 hour, p85 within 2 hours, p99 within 4 hours. **Bold** in the tables means inside the target.

What the replay holds against the drones:

- Crews drive on the real streets. They never drive through water. They learn that a road is flooded by standing in front of it, or when somebody has marked it.
- Every drone has three batteries (a Matrice 30T three pairs) and one charger that fills one after the other. A crew that has to wait drives to its next spot in the meantime.
- Wind, rain and daylight change hour by hour, as they were that day. The wind at flying height is 1.4 times the wind on the ground. A drone stays down when it could not make headway up there, or when the ground wind passes two thirds of what its maker allows: from 11.3 m/s at flying height for a Matrice 30T and 8 m/s for a Mini 4 Pro. A Matrice flies in light rain, up to 2.6 mm an hour. A Mini stays down.
- No take-off after dark. Power lines are obstacles.
- Crews reach the command post 70% of the time, with gaps of half an hour on average. 2% of the flights lose the drone. The person beside the pilot catches 90% of the water on the live picture, the film gives the rest.
- Reach is 2 km from the pilot, which needs a permit from CAAP.

## Typhoon Tino, the one storm with a real map

The satellite map of EOS-RS shows which streets flooded. The planner did not get to see it. First safe take-off: 14:00, five hours after the worst of the water, and 15:00 in Compostela. The last one: 17:00.

<!-- table: tino -->
| Town | Drones | p50 | p85 | p99 | known by the first evening | every street of the town seen |
|---|---|---|---|---|---|---|
| Talisay | four Matrice 30T | **0:28** | **1:23** | **3:02** | 99% | 5:41 |
| Minglanilla | four Matrice 30T | **0:37** | **1:21** | 4:50 | 97% | 6:10 |
| Naga | four Matrice 30T | **0:23** | **1:00** | **2:41** | 99% | 3:02 |
| Compostela | four Matrice 30T | **0:28** | **1:15** | **2:26** | 95% | 3:15 |
| Talisay | two and two | **0:54** | 3:01 | 6:18 | 84% | 7:58 |
| Minglanilla | two and two | 1:03 | 2:58 | 7:12 | 85% | 9:37 |
| Naga | two and two | **0:54** | 2:38 | 6:14 | 88% | 6:32 |
| Compostela | two and two | **0:28** | **1:46** | 5:42 | 86% | 6:41 |
<!-- end -->

- **Four Matrice 30T meet 11 of the 12 targets.** Only the last street in 100 of Minglanilla comes 50 minutes too late. By then it is the next morning: night falls three hours after the first take-off, and rain grounds the drones from 6 to 7 a.m.
- **Talisay passes its last target by a hair.** At nightfall 98.6 of every 100 streets are known. In some of the tables below, with fewer runs or other luck, the rest comes the next morning, at 4:05.
- **A Mini 4 Pro cannot help on the first afternoon.** The wind up there was 10.5 m/s. In a mixed fleet the Minis wait until the next morning, and two Matrices do the work of four.

### Version 0.2 looked better than it was

Version 0.2 reported 0:31, 1:42 and 3:36 for Talisay with two Matrice 30T and two Mini 4 Pro. The planner was not better. The replay was too kind. Cars drove in straight lines and through flood water, all batteries charged at once, the wind was the wind on the ground, nobody waited for daylight or for the wind to drop, and wires did not exist. The same fleet in the honest replay needs 0:54, 3:01 and 6:18, with the better planner.

## The exam: four towns that the planner had never seen

Every choice in the planner was made on Talisay, Minglanilla, Naga and Compostela. The rules of the exam were written down first, in [`sim/century/EXAM.md`](../sim/century/EXAM.md). Then it was run, once.

<!-- table: exam -->
| Town | Drones | p50 | p85 | p99 | known by the first evening | every street of the town seen |
|---|---|---|---|---|---|---|
| Consolacion | 4 Matrice 30T | **0:45** | **1:44** | **3:37** | 88% | 5:31 |
| Consolacion | 4 half and half | **0:55** | 2:30 | 7:46 | 78% | never |
| Liloan | 4 Matrice 30T | **0:29** | **1:31** | **3:25** | 91% | 6:32 |
| Liloan | 4 half and half | **0:29** | 2:38 | 6:32 | 79% | never |
| Mandaue | 4 Matrice 30T | 1:06 | 2:37 | 5:49 | 89% | 6:44 |
| Mandaue | 4 half and half | 1:49 | 5:33 | 9:32 | 68% | 10:38 |
| Cebu City | 12 Matrice 30T | **0:38** | **1:26** | 4:19 | 98% | 6:08 |
| Cebu City | 12 half and half | 1:32 | 5:04 | 6:20 | 71% | 8:32 |
<!-- end -->

- **Consolacion and Liloan pass** all three targets with four Matrice 30T. **Cebu City**, with twelve, passes two and misses p99 by 19 minutes.
- **Mandaue fails all three.** Its streets are spread over half as many squares again as Talisay's (1,788 of 120 m against 1,189), the water lay in small patches all over town, and the hazard map says almost nothing about where: 0.56, when 0.5 is a coin toss and 1 is perfect.
- Fleets with Minis miss nearly every target, for the reason above.

### After the exam

The question why Mandaue was slow led to one more change. Crews used to wait beside the car for a full battery and drive afterwards. Now they drive first and wait at the new spot. Later the planner also learned to keep clear of power lines. These are the same four towns with the finished version. It is no exam any more, because the changes came after it.

<!-- table: exam_final -->
| Town | Drones | the exam | the finished 0.3 |
|---|---|---|---|
| Consolacion | 4 Matrice 30T | **0:45** **1:44** **3:37**, 88% | **0:44** **1:50** **3:41**, 87% |
| Consolacion | 4 half and half | **0:55** 2:30 7:46, 78% | **0:59** 2:55 7:01, 74% |
| Liloan | 4 Matrice 30T | **0:29** **1:31** **3:25**, 91% | **0:29** **1:35** **3:12**, 90% |
| Liloan | 4 half and half | **0:29** 2:38 6:32, 79% | **0:27** 2:34 6:13, 75% |
| Mandaue | 4 Matrice 30T | 1:06 2:37 5:49, 89% | 1:04 2:26 5:44, 91% |
| Mandaue | 4 half and half | 1:49 5:33 9:32, 68% | 2:47 5:42 9:24, 54% |
| Cebu City | 12 Matrice 30T | **0:38** **1:26** 4:19, 98% | **0:40** **1:27** 4:10, 98% |
| Cebu City | 12 half and half | 1:32 5:04 6:20, 71% | 1:23 4:21 6:09, 77% |
<!-- end -->

Consolacion and Liloan still pass. Cebu City now misses its last target by 10 minutes, not 19. Mandaue hardly moves, because batteries are not what it lacks.

How many drones does Mandaue need?

<!-- table: after -->
| Mandaue | p50 | p85 | p99 | known by the first evening |
|---|---|---|---|---|
| 4 Matrice 30T | 1:04 | 2:26 | 5:44 | 91% |
| 5 Matrice 30T | **0:49** | 2:04 | 4:32 | 96% |
| 6 Matrice 30T | **0:41** | **1:36** | **3:01** | 99% |
| 8 Matrice 30T | **0:28** | **1:07** | **2:14** | 99% |
<!-- end -->

Six. With five it misses two targets, by 4 and 32 minutes.

Could an office have known that four are not enough? The Plan tab of the app makes a forecast before the first take-off. It knows the town, the drones and the wind, not the flood:

*This table is being computed again with the finished planner. It follows with the next commit.*

## What the changes to the planner bought

Four Matrice 30T, Tino, all in the same replay. Each line keeps the changes above it. p50, p85 and p99.

*This table is being computed again with the finished planner. It follows with the next commit.*

## How many drones

Tino, reach 2 km. p50, p85, p99, and the share known by the first evening.

<!-- table: fleet -->
| Drones | Talisay, Matrice 30T | Talisay, half Mini 4 Pro | Minglanilla, Matrice 30T | Minglanilla, half Mini 4 Pro |
|---|---|---|---|---|
| 2 | **0:54** 3:00 9:01, 84% | 1:25 5:39 never, 60% | 1:09 3:02 never, 83% | 1:53 5:44 never, 64% |
| 3 | **0:38** 2:05 5:30, 92% |  | **0:59** 2:24 6:21, 92% |  |
| 4 | **0:27** **1:22** 4:05, 99% | **0:53** 2:54 6:17, 86% | **0:38** **1:17** 4:45, 97% | 1:02 2:53 6:51, 86% |
| 5 | **0:32** **1:12** **2:26**, 99% |  | **0:28** **0:59** 4:10, 98% |  |
| 6 | **0:20** **0:54** **1:56**, 99% | **0:42** **1:43** 5:17, 95% | **0:29** **1:03** **3:02**, 99% | **0:58** 2:28 5:28, 92% |
| 8 | **0:18** **0:43** **1:37**, 100% | **0:32** **1:28** 4:21, 98% | **0:20** **0:40** **2:32**, 99% | **0:37** **1:35** 5:06, 97% |
<!-- end -->

- **Six Matrice 30T meet all three targets** in Talisay and Minglanilla, and in Mandaue too. Five do in Talisay, and miss the last one in Minglanilla by 10 minutes.
- Two drones know 83 of every 100 flooded streets by the first evening. The last ones take them until the next day is over, or longer.
- **With two drones, fixed halves were a mistake,** and it was found late. One half of a town can be the dry one, and its drone kept to it. Now two drones choose freely while they are in touch. Over 91 calculated floods in three towns a flooded street is known 29 minutes sooner on average. On Tino's flood it makes no difference. With three or more drones fixed parts are the better rule.
- In a mixed fleet only the Matrices count on that afternoon. **Four and four are no faster than four Matrices alone,** 1:28 against 1:22 for p85 in Talisay, 1:35 against 1:17 in Minglanilla. The town is cut into eight parts, and the four parts of the Minis are handed on, which makes longer ways. Cutting the town only among the drones that can fly was tried: a flooded street is known 6 minutes sooner on Tino's flood and 2 minutes later on the calculated ones. That is no clear win, so it stayed.

### If the wind was a quarter lower

Mactan airport measured 4 to 7 m/s on the ground that afternoon. The weather record that the replay uses (ERA5, a model with cells of 25 km) has 7.5. With a quarter less wind the Minis can fly:

<!-- table: calmer -->
| Town | four Matrice 30T | two and two |
|---|---|---|
| Talisay | **0:20** **1:23** **2:55**, 99% | **0:29** **1:27** 5:18, 97% |
| Minglanilla | **0:33** **1:09** 4:04, 98% | **0:31** **1:52** 5:57, 95% |
| Naga | **0:28** **0:58** **2:32**, 99% | **0:30** **1:27** 4:32, 97% |
| Compostela | **0:21** **0:53** **2:05**, 97% | **0:18** **1:12** 4:28, 93% |
<!-- end -->

With the airport's wind four Matrice 30T meet every target but one, and miss that one by 4 minutes. The Minis help too: two and two know 93 to 97 of every 100 streets by the first evening, instead of 84 to 88. Their last streets still wait for the next morning.

### What to buy first

A pair of batteries lasts one flight, and the station needs about 40 minutes to fill the next pair. After the third flight the crews wait. What would help most?

<!-- table: better -->
| Four Matrice 30T with | Talisay | Minglanilla | Mandaue |
|---|---|---|---|
| three battery pairs, one station (as sold) | **0:27** **1:22** 4:05, 99% | **0:38** **1:17** 4:45, 97% | 1:02 2:20 6:05, 91% |
| four pairs | **0:27** **1:22** **3:02**, 98% | **0:38** **1:17** 4:47, 98% | 1:02 2:16 5:26, 93% |
| six pairs | **0:27** **1:22** **3:02**, 99% | **0:38** **1:17** 4:54, 98% | 1:02 2:15 5:27, 93% |
| three pairs, two stations | **0:27** **1:22** **3:02**, 99% | **0:38** **1:17** 4:54, 98% | 1:02 2:16 5:39, 93% |
| four pairs, two stations | **0:27** **1:22** **3:02**, 99% | **0:38** **1:17** 4:54, 98% | 1:02 2:15 5:27, 93% |
| a fifth drone with three pairs and a station | **0:32** **1:12** **2:26**, 99% | **0:28** **0:59** 4:10, 98% | **0:51** 2:04 4:31, 96% |
<!-- end -->

- A fourth pair of batteries is enough. It brings the last streets of Talisay in before dark and those of Mandaue 39 minutes sooner. A second station does nearly the same. More than that changes nothing.
- Minglanilla gains nothing from batteries. Its last streets wait for the night and the morning rain to pass.
- A fifth drone helps more, and everywhere.

## How far from the pilot

Tino, Matrice 30T. "Ever" is the share that is found at all. A crew that must stay within 500 m of its drone cannot see streets that the water cuts off from every road.

*This table is being computed again with the finished planner. It follows with the next commit.*

## Why not send cars?

They cannot get there. This counts every flooded street that a car can come close enough to see when it starts at the town hall and never drives through water, with any number of cars and all the time in the world:

<!-- table: cars -->
| Town | flooded streets that cars from the town hall can ever see |
|---|---|
| Talisay | 23% |
| Minglanilla | 23% |
| Liloan | 45% |
| Cebu City | 62% |
<!-- end -->

## On a calm day

The same flood, but with wind of 6 m/s all day and no nightfall. This is the fairest look at the planner itself, and the time to expect when a crew starts at dawn on a calm day.

<!-- table: fullday -->
| Town | four Matrice 30T | two and two | four Mini 4 Pro |
|---|---|---|---|
| Talisay | **0:23** **1:07** **2:47** | **0:31** **1:26** **3:34** | **0:31** 2:25 6:48 |
| Minglanilla | **0:31** **1:06** **3:18** | **0:28** **1:12** 4:47 | **0:55** 2:15 9:26 |
| Naga | **0:24** **0:56** **1:51** | **0:28** **0:53** **2:21** | **0:29** **1:06** 5:10 |
| Compostela | **0:22** **0:51** **2:20** | **0:19** **1:09** **3:26** | **0:21** **1:29** 4:11 |
<!-- end -->

## When things go worse than planned

Tino, 60 runs each, so a few minutes up or down are noise. The last number is the share known by the first evening.

*This table is being computed again with the finished planner. It follows with the next commit.*

## First news from the barangays

Five of the six Talisay barangays in the NDRRMC report have a flooded street on the satellite map.

*This table is being computed again with the finished planner. It follows with the next commit.*

## How steady are these numbers?

Another 100 runs with other random numbers:

*This table is being computed again with the finished planner. It follows with the next commit.*

## 42 storms, 1951 to 2025

Every storm since 1951 that hit Metro Cebu hard: 25 typhoons that passed within 150 km, and 17 weaker or more distant storms that still brought 100 mm of rain in a day. Only Tino has a real flood map. For the others the water is calculated, with that storm's rain, wind and daylight. Three kinds: *as calculated*, *harder* (patches of water added where the hazard map says dry, until 38% of the water lies there, as the satellite saw in Talisay), and *any time* (every street that was wet at some point). Only storms that left at least 30 flooded pieces in the town.

*This table is being computed again with the finished planner. It follows with the next commit.*

### Storm by storm, Talisay, as calculated

*This table is being computed again with the finished planner. It follows with the next commit.*

## How the floods were made

Only Tino has a satellite map of which streets flooded here. The two that the same lab published for Odette cover [Leyte](https://sentinel-asia.org/EO/2021/article20211214PH/EOS/EOS-RS_20211216_FPM_A2_Philippines_Typhoon_Odette_v0.35_TXT.txt), and [northern Palawan, Mindoro and southern Luzon](https://sentinel-asia.org/EO/2021/article20211214PH/EOS/EOS-RS_20211217_FPM_S1_Philippines_Typhoon_Odette_v0.3_TXT.txt), not Cebu. For the other 41 storms:

1. Track and wind from NOAA's IBTrACS record. Hourly rain and wind from ERA5, by way of Open-Meteo. Where the Mactan weather station has a reading for the day, the rain is scaled to it (NOAA's GHCN-Daily, and PAGASA's own table of extremes, which gives 276.1 mm for Ruping).
2. The rain falls on a 30 m height map (Copernicus GLO-30) and runs downhill with the local inertial equations of Bates and others (2010). River beds come from OpenStreetMap. Walls that exist only in the height map are cut open.
3. A street piece counts when 15 cm or more is still on it at the first take-off.
4. First take-off: the first daylight hour after the worst of the water with wind up to 8 m/s on the ground and almost no rain, at least an hour and a half before sunset.

## How far to trust this

- **One storm, one flood map.** The exam towns are new to the planner, but the storm and the satellite are the same. A second real flood map would be worth more than all 41 calculated storms.
- **The calculated floods are plausible in size, not in place.** Held against the satellite map of Tino, the calculated flood picks the right streets hardly better than a coin toss: 0.54 in Talisay, 0.50 in Minglanilla, 0.46 in Naga, where 0.5 is chance and 1 is perfect. Project NOAH's 100-year map gets 0.61, 0.53 and 0.56.
- **Part of the tuning used the same map of Tino,** in the four practice towns: how much to trust each level of the hazard map, and how far water reaches from street to street. That is what the exam towns are for.
- The wind comes from ERA5, a weather model with cells of 25 km. Mactan airport measured 4 to 7 m/s that afternoon where ERA5 has 7.5. With the airport's wind the Minis could have flown.
- Water keeps draining while the drones fly. The replay freezes it at the first take-off.
- Nobody has measured how much water a person spots on a live picture. The replay assumes 90%, and finds the rest on the film.
- Charging in the field needs power. DJI's battery station for the Matrice 30 gives the batteries [525 W](https://store.dji.com/product/matrice-30-intelligent-battery-station), so every car needs a generator or a big inverter.

## Do it again

The floods and towns are in the repository, so the replays run in minutes. `sim/century/README.md` has the steps.

```
sh tools/build_core.sh
cd sim/century && python3 replay.py talisay tino 100 mix=0
```
