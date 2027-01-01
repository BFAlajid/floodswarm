# What comes next

**What only the field can tell**
- Does a real DJI controller take the file? [FIELD-TEST.md](FIELD-TEST.md) is half a day with one drone. Ask one office which drone and app it uses, and test that one first.
- How much water does a person spot on the live picture? The replay assumes 90% and says that 70% hardly matters. It has to be seen.
- The real pace of a DJI drone on a film flight.
- Whether the signal holds where the height map says so. Lupad knows the hills, not the trees and houses around the pilot.
- How long a crew needs to pack up, and how it keeps two chargers running in a car.
- What a real phone does with the page: the installed version, the downloaded file, a day in a pocket. Old Chrome versions and the iPhone's engine run it on a computer. That is not a phone.
- How hard it gusts above the hills in the hours after a typhoon. The records of Tino's afternoon disagree about whether a Matrice could fly at all.

**Without a drone**
- **Trees, in the app.** [Now it is known what they hide](SIMULATION.md#trees-hide-more-than-houses): a quarter of the streets' surface, and nearly all of 3 in 100 flooded streets. The map of every street under crowns exists (`sim/metro/trees.py`). Lupad should carry it, tell the crew where the film will show leaves, and put those streets on the list of what somebody has to look at from the road.
- **Crews that the water locks in.** In a replay a crew can stand on dry ground with flood on every road around it. Its drone finds what it can reach, and the car never gets out. That is what makes [the last streets of Talisay so late](TYPHOONS.md#the-cars-of-04-crossed-the-water). The first spots should be picked for the roads that stay open as well, and one more crew should be sent where nobody can drive to.
- **Where to keep the drones.** In [the replay of all Metro Cebu](../sim/metro/README.md) 12 drones from four places beat 48 from one. The four places were picked with the flood of Tino in hand. Which four are best when nobody knows the next flood? The hazard maps and the 41 calculated storms could answer that.
- **A second real flood map.** Everything about where water lies was learned from one storm and one satellite. None is published for Odette over Cebu. Free Sentinel-1 radar images are the place to look.
- **Reports before the first take-off.** The hazard map picks the flooded streets of Tino only a little better than chance. Calls from barangays would do more. The Plan tab can already put named barangays first. It should learn from the reports as it learns from marks.
- **Mandaue and other wide towns.** Four drones are too few. The Plan tab says so, but it does not yet say how many would do.
- **Getting a file into DJI Fly without fuss.** Today a crew copies it by hand over a cable. HOT's DroneTM does it from a phone app and [MavenBridge](https://docs.drone.hotosm.org/manuals/alternative-transfer/) from a computer. Lupad should do the same.
- Show the crew what the film has seen, square by square, as a carpet on the map.

**What would cut the time most**
- *Drones that hold in the wind.* On the afternoon after Tino a Mini 4 Pro stays on the ground.
- *More of them, not more batteries.* Five Matrice 30T meet every target in Talisay, and eight in Mandaue. In Minglanilla even with eight the last streets come 54 minutes too late. A fourth pair of batteries for each drone changes little.
- *A phone call.* Crews that hear from the start which roads are closed know nearly twice as much of Metro Cebu by the first evening. That costs nothing.
- *Reach.* In sight of the pilot part of the flooded streets is never seen, because the water also cuts the roads. That is a permit from CAAP, not code.

**Then**
- **An eye that knows water, in the app.** A small network guesses, a person confirms. [It is measured now](BRAIN.md#the-eye): taught on a flood in China it finds 44 of 47 flooded streets in Houston and sees water on 12 of 206 dry ones. With 50 photos of Houston among its lessons it is 46 and 1. So the next step needs no typhoon: photos of Cebu from above, on a dry day and after a downpour. The first place to look is [OpenDronePH](https://philsa.gov.ph/open-drone-ph/), the drone photos that the Philippine Space Agency collects. It is free and wants a registration. Whether it holds Cebu is not known here. The network runs on an ordinary laptop, seven photos a second.
- **A long leash, for offices with a permit.** A setting in the flight file lets a drone fly on when its remote loses it. [From one car park](BRAIN.md#all-of-metro-cebu) that finds the last 16 of 100 flooded streets of Metro Cebu, which nobody reaches today.
- Codes over LoRa radios (Meshtastic). The text parts already fit.
- Hand a finished area over to HOT's DroneTM, which turns drone photos into one big map. Lupad finds the water first, DroneTM maps the rest.

**Later**
- Other cities. An area pack needs that city's open files (streets, flood maps, heights, barangays) and a few minutes of computing.
- Live positions from drones that share them. That ends the guessing about the street under the drone.
- Drones that plan again in the air. [In the replays](BRAIN.md) they cut the time to 85 of 100 flooded streets by a third, as long as a person looks at the film or the eye has learned the town. It needs drones that carry a computer, and a permit.

**Not planned**
- Naming people, tracking people, or counting them for anything except a search that an office runs.
