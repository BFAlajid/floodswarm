"""Every number in docs/TYPHOONS.md. python3 tables.py <name> [runs]   Names: tino exam exam_final after forecast better pitch rest fullday reach fleet worse calmer steps storms kinds again barangays cars circle hills dawn luck wrongmap small wetspots
Writes results/<name>.json and prints the table. About two hours for all of them on two processor cores."""

import json, os, subprocess, sys
from replay import *

FOUR, MIX = dict(mix=0), dict(mix=2)
KNOWN = ["talisay", "minglanilla", "naga", "compostela"]
EXAM = ["consolacion", "liloan", "mandaue", "cebu"]
EIGHT = [*KNOWN, *EXAM]
NEW = ["lapulapu", "cordova", "danao", "sanfernando", "carcar"]  # with a map since 0.5
HALL = {
    "talisay": dict(hallx=9810, hally=8087),
    "minglanilla": dict(hallx=6124, hally=7235),
    "liloan": dict(hallx=8401, hally=4796),
    "cebu": dict(hallx=5710, hally=1931),
}  # the town halls, metres inside the area
SIZE = {
    "talisay": 5655,
    "minglanilla": 4827,
    "naga": 2085,
    "compostela": 2536,
    "consolacion": 5610,
    "liloan": 6781,
    "mandaue": 6384,
    "cebu": 17232,
}  # street pieces without driveways
FAR = dict(airport=1)  # written leave to fly inside the airport circle: without it most of these towns are closed


def row(r):
    return dict(
        times=times(r),
        evening=evening(r) if min(v["dusk"] for v in r.values()) >= 0 else None,
        ever=ever(r),
        whole=whole(r),
        storms=len(r),
        flights=float(np.mean([v["flights"] for v in r.values()])),
        quiet=float(np.mean([v["quiet"] for v in r.values()])),
        bad=float(sum(v["bad"] for v in r.values())),
        near=float(np.mean([v["near"] for v in r.values()])),
    )


def text(x):
    return (
        " ".join(hm(m) for m in x["times"])
        + (f" | {100 * x['evening']:.0f}%" if x["evening"] is not None else "")
        + f" | every street {hm(x['whole'][2])}"
        + (f" | ever {100 * x['ever']:.0f}%" if x["ever"] < 0.99 else "")
        + (f" | {x['bad']:.0f} BROKEN RULES" if x["bad"] else "")
    )


def table(name, jobs):
    """jobs: label -> (town, flood, runs, options)"""
    out = {k: row(r) for k, r in zip(jobs, both(list(jobs.values())))}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / f"results/{name}.json").write_text(json.dumps(out, indent=1))
    [print(f"{k:58s} {text(x)}", flush=True) for k, x in out.items()]
    return out


def tino(n):
    return table(
        "tino",
        {
            f"{t} | {f}": (t, "tino", n, dict(o, first=5001))
            for t in KNOWN
            for f, o in (("four Matrice 30T", FOUR), ("two and two", MIX))
        },
    )


def exam(n):
    """The four towns that no setting was tuned on. EXAM.md was written first, and the exam was run once, with the code of the first commit of the repository (144694f). results/exam.json is what came out."""
    raise SystemExit("The exam was run once. exam_final has the same lines with the planner as it is now.")


def fullday(n):
    return table(
        "fullday",
        {
            f"{t} | {f}": (t, "tino", n, dict(o, first=5001, wind=6, **(FAR if t in EXAM else {})))
            for t in KNOWN
            for f, o in (("four Matrice 30T", FOUR), ("two and two", MIX), ("four Mini 4 Pro", dict(mix=1)))
        },
    )


def reach(n):
    return table(
        "reach",
        {
            f"{t} | {d} drones | {r} m": (t, "tino", n, dict(FOUR, first=5001, range=r, drones=d))
            for t in KNOWN[:2]
            for d in (4, 8)
            for r in (500, 1000, 2000, 4000)
        },
    )


def fleet(n):
    return table(
        "fleet",
        {
            f"{t} | {d} {f}": (t, "tino", n, dict(o, first=5001, drones=d))
            for t in KNOWN[:2]
            for f, o in (("Matrice 30T", FOUR), ("half and half", MIX))
            for d in (2, 3, 4, 5, 6, 8)
            if d % 2 == 0 or o is FOUR
        },
    )


