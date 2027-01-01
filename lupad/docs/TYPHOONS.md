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
| Talisay | four Matrice 30T | **0:33** | **1:36** | never | 96% | never |
| Minglanilla | four Matrice 30T | **0:24** | **1:17** | 6:54 | 97% | never |
| Naga | four Matrice 30T | **0:30** | **0:58** | **2:47** | 99% | never |
| Compostela | four Matrice 30T | **0:21** | **1:01** | 5:25 | 94% | never |
| Talisay | two and two | **0:54** | 5:07 | never | 75% | never |
| Minglanilla | two and two | 1:10 | 3:01 | never | 83% | never |
| Naga | two and two | **0:47** | 2:35 | 6:52 | 87% | never |
| Compostela | two and two | **0:30** | **1:53** | 9:29 | 86% | never |
<!-- end -->

- **Four Matrice 30T meet 9 of the 12 targets.** The last street in 100 comes in time only in Naga. It is an hour and 25 minutes late in Compostela and almost three hours in Minglanilla. By then it is the next morning: night falls three hours after the first take-off, and rain grounds the drones from 6 to 7 a.m. In Talisay it is not known by the end of that day either.
- At nightfall 94 to 99 of every 100 flooded streets are known.
- **What keeps the last streets waiting is the road, not the drone.** In Talisay a crew can stand on dry ground with water on every road around it. It cannot leave, and nobody else can get in. On the middle day of 100 the last streets come after 4:25, on a bad one not by the end of the next day. [More on bad days](#how-bad-is-one-bad-day).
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
| Talisay | **0:29** **1:19** never, 92% | **0:42** **1:46** never, 96% | 1:35 8:18 never, 86% |
| Minglanilla | **0:22** **0:56** 5:59, 99% | **0:58** **1:40** 8:30, 99% | 1:34 2:28 never, 98% |
| Naga | **0:29** **0:57** **2:26**, 100% | **0:25** **1:21** **3:20**, 100% | 1:28 **1:58** 5:15, 100% |
| Compostela | **0:10** **0:33** 4:37, 100% | **0:43** **1:22** 7:32, 99% | 2:25 3:26 10:11, 99% |
| Consolacion | **0:33** **1:52** 6:14, 99% |  |  |
| Liloan | **0:20** **1:11** **3:44**, 100% |  |  |
| Mandaue | **0:46** **1:48** **3:37**, 100% |  |  |
| Cebu City, twelve | **0:29** **1:04** **3:29**, 100% |  |  |
<!-- end -->

- **Four Matrice 30T a town, and twelve in Cebu City, then meet 20 of the 24 targets:** the first two in every town, Mandaue included, and the last one in four. The wind up there has dropped from 10.5 m/s to between 4 and 7, so a battery reaches farther, and no night falls in between.
- Half of the flooded streets are known by 7:46 and 85 of every 100 by 8:52. For 99 of every 100 it takes until 9:26 in Naga and until 13:14 in Consolacion. In Talisay 8 of every 100 stay unknown all day, behind closed roads.
- What the wait costs is the night. Starting at 14:00 the office knows 83 to 99 of every 100 streets before dark on the first day.
- The Minis can fly now. In the practice towns two and two meet 9 of the 12 targets. Four Minis meet one, because light rain holds them on the ground at first.

### Earlier versions looked better than they were

Version 0.2 reported 0:31, 1:42 and 3:36 for Talisay with two Matrice 30T and two Mini 4 Pro. The planner was not better. The replay was too kind. Cars drove in straight lines and through flood water, all batteries charged at once, the wind was the wind on the ground, nobody waited for daylight or for the wind to drop, and wires did not exist. The same fleet in the honest replay needs 0:54 and 5:07 for the first two, and does not know the last streets by the end of the next day, with the better planner.

Version 0.3 reported 19 targets met of 24, 0.4 reported 17, and 0.5 first said 15. It meets 14. Each time the planner is the better one, and the replay before it was too kind. The drones of 0.3 flew behind hills, where the remote loses them, and nobody had told the replay. [What that did](#hills-the-fault-in-03) is further down.

### The cars of 0.4 crossed the water

Some streets on the open map touch no other street: a gap of a few metres, or a village track that nobody joined up. To reach them 0.4 counted the straight line two and a half times, and it did so across a flooded river as well. The replay believed it. 64 of the 792 take-off spots lay on such bits. A crew that the water had locked in could go there, and from there anywhere.

It came out in the first replay of [all of Metro Cebu](../sim/metro/README.md), where 126 of 423 arrivals had no drive. Now a loose bit gets a joint to its nearest street, 250 m long at most. What lies farther off is an island, and no car gets there.

The first count of 0.5 still had some of that fault in it. 26 of the 1,423 take-off spots on its six maps stand beside a street that no road of the map reaches: an island, or a lane whose junction lies beyond the edge of the map. The planner could send a crew there all the same, in a straight line through whatever lay between, and the replay let it pass. So it said 15 of 24. Now nobody is sent to such a spot, and it is 14. Every table of 0.5 on this page comes from after that change.

| Four Matrice 30T, twelve in Cebu City | 0.4 said | with roads that hang together |
|---|---|---|
| Talisay | **0:34** **1:33** 4:17, 98% | **0:33** **1:36** never, 96% |
| Minglanilla | **0:24** **1:17** 5:40, 97% | **0:24** **1:17** 6:54, 97% |
| Naga | **0:31** **0:59** **2:43**, 99% | **0:30** **0:58** **2:47**, 99% |
| Compostela | **0:21** **1:00** **3:06**, 95% | **0:21** **1:01** 5:25, 94% |
| Consolacion | **0:46** 2:01 **3:36**, 82% | **0:46** 2:01 5:24, 83% |
| Liloan | **0:25** **1:28** **3:16**, 90% | **0:25** **1:27** 4:14, 90% |
| Mandaue | 1:02 2:31 5:31, 91% | 1:09 2:42 5:38, 89% |
| Cebu City | **0:38** **1:29** 4:15, 98% | **0:34** **1:26** 4:47, 97% |

- **The first 85 of every 100 hold, to within 11 minutes.** So does what is known by the first evening.
- **The last streets do not.** They come later in all eight towns, by two hours in Compostela, and in Talisay not by the end of the next day. Three targets fall, in Compostela, in Consolacion and in Liloan.
- Part of the change is not the roads. 0.5 also knows 394 tall buildings that 0.4 did not, and no longer uses take-off spots beside them.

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
| Liloan | 57% | 34% |
| Mandaue | 99% | 99% |
| Cebu City | 51% | 67% |
| Lapu-Lapu | 100% | 100% |
| Cordova | 100% | 100% |
<!-- end -->

An office in Mandaue, Lapu-Lapu, Cordova, Consolacion or Cebu City needs that paper before the storm. Without it the numbers for these towns are out of reach. On Mactan nobody may fly at all without it.

### Streets that no drone may look at

Lupad flies no drone over a square beside a power line, a tower or a tall building, nor over ground too steep to keep the height. Flooded streets there are left out of every other table on this page, because no number of drones brings news of them. Somebody has to look from the road. The street list of the app names them.

<!-- table: closed -->
| Town | flooded streets left out | known by the first evening | the same with those counted as unknown |
|---|---|---|---|
| Talisay | 0.3% | 96% | 95% |
| Minglanilla | 0.5% | 97% | 96% |
| Naga | 0.0% | 99% | 99% |
| Compostela | 0.0% | 94% | 94% |
| Consolacion | 0.0% | 83% | 83% |
| Liloan | 0.0% | 90% | 90% |
| Mandaue | 2.8% | 89% | 87% |
| Cebu City | 10.8% | 97% | 87% |
<!-- end -->

Counted in, they would take one of the 14 targets that are met: 85 of every 100 in Cebu City would be known after 2:32, not 1:26. In Mandaue and Cebu City 99 of every 100 would be out of reach for any fleet. In Cebu City they are twice as many as in 0.4, because now the maps know its towers.

### After the exam

Four things changed after it. Crews used to wait beside the car for a full battery and drive afterwards. Now they drive first and wait at the new spot. The planner learned to keep clear of power lines, and of tall buildings that the open map does not know. Planner and replay learned what a hill does to the signal. And cars no longer cross water where no road is. These are the same four towns with the version of today. It is no exam any more, because the changes came after it, but no setting was tuned on these towns.

<!-- table: exam_final -->
| Town | Drones | the exam | today, with 0.5 |
|---|---|---|---|
| Consolacion | 4 Matrice 30T | **0:45** **1:44** **3:37**, 88% | **0:46** 2:01 5:24, 83% |
| Consolacion | 4 half and half | **0:55** 2:30 7:46, 78% | **0:50** 2:53 8:42, 76% |
| Liloan | 4 Matrice 30T | **0:29** **1:31** **3:25**, 91% | **0:25** **1:27** 4:14, 90% |
| Liloan | 4 half and half | **0:29** 2:38 6:32, 79% | **0:27** 5:09 never, 75% |
| Mandaue | 4 Matrice 30T | 1:06 2:37 5:49, 89% | 1:09 2:42 5:38, 89% |
| Mandaue | 4 half and half | 1:49 5:33 9:32, 68% | 2:46 5:45 9:18, 53% |
| Cebu City | 12 Matrice 30T | **0:38** **1:26** 4:19, 98% | **0:34** **1:26** 4:47, 97% |
| Cebu City | 12 half and half | 1:32 5:04 6:20, 71% | 1:36 5:03 6:55, 68% |
<!-- end -->

**Four Matrice 30T a town, and twelve in Cebu City, meet 5 of these 12 targets.** Liloan passes the first two and misses p99 by 14 minutes. Consolacion misses p85 by one minute and p99 by an hour and 24, and knows 83 of every 100 streets before dark instead of 88. That is what its hills and its closed roads cost. Cebu City misses p99 by 47 minutes. Mandaue misses all three as before.

How many drones does Mandaue need?

<!-- table: after -->
| Mandaue | p50 | p85 | p99 | known by the first evening |
|---|---|---|---|---|
| 4 Matrice 30T | 1:09 | 2:42 | 5:38 | 89% |
| 5 Matrice 30T | **0:50** | 2:14 | 5:21 | 93% |
| 6 Matrice 30T | **0:36** | **1:44** | 4:33 | 96% |
| 8 Matrice 30T | **0:30** | **1:05** | **2:30** | 99% |
<!-- end -->

Eight. With six it misses p99 by 33 minutes, with five p85 by 14 and p99 by 1 hour 21.

Could an office have known that four are not enough? The Plan tab of the app makes a forecast before the first take-off. It knows the town, the drones and the wind, not the flood:

<!-- table: forecast -->
| Town | the app beforehand | the replay with the real flood |
|---|---|---|
| Talisay | **1:00** 2:43 over 8:00 | **0:33** **1:36** never |
| Minglanilla | **0:49** 2:55 over 8:00 | **0:24** **1:17** 6:54 |
| Naga | **0:34** 2:19 over 8:00 | **0:30** **0:58** **2:47** |
| Compostela | **0:50** 7:12 over 8:00 | **0:21** **1:01** 5:25 |
| Consolacion | 1:05 5:12 over 8:00 | **0:46** 2:01 5:24 |
| Liloan | 1:25 7:09 over 8:00 | **0:25** **1:27** 4:14 |
| Mandaue | 1:12 2:54 6:20 | 1:09 2:42 5:38 |
| Cebu City | **0:51** 2:52 over 8:00 | **0:34** **1:26** 4:47 |
<!-- end -->

For Mandaue yes: the forecast is right to within 12 minutes for the first two and 42 for the last streets. For the other seven it is too dark, by 4 to 60 minutes for half of the streets and by one to more than six hours for 85 of every 100. It has to reckon with water wherever the hazard map shows any, up into the valleys, and Tino's lay mostly in the plain. It errs on the careful side, so it does not say which town needs more drones than another.

### The five towns that got a map in 0.5

With them Lupad covers all 13 cities and towns of Metro Cebu. No setting was tuned on them. Each line was run once, and once more when the planner stopped [sending crews where no road goes](#the-cars-of-04-crossed-the-water). Lapu-Lapu and Cordova take the leave to fly near the airport for granted.

<!-- table: rest -->
| Four Matrice 30T in | p50 | p85 | p99 | known by the first evening | first take-off at 7 the next morning |
|---|---|---|---|---|---|
| Lapu-Lapu | 1:54 | 6:17 | never | 64% | 1:41 5:01 never, 96% |
| Cordova | **0:11** | **0:30** | **0:57** | 100% | **0:10** **0:31** **0:52**, 100% |
| Danao | **0:23** | **1:21** | never | 90% | **0:24** **1:06** never, 97% |
| San Fernando | 1:17 | 4:59 | 6:38 | 71% | 1:02 3:14 5:28, 99% |
| Carcar | 1:05 | 2:06 | 4:53 | 96% | **0:25** **1:24** **3:02**, 100% |
<!-- end -->

- **Lapu-Lapu fails all three targets, like Mandaue.** It has 10,405 pieces of street, more than any town but Cebu City. Four drones are too few for it.
- **Cordova passes all three, Danao the first two.**
- San Fernando and Carcar had 23 flooded pieces of street each, far apart. One more or less moves their numbers a lot.

[All 13 towns at once, with every car leaving from one place](../sim/metro/README.md), is another story: there the way costs more than the search.

## What the changes to the planner bought

Four Matrice 30T, Tino, all in the same replay. Each line keeps the changes above it. p50, p85 and p99.

<!-- table: steps -->
| Planner | Talisay | Minglanilla | Naga | Compostela |
|---|---|---|---|---|
| 0.2's way: straight roads, the hazard map trusted | **0:32** 2:48 never | **0:37** 2:03 never | **0:30** **1:38** 7:16 | 1:11 2:33 never |
| + knows the roads and the water on them | **0:32** 2:06 never | **0:37** **1:51** never | **0:30** **1:24** 7:06 | 1:16 2:34 never |
| + trusts the hazard map less | **0:35** **1:59** never | **0:35** **1:30** never | **0:18** **1:22** 8:47 | **0:47** **1:46** never |
| + looks 250 m around known water, not 500 | **0:34** **1:56** never | **0:34** **1:25** never | **0:18** **1:06** 8:33 | **0:57** **1:44** never |
| + crews drive while a battery charges (0.3) | **0:34** **1:53** never | **0:34** **1:25** 11:06 | **0:18** **1:05** 5:01 | **0:57** **1:37** 9:22 |
| + knows where a hill cuts the signal (0.4) | **0:33** **1:32** never | **0:25** **1:14** 6:45 | **0:29** **0:57** **2:51** | **0:21** **1:01** 4:58 |
| 0.4 without learning from found water | **0:33** **1:45** never | **0:25** **1:14** 7:52 | **0:29** **1:00** **2:40** | **0:21** **0:57** 5:24 |
<!-- end -->

- **Knowing the hills brings the last streets in sooner in three towns of four:** two hours in Naga, and more than four in Minglanilla and Compostela. In Talisay they are not known by the end of the next day, with it or without. All lines above it send drones into the shadow of hills and lose flights there. [More on that below](#hills-the-fault-in-03).
- Planning round the water on the roads and trusting the hazard map less bring 85 of every 100 streets in 16 to 49 minutes sooner. The last streets they do not help: in three towns those are not known by the end of the next day either way, and in Naga they come an hour and a half later.
- Searching closer around known water takes 16 minutes off the 85 of every 100 in Naga, and 2 to 5 in the other towns. Driving while a battery charges brings the last streets of Minglanilla and Compostela in at all, and those of Naga three and a half hours sooner.
- **Learning from found water makes no clear difference on Tino's flood:** the last streets come 67 minutes sooner in Minglanilla and 26 in Compostela, and 11 minutes later in Naga. On the calculated floods of Talisay, Minglanilla and Compostela they came 11 to 36 minutes sooner with it, measured with 0.4. A second real map would settle it.

## Hills: the fault in 0.3

A drone needs to see its remote, or nearly. Version 0.3 took hills for something to fly over and nothing else. Its replay knew no better, so none of these tables could show the fault. It came out on 26 December 2026, when the routes were held against the raw 30 m height map: about one square in seven lay behind a hill for the crew that was to fly there.

Here both planners fly in the same replay, which now cuts the signal behind a hill and lets no car cross water. Four Matrice 30T a town, twelve in Cebu City. The first number is how many flights of one operation lose their remote for three seconds and come home.

<!-- table: hills -->
| Town | 0.3: flights that lost the signal | p50, p85, p99, first evening | 0.4: flights that lost the signal | p50, p85, p99, first evening |
|---|---|---|---|---|
| Talisay | 32 of 52 | **0:34** **1:57** never, 92% | 0.0 of 28 | **0:33** **1:36** never, 96% |
| Minglanilla | 31 of 55 | **0:34** **1:27** 11:24, 97% | 0.0 of 45 | **0:24** **1:17** 6:54, 97% |
| Naga | 46 of 62 | **0:23** **1:06** 5:34, 96% | 0.0 of 33 | **0:30** **0:58** **2:47**, 99% |
| Compostela | 52 of 68 | **0:54** **1:39** 9:21, 90% | 0.0 of 30 | **0:21** **1:01** 5:25, 94% |
| Consolacion | 41 of 66 | **0:41** **1:53** 7:49, 86% | 0.0 of 42 | **0:46** 2:01 5:24, 83% |
| Liloan | 40 of 63 | **0:25** **1:51** 5:30, 86% | 0.0 of 50 | **0:25** **1:27** 4:14, 90% |
| Mandaue | 2 of 40 | 1:10 2:40 5:30, 90% | 0.0 of 38 | 1:09 2:42 5:38, 89% |
| Cebu City | 106 of 170 | **0:36** **1:29** 7:41, 96% | 0.2 of 128 | **0:34** **1:26** 4:47, 97% |
<!-- end -->

- **Two of every three flights of 0.3 come home early,** 57 to 77 of 100, in every town but flat Mandaue. The crew has planned a whole flight, sees the first streets of it, and starts again somewhere else. 0.4 loses next to none.
- The last streets come one and a quarter to four and a half hours sooner with 0.4 in six towns. In Mandaue they come 8 minutes later, and in Talisay neither version knows them by the end of the next day.
- In this replay 0.3 meets 14 of the 24 targets, not 19. 0.4 meets 14 as well: the hills cost 0.3 the last streets, and most of those miss their target either way.

How 0.4 keeps clear of it: for every take-off spot Lupad works out the lowest height that the pilot's remote can see over each 100 m square, with 5 m to spare, from the 40 m height map in the app. A square that lies lower than that is flown from another spot, or by a crew that stands better. If a crew loses the signal all the same, it ticks that after the landing, and no plan sends a drone there from that spot again.

What no height map knows are the trees and houses beside the pilot. [Below](#when-things-go-worse-than-planned) is what it costs when every tenth or every fourth flight comes home early.

## How many drones

Tino, reach 2 km. p50, p85, p99, and the share known by the first evening.

<!-- table: fleet -->
| Drones | Talisay, Matrice 30T | Talisay, half Mini 4 Pro | Minglanilla, Matrice 30T | Minglanilla, half Mini 4 Pro |
|---|---|---|---|---|
| 2 | **0:54** 5:29 never, 76% | 1:19 10:19 never, 57% | 1:13 3:02 never, 82% | 2:01 5:46 never, 62% |
| 3 | **0:40** 4:14 never, 84% |  | **0:55** 2:13 8:49, 94% |  |
| 4 | **0:33** **1:32** never, 97% | **0:53** 4:50 never, 77% | **0:25** **1:14** 6:45, 98% | 1:08 3:00 9:17, 85% |
| 5 | **0:28** **1:10** **2:44**, 99% |  | **0:23** **0:55** 6:51, 97% |  |
| 6 | **0:21** **1:06** 4:16, 99% | **0:39** 2:15 5:53, 88% | **0:27** **1:00** 5:11, 98% | **0:38** **1:39** 6:52, 95% |
| 8 | **0:16** **0:35** **1:52**, 99% | **0:26** **1:27** 5:24, 93% | **0:19** **0:44** 4:54, 98% | **0:35** 2:39 5:34, 87% |
<!-- end -->

- **Five Matrice 30T meet all three targets in Talisay. In Minglanilla not even eight do:** the last streets there take 4 hours 54. With four the last streets of Talisay are not known by the end of the next day, with five after 2 hours 44: one crew more is one more that can stand where the water has closed the roads. It is no rule. With six they take 4 hours 16.
- Two drones know 76 to 82 of every 100 flooded streets by the first evening. The last ones take them until the next day is over, or longer.
- **With two drones, fixed halves were a mistake,** and it was found late. One half of a town can be the dry one, and its drone kept to it. Now two drones choose freely while they are in touch. Measured with 0.3 over 91 calculated floods in three towns, a flooded street was known 29 minutes sooner on average. On Tino's flood it made no difference. With three or more drones fixed parts are the better rule.
- In a mixed fleet only the Matrices count on that afternoon. **Four and four are no faster than four Matrices alone,** 1:27 against 1:32 for p85 in Talisay, 2:39 against 1:14 in Minglanilla. The town is cut into eight parts, and the four parts of the Minis are handed on, which makes longer ways. Cutting the town only among the drones that can fly was tried with 0.3: a flooded street was known 6 minutes sooner on Tino's flood and 2 minutes later on the calculated ones. That is no clear win, so it stayed.

### With one or two drones

Most offices own fewer. The same flood, 60 runs each:

<!-- table: small -->
| Town | Drones | first take-off that afternoon | first take-off at 7 the next morning |
|---|---|---|---|
| Talisay | one Mini 4 Pro | 7:36 never never, 0% | 3:39 never never, 55% |
| Talisay | two Mini 4 Pro | 6:05 never never, 0% | 2:04 never never, 72% |
| Talisay | one Matrice 30T | 1:19 never never, 58% | 1:05 never never, 60% |
| Talisay | two Matrice 30T | **0:54** 5:29 never, 76% | **0:40** never never, 72% |
| Compostela | one Mini 4 Pro | 5:54 10:21 never, 0% | 2:55 7:18 never, 87% |
| Compostela | two Mini 4 Pro | 5:38 6:58 never, 0% | 2:41 4:05 never, 94% |
| Compostela | one Matrice 30T | **0:53** 2:25 never, 80% | **0:53** 2:15 never, 89% |
| Compostela | two Matrice 30T | **0:27** **1:49** never, 87% | **0:13** **1:13** never, 97% |
| Liloan | one Mini 4 Pro | 5:30 never never, 0% | 2:33 never never, 58% |
| Liloan | two Mini 4 Pro | 5:24 never never, 0% | 2:25 never never, 79% |
| Liloan | one Matrice 30T | **0:38** never never, 59% | **0:32** never never, 59% |
| Liloan | two Matrice 30T | **0:30** 4:50 never, 75% | **0:22** 4:42 never, 89% |
<!-- end -->

- **One Matrice 30T** knows half of the flooded streets after 38 minutes to 1 hour 19, and 58 to 80 of every 100 before dark on the first day.
- **One Mini 4 Pro** stays on the ground that afternoon. From the next morning on it needs two and a half to more than three and a half hours for half of the streets, and knows 55 to 87 of every 100 by evening.
- Leave to fly 2 km from the pilot is in all of these numbers, and in Liloan leave to fly near the airport.

### If the wind was a quarter lower

Mactan airport measured 4 to 7 m/s on the ground that afternoon. The weather record that the replay uses (ERA5, a model with cells of 25 km) has 7.5. With a quarter less wind the Minis can fly:

<!-- table: calmer -->
| Town | four Matrice 30T | two and two |
|---|---|---|
| Talisay | **0:23** **1:23** never, 97% | **0:30** **1:31** 5:58, 95% |
| Minglanilla | **0:18** **0:55** 7:37, 98% | **0:30** **1:43** 7:39, 94% |
| Naga | **0:29** **0:55** **2:17**, 99% | **0:25** **1:14** 5:07, 95% |
| Compostela | **0:13** **0:48** **3:42**, 94% | **0:18** **1:14** 10:12, 92% |
<!-- end -->

With the airport's wind four Matrice 30T meet every target but two: the last streets of Talisay are not known by the end of the next day, and those of Minglanilla come more than three and a half hours too late. The Minis help too. Two and two meet the first two targets in all four towns and know 92 to 95 of every 100 streets by the first evening, instead of 75 to 87. Their last streets still wait for the next morning.

### What to buy first

A pair of batteries lasts one flight, and the station needs about 40 minutes to fill the next pair. After the third flight a crew can have to wait. What would help most?

<!-- table: better -->
| Four Matrice 30T with | Talisay | Minglanilla | Mandaue |
|---|---|---|---|
| three battery pairs, one station (as sold) | **0:33** **1:32** never, 97% | **0:25** **1:14** 6:45, 98% | 1:09 2:45 5:44, 89% |
| four pairs | **0:33** **1:32** never, 97% | **0:25** **1:14** 6:43, 97% | 1:09 2:41 5:45, 89% |
| six pairs | **0:33** **1:32** never, 97% | **0:25** **1:14** 6:40, 97% | 1:09 2:40 5:44, 89% |
| three pairs, two stations | **0:33** **1:32** never, 97% | **0:25** **1:14** 6:44, 97% | 1:09 2:40 5:44, 89% |
| four pairs, two stations | **0:33** **1:32** never, 97% | **0:25** **1:14** 6:45, 97% | 1:09 2:40 5:44, 89% |
| a fifth drone with three pairs and a station | **0:28** **1:10** **2:44**, 99% | **0:23** **0:55** 6:51, 97% | **0:52** 2:15 5:30, 93% |
<!-- end -->

- **A drone, not batteries.** More pairs or a second station bring next to nothing in any of the three towns.
- **A fifth drone helps everywhere:** 85 of every 100 streets are known 19 to 30 minutes sooner. With it Talisay meets all three targets before dark. The last streets of Minglanilla come no sooner.

## How far from the pilot

Tino, Matrice 30T. "Ever" is the share that is found at all. A crew that must stay within 500 m of its drone cannot see streets that the water cuts off from every road.

<!-- table: reach -->
| Matrice 30T | in sight, 500 m | 1 km | 2 km | 4 km |
|---|---|---|---|---|
| Talisay, 4 drones | 4:32 never never, 60% ever | **0:27** never never, 79% ever | **0:32** **1:32** never, 98% ever | **0:29** **1:31** 5:24 |
| Talisay, 8 drones | **0:17** never never, 83% ever | **0:15** **0:42** never, 99% ever | **0:16** **0:37** **2:03** | **0:17** **0:40** **1:29** |
| Minglanilla, 4 drones | 1:58 never never, 72% ever | **0:32** **1:30** never, 98% ever | **0:23** **1:13** 6:49 | **0:23** **1:15** 6:13 |
| Minglanilla, 8 drones | **0:42** never never, 78% ever | **0:20** **1:01** never, 98% ever | **0:19** **0:44** 4:58 | **0:18** **0:41** **3:01** |
<!-- end -->

- **In sight of the pilot four drones never find 28 to 40 of every 100 flooded streets,** and eight still miss 17 to 22. The water cuts every road that leads close enough to them. In 0.4 these numbers were 10 to 13 and 4 to 8, because its cars crossed that water.
- With 1 km half of the streets are known about as fast as with 2 km. But four drones never find 2 to 21 of every 100, and in Talisay they do not know 85 of every 100 by the end of the next day.
- 4 km helps where the water locks crews in: four drones know the last streets of Talisay after 5:24, and with 2 km not by the end of the next day. In Minglanilla they come 36 minutes sooner.

## Why not send cars?

They cannot get there. This counts every flooded street that a car can come close enough to see when it starts at the town hall and never drives through water, with any number of cars and all the time in the world:

<!-- table: cars -->
| Town | flooded streets that cars from the town hall can ever see |
|---|---|
| Talisay | 23% |
| Minglanilla | 23% |
| Liloan | 45% |
| Cebu City | 63% |
<!-- end -->

## On a calm day

The same flood, but with wind of 6 m/s all day and no nightfall. This is the fairest look at the planner itself, and the time to expect when a crew starts at dawn on a calm day.

<!-- table: fullday -->
| Town | four Matrice 30T | two and two | four Mini 4 Pro |
|---|---|---|---|
| Talisay | **0:23** **1:14** never | **0:28** **1:28** **3:19** | **0:31** never never |
| Minglanilla | **0:23** **0:57** 6:55 | **0:29** **1:13** 9:09 | **0:44** 2:19 never |
| Naga | **0:21** **0:45** **2:27** | **0:31** **1:15** **3:10** | **0:32** **1:40** 5:20 |
| Compostela | **0:22** **0:50** 4:44 | **0:15** **0:43** 6:09 | **0:23** **1:31** 8:29 |
<!-- end -->

## When things go worse than planned

Tino, 60 runs each, so a few minutes up or down are noise. The last number is the share known by the first evening.

<!-- table: worse -->
| Four Matrice 30T | Talisay | Minglanilla |
|---|---|---|
| As planned | **0:33** **1:32** never, 97% | **0:25** **1:14** 6:45, 98% |
| All crews start at the town hall | 1:08 2:15 4:30, 96% | **0:45** **1:49** 6:33, 93% |
| Contact 40% of the time, not 70% | **0:44** 2:02 never, 92% | **0:29** **1:27** 7:11, 96% |
| Contact 10%, no signal to drive to | **0:57** 4:50 never, 82% | **0:42** **1:51** never, 93% |
| Roads twice as slow | **0:33** **1:34** never, 96% | **0:25** **1:15** 9:19, 97% |
| One street piece in twenty closed by trees and poles too | **0:33** **1:45** never, 92% | **0:25** **1:15** never, 96% |
| One take-off spot in five is of no use | **0:38** **1:49** never, 94% | **0:29** **1:26** 7:11, 96% |
| Setting up takes 12 minutes, not 7 | **0:33** **1:37** never, 97% | **0:25** **1:16** 7:08, 97% |
| 5% of the flights lose the drone, not 2% | **0:34** **1:37** never, 95% | **0:27** **1:25** never, 96% |
| One flight in ten loses its remote and comes home early | **0:35** **1:35** never, 96% | **0:26** **1:18** 6:53, 97% |
| One flight in four does | **0:36** **1:46** never, 95% | **0:27** **1:21** 8:42, 96% |
| Two battery pairs a drone, not three | **0:33** **1:49** never, 95% | **0:25** **1:29** 6:58, 97% |
| Live marks catch 70% of the water, not 90% | **0:35** **1:38** never, 96% | **0:28** **1:20** 6:43, 97% |
| Nobody marks live, all from the film | **0:50** **1:54** never, 95% | **0:33** **1:23** 7:02, 97% |
| Calling in takes 5 minutes, not 1.5 | **0:36** **1:35** never, 96% | **0:28** **1:19** 6:56, 97% |
| The wind of the airport, a quarter less than the record | **0:23** **1:23** never, 97% | **0:18** **0:55** 7:37, 98% |
| Flies in all the rain that the maker allows, 4.2 mm an hour | **0:33** **1:32** never, 97% | **0:25** **1:14** 5:55, 98% |
<!-- end -->

- **The first half of the streets is safe against almost everything.** p50 stays within an hour, except when all crews start at the town hall of Talisay: 8 minutes over.
- **A start from the town hall costs 35 to 45 minutes** for 85 of every 100 streets. The two tables of Tino above do not count that. The last streets of Talisay even come sooner, after 4:30 and not after the end of the next day, because no crew starts behind closed roads.
- **Losing contact hurts most.** With contact 10% of the time and no signal to drive to, the last streets of either town are not known by the end of the next day.
- **Flights that lose the signal for another reason than a hill,** a tree or a house, cost little. When every fourth flight comes home early, 85 of every 100 streets take 7 to 14 minutes longer.
- Everything else costs 22 minutes at most for 85 of every 100 streets: slow roads, blocked roads, spots of no use, slow crews, more lost drones, fewer batteries, tired eyes, slow calls.
- **The last street in 100 is another matter.** In Talisay it is not known by the end of the next day in any line but the start from the town hall. In Minglanilla more closed roads or more lost drones are each enough for that, and slow roads bring it two and a half hours later.
- **One hour of rain costs most of an hour.** From 6 to 7 a.m. the next morning 2.8 mm fall, and the replay grounds a Matrice above 2.6 mm an hour. The maker allows [100 mm in 24 hours](https://manualslib.mx/manual/667380/Dji-Matrice-30-Serie.html?page=6), which is 4.2 mm an hour. Crews who fly in that rain know the last streets of Minglanilla 50 minutes sooner, after 5:55. That is still too late for the target. The airport [saw no rain](https://www.wunderground.com/history/daily/ph/lapu-lapu/RPVM/date/2025-11-5) in that hour.

### If the first spot stands in the water

Every table on this page takes for granted that a crew stands at its first take-off spot when the clock starts, and that the spot is dry. The [3D town](SIMULATION.md) showed that this is not always so. Of the 742 take-off spots in the eight towns 46 stand beside a street that the satellite saw under water. The hazard map warns of 19 of them, and of 118 dry ones too, so it is no help.

Here every such spot is of no use. Either the crew finds out when it stands there, tells the others and drives on, or somebody asked before it left. 60 runs each, four Matrice 30T a town, twelve in Cebu City:

<!-- table: wetspots -->
| Town | First take-off | Every spot counted as dry, as in all other tables | The crew finds out there | Somebody asked first |
|---|---|---|---|---|
| Talisay | that afternoon | **0:33** **1:32** never, 97% | **0:37** **1:49** never, 95% | **0:31** **1:25** never, 97% |
| Minglanilla | that afternoon | **0:25** **1:14** 6:45, 98% | **0:26** **1:17** 6:44, 98% | **0:29** **1:18** 6:55, 98% |
| Naga | that afternoon | **0:29** **0:57** **2:51**, 99% | **0:29** **0:57** **2:51**, 99% | **0:29** **0:57** **2:50**, 99% |
| Compostela | that afternoon | **0:21** **1:01** 4:58, 94% | **0:21** **1:01** 4:58, 94% | **0:21** **1:01** 4:58, 94% |
| Consolacion | that afternoon | **0:48** 2:01 5:43, 82% | 1:04 2:28 6:46, 71% | **0:49** 2:16 5:31, 78% |
| Liloan | that afternoon | **0:26** **1:22** **3:58**, 91% | **0:28** **1:36** 5:30, 89% | **0:23** **1:22** 4:18, 90% |
| Mandaue | that afternoon | 1:09 2:45 5:44, 89% | 1:09 2:45 5:44, 89% | 1:09 2:43 5:46, 89% |
| Cebu City | that afternoon | **0:36** **1:26** 4:53, 97% | 1:02 2:59 6:25, 85% | **0:39** **1:29** 4:11, 98% |
| Talisay | 7 the next morning | **0:28** **1:12** never, 92% | never never never, 39% | **0:22** **1:06** never, 98% |
| Minglanilla | 7 the next morning | **0:22** **0:54** 5:56, 99% | **0:23** **0:58** 6:00, 99% | **0:22** **0:58** 5:35, 99% |
| Naga | 7 the next morning | **0:27** **0:56** **2:22**, 100% | **0:27** **0:56** **2:22**, 100% | **0:27** **0:56** **2:24**, 100% |
| Compostela | 7 the next morning | **0:10** **0:33** 4:21, 100% | **0:10** **0:33** 4:21, 100% | **0:10** **0:33** 4:25, 100% |
| Consolacion | 7 the next morning | **0:33** **1:52** 5:58, 99% | **0:33** **1:52** 5:58, 99% | **0:33** **1:57** 5:43, 99% |
| Liloan | 7 the next morning | **0:20** **1:09** **3:45**, 100% | 2:28 3:23 6:25, 99% | **0:18** **1:09** **3:51**, 100% |
| Mandaue | 7 the next morning | **0:46** **1:46** **3:32**, 100% | **0:46** **1:46** **3:32**, 100% | **0:45** **1:46** **3:23**, 100% |
| Cebu City | 7 the next morning | **0:30** **1:04** **3:38**, 100% | **0:35** **1:32** 4:02, 100% | **0:31** **1:05** **2:46**, 100% |
<!-- end -->

- **In half of the towns it costs next to nothing, in four places a lot.** On the next morning the water closes every road out for the crews of Talisay: 39 of every 100 flooded streets are known by the evening instead of 92, and the rest never. In Liloan half of them are known after 2:28 instead of 0:20. That afternoon it is 1:02 instead of 0:36 in Cebu City, and 1:04 instead of 0:48 in Consolacion. There the first drive of a crew was for nothing. Of the 24 targets 11 are met that afternoon instead of 15, and 14 the next morning instead of 20.
- **One question before the drive wins nearly all of it back:** 14 targets that afternoon, 20 the next morning.
- Since version 0.4.2 the app asks it. The other tables on this page still count every spot as dry.
- 15 here and 14 in the first tables are the same planner. In these 60 runs the last streets of Liloan come 2 minutes inside the target, in those 100 they come 14 minutes late.

## First news from the barangays

The NDRRMC report names six barangays of Talisay. All six have flooded streets on the satellite map, Cansojong only 100 m of them.

<!-- table: barangays -->
| Minutes to the first news from | Biasong | Pooc | Lagtang | Dumlog | San Isidro | Cansojong |
|---|---|---|---|---|---|---|
| four Matrice 30T | 8 | 4 | 85 | 8 | 24 | 35 |
| two and two | 10 | 5 | 150 | 13 | 25 | 27 |
<!-- end -->

## How steady are these numbers?

Another 100 runs with other random numbers:

<!-- table: again -->
| Four Matrice 30T | first 100 runs | another 100 runs |
|---|---|---|
| Talisay | **0:33** **1:36** never | **0:33** **1:37** never |
| Minglanilla | **0:24** **1:17** 6:54 | **0:26** **1:15** 6:58 |
| Naga | **0:30** **0:58** **2:47** | **0:30** **0:59** **2:46** |
| Compostela | **0:21** **1:01** 5:25 | **0:22** **1:03** 5:08 |
<!-- end -->

### How bad is one bad day?

All tables give the average of many operations. An office has one. These are the runs of the first tables, one by one. The first number is the middle one of 100, the second is what 90 of the 100 reach. Four Matrice 30T a town, twelve in Cebu City.

<!-- table: luck -->
| Town | p50 | p85 | p99 | known by the first evening | runs of 100 that met all three targets |
|---|---|---|---|---|---|
| Talisay | **0:33**, **0:50** | **1:30**, 2:28 | 4:25, never | 97%, 88% | 29 |
| Minglanilla | **0:22**, **0:34** | **1:19**, **1:42** | 7:02, 11:49 | 98%, 95% | 0 |
| Naga | **0:26**, **0:40** | **0:54**, **1:21** | **2:04**, **3:02** | 100%, 97% | 90 |
| Compostela | **0:20**, **0:32** | **0:57**, **1:18** | 4:29, 8:33 | 94%, 93% | 41 |
| Consolacion | **0:43**, **0:58** | 2:01, 2:37 | 4:49, 6:33 | 83%, 76% | 9 |
| Liloan | **0:22**, **0:39** | **1:22**, **1:44** | **3:24**, 4:43 | 90%, 86% | 77 |
| Mandaue | 1:07, 1:33 | 2:29, 4:20 | 5:00, 6:33 | 92%, 80% | 0 |
| Cebu City | **0:35**, **0:44** | **1:24**, **1:45** | 4:36, 5:59 | 97%, 95% | 19 |
<!-- end -->

- **The first half holds on almost every day.** Outside Mandaue 94 to 100 of 100 runs know half of the flooded streets within the hour.
- **The last streets are a matter of luck.** One day in ten they come 58 minutes to 4 hours 47 later than on a usual one, and in Talisay not by the end of the next day. There the usual day misses the target by 25 minutes. A few bad days make the average of the first table. On 4 of the 6 worst of 100, as first counted with 0.5, two or more of the four drones were lost.
- Naga meets all three targets in 90 of 100 runs, Liloan in 77, Compostela in 41, Talisay in 29, Cebu City in 19, Consolacion in 9, Minglanilla and Mandaue in none.

### If the flood map is wrong

The map is a radar picture with pixels of 30 m. The text file that [comes with it](https://geo.btaa.org/resources/39b6270c-53f6-4279-aa37-bfb64f6a3dc9) calls it preliminary and says that it "may be less reliable over urban and vegetated areas". The streets of a town are both. So here a third of the flooded patches of 300 m are taken away and as much water is put where the map shows none, in twenty different ways:

<!-- table: wrongmap -->
| Four Matrice 30T | the map as it is | a third of the patches somewhere else |
|---|---|---|
| Talisay | **0:33** **1:36** never, 96% | **0:42** 2:15 never, 89% |
| Minglanilla | **0:24** **1:17** 6:54, 97% | **0:31** 2:03 never, 89% |
| Naga | **0:30** **0:58** **2:47**, 99% | **0:31** **1:17** 4:59, 97% |
| Compostela | **0:21** **1:01** 5:25, 94% | **0:26** 2:01 never, 85% |
<!-- end -->

- **Half of the streets still come in time,** within 42 minutes in all four towns.
- **The rest comes later.** 85 of every 100 takes 19 minutes to an hour longer. The last ones take more than two hours longer in Naga, and in the other three towns they are not known by the end of the next day. 5 of the 12 targets hold, not 9.
- So the results lean on that map. Water in scattered patches takes longer to find than water in one piece.

## 42 storms, 1951 to 2025

Every storm since 1951 that hit Metro Cebu hard: 25 typhoons that passed within 150 km, and 17 weaker or more distant storms that still brought 100 mm of rain in a day. Only Tino has a real flood map. For the others the water is calculated, with that storm's rain, wind and daylight. Three kinds: *as calculated*, *harder* (patches of water added where the hazard map says dry, until 38% of the water lies there, as the satellite saw in Talisay), and *any time* (every street that was wet at some point). Only storms that left at least 30 flooded pieces in the town.

<!-- table: kinds -->
| Town | Flood | Storms | four Matrice 30T | two and two |
|---|---|---|---|---|
| Talisay | calculated | 33 | **0:19** **1:04** **2:25**, 99% | **0:39** 2:02 4:05, 97% |
| Talisay | harder | 33 | **0:27** **1:20** 4:56, 98% | **0:56** 2:20 8:06, 95% |
| Talisay | anytime | 33 | **0:21** **1:08** **3:54**, 99% | **0:38** 2:01 6:13, 97% |
| Minglanilla | calculated | 9 | **0:18** **0:43** **1:56**, 99% | **0:19** **0:52** **3:30**, 99% |
| Minglanilla | harder | 9 | **0:21** **1:09** 4:56, 98% | **0:28** 2:02 6:56, 95% |
| Minglanilla | anytime | 28 | **0:18** **0:42** **2:32**, 99% | **0:19** **0:59** 4:45, 98% |
| Naga | anytime | 19 | **0:23** **1:30** never, 95% | **0:37** 2:49 never, 92% |
| Compostela | calculated | 29 | **0:16** **1:09** never, 96% | **0:18** **1:36** never, 94% |
| Compostela | harder | 29 | **0:18** **1:48** never, 93% | **0:24** 3:31 never, 90% |
| Compostela | anytime | 30 | **0:20** 3:38 never, 90% | **0:30** 5:46 never, 86% |
<!-- end -->

- With four Matrice 30T half of the flooded streets are known after 16 to 27 minutes, in every town and on every kind of flood, and 85 of every 100 within 1 hour 48. Only in Compostela, when every street counts that was wet at any time, it takes 3 hours 38.
- **The last streets depend on the valleys.** Talisay and Minglanilla meet that target on two of the three kinds. In Compostela 2 to 8 of every 100 flooded streets are never seen, because the roads up the valleys are closed.
- **In Naga 4 of every 100 are never seen.** They lie in folds of the hills, where no remote at a spot that a car can reach sees the drone. With the hills taken out of the replay of 0.4 the last ones were known after 2:13.
- A mixed fleet needs 52 minutes to 5 hours 46 for 85 of every 100, and its last streets often wait for the next day.

### Storm by storm, Talisay, as calculated

<!-- table: storms -->
| Storm | Rain, mm in a day | Flooded pieces | four Matrice 30T | two and two |
|---|---|---|---|---|
| Wanda 1951 | 104 | 99 | **0:18** **1:21** **2:30**, 100% | 1:33 2:38 5:40, 100% |
| Amy 1951 | 108 | 107 | **0:25** **1:21** **2:21**, 100% | 1:40 3:30 8:23, 92% |
| Emma 1952 | 65 | almost dry | | |
| Wilma 1952 | 64 | almost dry | | |
| Tilda 1954 | 27 | almost dry | | |
| Unnamed 1954 | 137 | 60 | **0:12** **0:57** **2:28**, 100% | **0:47** **1:09** **2:04**, 100% |
| Violet 1955 | 106 | 50 | **0:12** **1:09** **1:49**, 100% | 1:39 2:39 **3:57**, 100% |
| Unnamed 1956 | 101 | 116 | **0:43** **1:33** **3:05**, 100% | 1:40 2:37 5:16, 99% |
| Karen 1960 | 108 | 85 | **0:20** **1:23** **2:14**, 100% | **0:55** 2:09 4:20, 99% |
| Unnamed 1961 | 105 | 61 | **0:18** **1:07** **2:08**, 100% | 1:31 2:21 4:02, 100% |
| Lucy 1962 | 59 | almost dry | | |
| Louise:Marge 1964 | 224 | 82 | **0:26** **1:24** **2:05**, 100% | 1:08 2:10 **3:43**, 99% |
| Mamie 1968 | 62 | almost dry | | |
| Wanda 1971 | 102 | 128 | **0:16** **1:11** **2:42**, 100% | 1:16 2:27 6:49, 99% |
| Kit 1972 | 158 | 54 | **0:27** **1:11** **2:21**, 100% | **0:54** 2:19 4:26, 100% |
| Lola 1975 | 104 | 90 | **0:22** **1:12** **2:26**, 100% | 1:28 2:44 4:18, 100% |
| Nora 1976 | 255 | 232 | **0:30** 2:12 **3:01**, 99% | **0:42** 2:54 **3:53**, 88% |
| Cecil 1979 | 52 | almost dry | | |
| Fabian 1981 | 166 | 276 | **0:19** **0:59** **2:46**, 99% | **0:42** **1:54** **2:58**, 99% |
| Nelson 1982 | 141 | 75 | **0:24** **1:10** **2:21**, 100% | 1:11 2:20 **3:08**, 100% |
| Faye 1982 | 97 | 143 | **0:20** **0:56** **2:14**, 99% | **0:34** **1:10** **1:51**, 99% |
| Ike (Nitang) 1984 | 42 | 35 | **0:18** **1:25** **2:07**, 100% | **0:27** **0:56** **2:23**, 100% |
| Agnes 1984 | 16 | almost dry | | |
| Ida 1986 | 148 | 177 | **0:25** **1:15** **2:41**, 100% | 1:04 2:36 **3:46**, 99% |
| Marge 1986 | 54 | 66 | **0:38** **1:32** **2:31**, 100% | 1:36 2:31 4:19, 99% |
| Skip 1988 | 89 | 48 | **0:11** **1:21** **2:02**, 100% | **0:33** **1:08** **1:48**, 99% |
| Unnamed 1990 | 106 | 58 | **0:25** **1:12** **1:57**, 100% | 1:27 2:36 **3:43**, 100% |
| Mike (Ruping) 1990 | 276 | 48 | **0:12** **0:56** **2:05**, 100% | **0:32** **1:05** **1:37**, 100% |
| Nell 1993 | 105 | 74 | **0:13** **1:16** **1:57**, 100% | **0:44** **1:09** **2:46**, 100% |
| Owen 1994 | 174 | 67 | **0:12** **1:16** **2:10**, 100% | 1:24 2:14 **3:01**, 100% |
| Axel 1994 | 32 | almost dry | | |
| Zack 1995 | 166 | 97 | **0:18** **1:16** **2:28**, 100% | 1:19 2:22 4:25, 99% |
| Rumbia 2000 | 147 | 124 | **0:34** **1:58** **2:28**, 86% | 1:30 2:24 **3:08**, 61% |
| Kajiki 2001 | 185 | 56 | **0:12** **1:24** **2:20**, 100% | **0:43** **1:06** **2:19**, 100% |
| Roke 2005 | 7 | almost dry | | |
| Utor 2006 | 85 | 52 | **0:17** **1:12** **2:35**, 100% | **0:46** **1:11** **1:47**, 100% |
| Banyan 2011 | 166 | 253 | **0:21** **1:03** **2:28**, 100% | **0:36** **1:16** **2:29**, 100% |
| Haiyan (Yolanda) 2013 | 92 | 50 | **0:19** **1:13** **1:52**, 100% | **0:34** **1:07** **1:33**, 100% |
| Jangmi (Seniang) 2014 | 163 | 79 | **0:20** **0:58** **1:50**, 100% | **0:44** **1:08** **2:27**, 100% |
| Phanfone (Ursula) 2019 | 77 | 62 | **0:16** **1:10** **2:05**, 100% | **0:49** **1:30** **2:29**, 100% |
| Rai (Odette) 2021 | 143 | 65 | **0:28** **1:30** **2:57**, 100% | 1:16 3:01 5:13, 99% |
| Kalmaegi (Tino) 2025 | 183 | 123 | **0:28** **1:31** **3:01**, 99% | 1:37 2:55 5:39, 91% |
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
- **That map is a radar picture,** less reliable over towns and trees. [If a third of it is wrong](#if-the-flood-map-is-wrong), 5 of the 12 targets in the practice towns hold, not 9. It shows where water was likely, not how deep it stood on a street.
- **The calculated floods are plausible in size, not in place.** Held against the satellite map of Tino, the calculated flood picks the right streets hardly better than a coin toss: 0.54 in Talisay, 0.50 in Minglanilla, 0.46 in Naga, where 0.5 is chance and 1 is perfect. Project NOAH's 100-year map gets 0.61, 0.53 and 0.56.
- **Part of the tuning used the same map of Tino,** in the four practice towns: how much to trust each level of the hazard map, and how far water reaches from street to street. That is what the exam towns are for.
- The wind comes from ERA5, a weather model with cells of 25 km. Mactan airport measured 4 to 7 m/s that afternoon where ERA5 has 7.5. With the airport's wind the Minis could have flown. With ERA5's gusts [nobody could](#if-nobody-dares-to-fly-that-afternoon).
- Water keeps draining while the drones fly. The replay freezes it at the first take-off.
- **The signal** is worked out from hills alone. DJI gives the Matrice 30 [1.5 to 3 km in cities](https://enterprise.dji.com/matrice-30/specs), so 2 km over a town is at the edge of what it promises.
- Low cloud is not in the replay. A drone at 100 m has to see the ground.
- **Trees hide streets from above,** and the replay counts every street as seen when a drone passes over its square. An AI's map of the trees says that [3 of every 100 flooded pieces lie almost wholly under crowns](../sim/metro/README.md#what-trees-hide). No target of 99 in 100 holds for those.
- Nobody has measured how much water a person spots on a live picture. The replay assumes 90%, and finds the rest on the film.
- Charging in the field needs power. DJI's battery station for the Matrice 30 gives the batteries [525 W](https://store.dji.com/product/matrice-30-intelligent-battery-station), so every car needs a generator or a big inverter.

## Do it again

The floods and towns are in the repository, so the replays run in minutes. `sim/century/README.md` has the steps.

```
sh tools/build_core.sh
cd sim/century && python3 replay.py talisay tino 100 mix=0
```
