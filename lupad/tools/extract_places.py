"""Pull what a drone crew needs from OpenStreetMap: obstacles, the airport, open take-off spots and helpful places.

usage: python3 extract_places.py 1 philippines-latest.osm.pbf work.pkl
       python3 extract_places.py 2 philippines-latest.osm.pbf work.pkl places.json
Two passes, about a minute each, on any computer with pyosmium. Map data (c) OpenStreetMap contributors, ODbL.
"""

import json, pickle, sys, time
import osmium

BOX = 123.70, 10.12, 124.08, 10.60  # west, south, east, north
KEYS = (
    "building:levels",
    "height",
    "power",
    "man_made",
    "aeroway",
    "leisure",
    "amenity",
    "place",
    "landuse",
    "emergency",
)
SAVE = KEYS + ("building", "name", "voltage", "sport", "surface", "access", "icao", "tower:type", "operator")
KEEP = {
    "man_made": {"tower", "mast", "chimney", "water_tower", "communications_tower", "crane", "silo"},
    "power": {"line", "tower", "portal", "minor_line"},
    "aeroway": {"runway", "aerodrome", "helipad", "heliport"},
    "leisure": {"pitch", "park", "playground", "stadium", "track", "sports_centre", "common"},
    "amenity": {
        "school",
        "townhall",
        "community_centre",
        "hospital",
        "clinic",
        "fire_station",
        "police",
        "parking",
        "marketplace",
        "university",
        "college",
        "social_facility",
        "bus_station",
        "ferry_terminal",
    },
    "landuse": {"recreation_ground", "grass", "meadow", "village_green"},
    "place": {"city", "town", "village", "suburb", "neighbourhood", "quarter", "hamlet"},
    "emergency": {"assembly_point", "ambulance_station", "disaster_response", "siren"},
}


def num(v):
    try:
        return float(str(v).lower().replace("m", "").split(";")[0].strip())
    except ValueError:
        return 0.0


def wanted(t):
    if max(num(t.get("height", "")), 3.2 * num(t.get("building:levels", ""))) >= 25:
        return True
    return any(t.get(k) in v for k, v in KEEP.items())


def inside(x, y):
    return BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3]


t0 = time.time()
if sys.argv[1] == "1":
    nodes, ways = [], []
    for o in osmium.FileProcessor(sys.argv[2], osmium.osm.NODE | osmium.osm.WAY).with_filter(
        osmium.filter.KeyFilter(*KEYS)
    ):
        if not wanted(o.tags):
            continue
        t = {a.k: a.v for a in o.tags if a.k in SAVE}
        if o.is_node():
            if inside(o.lon, o.lat):
                nodes.append((o.id, t, [[round(o.lon, 6), round(o.lat, 6)]]))
        else:
            ways.append((o.id, t, [n.ref for n in o.nodes]))
    pickle.dump((nodes, ways), open(sys.argv[3], "wb"))
    print("nodes", len(nodes), "ways, whole country", len(ways), round(time.time() - t0), "s")
else:
    nodes, ways = pickle.load(open(sys.argv[3], "rb"))
    ids = {r for _, _, g in ways for r in g}
    at = {}
    for n in osmium.FileProcessor(sys.argv[2], osmium.osm.NODE).with_filter(osmium.filter.IdFilter(ids)):
        if inside(n.lon, n.lat):
            at[n.id] = [round(n.lon, 6), round(n.lat, 6)]
    out = [dict(k="n", id=i, t=t, g=g) for i, t, g in nodes]
    for i, t, g in ways:
        g = [at[r] for r in g if r in at]
        if g:
            out.append(dict(k="w", id=i, t=t, g=g))
    json.dump(out, open(sys.argv[4], "w"))
    print("kept", len(out), round(time.time() - t0), "s")
