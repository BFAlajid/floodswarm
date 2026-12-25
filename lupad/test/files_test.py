"""Check every exported file against the makers' formats.   python3 test/files_test.py <flights folder>       docs/SOURCES.md says where DJI's tables and samples come from"""

import csv, json, math, os, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

src = Path(sys.argv[1])
dji = Path(os.environ.get("SOURCES", Path(__file__).resolve().parent.parent / "sources"))
bad = []
W = "{http://www.dji.com/wpmz/1.0.2}"
K = "{http://www.opengis.net/kml/2.2}"


def ok(c, *a):
    bad.append(a) if not c else None
    (print("FAIL", *a) if len(bad) < 15 else None) if not c else None


name = lambda e: e.tag.split("}")[1]
spec = "\n".join(p.read_text() for p in (dji / "dji-docs/docs/en/60.api-reference/00.dji-wpml").glob("*.md"))
known = set(re.findall(r"wpml:([A-Za-z]+)", spec))
sample = {
    f: ET.fromstring(
        zipfile.ZipFile(p).read(f"wpmz/{f}")
        if p.suffix == ".kmz"
        else (p / "wpmz" / f).read_bytes().replace(b"wpmz/1.0.0", b"wpmz/1.0.2")
    )
    for f in ("template.kml", "waylines.wpml")
    for p in [dji / "dji-sample/kmz/waypointsample"]
}
known |= {
    name(e) for r in sample.values() for e in r.iter() if e.tag.startswith(W)
}  # DJI's own samples use a few fields that its text leaves out
flights = json.load(open(src / "flights.json"))
points = photos = films = 0


def before(root, tag, first, second):  # keep the order DJI's own files use
    for e in root.iter(tag):
        n = [name(c) for c in e]
        if first in n and second in n:
            ok(n.index(first) < n.index(second), "order", first, second)


