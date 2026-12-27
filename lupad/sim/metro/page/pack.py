"""Makes the 3D page of Metro Cebu out of the replays. python3 sim/metro/page/pack.py [land] [streets] [houses] [stories] [page]        all of them without a name
After streets.py, map.py, houses.py, trees.py, run.py and page/paint.py. Writes sim/metro/site/. Look at it with: python3 -m http.server -d sim/metro/site
Every replay comes twice: with Lupad's files (story-24-1.json) and with a brain on every drone (mind-24-1.json, core/brain.c), with the same bad luck.
MINE=<file> packs a page with another start: {"place": [x, y], "name": "...", "start": "...", "site": "<folder>", "lupad": {...}, "minds": {...}}, the last two like results.json.

x runs east, y north, in metres from the middle of the map (596300, 1142600), UTM 51N. Places in the stories are shrunk by 0.94 to fit into 16 bits. Times are seconds after 2 p.m. on 4 November 2025, in steps of 4."""

import base64, gzip, json, os, shutil, struct, subprocess, sys, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
IN = ROOT / "build/metro"
MINE = json.loads(Path(os.environ["MINE"]).read_text()) if "MINE" in os.environ else {}
SITE = Path(MINE.get("site", HERE.parent / "site"))
SITE.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE.parent))
import run

X0, Y0, W, H = 561800, 1110600, 69000, 64000
MID = np.array([34500, 32000])  # the middle, from the corner of the map
START = MINE.get("start", "the Provincial Capitol")
LABELS = [MINE.get("name", "Provincial Capitol"), "Talisay", "Consolacion", "Talisay coast"]
PLACED = [tuple(MINE.get("place", run.PLACES[0])), *run.PLACES[1:]]
CREWS, PLACES = (12, 24, 48), (1, 4)
MAIN = ("motorway", "trunk", "primary", "motorway_link", "trunk_link", "primary_link")
CLASS = {k: 0 for k in MAIN} | dict(secondary=1, secondary_link=1, tertiary=2, tertiary_link=2, service=4)
t0 = time.time()
say = lambda *a: print(*a, f"({time.time() - t0:.0f} s)", flush=True)
KIND = {"<f4": "f4", "<i2": "i2", "<u2": "u2", "|u1": "u1", "|i1": "i1", "<u4": "u4", "<i4": "i4"}
steps = lambda s: np.clip(np.round(np.asarray(s, float) / 4), 0, 65534).astype("<u2")
place = lambda p: np.round((np.asarray(p, float) - MID) * 0.94).astype("<i2")


def write(name, head, **arrays):
    """One JSON file: a small head and the arrays, packed together with gzip, as base64. So a server needs to know nothing but plain file types.
    Arrays go in as steps from the number 1 to 4 places before, whichever packs best. world.js adds them up again."""
    body, idx = b"", {}
    for k, v in arrays.items():
        v = np.ascontiguousarray(v)
        flat, step = v.ravel(), 0
        if v.size > 200:
            best = len(gzip.compress(v.tobytes(), 6))
            for s in (1, 2, 3, 4):
                d = flat.copy()
                d[s:] -= flat[:-s]
                n = len(gzip.compress(d.tobytes(), 6))
                if n < 0.97 * best:
                    step, best, v = s, n, d
        body += b"\0" * (-len(body) % 4)
        idx[k] = [KIND[v.dtype.str], len(body), int(v.size), step]
        body += v.tobytes()
    h = json.dumps({**head, "arrays": idx}, separators=(",", ":"), ensure_ascii=False).encode()
    h += b" " * (-(4 + len(h)) % 4)
    z = gzip.compress(struct.pack("<I", len(h)) + h + body, 9, mtime=0)
    (SITE / name).write_text(json.dumps({"gz": base64.b64encode(z).decode()}))
    say(f"{name}: {(SITE / name).stat().st_size / 1e6:.2f} MB")


