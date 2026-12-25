"""Hold every value in the DJI files against DJI's own published tables and sample files: known field, right type, allowed value.
python3 test/dji_spec.py <folder with .kmz files>       docs/SOURCES.md says where DJI's tables and samples come from"""

import math, os, re, sys, zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

src = Path(sys.argv[1])
SOURCES = Path(os.environ.get("SOURCES", Path(__file__).resolve().parent.parent / "sources"))
docs = SOURCES / "dji-docs/docs/en/60.api-reference/00.dji-wpml"
samples = SOURCES / "dji-sample/kmz"
W = "{http://www.dji.com/wpmz/1.0.2}"
K = "{http://www.opengis.net/kml/2.2}"
ROWS = defaultdict(list)  # field -> what each table says about it
for p in sorted(docs.glob("*.md")):
    head = None
    for l in p.read_text().splitlines():
        if not l.startswith("|"):
            head = None
            continue
        c = [x.strip() for x in l.strip("|").split("|")]
        if head is None:
            head = [x.lower() for x in c]
            continue
        if set("".join(c)) <= set("-: ") or not c[0].startswith("wpml:"):
            continue
        at = lambda *n: next((c[i] for i, h in enumerate(head) if i < len(c) and any(x in h for x in n)), "")
        ROWS[re.match(r"wpml:(\w+)", c[0]).group(1)].append(
            dict(page=p.stem, type=at("type").lower(), value=at("value"), need=at("required"), models=at("support"))
        )


def fits(row, v):
    """Does this value fit what one table says? None when the table does not say."""
    t, say = row["type"], re.sub(r"\*\s*Note.*", "", row["value"])
    number = re.fullmatch(r"-?\d+(\.\d+)?", v)
    if "bool" in t:
        return v in ("0", "1")
    if "enum" in t or re.search(r"`\w+`", say):
        words = set(re.findall(r"`(\w+)`", say)) | set(re.findall(r"(?:^|<br/?>|\s)(\w+)\s*:", say))
        return all(x in words for x in v.split(",")) if words else None
    if "int" in t and not re.fullmatch(r"-?\d+", v):
        return False
    if ("float" in t or "double" in t) and not number:
        return False
    r = re.search(r"([\[(])\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)?[^\])]*([\])])", say)
    if r and number:
        lo, hi, x = float(r[2]), float(r[3]) if r[3] else None, float(v)
        return (x >= lo if r[1] == "[" else x > lo) and (hi is None or (x <= hi if r[4] == "]" else x < hi))
    return True if number or not say or say == "-" else None


# values in DJI's own sample files. They use a few that its text leaves out, such as a cut corner of 0 m at a stop
SAMPLE = defaultdict(set)
for p in [*samples.glob("*/wpmz/*.kml"), *samples.glob("*/wpmz/*.wpml")]:
    for e in ET.parse(p).getroot().iter():
        if "wpmz" in e.tag and not len(e):
            SAMPLE[e.tag.split("}")[1]].add((e.text or "").strip())
ANY = {"duration", "distance"}  # sums for the whole route, any number
# DJI Fly's own words, as written by the open tools whose files have flown on Mini, Air and Mavic drones
FLY = {("actionGroupMode", "parallel"), ("gimbalHeadingYawBase", "aircraft")}
files = checked = legs = 0
short, long, turns = 1e9, 0, 0
bad, unsure, seen = defaultdict(int), defaultdict(set), set()
for f in sorted(src.glob("*.kmz")):
    z = zipfile.ZipFile(f)
    files += 1
    # DJI refuses points closer than 0.5 m to each other, legs over 5 km, and legs shorter than the turns at their two ends (sdk-forum.dji.net: TRAJ_DAMP_DIS_OUT_OF_RANGE). DJI Fly stops at 2 km
    p = [
        [float(v) for v in m.find(K + "Point/" + K + "coordinates").text.split(",")[:2]]
        + [float(m.find(W + "executeHeight").text), float(next(m.iter(W + "waypointTurnDampingDist")).text)]
        for m in ET.fromstring(z.read("wpmz/waylines.wpml")).iter(K + "Placemark")
    ]
    if len(p) < 2:
        bad["fewer than two points"] += 1
    for a, b in zip(p, p[1:]):
        flat = math.hypot((b[0] - a[0]) * 111320 * math.cos(math.radians(a[1])), (b[1] - a[1]) * 110600)
        space = math.hypot(flat, b[2] - a[2])
        legs, short, long, turns = (
            legs + 1,
            min(short, space),
            max(long, space),
            max(turns, (a[3] + b[3]) / max(flat, 0.01)),
        )
        if space < 0.6:
            bad["two points closer than 0.6 m"] += 1
        if space > 1999:
            bad["a leg over 1999 m"] += 1
        if a[3] + b[3] > flat:
            bad["the turns of a leg are longer than the leg"] += 1
    for part in ("template.kml", "waylines.wpml"):
        r = ET.fromstring(z.read(f"wpmz/{part}"))
        fly = b"<wpml:author>fly</wpml:author>" in z.read("wpmz/template.kml")
        for e in r.iter():
            if not e.tag.startswith(W) or len(e):
                continue
            n, v = e.tag[len(W) :], (e.text or "").strip()
            seen.add(n)
            if v in SAMPLE[n] or (n in ANY and SAMPLE[n] and float(v) > 0) or (fly and (n, v) in FLY):
                checked += 1
                continue
            rows = [
                x for x in ROWS[n] if ("template" in part) == ("template" in x["page"]) or "common" in x["page"]
            ] or ROWS[n]
            if not rows:
                bad[f"{part}: {n} = {v} is neither in DJI's tables nor in its samples"] += 1
                continue
            got = [fits(x, v) for x in rows]
            checked += 1
            if not any(g is True for g in got):
                if any(g is None for g in got):
                    unsure[n].add(v)
                else:
                    bad[f"{part}: {n} = {v}, but DJI allows {rows[0]['value'][:90]}"] += 1
print(
    f"{files} files, {checked:,} values of {len(seen)} fields held against DJI's tables: {sum(bad.values())} do not fit"
)
print(
    f"{legs:,} legs, {short:.1f} to {long:.0f} m in space. The turns at both ends take {100 * turns:.0f}% of a leg at most"
)
for k, n in list(bad.items())[:20]:
    print("  ", n, "x", k)
for k, v in unsure.items():
    print("   the table does not say what is allowed:", k, sorted(v)[:4])
sys.exit(bool(bad))
