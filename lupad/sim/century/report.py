"""Fills the tables of docs/TYPHOONS.md and docs/SIMULATION.md from results/, between the lines <!-- table: name --> and <!-- end -->.
python3 report.py"""

import csv, json, re
import numpy as np
from replay import HERE, ROOT, hm

GOAL = (60, 120, 240)  # minutes for 50, 85 and 99 of 100
NICE = dict(
    talisay="Talisay",
    minglanilla="Minglanilla",
    naga="Naga",
    compostela="Compostela",
    consolacion="Consolacion",
    liloan="Liloan",
    mandaue="Mandaue",
    cebu="Cebu City",
    lapulapu="Lapu-Lapu",
    cordova="Cordova",
    danao="Danao",
    sanfernando="San Fernando",
    carcar="Carcar",
)
EIGHT = list(NICE)[:8]
A, B = "four Matrice 30T", "two and two"
INF = float("inf")


def load(name):
    p = HERE / f"results/{name}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def mark(m, goal):
    """h:mm, bold inside the target."""
    m = INF if m is None else m
    return f"**{hm(m)}**" if m < INF and round(m) <= goal else hm(m)


def three(x, sep=" "):
    return sep.join(mark(m, g) for m, g in zip(x["times"], GOAL))


def share(v):
    """Rounded, but 100% only when nothing is missing."""
    return "" if v is None else f"{min(99, round(100 * v)) if v < 0.9995 else 100}%"


def rows(head, body):
    n = head.count("|") - 1
    return "\n".join([head, "|" + "---|" * n, *body])


def tino():
    x = load("tino")
    return rows(
        "| Town | Drones | p50 | p85 | p99 | known by the first evening | every street of the town seen |",
        [
            f"| {NICE[t]} | {f} | {three(x[f'{t} | {f}'], ' | ')} | {share(x[f'{t} | {f}']['evening'])} | {hm(x[f'{t} | {f}']['whole'][2])} |"
            for f in (A, B)
            for t in list(NICE)[:4]
        ],
    )


def exam():
    out = []
    for k, x in load("exam").items():
        t, f = k.split(" | ")
        out.append(f"| {NICE[t]} | {f} | {three(x, ' | ')} | {share(x['evening'])} | {hm(x['whole'][2])} |")
    return rows("| Town | Drones | p50 | p85 | p99 | known by the first evening | every street of the town seen |", out)


def exam_final():
    x, y = load("exam"), load("exam_final")
    out = []
    for k in x:
        t, f = k.split(" | ")
        out.append(
            f"| {NICE[t]} | {f} | {three(x[k])}, {share(x[k]['evening'])} | {three(y[k])}, {share(y[k]['evening'])} |"
        )
    return rows("| Town | Drones | the exam | today, with 0.5 |", out)


def better():
    x = load("better")
    kinds = list(dict.fromkeys(k.split(" | ")[1] for k in x))
    cell = lambda t, k: f"{three(x[f'{t} | {k}'])}, {share(x[f'{t} | {k}']['evening'])}"
    return rows(
        "| Four Matrice 30T with | Talisay | Minglanilla | Mandaue |",
        [f"| {k} | {cell('talisay', k)} | {cell('minglanilla', k)} | {cell('mandaue', k)} |" for k in kinds],
    )


def after():
    return rows(
        "| Mandaue | p50 | p85 | p99 | known by the first evening |",
        [f"| {k.split(' | ')[1]} | {three(x, ' | ')} | {share(x['evening'])} |" for k, x in load("after").items()],
    )


def rest():
    x = load("rest")
    return rows(
        "| Four Matrice 30T in | p50 | p85 | p99 | known by the first evening | first take-off at 7 the next morning |",
        [
            f"| {NICE[t]} | {three(x[f'{t} | tino'], ' | ')} | {share(x[f'{t} | tino']['evening'])} | {three(x[f'{t} | morning'])}, {share(x[f'{t} | morning']['evening'])} |"
            for t in list(NICE)[8:]
        ],
    )