CASES = [
    ("as planned", {}),
    ("all crews start at the town hall", "hall"),
    ("contact 40% of the time, not 70%", dict(sync=0.4)),
    ("contact 10%, no signal to drive to", dict(sync=0.1, find=0)),
    ("roads twice as slow", dict(drive=2.5)),
    ("one street piece in twenty closed by trees and poles too", dict(debris=0.05)),
    ("one take-off spot in five is of no use", dict(badspot=0.2)),
    ("setting up takes 12 minutes, not 7", dict(pack=720)),
    ("5% of the flights lose the drone, not 2%", dict(lose=0.05)),
    ("one flight in ten loses its remote and comes home early", dict(early=0.1)),
    ("one flight in four does", dict(early=0.25)),
    ("two battery pairs a drone, not three", dict(b0=2)),
    ("live marks catch 70% of the water, not 90%", dict(live=0.7)),
    ("nobody marks live, all from the film", dict(live=0)),
    ("calling in takes 5 minutes, not 1.5", dict(call=300)),
    ("the wind of the airport, a quarter less than the record", dict(calm=0.75)),
    ("flies in all the rain that the maker allows, 4.2 mm an hour", dict(rain0=4.2)),
]


def worse(n):
    return table(
        "worse",
        {
            f"{t} | {c}": (t, "tino", n, dict(FOUR, first=5001, **(HALL[t] if o == "hall" else o)))
            for t in KNOWN[:2]
            for c, o in CASES
        },
    )


def wetspots(n):
    """The take-off spots beside a street that the satellite shows under water. As planned: a crew stands there all the same, as in every other table.
    finds out: it gets there, sees the water, tells the others and drives on. knows: somebody rang up first."""
    fleet = lambda t: 12 if t == "cebu" else 4
    return table(
        "wetspots",
        {
            f"{t} | {f} | {c}": (t, f, n, dict(FOUR, first=5001, drones=fleet(t), **(FAR if t in EXAM else {}), **o))
            for f in ("tino", "morning")
            for t in (*KNOWN, *EXAM)
            for c, o in (("as planned", {}), ("finds out", dict(wetspot=1)), ("knows", dict(wetspot=2)))
        },
    )


STEPS = [
    ("0.2's way: straight roads, the hazard map trusted", dict(hills=0, blind=1, w0=0.1, w1=0.6, near=500, stay=1)),
    ("+ knows the roads and the water on them", dict(hills=0, w0=0.1, w1=0.6, near=500, stay=1)),
    ("+ trusts the hazard map less", dict(hills=0, near=500, stay=1)),
    ("+ looks 250 m around known water, not 500", dict(hills=0, stay=1)),
    ("+ crews drive while a battery charges (0.3)", dict(hills=0)),
    ("+ knows where a hill cuts the signal (0.4)", {}),
    ("0.4 without learning from found water", dict(learn=0)),
]


def calmer(n):
    """Mactan airport measured 4 to 7 m/s on the ground that afternoon, where the weather record has 7.5. Then a Mini can fly."""
    return table(
        "calmer",
        {
            f"{t} | {f}": (t, "tino", n, dict(o, first=5001, calm=0.75))
            for t in KNOWN
            for f, o in (("four Matrice 30T", FOUR), ("two and two", MIX))
        },
    )


def steps(n):
    return table("steps", {f"{t} | {c}": (t, "tino", n, dict(FOUR, first=5001, **o)) for c, o in STEPS for t in KNOWN})


def storms(n):
    out = {}
    for f, o in (("four Matrice 30T", FOUR), ("two and two", MIX)):
        r = run("talisay", "calculated", n, first=5001, **o)
        for i, v in r.items():
            out.setdefault(str(i), dict(n=v["n"]))[f] = row({i: v})
    (HERE / "results/storms.json").write_text(json.dumps(out, indent=1))
    [
        print(i, x["n"], "|", text(x["four Matrice 30T"]), "|", text(x["two and two"]), flush=True)
        for i, x in out.items()
    ]


