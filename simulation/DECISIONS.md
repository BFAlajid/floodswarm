# Decision log of the first simulation, 24 December 2026

## Data
1. Sources: OpenStreetMap by way of Geofabrik, and Project NOAH's flood areas. A ready-made bundle on Zenodo (floodnet-data-v1) is restricted by its owner and was not used.
2. NOAH's 5-year and 25-year files have no data over central Cebu City and most of Mandaue. Blank there does not mean dry. Only the 100-year file covers the whole city, so the simulation uses that one, raised by the smaller floods where they show more water.
3. A street piece is wet when at least about 10 m of it touches a flood area. Bridges count as dry, because NOAH maps the river below.
4. The study box is 12 km wide and 14 km tall: Basak in the south to Bacayan in the north, Mandaue in the east. Mactan is left out.
5. PhilSA's flood maps show nothing at all over Metro Cebu, so they cannot check anything here. The EOS-RS map can.
6. The check against Tino uses NDRRMC situation report no. 14 and press reports.

## Simulation
7. A drone photographs one 100 m square at a time. Every street piece in the square gets a level and a time.
8. Four launch points on dry streets, three drones each: Basak, Sambag, Talamban, Mandaue Centro.
9. A right-angle turn costs 2 seconds. A battery lasts 25 minutes and a swap takes 5.
10. One 200-byte radio message per drone every 5 seconds, 1.2 km range. This is faster than the test on real drones in Zurich, which sent one every 15 or 30 seconds. Both of its settings were tested separately.
11. A mission lasts 3 hours, because 12 drones cannot cover this box in one.
12. Each strategy was tuned on practice seeds that are never used in the race.

## Strategies
13. Fixed zones, nearest gap and bidding were in the plan from the start.
14. Careful bidding came later. It is bidding plus two habits. A drone copies the ground crew's map while its battery is swapped, and it stays nearer its own slice when few messages arrive. Neither habit uses radio time.
15. Tried and dropped, because they gained almost nothing on practice seeds:
    - A list of finished blocks inside every message: 0.06 points.
    - Squares near rivers first: no gain on deep water.
    - "Own slice first, then help": replaced by careful bidding.

## What counts as "holds up", written before the race was run
Main number: flooded street pieces that ground crews know about at 120 minutes. A drone's map reaches a ground crew by radio near a launch point, or by cable when the drone lands. Pairs share a seed, so luck is equal. Intervals are 95%.

- Holds: a swarm with no central brain finds more than fixed zones, and the whole interval is above zero.
- Ties: the interval includes zero.
- Falls apart: it finds less than fixed zones, and the whole interval is below zero.

The result is in the README and in `results/verdict.csv`. Careful bidding holds in all 8 setups with crashes. Bidding holds in 7 of those 8: it fails with 3 crashes when 90% of the messages are lost.

## Harder tests
16. A tougher rival: fixed zones where ground crews hand a missing drone's slice to its neighbours. Careful bidding still leads by 3.7 points with 3 crashes and 4.5 with 6.
17. Two other parts of Metro Cebu, run once, after every setting was fixed. With 6 crashes the lead repeats in both. With 3 crashes it is 1.6 points in the south and a tie in the north.
18. A second simulator for fixed zones, written from the rules and not from the C code. It lands within about 2 points.
19. The browser build and the native build fly the same missions: 72 checked, 0 differ.

## Mistakes that were found and fixed
20. The first careful bidding looked at the share of missed messages. It did not help when messages were sent rarely. The backtests showed that, so the rule was changed and tuned again on practice seeds. The three strategies of the plan were not touched: their 3,600 race results are the same before and after.
21. Two settings shared one slot in memory, which would have moved a launch point. The main results were not affected.
22. The counter for needless trips missed squares caught on the way to another square.

## What it leaves out
23. Wind, rain on the lens, wires, other aircraft, wrong readings and moving water. Every photo reads the water right.
24. Small drones cannot fly in the storm itself. The simulation starts when they can.