def forecast():
    said, was = load("forecast"), {}
    for k, x in [*load("tino").items(), *load("exam_final").items()]:
        if k.endswith("Matrice 30T"):
            was[k.split(" | ")[0]] = x
    return rows(
        "| Town | the app beforehand | the replay with the real flood |",
        [
            f"| {NICE[t]} | {three(dict(times=said[t])).replace('never', 'over 8:00')} | {three(was[t])} |"
            for t in EIGHT
        ],
    )


def calmer():
    x = load("calmer")
    cell = lambda t, f: f"{three(x[f'{t} | {f}'])}, {share(x[f'{t} | {f}']['evening'])}"
    return rows(f"| Town | {A} | {B} |", [f"| {NICE[t]} | {cell(t, A)} | {cell(t, B)} |" for t in list(NICE)[:4]])


def fullday():
    x = load("fullday")
    kinds = (A, B, "four Mini 4 Pro")
    return rows(
        "| Town | " + " | ".join(kinds) + " |",
        [f"| {NICE[t]} | " + " | ".join(three(x[f"{t} | {f}"]) for f in kinds) + " |" for t in list(NICE)[:4]],
    )


def fleet():
    x = load("fleet")
    out = []
    for d in (2, 3, 4, 5, 6, 8):
        cell = lambda t, f: x.get(f"{t} | {d} {f}")
        show = lambda c: f"{three(c)}, {share(c['evening'])}" if c else ""
        out.append(
            f"| {d} | "
            + " | ".join(show(cell(t, f)) for t in ("talisay", "minglanilla") for f in ("Matrice 30T", "half and half"))
            + " |"
        )
    return rows(
        "| Drones | Talisay, Matrice 30T | Talisay, half Mini 4 Pro | Minglanilla, Matrice 30T | Minglanilla, half Mini 4 Pro |",
        out,
    )


def reach():
    x = load("reach")
    out = []
    for t in ("talisay", "minglanilla"):
        for d in (4, 8):
            c = [x[f"{t} | {d} drones | {r} m"] for r in (500, 1000, 2000, 4000)]
            out.append(
                f"| {NICE[t]}, {d} drones | "
                + " | ".join(three(v) + (f", {share(v['ever'])} ever" if v["ever"] < 0.99 else "") for v in c)
                + " |"
            )
    return rows("| Matrice 30T | in sight, 500 m | 1 km | 2 km | 4 km |", out)


def cars():
    return rows(
        "| Town | flooded streets that cars from the town hall can ever see |",
        [f"| {NICE[t]} | {share(v['flooded_seen'])} |" for t, v in load("cars").items()],
    )


def hills():
    x = load("hills")
    early = lambda v: (
        f"{v['quiet']:.0f} of {v['flights']:.0f}" if v["quiet"] >= 1 else f"{v['quiet']:.1f} of {v['flights']:.0f}"
    )
    return rows(
        "| Town | 0.3: flights that lost the signal | p50, p85, p99, first evening | 0.4: flights that lost the signal | p50, p85, p99, first evening |",
        [
            f"| {n} | "
            + " | ".join(
                f"{early(x[f'{t} | {w}'])} | {three(x[f'{t} | {w}'])}, {share(x[f'{t} | {w}']['evening'])}"
                for w in ("0.3", "0.4")
            )
            + " |"
            for t, n in list(NICE.items())[:8]
        ],
    )


def circle():
    return rows(
        "| Town | its streets inside the circle | of those that Tino flooded |",
        [
            f"| {NICE[t]} | {share(v['streets'])} | {share(v['flooded'])} |"
            for t, v in load("circle").items()
            if v["streets"]
        ],
    )


def closed():
    """Flooded streets that no drone may fly over, from the runs of the first two tables."""
    out = []
    for k, x in [*load("tino").items(), *load("exam_final").items()]:
        t, f = k.split(" | ")
        if f.endswith("Matrice 30T"):
            out.append(
                f"| {NICE[t]} | {100 * (1 - x['near']):.1f}% | {share(x['evening'])} | {share(x['evening'] * x['near'])} |"
            )
    return rows(
        "| Town | flooded streets left out | known by the first evening | the same with those counted as unknown |", out
    )