def kinds(n):
    return table(
        "kinds",
        {
            f"{t} | {k} | {f}": (t, k, n, dict(o, first=5001))
            for t in KNOWN
            for k in ("calculated", "harder", "anytime")
            if (t, k) not in (("naga", "calculated"), ("naga", "harder"))
            for f, o in (("four Matrice 30T", FOUR), ("two and two", MIX))
        },
    )


def again(n):
    return table(
        "again",
        {
            f"{t} | {f}": (t, "tino", n, dict(o, first=90001))
            for t in KNOWN
            for f, o in (("four Matrice 30T", FOUR), ("two and two", MIX))
        },
    )  # the first table with other random numbers


def forecast(n):
    """What the app itself says before the first take-off, with the wind of that afternoon and without a flood map: node test/forecast.ts"""
    o = json.loads(subprocess.check_output(["node", str(ROOT / "test/forecast.ts"), str(n), "7.5"], text=True))
    (HERE / "results/forecast.json").write_text(json.dumps(o, indent=1))
    [print(f"{t:14s}", " ".join(hm(float("inf") if m is None else m) for m in v)) for t, v in o.items()]


def exam_final(n):
    """The same lines after the exam, with the planner as it is now: crews drive while a battery charges, and two drones choose freely."""
    fleet = lambda t: 12 if t == "cebu" else 4
    return table(
        "exam_final",
        {
            f"{t} | {fleet(t)} {f}": (t, "tino", n, dict(o, first=5001, drones=fleet(t), **FAR))
            for t in EXAM
            for f, o in (("Matrice 30T", FOUR), ("half and half", MIX))
        },
    )


def better(n):
    """What to buy first: batteries, a second charger, or a drone."""
    cases = [
        ("three battery pairs, one station (as sold)", {}),
        ("four pairs", dict(b0=4)),
        ("six pairs", dict(b0=6)),
        ("three pairs, two stations", dict(h0=2)),
        ("four pairs, two stations", dict(b0=4, h0=2)),
        ("a fifth drone with three pairs and a station", dict(drones=5)),
    ]
    return table(
        "better",
        {
            f"{t} | {c}": (t, "tino", n, dict(FOUR, first=5001, **o, **(FAR if t in EXAM else {})))
            for t in ("talisay", "minglanilla", "mandaue")
            for c, o in cases
        },
    )


def pitch(n):
    """What a permit and what more drones are worth, as the share known by the first evening."""
    return table(
        "pitch",
        {
            f"{t} | {d} Matrice 30T | {r} m": (
                t,
                "tino",
                n,
                dict(FOUR, first=5001, drones=d, **({} if r == 2000 else dict(range=r))),
            )
            for t in KNOWN
            for r in (500, 2000)
            for d in (2, 4)
        },
    )


def rest(n):
    """The five towns that got a map in 0.5. No setting was tuned on them, and each line was run once."""
    return table(
        "rest",
        {
            f"{t} | {f}": (t, f, n, dict(FOUR, first=5001, **(FAR if t in ("lapulapu", "cordova") else {})))
            for f in ("tino", "morning")
            for t in NEW
        },
    )


def after(n):
    """After the exam: how many drones does Mandaue need? The exam is used up by this question."""
    return table(
        "after",
        {
            f"mandaue | {d} Matrice 30T": ("mandaue", "tino", n, dict(FOUR, first=5001, drones=d, **FAR))
            for d in (4, 5, 6, 8)
        },
    )


def dawn(n):
    """Nobody dares to fly in the gusts of that afternoon. The first drone takes off at 7 a.m. of the next day, with that day's weather."""
    return table(
        "dawn",
        {
            f"{t} | {f}": (t, "morning", n, dict(o, first=5001))
            for t in KNOWN
            for f, o in (("four Matrice 30T", FOUR), ("two and two", MIX), ("four Mini 4 Pro", dict(mix=1)))
        }
        | {
            f"{t} | four Matrice 30T": (
                t,
                "morning",
                n,
                dict(FOUR, first=5001, drones=12 if t == "cebu" else 4, **FAR),
            )
            for t in EXAM
        },
    )


