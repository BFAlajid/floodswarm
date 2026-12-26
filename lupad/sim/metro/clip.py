"""All of Metro Cebu, 13 cities and towns from Carcar to Danao, out of the OpenStreetMap file of the Philippines.

usage: python3 sim/metro/clip.py 1 philippines-latest.osm.pbf work            relations: which ways are rings of houses, land and water
       python3 sim/metro/clip.py 2 philippines-latest.osm.pbf work            streets, rivers, coast, places, houses, trees
       python3 sim/metro/clip.py 3 philippines-latest.osm.pbf work out.json.gz   the rings, and all of it into one file
Each step takes about two minutes on any computer with pyosmium. Map data (c) OpenStreetMap contributors, ODbL.
"""

import gzip, json, os, pickle, sys, time
import osmium

BOX = 123.54, 10.03, 124.22, 10.64  # west, south, east, north
STREETS = set(
    "motorway trunk primary secondary tertiary unclassified residential living_street service pedestrian road motorway_link trunk_link primary_link secondary_link tertiary_link".split()
)
AREA = ("building", "landuse", "natural", "leisure", "man_made")
LOOK = (
    "building",
    "building:levels",
    "height",
    "landuse",
    "natural",
    "leisure",
    "man_made",
    "amenity",
    "tourism",
    "bridge",
    "roof:shape",
    "roof:colour",
    "building:material",
)
SAVE = (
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
    "building",
    "name",
    "voltage",
    "sport",
    "surface",
    "access",
    "icao",
    "tower:type",
    "operator",
)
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
W, S, E, N = BOX
inside = lambda x, y: W <= x <= E and S <= y <= N


def num(v):
    try:
        return float(str(v).lower().replace("m", "").split(";")[0].strip())
    except ValueError:
        return 0.0


def wanted(t):
    return max(num(t.get("height", "")), 3.2 * num(t.get("building:levels", ""))) >= 25 or any(
        t.get(k) in v for k, v in KEEP.items()
    )


step, SRC, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
t0 = time.time()
if step == "1":
    rel, need = [], set()
    for r in osmium.FileProcessor(SRC, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter(*AREA)):
        if r.tags.get("type") == "multipolygon":
            m = [(x.ref, x.role) for x in r.members if x.type == "w"]
            rel.append((r.id, {k: r.tags[k] for k in LOOK if k in r.tags}, m))
            need.update(a for a, _ in m)
    pickle.dump((rel, need), open(WORK + "/rel.pkl", "wb"))
    print("relations", len(rel), "their ways", len(need), round(time.time() - t0), "s")
elif step == "2":
    rel, need = pickle.load(open(WORK + "/rel.pkl", "rb"))
    o = dict(streets=[], rivers=[], coast=[], water=[], places=[], ways=[], ring={})
    n = 0
    keys = osmium.filter.KeyFilter(
        "highway",
        "waterway",
        "natural",
        "building",
        "landuse",
        "leisure",
        "man_made",
        "amenity",
        "power",
        "aeroway",
        "emergency",
        "place",
    )
    for w in (
        osmium.FileProcessor(SRC, osmium.osm.NODE | osmium.osm.WAY)
        .with_locations("sparse_file_array," + WORK + "/nodes.idx")
        .with_filter(keys)
    ):
        n += 1
        if w.is_node():
            if inside(w.lon, w.lat):
                t = {a.k: a.v for a in w.tags if a.k in SAVE}
                if wanted(t):
                    o["places"].append(dict(k="n", id=w.id, t=t, g=[[round(w.lon, 6), round(w.lat, 6)]]))
                if w.tags.get("natural") == "tree":
                    o["ways"].append([{"natural": "tree"}, [[round(w.lon * 1e6), round(w.lat * 1e6)]]])
            continue
        nd = w.nodes
        try:
            a = nd[0].location
            b = nd[-1].location
            if not (inside(a.lon, a.lat) or inside(b.lon, b.lat)):
                continue
        except Exception:
            continue
        g = [(q.location.lon, q.location.lat) for q in nd if q.location.valid()]
        t = w.tags
        hw = t.get("highway")
        if len(g) > 1:
            if hw in STREETS and t.get("area") != "yes":
                o["streets"].append(
                    dict(
                        id=w.id,
                        kind=hw,
                        name=t.get("name"),
                        service=t.get("service"),
                        bridge=t.get("bridge"),
                        tunnel=t.get("tunnel"),
                        oneway=t.get("oneway"),
                        maxspeed=t.get("maxspeed"),
                        surface=t.get("surface"),
                        pts=[(round(x, 7), round(y, 7)) for x, y in g],
                    )
                )
            if t.get("waterway"):
                o["rivers"].append(
                    dict(
                        id=w.id,
                        kind=t.get("waterway"),
                        name=t.get("name"),
                        pts=[(round(x, 6), round(y, 6)) for x, y in g],
                    )
                )
            if t.get("natural") == "coastline":
                o["coast"].append([(round(x, 6), round(y, 6)) for x, y in g])
            if t.get("natural") == "water" and g[0] == g[-1]:
                o["water"].append([(round(x, 6), round(y, 6)) for x, y in g])
        s = {a.k: a.v for a in t if a.k in SAVE}
        if wanted(s):
            o["places"].append(dict(k="w", id=w.id, t=s, g=[[round(x, 6), round(y, 6)] for x, y in g]))
        if any(k in t for k in AREA):
            o["ways"].append([{k: t[k] for k in LOOK if k in t}, [[round(x * 1e6), round(y * 1e6)] for x, y in g]])
    pickle.dump(o, open(WORK + "/o.pkl", "wb"))
    print({k: len(v) for k, v in o.items()}, "looked at", n, round(time.time() - t0), "s")
else:
    rel, need = pickle.load(open(WORK + "/rel.pkl", "rb"))
    o = pickle.load(open(WORK + "/o.pkl", "rb"))
    ring = {}
    for w in (
        osmium.FileProcessor(SRC, osmium.osm.NODE | osmium.osm.WAY)
        .with_locations("sparse_file_array," + WORK + "/nodes2.idx")
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(osmium.filter.IdFilter(need))
    ):
        try:
            a = w.nodes[0].location
            if inside(a.lon, a.lat):
                ring[w.id] = [
                    [round(q.location.lon * 1e6), round(q.location.lat * 1e6)] for q in w.nodes if q.location.valid()
                ]
        except Exception:
            pass
    o["relations"] = [[t, [[role, ring[a]] for a, role in m]] for _, t, m in rel if m and all(a in ring for a, _ in m)]
    del o["ring"]
    o["box"] = BOX
    with gzip.open(sys.argv[4] + ".part", "wt", compresslevel=6) as f:
        json.dump(o, f, separators=(",", ":"))
    os.replace(sys.argv[4] + ".part", sys.argv[4])
    print(
        "rings",
        len(ring),
        "relations",
        len(o["relations"]),
        os.path.getsize(sys.argv[4]) // 1024,
        "KB",
        round(time.time() - t0),
        "s",
    )