def dawn():
    x = load("dawn")
    kinds = (A, B, "four Mini 4 Pro")
    cell = lambda t, f: f"{three(x[f'{t} | {f}'])}, {share(x[f'{t} | {f}']['evening'])}" if f"{t} | {f}" in x else ""
    return rows(
        "| Town | " + " | ".join(kinds) + " |",
        [
            f"| {n}{', twelve' if t == 'cebu' else ''} | " + " | ".join(cell(t, f) for f in kinds) + " |"
            for t, n in list(NICE.items())[:8]
        ],
    )


def small():
    x = load("small")
    fleets = ("one Mini 4 Pro", "two Mini 4 Pro", "one Matrice 30T", "two Matrice 30T")
    cell = lambda t, f, w: f"{three(x[f'{t} | {f} | {w}'])}, {share(x[f'{t} | {f} | {w}']['evening'])}"
    return rows(
        "| Town | Drones | first take-off that afternoon | first take-off at 7 the next morning |",
        [
            f"| {NICE[t]} | {f} | {cell(t, f, 'tino')} | {cell(t, f, 'morning')} |"
            for t in ("talisay", "compostela", "liloan")
            for f in fleets
        ],
    )


def wrongmap():
    x = load("wrongmap")
    kinds = ("the map", "a third of it wrong")
    cell = lambda t, f: f"{three(x[f'{t} | {f}'])}, {share(x[f'{t} | {f}']['evening'])}"
    return rows(
        "| Four Matrice 30T | the map as it is | a third of the patches somewhere else |",
        [f"| {NICE[t]} | " + " | ".join(cell(t, f) for f in kinds) + " |" for t in list(NICE)[:4]],
    )


def luck():
    pair = lambda v, k: f"{mark(v['middle'][k], GOAL[k])}, {mark(v['bad'][k], GOAL[k])}"
    return rows(
        "| Town | p50 | p85 | p99 | known by the first evening | runs of 100 that met all three targets |",
        [
            f"| {NICE[t]} | {pair(v, 0)} | {pair(v, 1)} | {pair(v, 2)} | {share(v['evening'])}, {share(v['evening_bad'])} | {v['all']} |"
            for t, v in load("luck").items()
        ],
    )


def steps():
    x = load("steps")
    kinds = list(dict.fromkeys(k.split(" | ")[1] for k in x))
    return rows(
        "| Planner | Talisay | Minglanilla | Naga | Compostela |",
        [f"| {k} | " + " | ".join(three(x[f"{t} | {k}"]) for t in list(NICE)[:4]) + " |" for k in kinds],
    )


def worse():
    x = load("worse")
    kinds = list(dict.fromkeys(k.split(" | ")[1] for k in x))
    cell = lambda t, k: f"{three(x[f'{t} | {k}'])}, {share(x[f'{t} | {k}']['evening'])}"
    return rows(
        "| Four Matrice 30T | Talisay | Minglanilla |",
        [f"| {k[0].upper() + k[1:]} | {cell('talisay', k)} | {cell('minglanilla', k)} |" for k in kinds],
    )


def again():
    x, y = load("tino"), load("again")
    return rows(
        "| Four Matrice 30T | first 100 runs | another 100 runs |",
        [f"| {NICE[t]} | {three(x[f'{t} | {A}'])} | {three(y[f'{t} | {A}'])} |" for t in list(NICE)[:4]],
    )


def barangays():
    x = load("barangays")
    names = list(x[A])
    return rows(
        "| Minutes to the first news from | " + " | ".join(names) + " |",
        [f"| {k} | " + " | ".join(f"{v[n]:.0f}" for n in names) + " |" for k, v in x.items()],
    )


def kinds():
    x = load("kinds")
    out = []
    for k in dict.fromkeys(k.rsplit(" | ", 1)[0] for k in x):
        t, f = k.split(" | ")
        a, b = x[f"{k} | {A}"], x[f"{k} | {B}"]
        out.append(
            f"| {NICE[t]} | {f} | {a['storms']} | {three(a)}, {share(a['evening'])} | {three(b)}, {share(b['evening'])} |"
        )
    return rows(f"| Town | Flood | Storms | {A} | {B} |", out)


