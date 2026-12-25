"""Clip the Philippines OSM file to Metro Cebu. Runs once, on the PC's Linux side.

usage: python3 -I clip_osm.py philippines-latest.osm.pbf cebu-extract.osm.pbf

Keeps streets, rivers, coast, water and admin boundaries that touch the box,
with every node and way they refer to.
"""

import sys
import time

import osmium

SRC, DST = sys.argv[1], sys.argv[2]
W, S, E, N = 123.70, 10.18, 124.06, 10.58
KEYS = ("highway", "waterway", "natural", "boundary", "bridge")


def inside(way):
    for n in way.nodes:
        if n.location.valid() and W <= n.location.lon <= E and S <= n.location.lat <= N:
            return True
    return False


def wanted(tags):
    if "highway" in tags or "waterway" in tags:
        return True
    return tags.get("natural") in ("coastline", "water")


t0 = time.time()
way_ids, kept = set(), []
fp = (
    osmium.FileProcessor(SRC, osmium.osm.NODE | osmium.osm.WAY)
    .with_locations("sparse_file_array,/tmp/nodes.idx")
    .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
)
for w in fp:
    if inside(w):
        way_ids.add(w.id)
        if wanted(w.tags):
            kept.append(w.id)
print("ways in box", len(way_ids), "wanted", len(kept), round(time.time() - t0), "s", flush=True)

rels = []
for r in osmium.FileProcessor(SRC, osmium.osm.RELATION):
    if r.tags.get("boundary") == "administrative" or r.tags.get("natural") == "water":
        if any(m.type == "w" and m.ref in way_ids for m in r.members):
            rels.append((r.id, r.tags.get("admin_level"), r.tags.get("name")))
print("relations", len(rels), round(time.time() - t0), "s", flush=True)

keep_w, keep_r = set(kept), {r[0] for r in rels}
with osmium.BackReferenceWriter(DST, ref_src=SRC, overwrite=True, relation_depth=1) as out:
    for o in osmium.FileProcessor(SRC, osmium.osm.WAY | osmium.osm.RELATION):
        if o.is_way() and o.id in keep_w or o.is_relation() and o.id in keep_r:
            out.add(o)
print("done", round(time.time() - t0), "s", flush=True)
