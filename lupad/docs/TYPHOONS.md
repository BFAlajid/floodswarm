# How soon does the office know which streets are under water?

This page answers that with one real flood map, typhoon Tino over Metro Cebu on 4 November 2025, and with 41 older storms whose floods are calculated. Everything here is a computer replay. **No drone has flown.**

## What is measured

The clock starts when the first drone takes off. By then every crew stands at the take-off spot that Lupad picked for it. [Starting from the town hall](#when-things-go-worse-than-planned) costs more. The clock stops for a 50 m piece of street when the command post knows that it is flooded: on the satellite map for Tino, 15 cm deep or more for the calculated floods. It stands still at night. It keeps running while wind or rain holds the drones on the ground by day. Driveways and alleys are left out, and so are streets [where no drone may fly](#streets-that-no-drone-may-look-at).

- p50: half of the flooded pieces are known. p85: 85 of every 100. p99: all but one in 100. "never": not by the end of the next day.
- **Targets, fixed before the first run,** for a town the size of Talisay with four drones: p50 within 1 hour, p85 within 2 hours, p99 within 4 hours. **Bold** in the tables means inside the target.

What the replay holds against the drones:

- Every drone has its own car and a crew of two. They drive on the real streets. They never drive through water, and they learn that a road is flooded by standing in front of it, or when somebody has marked it.
- Every drone has three batteries (a Matrice 30T three pairs) and one charger that fills one after the other. A crew that has to wait drives to its next spot in the meantime.
- Wind, rain and daylight change hour by hour, as they were that day. The wind at flying height is 1.4 times the wind on the ground. A drone stays down when it could not make headway up there, or when the hourly mean on the ground passes two thirds of what its maker allows. The last third is kept for [gusts](#if-nobody-dares-to-fly-that-afternoon). That means: from 11.3 m/s at flying height for a Matrice 30T and 8 m/s for a Mini 4 Pro. A Matrice flies in light rain, up to 2.6 mm an hour. A Mini stays down.
- No take-off after dark. Power lines are obstacles.
- **Hills cut the signal.** A drone that hears nothing from its remote for three seconds comes home. The replay looks along the line between the two on a 30 m height map and counts what every ridge in the way costs a 2.4 GHz link, for a remote that reaches 8 km in the open, [DJI's lower number for the Matrice 30](https://enterprise.dji.com/matrice-30/specs). The planner itself knows only a coarser map. A crew that loses the signal does not send the drone there from the same spot again.
- Crews reach the command post 70% of the time, with gaps of half an hour on average. 2% of the flights lose the drone. The person beside the pilot catches 90% of the water on the live picture, the film gives the rest.
- Reach is 2 km from the pilot, which needs a permit from CAAP. The towns of the exam need a second one, [to fly near the airport](#they-need-leave-to-fly-near-the-airport). The replay takes both as given.

## Typhoon Tino, the one storm with a real map

The satellite map of EOS-RS shows which streets flooded. The planner did not get to see it. First safe take-off: 14:00, five hours after the worst of the water, and 15:00 in the north, in Compostela, Liloan and Consolacion. The last one: 17:00.

<!-- table: tino -->
| Town | Drones | p50 | p85 | p99 | known by the first evening | every street of the town seen |
|---|---|---|---|---|---|---|
| Talisay | four Matrice 30T | **0:34** | **1:33** | 4:17 | 98% | 6:33 |
| Minglanilla | four Matrice 30T | **0:24** | **1:17** | 5:40 | 97% | 7:44 |
| Naga | four Matrice 30T | **0:31** | **0:59** | **2:43** | 99% | never |
| Compostela | four Matrice 30T | **0:21** | **1:00** | **3:06** | 95% | 4:17 |
| Talisay | two and two | **0:54** | 3:02 | 6:16 | 82% | 9:00 |
| Minglanilla | two and two | 1:08 | 3:01 | 8:12 | 84% | 10:39 |
| Naga | two and two | **0:48** | 2:36 | 6:41 | 87% | 7:58 |
| Compostela | two and two | **0:30** | **1:49** | 6:28 | 87% | 7:49 |
<!-- end -->

- **Four Matrice 30T meet 10 of the 12 targets.** The last street in 100 comes too late in two towns, by 17 minutes in Talisay and by 1 hour 41 in Minglanilla. By then it is the next morning: night falls three hours after the first take-off, and rain grounds the drones from 6 to 7 a.m.
- At nightfall 95 to 99 of every 100 flooded streets are known.
- **A Mini 4 Pro cannot help on the first afternoon.** The wind up there was 10.5 m/s. In a mixed fleet the Minis wait until the next morning, and two Matrices do the work of four.

### If nobody dares to fly that afternoon

Were the gusts inside that last third? The two records disagree.

- ERA5's own estimate says no: 16 to 18 m/s near the ground from 2 to 5 p.m., where DJI allows a Matrice 30 [12 m/s](https://www.dji.com/support/product/matrice-30).
- The airport says yes. Its [hourly reports](https://www.wunderground.com/history/daily/ph/lapu-lapu/RPVM/date/2025-11-4) name gusts of up to 26 m/s until 7 in the morning and none from 8 on. Such a report [names a gust](https://skybrary.aero/index.php/METAR) once it is 5 m/s or more above the mean, so they stayed under 9 to 12 m/s there.

The airport is the better witness. For the next day ERA5 has gusts of up to 14 m/s too, and there the airport [measured 2 to 4 m/s](https://www.wunderground.com/history/daily/ph/lapu-lapu/RPVM/date/2025-11-5) and named no gust all day. But it lies on flat land by the sea, and nobody measured over the hills. It also noted moderate rain at 2 p.m. and again at 3:21, where ERA5 has 0.3 and 1 mm in the hour. In more than 2.6 mm the replay would have kept a Matrice down. And at 5 p.m. PAGASA still had [a wind signal up over Cebu](https://www.sunstar.com.ph/cebu/tino-gone-but-storm-threat-lingers).

So an office can have good reasons to wait for the next morning. This is the same flood with the first take-off at 7 a.m. The clock starts there, and the evening is the one of that day:

<!-- table: dawn -->
| Town | four Matrice 30T | two and two | four Mini 4 Pro |
|---|---|---|---|
| Talisay | **0:29** **1:09** **2:53**, 99% | **0:43** **1:54** **3:37**, 100% | 1:35 3:30 7:53, 99% |
| Minglanilla | **0:22** **0:56** **3:41**, 100% | **0:55** **1:40** 6:08, 99% | 1:34 2:29 8:25, 99% |
| Naga | **0:28** **0:54** **2:34**, 100% | **0:25** **1:20** **3:10**, 100% | 1:28 **1:59** 5:19, 100% |
| Compostela | **0:10** **0:33** **3:33**, 100% | **0:43** **1:12** 4:51, 100% | 2:25 3:20 8:13, 99% |
| Consolacion | **0:33** **1:39** **3:09**, 100% |  |  |
| Liloan | **0:20** **1:11** **3:04**, 100% |  |  |
| Mandaue | **0:44** **1:49** **3:33**, 100% |  |  |
| Cebu City, twelve | **0:29** **1:01** **3:04**, 100% |  |  |
<!-- end -->

- **Four Matrice 30T a town, and twelve in Cebu City, then meet all 24 targets,** Mandaue included. The wind up there has dropped from 10.5 m/s to between 4 and 7, so a battery reaches farther, and no night falls in between.
- Half of the flooded streets are known by 7:45, 85 of every 100 by 8:50, and 99 of every 100 by 10:45.
- What the wait costs is the night. Starting at 14:00 the office knows 82 to 99 of every 100 streets before dark on the first day.
- The Minis can fly now. In the practice towns two and two meet 10 of the 12 targets. Four Minis meet one, because light rain holds them on the ground at first.

### Earlier versions looked better than they were

Version 0.2 reported 0:31, 1:42 and 3:36 for Talisay with two Matrice 30T and two Mini 4 Pro. The planner was not better. The replay was too kind. Cars drove in straight lines and through flood water, all batteries charged at once, the wind was the wind on the ground, nobody waited for daylight or for the wind to drop, and wires did not exist. The same fleet in the honest replay needs 0:54, 3:02 and 6:16, with the better planner.

Version 0.3 reported 19 targets met of 24, and the finished 0.4 meets 17. Again the planner is the better one, and the replay was too kind: the drones of 0.3 flew behind hills, where the remote loses them, and nobody had told the replay. [What that did](#hills-the-fault-in-03) is further down.

## The exam: four towns that the planner had never seen

Every choice in the planner was made on Talisay, Minglanilla, Naga and Compostela. The rules of the exam were written down first, in [`sim/century/EXAM.md`](../sim/century/EXAM.md). Then it was run, once.

**These are the numbers of that day, and they are too good.** The planner of the exam did not know that a hill cuts the signal, and neither did the replay. What came out stays as it came out. The numbers to use stand under [After the exam](#after-the-exam).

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

### They need leave to fly near the airport

The four practice towns lie outside the 10 km circle of Mactan airport. The exam towns do not. Without CAAP's written leave Lupad plans nothing in there:

<!-- table: circle -->
| Town | its streets inside the circle | of those that Tino flooded |
|---|---|---|
| Consolacion | 75% | 99% |
| Liloan | 54% | 27% |
| Mandaue | 99% | 98% |
| Cebu City | 47% | 63% |
<!-- end -->

An office in Mandaue, Consolacion or Cebu City needs that paper before the storm. Without it the numbers above are out of reach.

### Streets that no drone may look at

Lupad flies no drone over a square beside a power line, a tower or a tall building, nor over ground too steep to keep the height. Flooded streets there are left out of every other table on this page, because no number of drones brings news of them. Somebody has to look from the road. The street list of the app names them.

<!-- table: closed -->
| Town | flooded streets left out | known by the first evening | the same with those counted as unknown |
|---|---|---|---|
| Talisay | 0.3% | 98% | 97% |
| Minglanilla | 0.5% | 97% | 96% |
| Naga | 0.0% | 99% | 99% |
| Compostela | 0.0% | 95% | 95% |
| Consolacion | 0.0% | 82% | 82% |
| Liloan | 0.0% | 90% | 90% |
| Mandaue | 1.8% | 91% | 89% |
| Cebu City | 5.7% | 98% | 92% |
<!-- end -->

Counted in, they would change none of the 17 targets that are met. In Mandaue and Cebu City 99 of every 100 would be out of reach for any fleet.

### After the exam

Three things changed after it. Crews used to wait beside the car for a full battery and drive afterwards. Now they drive first and wait at the new spot. The planner learned to keep clear of power lines. And planner and replay learned what a hill does to the signal. These are the same four towns with the finished version. It is no exam any more, because the changes came after it, but no setting was tuned on these towns.

<!-- table: exam_final -->
| Town | Drones | the exam | the finished 0.4 |
|---|---|---|---|
| Consolacion | 4 Matrice 30T | **0:45** **1:44** **3:37**, 88% | **0:46** 2:01 **3:36**, 82% |
| Consolacion | 4 half and half | **0:55** 2:30 7:46, 78% | **0:50** 2:50 7:35, 76% |
| Liloan | 4 Matrice 30T | **0:29** **1:31** **3:25**, 91% | **0:25** **1:28** **3:16**, 90% |
| Liloan | 4 half and half | **0:29** 2:38 6:32, 79% | **0:28** 2:58 6:54, 72% |
| Mandaue | 4 Matrice 30T | 1:06 2:37 5:49, 89% | 1:02 2:31 5:31, 91% |
| Mandaue | 4 half and half | 1:49 5:33 9:32, 68% | 2:58 5:47 8:22, 50% |
| Cebu City | 12 Matrice 30T | **0:38** **1:26** 4:19, 98% | **0:38** **1:29** 4:15, 98% |
| Cebu City | 12 half and half | 1:32 5:04 6:20, 71% | 1:32 4:20 6:11, 76% |
<!-- end -->

**Four Matrice 30T a town, and twelve in Cebu City, meet 7 of these 12 targets.** Liloan passes all three. Consolacion misses p85 by one minute, and knows 82 of every 100 streets before dark instead of 88. That is what its hills cost. Cebu City misses p99 by 15 minutes. Mandaue, which is flat, misses all three as before.

How many drones does Mandaue need?

<!-- table: after -->
| Mandaue | p50 | p85 | p99 | known by the first evening |
|---|---|---|---|---|
| 4 Matrice 30T | 1:02 | 2:31 | 5:31 | 91% |
| 5 Matrice 30T | **0:50** | 2:01 | 4:46 | 96% |
| 6 Matrice 30T | **0:34** | **1:45** | 4:04 | 98% |
| 8 Matrice 30T | **0:29** | **1:06** | **2:14** | 99% |
<!-- end -->

Eight. With six it misses p99 by 4 minutes, with five p85 by one minute and p99 by 46.

Could an office have known that four are not enough? The Plan tab of the app makes a forecast before the first take-off. It knows the town, the drones and the wind, not the flood:

<!-- table: forecast -->
| Town | the app beforehand | the replay with the real flood |
|---|---|---|
| Talisay | **1:00** 2:27 6:08 | **0:34** **1:33** 4:17 |
| Minglanilla | **0:50** 2:41 over 8:00 | **0:24** **1:17** 5:40 |
| Naga | **0:34** 2:10 over 8:00 | **0:31** **0:59** **2:43** |
| Compostela | **0:48** 2:33 over 8:00 | **0:21** **1:00** **3:06** |
| Consolacion | 1:05 3:12 over 8:00 | **0:46** 2:01 **3:36** |
| Liloan | 1:27 4:23 over 8:00 | **0:25** **1:28** **3:16** |
| Mandaue | 1:06 2:40 5:48 | 1:02 2:31 5:31 |
| Cebu City | **0:54** 2:37 7:31 | **0:38** **1:29** 4:15 |
<!-- end -->

For Mandaue yes: the forecast is right to within 17 minutes. For the other seven it is too dark, by 3 to 62 minutes for half of the streets and by about one to three hours for 85 of every 100. It has to reckon with water wherever the hazard map shows any, up into the valleys, and Tino's lay mostly in the plain. It errs on the careful side, so it does not say which town needs more drones than another.

## What the changes to the planner bought

Four Matrice 30T, Tino, all in the same replay. Each line keeps the changes above it. p50, p85 and p99.

<!-- table: steps -->
| Planner | Talisay | Minglanilla | Naga | Compostela |
|---|---|---|---|---|
| 0.2's way: straight roads, the hazard map trusted | **0:32** 2:54 7:21 | **0:37** 2:01 9:37 | **0:30** **1:37** 8:04 | 1:11 2:26 never |
| + knows the roads and the water on them | **0:32** 2:08 6:50 | **0:37** **1:50** 10:17 | **0:30** **1:26** 7:39 | 1:16 2:30 11:05 |
| + trusts the hazard map less | **0:35** **1:57** 6:09 | **0:35** **1:33** 8:48 | **0:17** **1:42** 7:07 | **0:47** **1:48** 10:14 |
| + looks 250 m around known water, not 500 | **0:34** **1:56** 5:35 | **0:34** **1:24** 7:50 | **0:17** **1:01** 7:27 | **0:57** **1:46** never |
| + crews drive while a battery charges (0.3) | **0:34** **1:52** 5:08 | **0:34** **1:24** 6:05 | **0:17** **1:01** 5:15 | **0:57** **1:34** 7:21 |
| + knows where a hill cuts the signal (0.4) | **0:33** **1:26** 4:05 | **0:25** **1:14** 5:37 | **0:30** **0:57** **2:40** | **0:21** **1:01** **3:06** |
| 0.4 without learning from found water | **0:33** **1:37** 4:34 | **0:25** **1:14** 5:50 | **0:29** **1:04** **2:46** | **0:21** **0:55** **2:58** |
<!-- end -->

- **Knowing the hills brings the last streets in much sooner:** 28 minutes in Minglanilla, an hour in Talisay, 2 hours 35 in Naga, 4 hours 15 in Compostela. All lines above it send drones into the shadow of hills and lose flights there. [More on that below](#hills-the-fault-in-03).
- Planning round the water on the roads and trusting the hazard map less take 49 minutes to more than an hour off the last streets.
- Searching closer around known water helps in Talisay and Minglanilla and costs time in the other two towns. Driving while a battery charges brings 27 minutes to more than two hours.
- **Learning from found water makes no clear difference on Tino's flood:** up to 29 minutes sooner for the last streets of Talisay, 8 minutes later in Compostela. On the calculated floods of Talisay, Minglanilla and Compostela they come 11 to 36 minutes sooner with it. A second real map would settle it.

## Hills: the fault in 0.3

A drone needs to see its remote, or nearly. Version 0.3 took hills for something to fly over and nothing else. Its replay knew no better, so none of these tables could show the fault. It came out on 26 December 2026, when the routes were held against the raw 30 m height map: about one square in seven lay behind a hill for the crew that was to fly there.

Here both planners fly in the same replay, which now cuts the signal behind a hill. Four Matrice 30T a town, twelve in Cebu City. The first number is how many flights of one operation lose their remote for three seconds and come home.

<!-- table: hills -->
| Town | 0.3: flights that lost the signal | p50, p85, p99, first evening | 0.4: flights that lost the signal | p50, p85, p99, first evening |
|---|---|---|---|---|
| Talisay | 43 of 68 | **0:34** **1:56** 5:29, 95% | 0.0 of 41 | **0:34** **1:33** 4:17, 98% |
| Minglanilla | 49 of 74 | **0:34** **1:25** 5:58, 98% | 0.0 of 48 | **0:24** **1:17** 5:40, 97% |
| Naga | 51 of 67 | **0:23** **1:05** 5:19, 96% | 0.0 of 32 | **0:31** **0:59** **2:43**, 99% |
| Compostela | 52 of 69 | **0:54** **1:34** 7:42, 90% | 0.0 of 33 | **0:21** **1:00** **3:06**, 95% |
| Consolacion | 44 of 69 | **0:41** **1:59** 5:09, 85% | 0.0 of 44 | **0:46** 2:01 **3:36**, 82% |
| Liloan | 57 of 82 | **0:25** **1:50** **4:00**, 88% | 0.0 of 56 | **0:25** **1:28** **3:16**, 90% |
| Mandaue | 2 of 40 | 1:03 2:19 5:18, 92% | 0.0 of 39 | 1:02 2:31 5:31, 91% |
| Cebu City | 138 of 212 | **0:40** **1:31** 4:41, 98% | 0.3 of 134 | **0:38** **1:29** 4:15, 98% |
<!-- end -->

- **Two of every three flights of 0.3 come home early,** 63 to 76 of 100, in every town but flat Mandaue. The crew has planned a whole flight, sees the first streets of it, and starts again somewhere else. 0.4 loses next to none.
- The last streets come 18 minutes to 4 hours 36 sooner with 0.4. In Mandaue they come 13 minutes later.
- In this replay 0.3 meets 15 of the 24 targets, not 19. 0.4 meets 17.

How 0.4 keeps clear of it: for every take-off spot Lupad works out the lowest height that the pilot's remote can see over each 100 m square, with 5 m to spare, from the 40 m height map in the app. A square that lies lower than that is flown from another spot, or by a crew that stands better. If a crew loses the signal all the same, it ticks that after the landing, and no plan sends a drone there from that spot again.

What no height map knows are the trees and houses beside the pilot. [Below](#when-things-go-worse-than-planned) is what it costs when every tenth or every fourth flight comes home early.

## How many drones

Tino, reach 2 km. p50, p85, p99, and the share known by the first evening.

<!-- table: fleet -->
| Drones | Talisay, Matrice 30T | Talisay, half Mini 4 Pro | Minglanilla, Matrice 30T | Minglanilla, half Mini 4 Pro |
|---|---|---|---|---|
| 2 | **0:54** 4:02 never, 80% | 1:22 5:50 never, 60% | 1:13 3:02 never, 82% | 2:02 5:50 never, 61% |
| 3 | **0:40** 2:04 5:24, 93% |  | **0:55** 2:12 6:42, 94% |  |
| 4 | **0:33** **1:26** 4:05, 98% | **0:53** 3:01 6:14, 83% | **0:25** **1:14** 5:37, 97% | 1:05 3:00 8:08, 85% |
| 5 | **0:28** **1:13** **2:26**, 99% |  | **0:23** **0:56** 5:18, 98% |  |
| 6 | **0:21** **1:03** **2:12**, 99% | **0:39** **1:51** 5:11, 95% | **0:27** **1:00** 4:32, 98% | **0:38** **1:43** 6:08, 95% |
| 8 | **0:16** **0:36** **1:41**, 99% | **0:26** **1:25** 4:14, 98% | **0:19** **0:44** 4:05, 99% | **0:35** **1:49** 5:11, 96% |
<!-- end -->

- **Five Matrice 30T meet all three targets in Talisay.** In Minglanilla even eight miss the last one, by 5 minutes. They know 99 of every 100 streets on the first evening, and the rest waits for the next morning.
- Two drones know 80 to 82 of every 100 flooded streets by the first evening. The last ones take them until the next day is over, or longer.
- **With two drones, fixed halves were a mistake,** and it was found late. One half of a town can be the dry one, and its drone kept to it. Now two drones choose freely while they are in touch. Measured with 0.3 over 91 calculated floods in three towns, a flooded street was known 29 minutes sooner on average. On Tino's flood it made no difference. With three or more drones fixed parts are the better rule.
- In a mixed fleet only the Matrices count on that afternoon. **Four and four are no faster than four Matrices alone,** 1:25 against 1:26 for p85 in Talisay, 1:49 against 1:14 in Minglanilla. The town is cut into eight parts, and the four parts of the Minis are handed on, which makes longer ways. Cutting the town only among the drones that can fly was tried with 0.3: a flooded street was known 6 minutes sooner on Tino's flood and 2 minutes later on the calculated ones. That is no clear win, so it stayed.

### With one or two drones

Most offices own fewer. The same flood, 60 runs each:

<!-- table: small -->
| Town | Drones | first take-off that afternoon | first take-off at 7 the next morning |
|---|---|---|---|
| Talisay | one Mini 4 Pro | 7:29 never never, 0% | 3:32 never never, 78% |
| Talisay | two Mini 4 Pro | 6:08 10:33 never, 0% | 2:08 6:32 never, 94% |
| Talisay | one Matrice 30T | 1:23 6:19 never, 60% | 1:06 4:53 never, 93% |
| Talisay | two Matrice 30T | **0:54** 4:02 never, 80% | **0:40** 2:35 6:43, 99% |
| Compostela | one Mini 4 Pro | 6:03 never never, 0% | 3:01 8:58 never, 89% |
| Compostela | two Mini 4 Pro | 5:38 7:18 never, 0% | 2:42 4:19 never, 95% |
| Compostela | one Matrice 30T | **0:53** 2:45 never, 79% | **0:52** **1:40** never, 98% |
| Compostela | two Matrice 30T | **0:27** **1:42** 6:31, 87% | **0:13** **1:04** 6:30, 99% |
| Liloan | one Mini 4 Pro | 5:30 never never, 0% | 2:33 11:44 never, 79% |
| Liloan | two Mini 4 Pro | 5:24 9:20 never, 0% | 2:25 7:10 never, 92% |
| Liloan | one Matrice 30T | **0:39** 4:52 never, 58% | **0:32** 5:05 never, 94% |
| Liloan | two Matrice 30T | **0:30** 2:33 8:09, 75% | **0:22** 2:29 6:24, 99% |
<!-- end -->

- **One Matrice 30T** knows half of the flooded streets after 39 minutes to 1 hour 23, and 58 to 79 of every 100 before dark on the first day.
- **One Mini 4 Pro** stays on the ground that afternoon. From the next morning on it needs two and a half to three and a half hours for half of the streets, and knows 78 to 89 of every 100 by evening.
- Leave to fly 2 km from the pilot is in all of these numbers, and in Liloan leave to fly near the airport.

### If the wind was a quarter lower

Mactan airport measured 4 to 7 m/s on the ground that afternoon. The weather record that the replay uses (ERA5, a model with cells of 25 km) has 7.5. With a quarter less wind the Minis can fly:

<!-- table: calmer -->
| Town | four Matrice 30T | two and two |
|---|---|---|
| Talisay | **0:23** **1:27** **2:49**, 99% | **0:30** **1:33** 5:11, 96% |
| Minglanilla | **0:18** **0:55** 5:10, 98% | **0:30** **1:37** 7:06, 94% |
| Naga | **0:29** **0:54** **2:16**, 99% | **0:25** **1:12** 5:22, 95% |
| Compostela | **0:13** **0:46** **2:30**, 97% | **0:18** **1:09** 5:28, 93% |
<!-- end -->

With the airport's wind four Matrice 30T meet every target but one: the last streets of Minglanilla come 1 hour 10 too late. The Minis help too. Two and two meet the first two targets in all four towns and know 93 to 96 of every 100 streets by the first evening, instead of 82 to 87. Their last streets still wait for the next morning.

### What to buy first

A pair of batteries lasts one flight, and the station needs about 40 minutes to fill the next pair. After the third flight a crew can have to wait. What would help most?

<!-- table: better -->
| Four Matrice 30T with | Talisay | Minglanilla | Mandaue |
|---|---|---|---|
| three battery pairs, one station (as sold) | **0:33** **1:26** 4:05, 98% | **0:25** **1:14** 5:37, 97% | 1:02 2:33 5:46, 91% |
| four pairs | **0:33** **1:26** 4:06, 98% | **0:25** **1:14** 5:22, 98% | 1:02 2:26 5:46, 91% |
| six pairs | **0:33** **1:26** 4:05, 98% | **0:25** **1:14** 5:22, 98% | 1:02 2:25 5:43, 91% |
| three pairs, two stations | **0:33** **1:26** 4:05, 98% | **0:25** **1:14** 5:22, 98% | 1:02 2:25 5:36, 91% |
| four pairs, two stations | **0:33** **1:26** 4:05, 98% | **0:25** **1:14** 5:22, 98% | 1:02 2:25 5:43, 91% |
| a fifth drone with three pairs and a station | **0:28** **1:13** **2:26**, 99% | **0:23** **0:56** 5:18, 98% | **0:51** 2:01 4:38, 96% |
<!-- end -->

- **A drone, not batteries.** More pairs or a second station change nothing in Talisay, and 15 minutes at most elsewhere.
- **A fifth drone helps everywhere.** With it Talisay meets all three targets before dark.

## How far from the pilot

Tino, Matrice 30T. "Ever" is the share that is found at all. A crew that must stay within 500 m of its drone cannot see streets that the water cuts off from every road.

<!-- table: reach -->
| Matrice 30T | in sight, 500 m | 1 km | 2 km | 4 km |
|---|---|---|---|---|
| Talisay, 4 drones | 1:46 8:56 never, 87% ever | **0:27** 2:13 5:36 | **0:32** **1:25** **3:02** | **0:29** **1:20** 4:17 |
| Talisay, 8 drones | **0:17** 2:42 never, 92% ever | **0:15** **0:42** **2:14** | **0:16** **0:38** **1:44** | **0:17** **0:41** **1:40** |
| Minglanilla, 4 drones | 1:19 7:14 never, 90% ever | **0:32** **1:30** 8:49 | **0:23** **1:13** 5:35 | **0:23** **1:14** 5:12 |
| Minglanilla, 8 drones | **0:36** 2:46 never, 96% ever | **0:20** **1:00** 6:13 | **0:19** **0:43** 4:06 | **0:18** **0:41** **3:00** |
<!-- end -->

- **In sight of the pilot four drones never find 10 to 13 of every 100 flooded streets,** and eight still miss 4 to 8. The water cuts every road that leads close enough to them. And four drones need more than seven hours for 85 of every 100.
- With 1 km half of the streets are known about as fast as with 2 km. The last ones take four drones two and a half to more than three hours longer.
- 4 km adds little: about an hour for the last streets of Minglanilla with eight drones, and nothing in Talisay.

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
| Talisay | **0:23** **1:16** **3:03** | **0:28** **1:31** **3:21** | **0:31** 2:28 6:45 |
| Minglanilla | **0:23** **0:57** 4:35 | **0:29** **1:14** 6:10 | **0:45** 2:17 9:59 |
| Naga | **0:25** **0:52** **2:13** | **0:31** **1:15** **3:08** | **0:32** **1:38** 5:13 |
| Compostela | **0:22** **0:50** **3:34** | **0:15** **0:43** 4:06 | **0:23** **1:27** 6:08 |
<!-- end -->

## When things go worse than planned

Tino, 60 runs each, so a few minutes up or down are noise. The last number is the share known by the first evening.

<!-- table: worse -->
| Four Matrice 30T | Talisay | Minglanilla |
|---|---|---|
| As planned | **0:33** **1:26** 4:05, 98% | **0:25** **1:14** 5:37, 97% |
| All crews start at the town hall | 1:08 2:14 4:30, 96% | **0:45** **1:49** 6:02, 94% |
| Contact 40% of the time, not 70% | **0:44** 2:05 5:20, 95% | **0:29** **1:27** 5:57, 96% |
| Contact 10%, no signal to drive to | **0:57** 3:00 never, 84% | **0:42** **1:52** never, 93% |
| Roads twice as slow | **0:33** **1:29** 4:23, 97% | **0:25** **1:14** 6:37, 97% |
| One street piece in twenty closed by trees and poles too | **0:33** **1:31** 4:09, 98% | **0:25** **1:15** 6:26, 96% |
| One take-off spot in five is of no use | **0:38** **1:42** 4:26, 97% | **0:29** **1:16** 5:56, 97% |
| Setting up takes 12 minutes, not 7 | **0:33** **1:30** 4:14, 98% | **0:25** **1:15** 5:31, 97% |
| 5% of the flights lose the drone, not 2% | **0:35** **1:36** 5:06, 96% | **0:27** **1:24** 6:49, 96% |
| One flight in ten loses its remote and comes home early | **0:35** **1:28** 4:40, 98% | **0:26** **1:18** 5:40, 97% |
| One flight in four does | **0:37** **1:34** 4:56, 97% | **0:28** **1:22** 6:21, 97% |
| Two battery pairs a drone, not three | **0:33** **1:38** 4:28, 97% | **0:25** **1:28** 5:25, 97% |
| Live marks catch 70% of the water, not 90% | **0:35** **1:30** 4:21, 98% | **0:28** **1:19** 5:31, 97% |
| Nobody marks live, all from the film | **0:50** **1:45** 4:34, 97% | **0:33** **1:24** 5:49, 97% |
| Calling in takes 5 minutes, not 1.5 | **0:36** **1:30** 4:18, 98% | **0:28** **1:19** 5:39, 97% |
| The wind of the airport, a quarter less than the record | **0:23** **1:27** **2:49**, 99% | **0:18** **0:55** 5:10, 98% |
| Flies in all the rain that the maker allows, 4.2 mm an hour | **0:33** **1:26** **3:05**, 98% | **0:25** **1:14** 4:51, 97% |
<!-- end -->

- **The first half of the streets is safe against almost everything.** p50 stays within an hour, except when all crews start at the town hall of Talisay: 8 minutes over.
- **A start from the town hall costs 35 to 48 minutes** for 85 of every 100 streets. The two tables of Tino above do not count that.
- **Losing contact hurts most.** With contact 10% of the time and no signal to drive to, the last streets of either town are not known by the end of the next day.
- **Flights that lose the signal for another reason than a hill,** a tree or a house, cost little. When every fourth flight comes home early, 85 of every 100 streets take 8 minutes longer and the last ones 44 to 51.
- Everything else costs 19 minutes at most for 85 of every 100 streets: slow roads, blocked roads, spots of no use, slow crews, more lost drones, fewer batteries, tired eyes, slow calls. The last streets come up to 1 hour 12 later.
- **In Talisay the last target hangs on one hour of rain,** from 6 to 7 a.m. the next morning, 2.8 mm. The replay grounds a Matrice above 2.6 mm an hour. The maker allows [100 mm in 24 hours](https://manualslib.mx/manual/667380/Dji-Matrice-30-Serie.html?page=6), which is 4.2 mm an hour. Crews who fly in that rain meet the target in Talisay, at 3:05, and come 46 minutes sooner in Minglanilla. The airport [saw no rain](https://www.wunderground.com/history/daily/ph/lapu-lapu/RPVM/date/2025-11-5) in that hour.

### If the first spot stands in the water

Every table on this page takes for granted that a crew stands at its first take-off spot when the clock starts, and that the spot is dry. The [3D town](SIMULATION.md) showed that this is not always so. Of the 736 take-off spots in the eight towns 46 stand beside a street that the satellite saw under water. The hazard map warns of 19 of them, and of 118 dry ones too, so it is no help.

Here every such spot is of no use. Either the crew finds out when it stands there, tells the others and drives on, or somebody asked before it left. 60 runs each, four Matrice 30T a town, twelve in Cebu City:

<!-- table: wetspots -->
| Town | First take-off | Every spot counted as dry, as in all other tables | The crew finds out there | Somebody asked first |
|---|---|---|---|---|
| Talisay | that afternoon | **0:33** **1:26** 4:05, 98% | **0:35** **1:31** 4:23, 98% | **0:31** **1:27** 4:14, 98% |
| Minglanilla | that afternoon | **0:25** **1:14** 5:37, 97% | **0:26** **1:16** 5:40, 97% | **0:29** **1:19** 5:46, 97% |
| Naga | that afternoon | **0:30** **0:57** **2:40**, 99% | **0:30** **0:57** **2:40**, 99% | **0:30** **0:57** **2:37**, 99% |
| Compostela | that afternoon | **0:21** **1:01** **3:06**, 95% | **0:21** **1:01** **3:06**, 95% | **0:21** **1:01** **3:06**, 95% |
| Consolacion | that afternoon | **0:48** 2:01 **3:36**, 82% | 1:03 2:03 **3:49**, 76% | **0:49** 2:09 **3:29**, 78% |
| Liloan | that afternoon | **0:26** **1:25** **3:07**, 91% | **0:27** **1:25** **3:11**, 93% | **0:23** **1:26** **3:50**, 90% |
| Mandaue | that afternoon | 1:02 2:33 5:46, 91% | 1:42 3:01 5:45, 83% | 1:08 2:32 5:52, 91% |
| Cebu City | that afternoon | **0:39** **1:29** 4:15, 98% | **0:40** **1:31** 4:14, 98% | **0:40** **1:28** 4:25, 98% |
| Talisay | 7 the next morning | **0:28** **1:05** **2:50**, 99% | 1:12 **1:53** **3:13**, 99% | **0:22** **1:06** **2:53**, 99% |
| Minglanilla | 7 the next morning | **0:22** **0:54** **3:27**, 100% | **0:23** **0:56** **3:34**, 99% | **0:22** **0:58** **3:41**, 99% |
| Naga | 7 the next morning | **0:26** **0:54** **2:41**, 100% | **0:26** **0:54** **2:41**, 100% | **0:27** **0:54** **2:21**, 100% |
| Compostela | 7 the next morning | **0:10** **0:33** **3:33**, 100% | **0:10** **0:33** **3:33**, 100% | **0:10** **0:33** **3:33**, 100% |
| Consolacion | 7 the next morning | **0:33** **1:38** **3:14**, 100% | **0:33** **1:44** **3:24**, 100% | **0:33** **1:50** **3:24**, 100% |
| Liloan | 7 the next morning | **0:20** **1:10** **3:09**, 100% | **0:39** **1:23** **3:38**, 100% | **0:18** **1:09** **3:17**, 100% |
| Mandaue | 7 the next morning | **0:44** **1:49** **3:31**, 100% | **0:44** **1:49** **3:31**, 100% | **0:44** **1:44** **3:21**, 100% |
| Cebu City | 7 the next morning | **0:29** **1:01** **3:03**, 100% | **0:32** **1:08** **2:56**, 100% | **0:30** **1:01** **2:51**, 100% |
<!-- end -->

- **Mostly it costs minutes, in three places much more.** In Talisay on the next morning half of the flooded streets are known after 1:12 instead of 0:28, in Mandaue on the afternoon after 1:42 instead of 1:02, and in Consolacion after 1:03 instead of 0:48. There the first drive of a crew was for nothing. Of the 24 targets it costs one: 16 are met that afternoon instead of 17, and 23 the next morning instead of 24.
- **One question before the drive wins nearly all of it back.** What stays is noise of a few minutes, up or down.
- Since version 0.4.2 the app asks it. The other tables on this page still count every spot as dry.

## First news from the barangays

The NDRRMC report names six barangays of Talisay. All six have flooded streets on the satellite map, Cansojong only 100 m of them.

<!-- table: barangays -->
| Minutes to the first news from | Biasong | Pooc | Lagtang | Dumlog | San Isidro | Cansojong |
|---|---|---|---|---|---|---|
| four Matrice 30T | 8 | 4 | 77 | 8 | 22 | 34 |
| two and two | 10 | 5 | 159 | 13 | 49 | 50 |
<!-- end -->

## How steady are these numbers?

Another 100 runs with other random numbers:

<!-- table: again -->
| Four Matrice 30T | first 100 runs | another 100 runs |
|---|---|---|
| Talisay | **0:34** **1:33** 4:17 | **0:33** **1:32** 4:23 |
| Minglanilla | **0:24** **1:17** 5:40 | **0:26** **1:14** 5:46 |
| Naga | **0:31** **0:59** **2:43** | **0:31** **1:00** **2:40** |
| Compostela | **0:21** **1:00** **3:06** | **0:22** **1:01** **3:11** |
<!-- end -->

### How bad is one bad day?

All tables give the average of many operations. An office has one. These are the runs of the first tables, one by one. The first number is the middle one of 100, the second is what 90 of the 100 reach. Four Matrice 30T a town, twelve in Cebu City.

<!-- table: luck -->
| Town | p50 | p85 | p99 | known by the first evening | runs of 100 that met all three targets |
|---|---|---|---|---|---|
| Talisay | **0:33**, **0:47** | **1:27**, 2:13 | **3:01**, 4:47 | 99%, 94% | 58 |
| Minglanilla | **0:22**, **0:34** | **1:18**, **1:43** | 5:53, 7:49 | 98%, 95% | 1 |
| Naga | **0:26**, **0:34** | **0:55**, **1:19** | **2:12**, **2:59** | 100%, 99% | 95 |
| Compostela | **0:20**, **0:33** | **0:57**, **1:15** | **2:50**, **3:59** | 94%, 92% | 91 |
| Consolacion | **0:43**, **0:59** | 2:01, 2:24 | **3:19**, 4:27 | 82%, 74% | 34 |
| Liloan | **0:22**, **0:39** | **1:24**, **1:48** | **2:49**, **3:42** | 91%, 86% | 91 |
| Mandaue | 1:01, 1:16 | 2:24, 3:01 | 4:56, 6:12 | 92%, 84% | 1 |
| Cebu City | **0:38**, **0:46** | **1:27**, **1:43** | 4:09, 5:15 | 99%, 96% | 39 |
<!-- end -->

- **The first half holds on almost every day.** Outside Mandaue 93 to 100 of 100 runs know half of the flooded streets within the hour.
- **The last streets are a matter of luck.** One day in ten they come 47 minutes to two hours later than on a usual one.
- Naga, Compostela and Liloan meet all three targets in more than 90 of 100 runs. Talisay does in 58, Cebu City in 39, Consolacion in 34, Minglanilla and Mandaue in 1.

### If the flood map is wrong

The map is a radar picture with pixels of 30 m. The text file that [comes with it](https://geo.btaa.org/resources/39b6270c-53f6-4279-aa37-bfb64f6a3dc9) calls it preliminary and says that it "may be less reliable over urban and vegetated areas". The streets of a town are both. So here a third of the flooded patches of 300 m are taken away and as much water is put where the map shows none, in twenty different ways:

<!-- table: wrongmap -->
| Four Matrice 30T | the map as it is | a third of the patches somewhere else |
|---|---|---|
| Talisay | **0:34** **1:33** 4:17, 98% | **0:42** 2:06 5:48, 92% |
| Minglanilla | **0:24** **1:17** 5:40, 97% | **0:31** 2:01 7:48, 91% |
| Naga | **0:31** **0:59** **2:43**, 99% | **0:31** **1:16** 4:21, 98% |
| Compostela | **0:21** **1:00** **3:06**, 95% | **0:26** **1:48** 5:40, 87% |
<!-- end -->

- **Half of the streets still come in time,** within 42 minutes in all four towns.
- **The rest comes later.** 85 of every 100 takes 17 to 48 minutes longer, the last ones an hour and a half to two and a half hours. 6 of the 12 targets hold, not 10.
- So the results lean on that map. Water in scattered patches takes longer to find than water in one piece.

## 42 storms, 1951 to 2025

Every storm since 1951 that hit Metro Cebu hard: 25 typhoons that passed within 150 km, and 17 weaker or more distant storms that still brought 100 mm of rain in a day. Only Tino has a real flood map. For the others the water is calculated, with that storm's rain, wind and daylight. Three kinds: *as calculated*, *harder* (patches of water added where the hazard map says dry, until 38% of the water lies there, as the satellite saw in Talisay), and *any time* (every street that was wet at some point). Only storms that left at least 30 flooded pieces in the town.

<!-- table: kinds -->
| Town | Flood | Storms | four Matrice 30T | two and two |
|---|---|---|---|---|
| Talisay | calculated | 33 | **0:19** **1:05** **2:23**, 99% | **0:39** 2:02 4:06, 97% |
| Talisay | harder | 33 | **0:27** **1:22** **3:11**, 99% | **0:56** 2:19 6:10, 96% |
| Talisay | anytime | 33 | **0:21** **1:07** **2:53**, 99% | **0:39** **2:00** 4:41, 98% |
| Minglanilla | calculated | 9 | **0:18** **0:43** **1:54**, 99% | **0:19** **0:51** **3:30**, 99% |
| Minglanilla | harder | 9 | **0:21** **1:09** 5:01, 99% | **0:28** **1:59** 6:03, 95% |
| Minglanilla | anytime | 28 | **0:18** **0:42** **2:23**, 99% | **0:19** **0:59** 4:15, 98% |
| Naga | anytime | 19 | **0:24** **1:29** never, 96% | **0:37** 2:41 never, 92% |
| Compostela | calculated | 29 | **0:16** **1:07** 6:06, 98% | **0:18** **1:32** 11:28, 94% |
| Compostela | harder | 29 | **0:18** **1:28** 10:05, 96% | **0:24** 2:54 never, 92% |
| Compostela | anytime | 30 | **0:20** **1:27** 7:33, 98% | **0:30** 3:10 11:10, 92% |
<!-- end -->

- With four Matrice 30T half of the flooded streets are known after 16 to 27 minutes and 85 of every 100 within an hour and a half, in every town and on every kind of flood.
- **The last streets depend on the valleys.** Talisay meets that target on all three kinds, Minglanilla on two. In Compostela they take 6 to 10 hours.
- **In Naga 3 of every 100 flooded streets are never seen.** They lie in folds of the hills, where no remote at a spot that a car can reach sees the drone. With the hills taken out of the replay the last ones are known after 2:13.
- A mixed fleet needs 51 minutes to 3 hours 10 for 85 of every 100, and its last streets often wait for the next day.

### Storm by storm, Talisay, as calculated

<!-- table: storms -->
| Storm | Rain, mm in a day | Flooded pieces | four Matrice 30T | two and two |
|---|---|---|---|---|
| Wanda 1951 | 104 | 99 | **0:18** **1:18** **2:26**, 100% | 1:29 2:42 5:22, 100% |
| Amy 1951 | 108 | 107 | **0:25** **1:23** **2:24**, 100% | 1:44 3:08 8:21, 94% |
| Emma 1952 | 65 | almost dry | | |
| Wilma 1952 | 64 | almost dry | | |
| Tilda 1954 | 27 | almost dry | | |
| Unnamed 1954 | 137 | 60 | **0:12** **0:58** **2:09**, 100% | **0:47** **1:09** **2:15**, 100% |
| Violet 1955 | 106 | 50 | **0:12** **1:08** **1:46**, 100% | 1:45 2:35 **3:18**, 100% |
| Unnamed 1956 | 101 | 116 | **0:45** **1:33** **2:46**, 100% | 1:36 2:37 5:09, 99% |
| Karen 1960 | 108 | 85 | **0:20** **1:18** **1:54**, 100% | **0:54** 2:10 **3:35**, 99% |
| Unnamed 1961 | 105 | 61 | **0:18** **1:09** **2:03**, 100% | 1:30 2:19 **3:50**, 100% |
| Lucy 1962 | 59 | almost dry | | |
| Louise:Marge 1964 | 224 | 82 | **0:26** **1:29** **2:17**, 100% | 1:04 2:15 **3:43**, 99% |
| Mamie 1968 | 62 | almost dry | | |
| Wanda 1971 | 102 | 128 | **0:16** **1:16** **2:41**, 100% | 1:18 2:28 6:48, 99% |
| Kit 1972 | 158 | 54 | **0:27** **1:13** **2:16**, 100% | **0:46** 2:22 4:40, 100% |
| Lola 1975 | 104 | 90 | **0:22** **1:14** **2:11**, 100% | 1:28 2:32 4:19, 100% |
| Nora 1976 | 255 | 232 | **0:30** 2:08 **3:01**, 98% | **0:42** 2:57 **3:54**, 87% |
| Cecil 1979 | 52 | almost dry | | |
| Fabian 1981 | 166 | 276 | **0:19** **0:59** **2:37**, 99% | **0:42** **1:48** **2:38**, 99% |
| Nelson 1982 | 141 | 75 | **0:24** **1:09** **1:54**, 100% | 1:18 2:23 **3:19**, 100% |
| Faye 1982 | 97 | 143 | **0:20** **0:56** **2:19**, 99% | **0:34** **1:10** **1:54**, 99% |
| Ike (Nitang) 1984 | 42 | 35 | **0:18** **1:27** **1:58**, 100% | **0:27** **0:56** **2:27**, 100% |
| Agnes 1984 | 16 | almost dry | | |
| Ida 1986 | 148 | 177 | **0:25** **1:17** **2:36**, 100% | 1:12 2:32 **3:47**, 99% |
| Marge 1986 | 54 | 66 | **0:38** **1:30** **2:31**, 100% | 1:36 2:28 4:52, 99% |
| Skip 1988 | 89 | 48 | **0:11** **1:23** **2:05**, 100% | **0:33** **1:09** **1:39**, 99% |
| Unnamed 1990 | 106 | 58 | **0:25** **1:13** **1:57**, 100% | 1:27 2:30 **3:25**, 100% |
| Mike (Ruping) 1990 | 276 | 48 | **0:12** **0:56** **1:52**, 100% | **0:32** **1:05** **1:37**, 100% |
| Nell 1993 | 105 | 74 | **0:13** **1:14** **1:59**, 100% | **0:45** **1:09** **3:12**, 100% |
| Owen 1994 | 174 | 67 | **0:12** **1:16** **2:16**, 100% | 1:24 2:17 **3:02**, 100% |
| Axel 1994 | 32 | almost dry | | |
| Zack 1995 | 166 | 97 | **0:18** **1:17** **2:16**, 100% | 1:18 2:24 4:25, 99% |
| Rumbia 2000 | 147 | 124 | **0:34** **1:56** **2:28**, 88% | 1:45 2:28 **3:04**, 56% |
| Kajiki 2001 | 185 | 56 | **0:12** **1:25** **2:06**, 100% | **0:43** **1:06** **2:20**, 100% |
| Roke 2005 | 7 | almost dry | | |
| Utor 2006 | 85 | 52 | **0:17** **1:11** **2:15**, 100% | **0:46** **1:11** **1:45**, 100% |
| Banyan 2011 | 166 | 253 | **0:21** **1:01** **2:41**, 100% | **0:35** **1:17** **2:29**, 100% |
| Haiyan (Yolanda) 2013 | 92 | 50 | **0:19** **1:14** **2:06**, 100% | **0:34** **1:07** **1:35**, 100% |
| Jangmi (Seniang) 2014 | 163 | 79 | **0:20** **0:59** **1:49**, 100% | **0:44** **1:08** **2:27**, 100% |
| Phanfone (Ursula) 2019 | 77 | 62 | **0:16** **1:13** **2:19**, 100% | **0:48** **1:29** **2:27**, 100% |
| Rai (Odette) 2021 | 143 | 65 | **0:28** **1:34** **3:20**, 100% | 1:20 3:07 5:15, 99% |
| Kalmaegi (Tino) 2025 | 183 | 123 | **0:28** **1:30** **2:58**, 99% | 1:38 2:58 5:49, 88% |
<!-- end -->

In 32 of the 42 storms more than 1% of Talisay's streets flooded. In those the first safe take-off comes 5.5 hours after the worst of the water (the middle value; the longest wait is 24 hours), and 54% of the flooded streets are still under water by then. **Drones cannot fly in the storm. They come for what stays.**

The rule that picked the storms: a centre within 150 km with winds of 64 knots or more, or 100 mm of rain in a day at Cebu from any storm within 300 km. 328 storms since 1925 passed within 300 km, and 42 pass the rule. The list starts in 1951 because the storms on record before 1940 have a track but no wind or rain, and none from 1940 to 1950 passes.

## How the floods were made

Only Tino has a satellite map of which streets flooded here. The two that the same lab published for Odette cover [Leyte](https://sentinel-asia.org/EO/2021/article20211214PH/EOS/EOS-RS_20211216_FPM_A2_Philippines_Typhoon_Odette_v0.35_TXT.txt), and [northern Palawan, Mindoro and southern Luzon](https://sentinel-asia.org/EO/2021/article20211214PH/EOS/EOS-RS_20211217_FPM_S1_Philippines_Typhoon_Odette_v0.3_TXT.txt), not Cebu. For the other 41 storms:

1. Track and wind from NOAA's IBTrACS record. Hourly rain and wind from ERA5, by way of Open-Meteo. Where the Mactan weather station has a reading for the day, the rain is scaled to it (NOAA's GHCN-Daily, and PAGASA's own table of extremes, which gives 276.1 mm for Ruping).
2. The rain falls on a 30 m height map (Copernicus GLO-30) and runs downhill with the local inertial equations of Bates and others (2010). River beds come from OpenStreetMap. Walls that exist only in the height map are cut open.
3. A street piece counts when 15 cm or more is still on it at the first take-off.
4. First take-off: the first daylight hour after the worst of the water with wind up to 8 m/s on the ground and almost no rain, at least an hour and a half before sunset.

## How far to trust this

- **One storm, one flood map.** The exam towns are new to the planner, but the storm and the satellite are the same. A second real flood map would be worth more than all 41 calculated storms.
- **That map is a radar picture,** less reliable over towns and trees. [If a third of it is wrong](#if-the-flood-map-is-wrong), 6 of the 12 targets in the practice towns hold, not 10. It shows where water was likely, not how deep it stood on a street.
- **The calculated floods are plausible in size, not in place.** Held against the satellite map of Tino, the calculated flood picks the right streets hardly better than a coin toss: 0.54 in Talisay, 0.50 in Minglanilla, 0.46 in Naga, where 0.5 is chance and 1 is perfect. Project NOAH's 100-year map gets 0.61, 0.53 and 0.56.
- **Part of the tuning used the same map of Tino,** in the four practice towns: how much to trust each level of the hazard map, and how far water reaches from street to street. That is what the exam towns are for.
- The wind comes from ERA5, a weather model with cells of 25 km. Mactan airport measured 4 to 7 m/s that afternoon where ERA5 has 7.5. With the airport's wind the Minis could have flown. With ERA5's gusts [nobody could](#if-nobody-dares-to-fly-that-afternoon).
- Water keeps draining while the drones fly. The replay freezes it at the first take-off.
- **The signal** is worked out from hills alone. DJI gives the Matrice 30 [1.5 to 3 km in cities](https://enterprise.dji.com/matrice-30/specs), so 2 km over a town is at the edge of what it promises.
- Low cloud is not in the replay. A drone at 100 m has to see the ground.
- Trees hide streets from above. The replay counts every street as seen when a drone passes over its square. How many lie under a closed roof of leaves is not known.
- Nobody has measured how much water a person spots on a live picture. The replay assumes 90%, and finds the rest on the film.
- Charging in the field needs power. DJI's battery station for the Matrice 30 gives the batteries [525 W](https://store.dji.com/product/matrice-30-intelligent-battery-station), so every car needs a generator or a big inverter.

## Do it again

The floods and towns are in the repository, so the replays run in minutes. `sim/century/README.md` has the steps.

```
sh tools/build_core.sh
cd sim/century && python3 replay.py talisay tino 100 mix=0
```