for f in flights:
    film, shots = f["film"], 0 if f["film"] else f["photos"]
    fly = f["model"].startswith(("mini", "air", "mavic"))
    z = zipfile.ZipFile(src / f"{f['name']}.kmz")
    ok(z.namelist() == ["wpmz/template.kml", "wpmz/waylines.wpml"], f["name"], z.namelist())
    ok(all(i.compress_type in (0, 8) for i in z.infolist()), "zip method")
    for part in ("template.kml", "waylines.wpml"):
        r = ET.fromstring(z.read(f"wpmz/{part}"))
        used = {name(e) for e in r.iter() if e.tag.startswith(W)}
        ok(used <= known, part, "unknown fields", used - known)
        ok(
            {name(e) for e in r.find(f"{K}Document/{W}missionConfig")}
            >= {name(e) for e in sample[part].find(f"{K}Document/{W}missionConfig")}
            - {"droneInfo", "payloadInfo"}
            - ({"takeOffSecurityHeight"} if fly else set()),
            part,
            "missing config",
        )
        if fly:
            ok("takeOffSecurityHeight" not in used and "fileSuffix" not in used, part, "a field DJI Fly does not write")
        if fly and part == "template.kml":
            ok(
                r.find(f".//{K}Folder") is None and r.find(f"{K}Document/{W}author").text == "fly",
                part,
                "DJI Fly's own template is short",
            )
            continue
        sp, mp = sample[part].find(f".//{K}Placemark"), r.findall(f".//{K}Placemark")
        need = {name(e) for e in sp}
        ok(
            all(need <= {name(e) for e in p} | {"useGlobalTurnParam"} for p in mp),
            part,
            "missing point fields",
            need - {name(e) for e in mp[1]},
        )
        ok([int(p.find(f"{W}index").text) for p in mp] == list(range(len(mp))), part, "index")
        for a, b in (
            ("Point", "index"),
            ("index", "executeHeight"),
            ("executeHeight", "waypointSpeed"),
            ("waypointSpeed", "waypointHeadingParam"),
            ("waypointHeadingParam", "waypointTurnParam"),
        ):
            before(r, f"{K}Placemark", a, b)
        ids = [int(e.text) for e in r.iter(f"{W}actionGroupId")]
        ok(ids == list(range(len(ids))), part, "group ids")
        funcs = [e.text for e in r.iter(f"{W}actionActuatorFunc")]
        ok(funcs.count("takePhoto") == shots and funcs[0] == "gimbalRotate", part, "actions")
        rec = [[e.text for e in p.iter(f"{W}actionActuatorFunc")] for p in mp]
        want = film and not fly
        ok(
            funcs.count("startRecord") == funcs.count("stopRecord") == int(want)
            and (not want or ("startRecord" in rec[0] and "stopRecord" in rec[-1])),
            part,
            "recording",
        )
        c = r.find(f"{K}Document/{W}missionConfig")
        v = lambda t: float(c.find(W + t).text)
        ok(
            (fly or 1.2 <= v("takeOffSecurityHeight") <= 1500)
            and 0 < v("globalTransitionalSpeed") <= 15
            and v("globalRTHHeight") >= f["home"] - 0.01,
            "config values",
        )
        prev = None
        damp = [float(e.text) for e in r.iter(f"{W}waypointTurnDampingDist")]
        turn = [e.text for e in r.iter(f"{W}waypointTurnMode")]
        xy = [tuple(map(float, p.find(f"{K}Point/{K}coordinates").text.split(","))) for p in mp]
        m = [
            math.hypot((b[0] - a[0]) * 111320 * math.cos(math.radians(a[1])), (b[1] - a[1]) * 110574)
            for a, b in zip(xy, xy[1:])
        ]
        ok(all(x < 2000 for x in m), "leg too long", max(m))
        up = [
            float(p.find(f"{W}executeHeight").text)
            for p in r.iter(f"{K}Placemark")
            if p.find(f"{W}executeHeight") is not None
        ]
        ok(
            all(math.hypot(x, b - a) > 0.6 for x, a, b in zip(m, up, up[1:])) if up else True,
            "points on top of each other",
            min(m),
        )
        ok(all(damp[i] + damp[i + 1] < m[i] for i in range(len(m))), "corner cuts overlap")
        ok(
            all((t.startswith("toPointAndPass")) == (d > 0) for t, d in zip(turn, damp)) and any(damp) != f["halts"],
            "turn mode and distance",
        )
        points += len(mp)
        photos += shots
    rows = list(csv.reader(open(src / f"{f['name']}.csv")))
    ok(len(rows[0]) == 46 and all(len(x) == 46 for x in rows), "litchi columns", len(rows[0]), {len(x) for x in rows})
    ok(sum("1" == x[c] for x in rows[1:] for c in range(8, 38, 2)) == shots, "litchi photos")
    ok(len(rows) - 1 == len(f["points"]), "litchi rows")
    # a climb on the spot, with no room to start it earlier: the drone stops there
    flat = [
        math.hypot(
            (float(b[1]) - float(a[1])) * 111320 * math.cos(math.radians(float(a[0]))),
            (float(b[0]) - float(a[0])) * 110574,
        )
        for a, b in zip(rows[1:], rows[2:])
    ]
    close = [min([9, *flat[max(0, i - 1) : i + 1]]) < 1.1 for i in range(len(rows) - 1)]
    ok(
        all(
            (float(x[4]) > 0) == (film and 0 < i < len(rows) - 2) or (film and close[i]) for i, x in enumerate(rows[1:])
        ),
        "litchi curve: photos need a stop, a film must not have one",
    )
    ok(all(float(x[7]) == -90 for x in rows[1:]), "litchi camera straight down")
    for v in ("plan", "px4.plan"):
        j = json.load(open(src / f"{f['name']}.{v}"))
        it = j["mission"]["items"]
        ok(
            j["fileType"] == "Plan"
            and j["version"] == 1
            and j["mission"]["version"] == 2
            and [i["doJumpId"] for i in it] == list(range(1, len(it) + 1))
            and it[0]["command"] == 22
            and it[-1]["command"] == 20
            and all(len(i["params"]) == 7 for i in it),
            v,
            "structure",
        )
        ok(sum(i["command"] == (2000 if "px4" in v else 203) for i in it) == shots, v, "photos")
        ok([i["params"][0] for i in it if i["command"] == 206] == ([25, 0] if film else []), v, "photo every 25 m")
    films += film
    t = open(src / f"{f['name']}.waypoints").read().splitlines()
    ok(
        t[0] == "QGC WPL 110"
        and all(len(x.split("\t")) == 12 for x in t[1:])
        and [int(x.split("\t")[0]) for x in t[1:]] == list(range(len(t) - 1)),
        "waypoints",
    )
    for ext in ("kml", "gpx"):
        if (src / f"{f['name']}.{ext}").exists():
            ET.parse(src / f"{f['name']}.{ext}")
print(
    f"{len(flights)} flights, {films} of them film flights, {points} DJI points and {photos} photo actions checked in both parts of each file: {len(bad)} problems"
)
sys.exit(bool(bad))