def small(n):
    """What an office has that owns one or two drones: started that afternoon, and at 7 a.m. of the next day."""
    return table(
        "small",
        {
            f"{t} | {f} | {w}": (t, w, n, dict(o, first=5001, **(FAR if t in EXAM else {})))
            for t in ("talisay", "compostela", "liloan")
            for f, o in (
                ("one Mini 4 Pro", dict(mix=1, drones=1)),
                ("two Mini 4 Pro", dict(mix=1, drones=2)),
                ("one Matrice 30T", dict(mix=0, drones=1)),
                ("two Matrice 30T", dict(mix=0, drones=2)),
            )
            for w in ("tino", "morning")
        },
    )


def wrongmap(n):
    """The satellite map is a radar picture, and its makers call it less reliable over towns. What if a third of it is wrong?"""
    return table(
        "wrongmap",
        {
            f"{t} | {k}": (t, f, r, dict(FOUR, first=5001))
            for t in KNOWN
            for k, f, r in (("the map", "tino", n), ("a third of it wrong", "wrong", n // 10))
        },
    )


def luck(n):
    """The same runs as in the tables tino and exam_final, one by one. How bad is a bad day?"""
    out = {}
    for t in EIGHT:
        o = dict(FAR, drones=12 if t == "cebu" else 4) if t in EXAM else {}
        r = both([(t, "tino", 1, dict(FOUR, first=5001 + i, **o)) for i in range(n)])
        T = np.array([times(x) for x in r])
        E = np.array([evening(x) for x in r])
        good = [int(sum(np.round(T[:, k]) <= g)) for k, g in enumerate((60, 120, 240))]
        out[t] = dict(
            middle=[float(x) for x in np.quantile(T, 0.5, 0, method="higher")],
            bad=[float(x) for x in np.quantile(T, 0.9, 0, method="higher")],
            evening=float(np.median(E)),
            evening_bad=float(np.quantile(E, 0.1, method="lower")),
            good=good,
            all=int(((np.round(T) <= [60, 120, 240]).all(1)).sum()),
            runs=n,
        )
        print(
            t,
            " ".join(map(hm, out[t]["middle"])),
            "| nine in ten",
            " ".join(map(hm, out[t]["bad"])),
            out[t],
            flush=True,
        )
    (HERE / "results/luck.json").write_text(json.dumps(out, indent=1))


def barangays(n):
    """Minutes until the command post hears of the first flooded street in each Talisay barangay that the NDRRMC report names."""
    sys.path.insert(0, str(ROOT / "tools"))
    from core import load

    h = load(*[TOWNS["talisay"][0]], lambda h: np.array([b[1] == "Talisay City" for b in h["barangays"]])[h["bg"]])
    names = ["Biasong", "Pooc", "Lagtang", "Dumlog", "San Isidro", "Cansojong"]
    of = np.array([names.index(b[0]) + 1 if b[0] in names and b[1] == "Talisay City" else 0 for b in h["barangays"]])[
        h["bg"]
    ][h["mine"]].astype("u1")
    g = WORK / "groups.bin"
    a, f = ready("talisay", "tino")
    g.write_bytes(of.tobytes())
    out = {}
    for k, o in (("four Matrice 30T", FOUR), ("two and two", MIX)):
        e = subprocess.run(
            [str(EXE), str(a), str(f), "5001", str(n)] + [f"{x}={y}" for x, y in o.items()],
            capture_output=True,
            text=True,
            env={**os.environ, "GROUPS": str(g)},
        ).stderr
        out[k] = {names[int(l.split()[2]) - 1]: float(l.split()[3]) for l in e.splitlines() if l.startswith("G ")}
        print(k, out[k])
    (HERE / "results/barangays.json").write_text(json.dumps(out, indent=1))


def cars(_):
    """How many flooded streets can any number of cars ever see that start at the town hall and never drive through water? A car sees a flooded street when it can stand at one of its ends."""
    from scipy.spatial import cKDTree

    sys.path.insert(0, str(ROOT / "tools"))
    import core as K

    out = {}
    for t in HALL:
        h = K.load(TOWNS[t][0], lambda h: np.array([b[1] == TOWNS[t][1] for b in h["barangays"]])[h["bg"]])
        K.setup(size=120)
        n = h["pieces"]
        b = gzip.decompress((HERE / f"floods/{t}_tino.bin.gz").read_bytes())
        wet = np.frombuffer(b, "u1", n, len(b) - n) > 0
        mid = (K.RC[:n, :2] + K.RC[:n, 2:]) / 2
        dry = np.flatnonzero(~wet & (K.RK[:n] < 4))
        start = dry[np.hypot(*(mid[dry] - [HALL[t]["hallx"], HALL[t]["hally"]]).T).argmin()]
        K.SHUT[:n] = wet
        K.L.by_road(int(start), K.C.c_double(1e9))
        K.L.by_car.restype = K.C.c_double
        K.num("car_at").value = int(start)
        there = np.array([K.L.way(int(p)) > 0 for p in range(n)]) & ~wet
        ends = np.concatenate(
            [K.RC[:n, :2][there] * (1 - f) + K.RC[:n, 2:][there] * f for f in (0, 0.25, 0.5, 0.75, 1)]
        )
        mine = np.zeros(n, bool)
        mine[h["mine"]] = True
        target = np.flatnonzero(wet & mine & (K.RK[:n] < 4))
        d = cKDTree(ends).query(np.stack([K.RC[target, :2], K.RC[target, 2:]], 1))[0].min(1)
        sq = K.PQ[
            K.RO[target]
        ]  # by the same yardstick as the drones: water seen in a square counts for all of its flooded streets
        out[t] = dict(
            streets_reached=float(there[mine & (K.RK[:n] < 4)].mean()),
            flooded_seen=float(np.isin(sq, np.unique(sq[d <= 12])).mean()),
            pieces_seen=float((d <= 12).mean()),
        )
        print(t, {k: f"{100 * v:.0f}%" for k, v in out[t].items()}, flush=True)
    (HERE / "results/cars.json").write_text(json.dumps(out, indent=1))


def hills(n):
    """The planner as it was in 0.3, which did not know that a hill between remote and drone cuts the signal, in the same replay as 0.4."""
    return table(
        "hills",
        {
            f"{t} | {w}": (t, "tino", n, dict(FOUR, first=5001, **o, **more))
            for t in EIGHT
            for more in [dict(FAR, drones=12 if t == "cebu" else 4) if t in EXAM else {}]
            for w, o in (("0.3", dict(hills=0)), ("0.4", {}))
        },
    )


def circle(_):
    """How much of each town lies where nothing may fly without written leave: 10 km around the airport and 400 m to spare."""
    sys.path.insert(0, str(ROOT / "tools"))
    from core import RC, RK, load

    out = {}
    for t, (area, town) in TOWNS.items():
        h = load(area, lambda h: np.array([b[1] == town for b in h["barangays"]])[h["bg"]])
        n, a = h["pieces"], h["airport"]
        b = gzip.decompress((HERE / f"floods/{t}_tino.bin.gz").read_bytes())
        wet = np.frombuffer(b, "u1", n, len(b) - n) > 0
        inside = np.hypot(*((RC[:n, :2] + RC[:n, 2:]) / 2 - [a["x"], a["y"]]).T) < a["r"] + 400
        mine = np.zeros(n, bool)
        mine[h["mine"]] = True
        mine &= RK[:n] < 4
        out[t] = dict(streets=float(inside[mine].mean()), flooded=float(inside[mine & wet].mean()))
        print(t, {k: f"{100 * v:.0f}%" for k, v in out[t].items()})
    (HERE / "results/circle.json").write_text(json.dumps(out, indent=1))


RUNS = dict(
    tino=100,
    exam=100,
    fullday=100,
    reach=40,
    fleet=60,
    worse=60,
    calmer=60,
    steps=60,
    storms=20,
    kinds=6,
    again=100,
    barangays=100,
    forecast=60,
    after=100,
    exam_final=100,
    rest=100,
    better=60,
    pitch=60,
    cars=1,
    circle=1,
    hills=100,
    dawn=100,
    luck=100,
    wrongmap=100,
    small=60,
    wetspots=60,
)
if __name__ == "__main__":
    f = sys.argv[1]
    globals()[f](int(sys.argv[2]) if len(sys.argv) > 2 else RUNS[f])