def roads():
    """The streets of the page: those of the map, and behind them the links that stand for gaps in the open map."""
    a, z = np.load(IN / "area.npz"), np.load(IN / "pieces.npz", allow_pickle=True)
    k = a["roads"]
    cls = np.array([CLASS.get(str(q), 3) for q in z["kinds"]], "u1")[z["kind"][k]]
    return a, z, k, z["A"][k], z["B"][k], cls


def land():
    im = cv2.imread(str(IN / "ground8.png"))
    big = cv2.resize(im, (8192, 7598), interpolation=cv2.INTER_AREA)
    small = cv2.resize(im, (4096, 3799), interpolation=cv2.INTER_AREA)
    small = cv2.filter2D(small, -1, np.array([[0, -0.22, 0], [-0.22, 1.88, -0.22], [0, -0.22, 0]], "f4"))
    for n, p, q in (("ground.webp", big, 58), ("ground-small.webp", small, 62)):
        cv2.imwrite(str(SITE / n), p, [cv2.IMWRITE_WEBP_QUALITY, q])
    # one more picture, never shown: how much water, how tall the trees, how many of them
    c, t, b, f = (np.load(IN / f"{n}.npy").astype("f4") for n in ("cover", "tall", "built", "flood"))
    c *= 1 - np.clip(b / 255 * 1.6 - 0.1, 0, 1)
    m = lambda a: cv2.resize(a[:8000, :8624], (4312, 4000), interpolation=cv2.INTER_AREA)
    u1 = lambda a: np.clip(a, 0, 255).astype("u1")
    tr = np.dstack([u1(m(f)), u1(m(t * c) / np.maximum(m(c), 1)), u1(m(c))])
    cv2.imwrite(str(SITE / "trees.webp"), tr, [cv2.IMWRITE_WEBP_QUALITY, 45])
    say("ground and trees")


def streets():
    a, z, k, A, B, cls = roads()
    metre = lambda p: np.clip(np.round(p - [X0, Y0]), 0, 65535).astype("i8") - MID
    a_, b_ = metre(A), metre(B)
    jump = a_ - np.r_[[[0, 0]], b_[:-1]]  # most pieces begin where the one before ends
    idx = np.flatnonzero((np.abs(jump) > 0).any(1))
    # the ground at the corners of a grid of 100 m, row 0 in the south, tenths of a metre above -1
    g = np.load(IN / "z20.npy")[::-1]
    g = cv2.copyMakeBorder(cv2.GaussianBlur(g, (0, 0), 1.8), 1, 1, 1, 1, cv2.BORDER_REPLICATE)
    yy, xx = np.meshgrid(np.arange(641) * 5 + 0.5, np.arange(691) * 5 + 0.5, indexing="ij")
    g = cv2.remap(g, xx.astype("f4"), yy.astype("f4"), cv2.INTER_LINEAR)
    g = np.round((g + 1) * 10).astype("<u2").astype("i4")
    write(
        "land.json",
        dict(nx=691, ny=641, step=100, mid=[596300, 1142600], names=[str(n) for n in z["names"]], pieces=len(k)),
        ground=np.diff(g, axis=1, prepend=0).astype("<i2"),
        delta=np.clip(b_ - a_, -127, 127).astype("i1"),
        jump=np.diff(idx, prepend=0).astype("<u2"),
        to=jump[idx].astype("<i4"),
        cls=cls | (z["bridge"][k].astype("u1") << 3) | (a["wet"].astype("u1") << 4),
        town=a["town"][k].astype("i1"),
        open=np.round(np.load(IN / "open_share.npy")[k] * 200).astype("u1"),
    )


