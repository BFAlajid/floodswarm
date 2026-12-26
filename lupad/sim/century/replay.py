"""Replay one flood over one town: how soon does the command post know the flooded streets?
python3 replay.py <town> <flood> [runs] [name=value ...]        python3 replay.py talisay tino 40 mix=0 drones=4 range=2000
Towns: talisay minglanilla naga compostela consolacion liloan mandaue cebu lapulapu cordova danao sanfernando carcar. Floods: tino (the satellite map), morning (the same, but nobody flies before 7 a.m. of the next day), wrong (twenty versions with a third of its patches somewhere else), or a name in floods/.
Settings: see core/century.c. mix=0 four Matrice 30T, 1 four Mini 4 Pro, 2 half and half. wind=6: that wind all day, and no night."""

import gzip, hashlib, struct, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXE = ROOT / "build/century"
WORK = ROOT / "build/replay"
H = 361
TOWNS = {
    "talisay": ("south", "Talisay City"),
    "minglanilla": ("south", "Minglanilla"),
    "naga": ("south", "Naga City"),
    "compostela": ("north", "Compostela"),
    "consolacion": ("north", "Consolacion"),
    "liloan": ("north", "Liloan"),
    "mandaue": ("city", "Mandaue City"),
    "cebu": ("city", "Cebu City"),
    "lapulapu": ("mactan", "Lapu-Lapu City"),
    "cordova": ("mactan", "Cordova"),
    "danao": ("danao", "Danao City"),
    "sanfernando": ("carcar", "San Fernando"),
    "carcar": ("carcar", "Carcar City"),
}


def morning(b):
    """The flood of Tino with the first take-off at 7 a.m. of the next day: the hours before it are cut off the weather. Its light ends at 5 p.m."""
    n, m, hours = struct.unpack("<iii", b[:12])
    i, _, to, _ = struct.unpack("<ifff", b[12:28])
    sky = np.frombuffer(b, "<f4", 4 * hours, 28).reshape(hours, 4)
    cut = 14 + int(np.argmin(sky[:, 2] > 0))  # three hours of light before the first night: it began at 2 p.m.
    sky = sky[cut:]
    wind = float(np.hypot(sky[:4, 0], sky[:4, 1]).mean() / 1.4)
    assert n == 1 and sky[0, 2] > 0
    return (
        struct.pack("<iii", 1, m, len(sky))
        + struct.pack("<ifff", i, wind, to, 10.3)
        + sky.tobytes()
        + b[28 + 16 * hours :]
    )


