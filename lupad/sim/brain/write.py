"""Fills the tables of docs/BRAIN.md from results.json, extra.json, the photo counts and the flights in Webots. python3 write.py"""

import json, re
from pathlib import Path
import numpy as np
from exam import TOWNS, number
from extra import EXTRA
from replay import TOWNS as NAMES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
R = json.loads((HERE / "results.json").read_text())
X = json.loads((HERE / "extra.json").read_text())
E = json.loads((HERE / "spotter/counts.json").read_text())
hm = lambda m: "never" if m < 0 or m >= 719 else f"{round(m) // 60}:{round(m) % 60:02d}"
mean = lambda r, n, i: float(np.exp(np.mean([np.log(r[n][t]["t"][i] if r[n][t]["t"][i] > 0 else 720) for t in TOWNS])))
GOAL = (60, 120, 240)
name = lambda t: NAMES[t][1].replace(" City", "") if t != "cebu" else "Cebu City, 12 drones"


def row(*c):
    return "| " + " | ".join(map(str, c)) + " |"


def table(head, rows):
    return "\n".join([row(*head), "|" + "---|" * len(head), *(row(*r) for r in rows)])


def runner(r, n, label):
    met = sum(0 < r[n][t]["t"][i] <= GOAL[i] for t in TOWNS for i in range(3))
    a, b = number(r, n), number(R, "lupad")
    return [
        label,
        *(hm(mean(r, n, i)) for i in range(3)),
        f"{met} of 27",
        f"**{a:.0f}**" + ("" if n == "lupad" else f" ({100 * (a / b - 1):+.0f}%)"),
    ]


HEAD = ["Runner", "Half of the flooded streets", "85 of 100", "99 of 100", "Targets met", "The one number"]


def runners():
    L = [
        ("lupad", "1. Lupad 0.5.1"),
        ("leash", "2. Lupad on a long leash"),
        ("phone", "3. The phone changes the route in the air"),
        ("short", "4. A brain on every drone, short leash"),
        ("long", "5. A brain on every drone, long leash"),
        ("alone94", "6. The same, nobody looks. Eyes as published, 94 and 2"),
        ("alone", "6. The same, nobody looks. Eyes as assumed, 80 and 8"),
    ]
    return table(HEAD, [runner(R, n, l) for n, l in L])


def towns():
    out = []
    for t in TOWNS:
        a, b = R["lupad"][t], R["long"][t]
        out.append(
            [
                name(t),
                " ".join(map(hm, a["t"])),
                f"{100 * a['evening']:.0f}%",
                " ".join(map(hm, b["t"])),
                f"{100 * b['evening']:.0f}%",
                f"{100 * (b['t'][1] / a['t'][1] - 1):+.0f}%",
            ]
        )
    return table(
        [
            "Town",
            "Lupad: 50, 85, 99 of 100",
            "before dark",
            "Brain, long leash: 50, 85, 99",
            "before dark",
            "Time to 85",
        ],
        out,
    )


def parts_():
    L = [
        ("long", "Everything on"),
        ("weak", "The radio reaches 1.5 km, not 5"),
        ("silent", "No radio between the drones"),
        ("fixed", "No route changes in the air"),
    ]
    return table(HEAD, [runner(R, n, l) for n, l in L])


def eyes():
    c = lambda k: E[k]["0.15"]
    f = lambda v: (f"{v[0]} of {v[1]}" if v[1] else "cannot be counted", f"{v[2]} of {v[3]}")
    half = "the half of Houston's photos that no network here learned from"
    L = [
        ("Houston", "other photos of the same flood", "Houston, other photos of the same flood"),
        ("Jiujiang", "Houston, a flood it never saw", "Jiujiang -> Houston"),
        ("Jiujiang, a second time", "the same", "Jiujiang -> Houston, again"),
        ("Houston", "Jiujiang, a flood it never saw", "Houston -> Jiujiang"),
        ("Jiujiang", half, "Jiujiang -> Houston, test half"),
        ("Jiujiang and 50 photos of Houston without any water", "the same half", "Jiujiang + 50 dry"),
        (
            "Jiujiang and 50 photos of the flood in Houston, 6 of them with a flooded street",
            "the same half",
            "Jiujiang + 50 labelled",
        ),
    ]
    return table(
        ["Learned on", "Tested on", "Finds the flooded street", "Sees water on a dry street"],
        [[a, b, *f(c(k))] for a, b, k in L],
    )


def measured():
    L = [
        ("eyes good", "Brain, long leash. Eyes as measured: 92 and 6"),
        ("eyes poor", "Brain, long leash. Bad eyes: 50 and 34"),
        ("alone worst", "Nobody looks. The worst eyes I trained: 94 and 15.5"),
        ("alone good", "Nobody looks. Eyes as measured: 92 and 6"),
        ("alone local", "Nobody looks. Eyes that learned the town itself: 98 and 0.5"),
    ]
    return table(HEAD, [runner(R, "lupad", "Lupad 0.5.1"), *(runner(X, n, l) for n, l in L)])