def storms():
    x = load("storms")
    out = []
    for r in csv.DictReader(open(HERE / "storms.csv")):
        s = x.get(r["id"])
        name = {"UNNAMED": "Unnamed"}.get(r["name"], r["name"].title())
        known = {
            "Ike": " (Nitang)",
            "Mike": " (Ruping)",
            "Haiyan": " (Yolanda)",
            "Jangmi": " (Seniang)",
            "Phanfone": " (Ursula)",
            "Rai": " (Odette)",
            "Kalmaegi": " (Tino)",
        }
        label = f"{name}{known.get(name, '')} {r['year']}"
        if s is None:
            out.append(f"| {label} | {float(r['used24']):.0f} | almost dry | | |")
        else:
            a, b = s[A], s[B]
            out.append(
                f"| {label} | {float(r['used24']):.0f} | {s['n']} | {three(a)}, {share(a['evening'])} | {three(b)}, {share(b['evening'])} |"
            )
    return rows("| Storm | Rain, mm in a day | Flooded pieces | four Matrice 30T | two and two |", out)


def wetspots():
    x = load("wetspots")
    cell = lambda t, f, c: f"{three(x[f'{t} | {f} | {c}'])}, {share(x[f'{t} | {f} | {c}']['evening'])}"
    return rows(
        "| Town | First take-off | Every spot counted as dry, as in all other tables | The crew finds out there | Somebody asked first |",
        [
            f"| {NICE[t]} | {w} | " + " | ".join(cell(t, f, c) for c in ("as planned", "finds out", "knows")) + " |"
            for f, w in (("tino", "that afternoon"), ("morning", "7 the next morning"))
            for t in EIGHT
        ],
    )


def webots():
    """The flights in Webots. sim/webots/compare.py --save writes them, one file for each round."""
    out = []
    for name, where in (
        ("talisay", "Talisay"),
        ("north-0", "Liloan to Compostela"),
        ("city-4", "Cebu City"),
        ("south-6", "Talisay to Naga"),
        ("south-8", "Talisay to Naga"),
        ("cebu-towers-5", "Cebu City, between its towers"),
        ("lapulapu-5", "Lapu-Lapu"),
    ):
        p = ROOT / f"sim/webots/results/{name}.json"
        if not p.exists():
            continue
        r = json.loads(p.read_text())
        ok = [q for q in r["flights"] if q["ok"]]

        def span(k, d=1):
            a, b = (f"{f(q[k] for q in ok):.{d}f}" for f in (min, max))
            return a if a == b else f"{a} to {b}"

        wind = (
            f"{np.mean([q['wind'] for q in ok]):.1f}, gusts to {max(q['gust'] for q in ok):.1f}"
            if r["ground"]
            else "none"
        )
        out.append(
            f"| {where} | {len(ok)} of {len(r['flights'])} | {r['ground']:g} | {wind} | {span('plan')} | {span('minutes')} | {span('battery', 0)}% | {max(q['miss'] for q in ok):.1f} m |"
        )
    return rows(
        "| Where | Came home | Wind on the ground, m/s | Wind up there, m/s | Minutes, planned | Minutes, flown | Battery used, planned 60% | Farthest from a square |",
        out,
    )


if __name__ == "__main__":
    for p in (ROOT / "docs/TYPHOONS.md", ROOT / "docs/SIMULATION.md"):
        text = p.read_text()

        def fill(m):  # a table that was not run yet stays as it is
            there = (
                ROOT / "sim/webots/results/talisay.json"
                if m[1] == "webots"
                else HERE / f"results/{dict(closed='exam_final').get(m[1], m[1])}.json"
            )
            return f"<!-- table: {m[1]} -->\n{globals()[m[1]]()}\n<!-- end -->" if there.exists() else m[0]

        p.write_text(re.sub(r"<!-- table: (\w+) -->\n.*?<!-- end -->", fill, text, flags=re.S))
        print("filled", re.findall(r"<!-- table: (\w+) -->", text))
