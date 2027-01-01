# All of Metro Cebu, with every crew leaving from one place

The tables in [TYPHOONS.md](../../docs/TYPHOONS.md) take one town at a time and let every crew wait beside its first take-off spot. This asks the harder question. **One office, one car park, 13 cities and towns.** Typhoon Tino has just passed, it is 2 p.m. on 4 November 2025, and every drone leaves by car with a crew of two. When does the command post know which streets are under water?

The start here is the Provincial Capitol in Cebu City. [Any other place](#start-somewhere-else) is one line. Everything is a computer replay. **No crew drove and no drone flew.**

![Metro Cebu from the south on the first evening, with the crews on the road](metro.jpg)

**To look at it:** `python3 -m http.server -d sim/metro/site`, then open http://localhost:8000. It needs the internet for three.js and a typeface. The switch at the top left changes who decides where the drones fly: **a brain on every drone** ([BRAIN.md](../../docs/BRAIN.md)) or **Lupad's files**, in the same storm, from the same start, with the same bad luck. Light blue lines are the routes that the drones have in mind, thin white ones are two drones talking.

## What came out

Share of the flooded streets that the command post knows. Average of eight replays for each line, each with other bad luck. Matrice 30T, three battery pairs each, 2 km from the pilot.

| Drones | Cars leave from | 5 p.m., first day | 5 p.m., second day | ever |
|---|---|---|---|---|
| 4 | the Capitol | 11% | 40% | 58% |
| 12 | the Capitol | 17% | 70% | 81% |
| 24 | the Capitol | 24% | 81% | 84% |
| 48 | the Capitol | 34% | 83% | 84% |
| 12 | four places | **42%** | 85% | 92% |
| 24 | two places | 39% | 88% | 94% |
| 24 | four places | 55% | 93% | 99% |
| 48 | four places | 68% | 98% | over 99% |
| 24 | every crew is already at its first spot | 63% | 97% | 98% |

- **Where the crews wait matters more than how many drones there are.** 12 drones from four places know more by the first evening than 48 from one.
- **The water cuts the roads.** With every crew at the Capitol, 16 of every 100 flooded streets stay unknown, with 24 drones or with 48. No crew gets close enough to them, however long it drives.
- **A phone call is worth more than 24 drones.** Crews that know from the start which roads are closed find 44% by the first evening, not 24%. Another 24 drones bring 34%. From four places it is 61% and not 55%.
- **If nobody flies before 7 the next morning,** 24 drones from the Capitol know 70% by that evening, and 89% from four places.
- The four places: the Capitol, two in Talisay, one on each side of the water, and one in Consolacion. They were picked for the roads that Tino left open. Another storm closes others.

`results.json` has all 104 replays. No flight in any of them broke a safety rule. They were run again on 31 December 2026, after the planner had stopped [sending crews where no road goes](../../docs/TYPHOONS.md#the-cars-of-04-crossed-the-water), and every figure came out the same: a road leads to all 697 take-off spots of this map.

**And with a brain on every drone?** 24 drones from the Capitol know 28% by the first evening and 97% by the second, and in the end almost every street, because such a drone may fly on where its remote has no signal. From four places it is 67% by the first evening. [The table](../../docs/BRAIN.md#all-of-metro-cebu) has 12 and 48 drones too. No drone carries such a computer today, and flying out of reach of the pilot needs a permit.

## What is measured, guessed and made up

- **Measured.** Where the water stood, by a radar satellite: 257 km of streets. 5,400 km of streets, the coast and the names, from OpenStreetMap. Hills, wind and rain of every hour.
- **Guessed by an AI from satellite photos.** 976,000 houses and how high they are, from Google's Open Buildings. Held against 1,644 houses whose height the open map knows, Google is 5 m off on average. The trees, from the canopy map of Meta and the World Resources Institute. Held against 36 places by eye, all 8 crowns that are plain to see are on it, and 5 of the 18 that it names looked open.
- **Made up.** Cars drive 18 km/h on every road. That was checked by hand against the usual driving times that Google Maps gives from one start to 14 places, and lies inside their range for all 14. The times are not in here, because Google's terms do not allow copying them. The water stays where the satellite saw it, and no car drives through it.
- **Taken for granted.** Written leave to fly near the airport and 2 km from the pilot. Nobody has asked for it.
- **Left out.** Olango and the other islands without a bridge: 31 flooded pieces of street that need a boat. The 3 in 100 flooded streets where Lupad lets no drone fly, beside towers and power lines or behind a hill.

### What trees hide

Of all streets 71% of the surface is open to the sky, of the flooded ones 84%. They lie in the plain, where fewer trees stand. **3 of every 100 flooded pieces lie almost wholly under crowns**: a drone passes over them and sees leaves. The replay does not know that and counts them as seen. `trees.py` works it out.

## Do it again

`python3 sim/metro/run.py` makes the table from the map in `data/`. It needs gcc, numpy and nothing else, and about 25 minutes on four cores.

The map and the page come from open files that are too big for this repository. [SOURCES.md](../../docs/SOURCES.md) names them.

```
python3 sim/metro/streets.py        # streets in pieces of 50 m, flood levels, towns, what the satellite saw
python3 sim/metro/map.py            # the map of the planner
python3 sim/metro/houses.py         # Google's houses and heights
python3 sim/metro/trees.py          # Meta's trees
python3 sim/metro/run.py            # the replays
python3 sim/metro/page/paint.py     # the ground of the page
python3 sim/metro/page/pack.py      # the page, into site/
```

`clip.py` cuts the open map of the Philippines first. `tale.c` is the replay of `core/century.c` that also writes down every drive and every flight, for the page, and `sim/brain/tale.c` does it for the brains. `python3 sim/metro/page/pack.py stories page` is enough when only the replays have changed: about ten minutes on two cores.

### Start somewhere else

`PLACES` in `run.py`, in metres on the map. (0, 0) is 561800 E, 1110600 N in UTM zone 51N. For one replay:

```
build/metro/century build/metro/metro.raw build/metro/metro_tino.bin 101 1 mix=0 airport=1 hours=58 info=1 drones=24 hallx=36063 hally=30001
```

In the app it is on the Plan tab: "All cars start at one place". For the 3D page, `MINE=my.json python3 sim/metro/page/pack.py stories page` packs a second one with your own place in it. The head of `pack.py` says what `my.json` holds. Keep it out of the repository if the place is your home.
