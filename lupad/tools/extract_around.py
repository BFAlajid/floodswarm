"""Pull the roads, rivers and town names around the planning areas out of an OpenStreetMap file, for the faded map beyond their edges.

usage: python3 extract_around.py 1 philippines-latest.osm.pbf work.pkl
       python3 extract_around.py 2 philippines-latest.osm.pbf work.pkl around.json
Two passes on any computer with pyosmium. Map data (c) OpenStreetMap contributors, ODbL.
"""

import json, pickle, sys, time
import osmium

BOX = 123.40, 9.98, 124.36, 10.86  # west, south, east, north: main roads and rivers
NEAR = 123.60, 10.08, 124.12, 10.68  # small streets only this close to the planning areas
ROAD = {
    "motorway": 0,
    "trunk": 0,
    "primary": 0,
    "secondary": 1,
    "tertiary": 2,
    "unclassified": 3,
    "residential": 3,
    "living_street": 3,
}
inside = lambda b, x, y: b[0] <= x <= b[2] and b[1] <= y <= b[3]
t0 = time.time()
if sys.argv[1] == "1":
    ways, towns = [], []
    for o in osmium.FileProcessor(sys.argv[2], osmium.osm.NODE | osmium.osm.WAY).with_filter(
        osmium.filter.KeyFilter("highway", "waterway", "place")
    ):
        if o.is_node():
            if o.tags.get("place") in ("city", "town") and inside(BOX, o.lon, o.lat):
                towns.append([o.tags.get("name", ""), round(o.lon, 5), round(o.lat, 5)])
        elif o.tags.get("highway") in ROAD:
            ways.append((ROAD[o.tags["highway"]], "", [n.ref for n in o.nodes]))
        elif o.tags.get("waterway") == "river":
            ways.append((9, o.tags.get("name", ""), [n.ref for n in o.nodes]))
    pickle.dump((ways, towns), open(sys.argv[3], "wb"))
    print("ways, whole country", len(ways), "towns here", len(towns), round(time.time() - t0), "s")
else:
    ways, towns = pickle.load(open(sys.argv[3], "rb"))
    at = {}
    for n in osmium.FileProcessor(sys.argv[2], osmium.osm.NODE).with_filter(
        osmium.filter.IdFilter({r for _, _, g in ways for r in g})
    ):
        if inside(BOX, n.lon, n.lat):
            at[n.id] = [round(n.lon, 5), round(n.lat, 5)]
    out = [[k, name, [at[r] for r in g if r in at]] for k, name, g in ways]
    out = [w for w in out if len(w[2]) > 1 and (w[0] != 3 or any(inside(NEAR, *p) for p in w[2]))]
    json.dump({"ways": out, "towns": towns}, open(sys.argv[4], "w"), separators=(",", ":"))
    print("kept", len(out), "ways", round(time.time() - t0), "s")