pct = lambda v: "over 99%" if 99 <= v < 100 else f"{v:.0f}%"


def metro():
    L = [
        ("lupad 1", "Lupad, all from the Capitol"),
        ("short 1", "Brain, short leash"),
        ("leash 1", "Lupad on a long leash"),
        ("long 1", "Brain, long leash"),
        ("car 1", "Brain, long leash, lands where the car will be"),
        ("lupad 4", "Lupad, from four places"),
        ("leash 4", "Lupad on a long leash, from four places"),
        ("long 4", "Brain, long leash, from four places"),
    ]
    out = []
    for n, l in L:
        a = np.array(list(X["metro " + n].values())).mean(0)
        out.append([l, *map(pct, a[:3])])
    return table(["24 drones over all of Metro Cebu", "Known by 5 p.m.", "by 5 p.m. of the next day", "ever"], out)


def fleets():
    """Fewer drones, and more: Lupad from the replays of sim/metro, the brains from extra.py."""
    U = json.loads((ROOT / "sim/metro/results.json").read_text())
    out = []
    for d in (12, 24, 48):
        for p, w in ((1, "the Capitol"), (4, "four places")):
            a, b = (
                np.array([v[:3] for v in r.values()]).mean(0)
                for r in (U[f"tino {d} {p}"], X[f"metro long {'' if d == 24 else f'{d} '}{p}"])
            )
            out.append([d, w, *(f"{pct(x)}, **{pct(y)}**" for x, y in zip(a, b))])
    return table(["Drones", "Cars leave from", "5 p.m., first day", "5 p.m., second day", "ever"], out)


def webots():
    out = []
    for f, l in (
        ("brains-talisay", "Talisay, radio half gone at 5 km"),
        ("brains-liloan", "Liloan, radio half gone at 1.5 km"),
    ):
        r = json.loads((ROOT / f"sim/webots/results/{f}.json").read_text())
        d = r["drones"]
        span = lambda k, u="": f"{min(x[k] for x in d)} to {max(x[k] for x in d)}{u}"
        out.append(
            [
                l,
                f"{len(d)} of {len(d)}",
                f"{r['arrived']:,} of {r['messages']:,}",
                r["squares"],
                r["twice"],
                span("routes"),
                span("other"),
                " ".join(map(str, r["known_at_the_end"])),
                span("minutes"),
                span("battery", "%"),
                f"{max(x['miss'] for x in d)} m",
                f"{min(x['house'] for x in d)} m",
            ]
        )
    return table(
        [
            "Where",
            "Came home",
            "Messages that arrived",
            "Squares flown",
            "of them twice",
            "Times each drone thought its route over",
            "and another one came out",
            "Squares each knew in the end",
            "Minutes",
            "Battery used, planned 75%",
            "Farthest from a square",
            "Nearest building",
        ],
        out,
    )


if __name__ == "__main__":
    p = ROOT / "docs/BRAIN.md"
    s = p.read_text()
    for k, f in dict(
        runners=runners,
        towns=towns,
        parts=parts_,
        eyes=eyes,
        measured=measured,
        metro=metro,
        fleets=fleets,
        webots=webots,
    ).items():
        s, n = re.subn(rf"(<!-- table: {k} -->\n).*?(<!-- end -->)", lambda m: m[1] + f() + "\n" + m[2], s, flags=re.S)
        assert n == 1, k
    p.write_text(s)
    flights = sum(r["flights"] * 100 for n, d in R.items() if n not in ("lupad", "leash") for r in d.values()) + sum(
        X[n][t]["flights"] * 100 for n in EXTRA for t in TOWNS
    )
    flights += sum(
        v[3]
        for n, d in X.items()
        if n.startswith("metro") and n.split()[1] not in ("lupad", "leash")
        for v in d.values()
    )
    bad = sum(r["bad"] for d in (*R.values(), *(X[n] for n in EXTRA)) for r in d.values()) + sum(
        v[4] for n, d in X.items() if n.startswith("metro") for v in d.values()
    )
    L = R["long"]
    print(
        f"{flights:,.0f} flights with a brain, {bad:.0f} broken rules. Close calls {100 * sum(r['close'] for r in L.values()) / sum(r['flew'] for r in L.values()):.1f}% of the flights with the long leash,",
        f"before dark {100 * np.mean([r['evening'] for r in R['lupad'].values()]):.0f}% and {100 * np.mean([r['evening'] for r in L.values()]):.0f}%, routes changed in the air {np.mean([r['turns'] / r['flew'] for r in L.values()]):.1f} a flight (whole new ones),",
        "wrong and missed:",
        {
            n: (
                round(100 * sum(r["wrong2"] for r in d.values()) / sum(r["called2"] for r in d.values())),
                round(100 * sum(r["missed2"] for r in d.values()) / sum(r["flooded"] for r in d.values())),
            )
            for n, d in {**R, **{k: X[k] for k in EXTRA}}.items()
            if n.startswith("alone")
        },
    )
