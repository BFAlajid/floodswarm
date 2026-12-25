"""Read the clipped OSM file and save streets, rivers, coast and water as one pickle.

usage: python3 -I load_osm.py cebu-extract.osm.pbf osm.pkl
"""

import pickle
import sys
from collections import Counter

import osmium

SRC, DST = sys.argv[1], sys.argv[2]

# Streets a rescue truck or a person on foot would use. Footways inside malls,
# steps, private farm tracks and unbuilt roads are left out.
STREETS = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "living_street",
    "service",
    "pedestrian",
    "road",
    "motorway_link",
    "trunk_link",
    "primary_link",
    "secondary_link",
    "tertiary_link",
}

streets, rivers, coast, water = [], [], [], []
seen = Counter()
for w in osmium.FileProcessor(SRC, osmium.osm.NODE | osmium.osm.WAY).with_locations("flex_mem"):
    if not w.is_way():
        continue
    pts = [(n.location.lon, n.location.lat) for n in w.nodes if n.location.valid()]
    if len(pts) < 2:
        continue
    t = w.tags
    hw = t.get("highway")
    if hw:
        seen[hw] += 1
        if hw in STREETS and t.get("area") != "yes":
            streets.append(
                dict(
                    id=w.id,
                    kind=hw,
                    name=t.get("name"),
                    service=t.get("service"),
                    bridge=t.get("bridge"),
                    tunnel=t.get("tunnel"),
                    pts=pts,
                )
            )
    if t.get("waterway"):
        rivers.append(dict(id=w.id, kind=t.get("waterway"), name=t.get("name"), pts=pts))
    if t.get("natural") == "coastline":
        coast.append(pts)
    if t.get("natural") == "water" and pts[0] == pts[-1]:
        water.append(pts)

pickle.dump(dict(streets=streets, rivers=rivers, coast=coast, water=water), open(DST, "wb"))
print("highway tags:", seen.most_common(30))
print("streets", len(streets), "rivers", len(rivers), "coast ways", len(coast), "water", len(water))