def houses():
    """A box for every house, in squares of 2 km, the big ones first: houses0.json has the first 40 of 100 in each square."""
    z = np.load(IN / "houses.npz")
    C, F, h = z["c"], z["first"], z["h"].copy()
    h[h < 2.5] = 2.8
    R = np.zeros((len(h), 5), "f4")
    for i in range(len(h)):
        p = C[F[i] : F[i + 1]]
        (cx, cy), (w, l), turn = cv2.minAreaRect((p - p[0]).astype("f4"))
        R[i] = cx + p[0, 0] - X0, cy + p[0, 1] - Y0, w, l, turn
    k = np.sqrt(np.clip(z["area"] / np.maximum(R[:, 2] * R[:, 3], 1), 0.35, 1))  # an L-shaped house covers less
    R[:, 2] *= k
    R[:, 3] *= k
    ok = (R[:, 0] > 0) & (R[:, 0] < W) & (R[:, 1] > 0) & (R[:, 1] < H) & (z["area"] >= 12)
    R, h = R[ok], h[ok]
    c = (R[:, 1] // 2000).astype(int) * 35 + (R[:, 0] // 2000).astype(int)
    o = np.lexsort((-R[:, 2] * R[:, 3] * np.maximum(h, 3), c))
    R, h, c = R[o], h[o], c[o]
    cells, count = np.unique(c, return_counts=True)
    x, y = (np.clip((R[:, q] % 2000) * 2.048, 0, 4095).astype("u4") for q in (0, 1))
    byte = lambda v, s: np.clip(np.round(v * s), 1, 255).astype("u1")
    turn = np.round((R[:, 4] % 180) / 180 * 255).astype("u1")
    share = np.concatenate([np.arange(m) for m in count]) / np.repeat(count, count)
    for part, m in ((0, share < 0.4), (1, share >= 0.4)):
        many = np.bincount(np.searchsorted(cells, c[m]), minlength=len(cells))
        write(
            f"houses{part}.json",
            dict(cells=cells.tolist(), count=many.tolist()),
            xy=np.stack([x[m] & 255, (x[m] >> 8) | ((y[m] & 15) << 4), y[m] >> 4]).astype("u1"),
            w=byte(R[m, 2], 2),
            l=byte(R[m, 3], 2),
            a=turn[m],
            h=byte(h[m], 2),
        )


def numbers():
    """Eight replays for every line: share known by 5 p.m., by 5 p.m. of the next day, and ever. With Lupad's files, and with a brain on every drone."""
    if MINE:
        return MINE["lupad"], MINE["minds"]
    x = json.loads((ROOT / "sim/brain/extra.json").read_text())
    long = {f"tino {d} {p}": x[f"metro long {'' if d == 24 else f'{d} '}{p}"] for d in CREWS for p in PLACES}
    return json.loads((HERE.parent / "results.json").read_text()), long


def pick(drones, places):
    """The seed whose replays lie nearest to the middle of the eight, for Lupad and the brains together."""
    far = 0
    for r in numbers():
        if v := r.get(f"tino {drones} {places}"):
            a = np.array([q[:3] for q in v.values()])
            far, seeds = far + np.abs(a - a.mean(0)).sum(1), list(v)
    return seeds[int(far.argmin())]


def tell(drones, places, brain):
    """One replay told event by event. The lines are explained in tale.c and in sim/brain/tale.c."""
    exe, seed = IN / ("mind" if brain else "tale"), pick(drones, places)
    f = IN / f"{exe.name}-{drones}-{places}-{seed}{'-mine' if MINE else ''}.txt"
    if f.exists() and f.stat().st_mtime > max(n.stat().st_mtime for n in (exe, IN / "metro.raw")):
        return f
    o = dict(mix=0, airport=1, hours=58, drones=drones, hallx=PLACED[0][0], hally=PLACED[0][1])
    o |= {f"b{i}{c}": PLACED[i][k] for i in range(1, places) for k, c in enumerate("xy")}
    if brain:  # what the runner "long" of sim/brain/exam.py has: long leash, a person at the film
        o |= {"brain": 1, "person": 2, "hit": 0.8, "false": 0.08, "free": 1, "range": 9000, "fresh": 0.6}
    args = [str(exe), str(IN / "metro.raw"), str(IN / "metro_tino.bin"), seed, "1"]
    subprocess.run(
        args + [f"{k}={x}" for k, x in o.items()],
        env=os.environ | dict(TALE=str(f)),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    return f


def other(way, before, looks, flights):
    """A brain thinks its route over some 40 times a flight and mostly keeps it. 0: the route it had, 1: another one, made in the air, 2: the first of a flight."""
    if before and way[1] == before[1][sum(before[0] < l[0] <= way[0] for l in looks) :]:
        return 0
    return 1 if any(f[0] + 5 < way[0] < f[0] + f[1] for f in flights) else 2


def story(drones, places, brain):
    a, z, k, A, B, cls = roads()
    links = a["links"]
    A, B = np.r_[A, links[:, :2]] - [X0, Y0], np.r_[B, links[:, 2:]] - [X0, Y0]
    N, END = len(k), 27.05 * 3600
    number = np.full(len(z["A"]), -1)
    number[k] = np.arange(N)
    of = number[a["job"]]  # a piece of the job -> a street of the page
    drive, flood, fly = defaultdict(list), defaultdict(list), defaultdict(list)
    way, look, talks, last = defaultdict(list), defaultdict(list), set(), {}
    spots = a["spots"] - [X0, Y0]
    for l in open(tell(drones, places, brain)):
        v = l.split()
        c = int(v[1])
        if v[0] == "D":
            drive[c].append((float(v[2]), int(v[3])))
        elif v[0] == "W":
            flood[c].append((float(v[2]), int(v[3])))
        elif v[0] == "F":
            w = np.array(v[8 : 8 + 4 * int(v[7])], float).reshape(-1, 4)
            fly[c].append((float(v[2]), float(v[3]), int(v[4]), int(v[5]), int(v[6]), w))
        elif v[0] == "U":  # with a brain: a take-off, then every place it passes, at last the landing
            last[c] = [float(v[2]), 0, 0, 0, int(np.hypot(*(spots - np.array(v[3:5], float)).T).argmin()), []]
            fly[c].append(last[c])
        elif v[0] == "P" and c in last:
            last[c][5].append([float(q) for q in v[2:6]])
        elif v[0] == "X" and c in last:
            last[c][1:3] = float(v[2]) - last[c][0], 1
        elif v[0] == "R":
            way[c].append((float(v[2]), [int(q) for q in v[4:]]))
        elif v[0] == "L":
            look[c].append((float(v[2]), int(v[3]), int(v[4]), int(v[5])))
        elif v[0] == "T":
            talks.add((int(float(v[3]) // 60), min(c, int(v[2])), max(c, int(v[2]))))
        elif v[0] == "K":
            squares = np.array(v[2 : 2 + 8 * c], float).reshape(-1, 8)
        elif v[0] == "Q":
            square = np.array(v[2:], int)
    crews = drones
    # when the command post hears of every street
    m = square >= 0
    when, shut = squares[square[m], 4], squares[square[m], 7] > 0
    heard, on = np.full(N, 65535, "<u2"), of[m]
    ok = (when < END + 3600) & ~shut
    heard[on[ok]] = steps(when[ok])
    heard[on[shut]] = 65534  # no drone may look there
    wet = a["wet"][of] & (cls[of] < 4)
    near = int((squares[square[wet & m], 7] == 0).sum())
    # the cars: the middle of every street they pass, and the corner between two of them
    ct, cp, cn, wt, wp, wc = [], [], [], [], [], []
    for c in range(crews):
        t, p, last = [], [], None
        for s, i in drive[c]:
            if s > END:
                break
            if last and s - last[0] < 120:
                j = last[1]
                gap, corner = min(((np.hypot(*(u - v)), tuple(u)) for u in (A[i], B[i]) for v in (A[j], B[j])))
                if gap < 3:
                    t.append((s + last[0]) / 2)
                    p.append(corner)
            t.append(s)
            p.append((A[i] + B[i]) / 2)
            last = s, i
        o = np.argsort(t, kind="stable")
        ct.append(np.array(t)[o])
        cp.append(np.array(p).reshape(-1, 2)[o])
        cn.append(len(t))
        for s, i in flood[c]:
            if s <= END:
                wt.append(s), wp.append((A[i] + B[i]) / 2), wc.append(c)
    # the flights: every bend, with its time after take-off
    fs, fn, ft, fp, fz = [], [], [], [], []
    for c in range(crews):
        if brain:
            for f in fly[c]:
                p = np.array(f[5]).reshape(-1, 4)
                if not f[2] and len(p) > 1:  # the last place is the pad; before it the drone stood above it
                    f[1] = p[-1, 0] - f[0]
                    high = p[-2, 3]
                    p = np.r_[p[:-1], [[max(p[-2, 0], p[-1, 0] - (high - p[-1, 3]) / 4), *p[-1, 1:3], high]]]
                if f[0] > END or not len(p):
                    continue
                fs.append((c, steps(f[0]), round(f[1]), f[4], f[2]))
                fn.append(len(p)), ft.append(p[:, 0] - f[0]), fp.append(p[:, 1:3]), fz.append(p[:, 3])
            continue
        for s, sec, lost, cut, spot, w in fly[c]:
            if s > END:
                continue
            g, home = float(a["spot_h"][spot]), spots[spot][None]
            xy, up = np.r_[w[:, :2], home], np.r_[w[:, 2], w[-1, 2]]
            leg = np.cumsum(np.hypot(*np.diff(np.r_[home, xy], axis=0).T))
            rise, sink = (up[0] - g) / 5, (up[-1] - g) / 4
            ft.append(rise + leg / max(leg[-1], 1) * max(sec - rise - sink, 1))
            fs.append((c, steps(s), round(sec), spot, lost + 2 * cut))
            fn.append(len(xy)), fp.append(xy), fz.append(up)
    f, name, town = np.array(fs), a["spot_name"], a["spot_town"]
    at = PLACED[:places]
    cp = place(np.concatenate(cp))
    more = {}
    if brain:
        ways = [
            (c, *w, other(w, i and way[c][i - 1], look[c], fly[c]))
            for c in range(crews)
            for i, w in enumerate(way[c])
            if w[0] < END
        ]
        ways = [w for w in ways if w[3]]
        looks = [(c, *l) for c in range(crews) for l in look[c] if l[0] < END]
        wet_ = squares[:, 5] > 0
        L_ = np.array(looks)
        K_ = np.array(sorted(t for t in talks if t[0] * 60 < END)).reshape(-1, 3)
        more = dict(
            sqP=place(squares[:, :2]),
            rCrew=np.array([w[0] for w in ways], "u1"),
            rT=steps([w[1] for w in ways]),
            rN=np.array([len(w[2]) for w in ways], "u1"),
            rC=np.array([w[3] == 1 for w in ways], "u1"),
            rQ=np.concatenate([np.array(w[2], "<u2") for w in ways]),
            lCrew=L_[:, 0].astype("u1"),
            lT=steps(L_[:, 1]),
            lQ=L_[:, 2].astype("<u2"),
            lW=(L_[:, 3] + 2 * wet_[L_[:, 2].astype(int)]).astype("u1"),  # 1: says water, 2: is water
            lN=L_[:, 4].astype("<u2"),  # looks it knows of, its own and those of the others
            kT=K_[:, 0].astype("<u2"),
            kA=K_[:, 1].astype("u1"),
            kB=K_[:, 2].astype("u1"),
        )
    write(
        f"{'mind' if brain else 'story'}-{drones}-{places}.json",
        dict(
            crews=crews,
            wet=int(wet.sum()),
            near=near,
            names=[str(n) for n in z["names"]],
            start=START if places == 1 else f"{START} and {places - 1} more places",
            bases=[[x - int(MID[0]), y - int(MID[1]), n] for (x, y), n in zip(at, LABELS)],
            spots={int(i): [str(name[i]), int(town[i])] for i in np.unique(f[:, 3])},
        ),
        heard=heard,
        carN=np.array(cn, "<u4"),
        carT=np.concatenate([np.round(t / 4).astype("<u2") for t in ct]),
        carX=cp[:, 0],
        carY=cp[:, 1],
        wetT=steps(wt),
        wetP=place(np.array(wp).reshape(-1, 2)),
        wetC=np.array(wc, "u1"),
        fCrew=f[:, 0].astype("u1"),
        fStart=f[:, 1].astype("<u2"),
        fSecs=f[:, 2].astype("<u2"),
        fSpot=f[:, 3].astype("<u2"),
        fEnd=f[:, 4].astype("u1"),
        fN=np.array(fn, "<u2"),
        fT=np.concatenate([np.round(t).astype("<u2") for t in ft]),
        fP=place(np.concatenate(fp)),
        fZ=np.round(np.concatenate(fz)).astype("<i2"),
        spotP=place(spots),
        spotZ=np.round(a["spot_h"]).astype("<i2"),
        **more,
    )
    t = np.sort(heard[(a["wet"] & (cls < 4)) & (heard < 65000)].astype(int) * 4)  # a value every ten minutes
    return [round(1000 * float(s)) for s in np.searchsorted(t, np.arange(0, 28 * 3600, 600), side="right") / near]


def stories():
    flags = "-O3 -march=native -fno-math-errno -ffp-contract=off -DMETRO -DH=901 -mcmodel=large -w".split()
    core = ROOT / "core"
    for exe, src, more in (
        (IN / "tale", HERE.parent / "tale.c", []),
        (IN / "mind", core / "century.c", ['-DLUPAD="../sim/brain/tale.c"']),
    ):
        code = [src, ROOT / "sim/brain/tale.c", *(core / f"{n}.c" for n in ("century", "lupad", "brain"))]
        if not exe.exists() or exe.stat().st_mtime < max(c.stat().st_mtime for c in code):
            subprocess.check_call(["gcc", *flags, *more, "-I", str(core), "-o", str(exe), str(src), "-lm"])
    jobs = [(d, p, b) for d in CREWS for p in PLACES for b in (False, True)]
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        curves = {f"{'m' if b else ''}{d}-{p}": c for (d, p, b), c in zip(jobs, ex.map(lambda j: story(*j), jobs))}
    (SITE / "runs.json").write_text(json.dumps(curves, separators=(",", ":")))


def page():
    r, minds = numbers()
    mean = lambda v: np.array(list(v.values()), float).mean(0)
    pct = lambda v: "over 99%" if 99 <= v < 100 else f"{v:.0f}%"
    words = {1: START, 2: "two places", 4: "four places"}
    rows = ""
    for d, p in ((12, 1), (24, 1), (48, 1), (12, 4), (24, 2), (24, 4), (48, 4)):
        both = [mean(v)[:3] for v in (r.get(f"tino {d} {p}"), minds.get(f"tino {d} {p}")) if v]
        cell = lambda i: " ".join(
            (f"<b>{pct(v[i])}</b>" if k else pct(v[i])).replace("over ", "&gt;") for k, v in enumerate(both)
        )
        if both:
            rows += f"<tr><td>{d}, {words[p]}</td>{''.join(f'<td>{cell(i)}</td>' for i in range(3))}</tr>\n"
    one, four = (mean(minds[f"tino 24 {p}"]) for p in PLACES)
    text = (HERE / "index.html").read_text()
    for k, v in dict(
        rows=rows,
        start=START,
        never=f"{100 - mean(r['tino 48 1'])[2]:.0f}",
        told=pct(mean(r["tino told 24 1"])[0]),
        untold=pct(mean(r["tino 24 1"])[0]),
        mind1=pct(one[0]),
        ever=pct(one[2]),
        lupad4=pct(mean(r["tino 24 4"])[0]),
        mind4=pct(four[0]),
    ).items():
        assert f"<!-- {k} -->" in text, k
        text = text.replace(f"<!-- {k} -->", v)
    mb = sum((SITE / n).stat().st_size for n in ("land.json", "mind-24-1.json", "ground-small.webp")) / 1e6
    (SITE / "index.html").write_text(text.replace("<!-- mb -->", f"{mb:.1f}"))
    for f in ("main.js", "world.js"):
        shutil.copy(HERE / f, SITE / f)
    say(f"{sum(f.stat().st_size for f in SITE.iterdir()) / 1e6:.1f} MB in {len(list(SITE.iterdir()))} files")


if __name__ == "__main__":
    for step in sys.argv[1:] or ["land", "streets", "houses", "stories", "page"]:
        globals()[step]()
