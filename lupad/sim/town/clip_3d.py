"""Houses, land use and trees of Metro Cebu out of the OpenStreetMap file of the Philippines.
usage: python3 clip_3d.py philippines-latest.osm.pbf cebu-3d.json.gz"""

import gzip, json, sys, time
import osmium

SRC, DST = sys.argv[1], sys.argv[2]
W, S, E, N = 123.72, 10.18, 124.06, 10.52
KEEP = (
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
t0 = time.time()
tags = lambda o: {k: o.tags[k] for k in KEEP if k in o.tags}
AREA = ("building", "landuse", "natural", "leisure", "man_made")
# relations first: which ways are the outer rings of a building or a piece of land
rel, need = [], {}
for r in osmium.FileProcessor(SRC, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter(*AREA)):
    if r.tags.get("type") != "multipolygon":
        continue
    m = [(x.ref, x.role) for x in r.members if x.type == "w"]
    rel.append((tags(r), m))
    for ref, _ in m:
        need[ref] = None
print("relations", len(rel), round(time.time() - t0), "s", flush=True)
ways, trees = [], []
fp = osmium.FileProcessor(SRC, osmium.osm.NODE | osmium.osm.WAY).with_locations("sparse_file_array," + sys.argv[3])
n = 0
for o in fp.with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)):
    n += 1
    a = any(k in o.tags for k in AREA)
    if not a and o.id not in need:
        continue
    nd = o.nodes
    try:
        p = nd[0].location
        lon, lat = p.lon, p.lat
    except Exception:
        continue
    if not (W <= lon <= E and S <= lat <= N):
        continue
    c = [(round(q.lon * 1e6), round(q.lat * 1e6)) for q in nd if q.location.valid()]
    if o.id in need:
        need[o.id] = c
    if a:
        ways.append((tags(o), c))
    if len(ways) % 100000 == 0:
        print(len(ways), "kept of", n, round(time.time() - t0), "s", flush=True)
print("ways", len(ways), "of", n, round(time.time() - t0), "s", flush=True)
rels = [(t, [(role, need[ref]) for ref, role in m]) for t, m in rel if m and all(need[ref] for ref, _ in m)]
json.dump(
    {"box": [W, S, E, N], "ways": ways, "relations": rels},
    gzip.open(DST + ".part", "wt", compresslevel=6),
    separators=(",", ":"),
)
import os

os.replace(DST + ".part", DST)
print("done", len(rels), "relations", round(time.time() - t0), "s", flush=True)
