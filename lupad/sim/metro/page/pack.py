"""Makes the 3D page of Metro Cebu out of the replays. python3 sim/metro/page/pack.py [land] [streets] [houses] [stories] [page]        all of them without a name
After streets.py, map.py, houses.py, trees.py, run.py and page/paint.py. Writes sim/metro/site/. Look at it with: python3 -m http.server -d sim/metro/site

x runs east, y north, in metres from the middle of the map (596300, 1142600), UTM 51N. Places in the stories are shrunk by 0.94 to fit into 16 bits. Times are seconds after 2 p.m. on 4 November 2025, in steps of 4."""

import base64, gzip, json, os, shutil, struct, subprocess, sys, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
IN = ROOT / "build/metro"
SITE = HERE.parent / "site"
SITE.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE.parent))
import run

X0, Y0, W, H = 561800, 1110600, 69000, 64000
MID = np.array([34500, 32000])  # the middle, from the corner of the map
START = "the Provincial Capitol"
LABELS = ["Provincial Capitol", "Talisay", "Consolacion", "Talisay coast"]
CREWS, PLACES = (12, 24, 48), (1, 4)
MAIN = ("motorway", "trunk", "primary", "motorway_link", "trunk_link", "primary_link")
CLASS = {k: 0 for k in MAIN} | dict(secondary=1, secondary_link=1, tertiary=2, tertiary_link=2, service=4)
t0 = time.time()
say = lambda *a: print(*a, f"({time.time() - t0:.0f} s)", flush=True)
KIND = {"<f4": "f4", "<i2": "i2", "<u2": "u2", "|u1": "u1", "|i1": "i1", "<u4": "u4", "<i4": "i4"}
steps = lambda s: np.clip(np.round(np.asarray(s, float) / 4), 0, 65534).astype("<u2")
place = lambda p: np.round((np.asarray(p, float) - MID) * 0.94).astype("<i2")


def write(name, head, **arrays):
    """One JSON file: a small head and the arrays, packed together with gzip, as base64. So a server needs to know nothing but plain file types."""
    body, idx = b"", {}
    for k, v in arrays.items():
        v = np.ascontiguousarray(v)
        body += b"\0" * (-len(body) % 4)
        idx[k] = [KIND[v.dtype.str], len(body), int(v.size)]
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


def tell(drones, places):
    """One replay told event by event: the one of the eight that lies nearest to their middle. The lines are explained in tale.c."""
    v = json.loads((HERE.parent / "results.json").read_text())[f"tino {drones} {places}"]
    a = np.array([q[:3] for q in v.values()])
    seed = list(v)[int(np.abs(a - a.mean(0)).sum(1).argmin())]
    f = IN / f"tale-{drones}-{places}.txt"
    if f.exists() and f.stat().st_mtime > max((IN / n).stat().st_mtime for n in ("tale", "metro.raw")):
        return f
    o = dict(mix=0, airport=1, hours=58) | run.LINES[f"tino {drones} {places}"][1]
    args = [str(IN / "tale"), str(IN / "metro.raw"), str(IN / "metro_tino.bin"), seed, "1"]
    subprocess.run(
        args + [f"{k}={x}" for k, x in o.items()], env=os.environ | dict(TALE=str(f)), stdout=subprocess.DEVNULL
    )
    return f


def story(drones, places):
    a, z, k, A, B, cls = roads()
    links = a["links"]
    A, B = np.r_[A, links[:, :2]] - [X0, Y0], np.r_[B, links[:, 2:]] - [X0, Y0]
    N, END = len(k), 27.05 * 3600
    number = np.full(len(z["A"]), -1)
    number[k] = np.arange(N)
    of = number[a["job"]]  # a piece of the job -> a street of the page
    drive, flood, fly = defaultdict(list), defaultdict(list), defaultdict(list)
    for l in open(tell(drones, places)):
        v = l.split()
        c = int(v[1])
        if v[0] == "D":
            drive[c].append((float(v[2]), int(v[3])))
        elif v[0] == "W":
            flood[c].append((float(v[2]), int(v[3])))
        elif v[0] == "F":
            way = np.array(v[8 : 8 + 4 * int(v[7])], float).reshape(-1, 4)
            fly[c].append((float(v[2]), float(v[3]), int(v[4]), int(v[5]), int(v[6]), way))
        elif v[0] == "K":
            squares = np.array(v[2 : 2 + 8 * c], float).reshape(-1, 8)
        elif v[0] == "Q":
            square = np.array(v[2:], int)
    crews = max([*drive, *fly]) + 1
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
    spots = a["spots"] - [X0, Y0]
    for c in range(crews):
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
    at = run.PLACES[:places]
    cp = place(np.concatenate(cp))
    write(
        f"story-{drones}-{places}.json",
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
    )
    t = np.sort(heard[(a["wet"] & (cls < 4)) & (heard < 65000)].astype(int) * 4)  # a value every ten minutes
    return [round(1000 * float(s)) for s in np.searchsorted(t, np.arange(0, 28 * 3600, 600), side="right") / near]


def stories():
    flags = "-O3 -march=native -fno-math-errno -ffp-contract=off -DMETRO -DH=901 -mcmodel=large".split()
    src = [str(HERE.parent / "tale.c"), "-I", str(ROOT / "core"), "-lm"]
    exe, code = IN / "tale", [HERE.parent / "tale.c", ROOT / "core/century.c", ROOT / "core/lupad.c"]
    if not exe.exists() or exe.stat().st_mtime < max(c.stat().st_mtime for c in code):
        subprocess.check_call(["gcc", *flags, "-o", str(exe), *src])
    jobs = [(d, p) for d in CREWS for p in PLACES]
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        curves = {f"{d}-{p}": c for (d, p), c in zip(jobs, ex.map(lambda j: story(*j), jobs))}
    (SITE / "runs.json").write_text(json.dumps(curves, separators=(",", ":")))


def page():
    r = json.loads((HERE.parent / "results.json").read_text())
    mean = lambda k: np.array(list(r[k].values()), float).mean(0)
    pct = lambda v: "over 99%" if 99 <= v < 100 else f"{v:.0f}%"
    words = {1: START, 2: "two places", 4: "four places"}
    rows = ""
    for d, p in ((12, 1), (24, 1), (48, 1), (12, 4), (24, 2), (24, 4), (48, 4)):
        a = mean(f"tino {d} {p}")
        rows += f"<tr><td>{d}</td><td>{words[p]}</td>" + "".join(f"<td>{pct(v)}</td>" for v in a[:3]) + "</tr>\n"
    text = (HERE / "index.html").read_text()
    for k, v in dict(
        rows=rows,
        start=START,
        never=f"{100 - mean('tino 48 1')[2]:.0f}",
        told=pct(mean("tino told 24 1")[0]),
        untold=pct(mean("tino 24 1")[0]),
    ).items():
        assert f"<!-- {k} -->" in text, k
        text = text.replace(f"<!-- {k} -->", v)
    (SITE / "index.html").write_text(text)
    for f in ("main.js", "world.js"):
        shutil.copy(HERE / f, SITE / f)
    say(f"{sum(f.stat().st_size for f in SITE.iterdir()) / 1e6:.1f} MB in {len(list(SITE.iterdir()))} files")


if __name__ == "__main__":
    for step in sys.argv[1:] or ["land", "streets", "houses", "stories", "page"]:
        globals()[step]()