def wrong(b, town, versions=20, share=1 / 3, block=300):
    """The flood of Tino twenty times over, each time with a third of the town's flooded blocks of 300 m dry, and as much water in blocks that the map shows dry."""
    sys.path.insert(0, str(ROOT / "tools"))
    from core import RC, load

    _, m, hours = struct.unpack("<iii", b[:12])
    cut = 28 + 16 * hours
    wet = np.frombuffer(b, "u1", -m, cut)
    h = load(TOWNS[town][0])
    k = h["pieces"]
    mid = np.c_[(RC[:k, 0] + RC[:k, 2]) / 2, (RC[:k, 1] + RC[:k, 3]) / 2]
    mine = np.array([x[1] == TOWNS[town][1] for x in h["barangays"]])[h["bg"]]
    at = (mid // block).astype(int) @ [1000, 1]
    of = {c: np.flatnonzero((at == c) & mine) for c in np.unique(at[mine])}
    full = [c for c, p in of.items() if wet[p].any()]
    dry = [c for c, p in of.items() if not wet[p].any()]
    dice = np.random.default_rng(1)
    out = []
    for v in range(versions):
        w = wet.copy()
        gone = dice.choice(full, round(share * len(full)), replace=False)
        for a, c in zip(gone, dice.choice(dry, len(gone), replace=False)):
            w[of[a]] = 0
            p = of[c]
            far = ((mid[p] - mid[dice.choice(p)]) ** 2).sum(1)
            w[p[np.argsort(far)[: wet[of[a]].sum()]]] = 1
        out.append(struct.pack("<i", v + 1) + b[16:cut] + w.tobytes())
    return struct.pack("<iii", versions, m, hours) + b"".join(out)


def ready(town, flood):
    """The town from its area pack, and the flood from floods/, as plain files for the program."""
    WORK.mkdir(parents=True, exist_ok=True)
    a, f = WORK / f"{town}.raw", WORK / f"{town}_{flood}.bin"
    made = {"morning": morning, "wrong": lambda b: wrong(b, town)}.get(flood)
    pack, src = ROOT / f"data/areas/{TOWNS[town][0]}.bin", HERE / f"floods/{town}_{'tino' if made else flood}.bin.gz"
    if not a.exists() or a.stat().st_mtime < pack.stat().st_mtime:
        subprocess.check_call(
            [
                sys.executable,
                "-c",
                f"import sys; sys.path.insert(0, {str(ROOT / 'tools')!r}); from raw_area import write; write({str(a)!r}, *{TOWNS[town]!r})",
            ]
        )
    if not f.exists() or f.stat().st_mtime < src.stat().st_mtime:
        b = gzip.decompress(src.read_bytes())
        f.write_bytes(made(b) if made else b)
    return a, f


def run(town, flood, runs=40, first=1, exe=EXE, **opts):
    """One dict per storm. h: minutes in steps of two, for the three clocks (drone over it, crew knows, command post knows). dusk: share known by the first evening. whole: the last clock for every street of the town."""
    a, f = ready(town, flood)
    args = [str(exe), str(a), str(f), str(first), str(runs)] + [f"{k}={v}" for k, v in sorted(opts.items())]
    key = WORK / (
        "run_"
        + hashlib.md5(
            (
                " ".join(args[1:]) + hashlib.md5(Path(exe).read_bytes() + a.read_bytes() + f.read_bytes()).hexdigest()
            ).encode()
        ).hexdigest()
    )
    if not key.exists():
        t = subprocess.run(args, capture_output=True, text=True, check=True).stdout
        key.with_suffix(".tmp").write_text(t)
        key.with_suffix(".tmp").rename(key)
    out = {}
    for l in key.read_text().splitlines():
        v = l.split(",")
        n = 8 + 3 * (H + 1)
        out[int(v[0])] = dict(
            n=int(v[1]),
            near=float(v[2]),
            flights=float(v[3]),
            twice=float(v[4]),
            bad=float(v[5]),
            wind=float(v[6]),
            quiet=float(v[7]),
            h=np.array(v[8:n], float).reshape(3, H + 1),
            dusk=float(v[n]),
            whole=np.array(v[n + 1 :], float),
        )
    return out


def pct(h, q):
    """Minutes until a share q is known. Infinite when it never is."""
    c = np.cumsum(h)
    t = c[-1] * q
    if t > c[-2]:
        return float("inf")
    i = int(np.searchsorted(c, t))
    a = c[i - 1] if i else 0
    return 2 * (i + (t - a) / max(1e-9, c[i] - a))


def times(r, clock=2, q=(0.5, 0.85, 0.99)):
    h = sum(v["h"][clock] for v in r.values())
    return [pct(h, x) for x in q]


def whole(r, q=(0.5, 0.85, 0.99)):
    h = sum(v["whole"] for v in r.values())
    return [pct(h, x) for x in q]


def evening(r):
    w = [v["n"] * v["near"] for v in r.values()]
    return sum(a * v["dusk"] for a, v in zip(w, r.values())) / sum(w)


def ever(r):
    h = sum(v["h"][2] for v in r.values())
    return 1 - h[-1] / h.sum()


def hm(m):
    return "never" if not np.isfinite(m) else f"{int(round(m)) // 60}:{int(round(m)) % 60:02d}"


def both(jobs):
    """Many replays, two at a time. jobs: (town, flood, runs, options)."""
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        return list(ex.map(lambda j: run(j[0], j[1], j[2], **j[3]), jobs))


if __name__ == "__main__":
    o = dict(x.split("=") for x in sys.argv[3:] if "=" in x)
    n = [x for x in sys.argv[3:] if "=" not in x]
    r = run(sys.argv[1], sys.argv[2], int(n[0]) if n else 40, **o)
    print(f"{sys.argv[1]}, {sys.argv[2]}: {len(r)} storm(s), {sum(v['n'] for v in r.values())} flooded pieces of 50 m")
    print(
        "command post knows 50, 85 and 99 of 100 after",
        " ".join(hm(x) for x in times(r)),
        "| every street of the town, wet or dry, after",
        " ".join(hm(x) for x in whole(r)),
    )
    print(
        f"by the first evening {100 * evening(r):.0f}%"
        if min(v["dusk"] for v in r.values()) >= 0
        else "no night in this replay",
        f"| ever {100 * ever(r):.1f}% | {np.mean([v['flights'] for v in r.values()]):.0f} flights, {np.mean([v['quiet'] for v in r.values()]):.1f} of them home early without a signal, {100 * np.mean([v['twice'] for v in r.values()]):.0f}% of the squares twice, {sum(v['bad'] for v in r.values()):.0f} broken safety rules",
    )
