"""Use the planning core from Python: load an area pack, set a fleet, plan, simulate. For tests and for exploring."""

import ctypes as C, gzip, json, struct, subprocess
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SO = ROOT / "build/liblupad.so"
if not SO.exists() or SO.stat().st_mtime < (ROOT / "core/lupad.c").stat().st_mtime:
    SO.parent.mkdir(exist_ok=True)
    subprocess.check_call(
        [
            "gcc",
            "-O3",
            "-march=native",
            "-fno-math-errno",
            "-ffp-contract=off",
            "-Wall",
            "-Wextra",
            "-Wno-misleading-indentation",
            "-shared",
            "-fPIC",
            "-o",
            str(SO),
            str(ROOT / "core/lupad.c"),
        ]
    )
L = C.CDLL(str(SO))
L.path.restype = L.plan_next.restype = L.simulate.restype = L.ground.restype = C.c_double
L.path.argtypes = [C.c_int, C.c_int]
L.plan_next.argtypes = [C.c_int, C.c_int, C.c_double, C.c_int]
L.ready.argtypes = [C.c_double]
L.ground.argtypes = [C.c_double, C.c_double]
L.check.argtypes = [C.c_int]
GW, GH, MAXP, MAXQ, MAXO, MAXS, MAXD, MAXR, MAXW, BINS, MAXWR, SKYH = (
    120,
    140,
    60000,
    24000,
    1600,
    480,
    12,
    420,
    2600,
    97,
    2000,
    72,
)


def arr(name, t, shape):
    return np.ctypeslib.as_array((t * int(np.prod(shape))).in_dll(L, name)).reshape(shape)


G_ = "SIZE CLEAR MAXAGL WX WY AIRPORT AX AY AR TURN BLOCK DRIVE PACK REVIEW MOVES STEEP FRESH QUIET LATEST".split()
D_ = "SPEED UP DOWN USE RANGE AGL STOP BATT SWAP CHARGE SPOT START CAP FULL AIR FILM HUBS WIND RAIN".split()
M_ = "SEED HOURS MODE SYNC LOSE WINDERR TIRED SLOW BLUR LATE LIVE FILM CALL OUT LEARN FIND DRAIN FROM SKY EARLY".split()
O_ = "FLIGHTS SQUARES TWICE CUT MINLEFT LOW FLAT LOST DONE AIR KM BADAIR BADLOW BADHIGH BADTOWER MOVED NEAR FLATNEAR BADHOME BADSKY BADLINK NOLINK".split()
G, D, M, OUT = (
    arr("G", C.c_double, (len(G_),)),
    arr("D", C.c_double, (MAXD, len(D_))),
    arr("M", C.c_double, (len(M_),)),
    arr("OUT", C.c_double, (len(O_),)),
)
PC, PL, PK, WT = (
    arr("PC", C.c_float, (MAXP, 4)),
    arr("PL", C.c_ubyte, (MAXP,)),
    arr("PK", C.c_ubyte, (MAXP,)),
    arr("WT", C.c_float, (4, 5)),
)
MID, HI, LO, OB, SP, SG, OKS = (
    arr("MID", C.c_ushort, (GH, GW)),
    arr("HI", C.c_ushort, (GH, GW)),
    arr("LO", C.c_ushort, (GH, GW)),
    arr("OB", C.c_float, (MAXO, 4)),
    arr("SP", C.c_float, (MAXS, 2)),
    arr("SG", C.c_float, (MAXS,)),
    arr("spot_ok", C.c_ubyte, (MAXS,)),
)
QX, QY, QW, QZ, WHY, SKIP, SLICE = (
    arr("QX", C.c_float, (MAXQ,)),
    arr("QY", C.c_float, (MAXQ,)),
    arr("QW", C.c_float, (MAXQ,)),
    arr("QZ", C.c_float, (MAXQ,)),
    arr("WHY", C.c_ubyte, (MAXQ,)),
    arr("SKIP", C.c_ubyte, (MAXQ,)),
    arr("SLICE", C.c_ubyte, (MAXQ,)),
)
POST = arr("POST", C.c_float, (BINS,))
STOP, KEEP, WET, WV, QN = (
    arr("STOP", C.c_ubyte, (MAXS,)),
    arr("KEEP", C.c_ubyte, (MAXW,)),
    arr("WET", C.c_ubyte, (MAXQ,)),
    arr("WV", C.c_float, (MAXQ,)),
    arr("QN", C.c_float, (MAXQ,)),
)
R, RT, W3, KNOWN = (
    arr("R", C.c_int, (MAXR,)),
    arr("RT", C.c_float, (MAXR,)),
    arr("W3", C.c_float, (MAXW, 4)),
    arr("KNOWN", C.c_float, (BINS,)),
)
RC, RK, RO, PQ, RQ, SR, WR, WP, SHUT = (
    arr("RC", C.c_float, (MAXP, 4)),
    arr("RK", C.c_ubyte, (MAXP,)),
    arr("RO", C.c_int, (MAXP,)),
    arr("PQ", C.c_int, (MAXP,)),
    arr("RQ", C.c_int, (MAXP,)),
    arr("SR", C.c_int, (MAXS,)),
    arr("WR", C.c_float, (MAXWR, 6)),
    arr("WP", C.c_ubyte, (MAXP,)),
    arr("SHUT", C.c_ubyte, (MAXP,)),
)
SKY, IDLE = arr("SKY", C.c_float, (SKYH, 4)), arr("IDLE", C.c_double, (3,))
FINE = arr("FINE", C.c_ushort, (350, 300))
num = lambda n, t=C.c_int: t.in_dll(L, n)
FLOOD = [
    [0.3, 0.3, 0.3, 0.3, 0.045],
    [0.7, 0.7, 0.7, 0.7, 0.105],
    [1, 1, 1, 1, 0.15],
    [1, 1, 1, 1, 0.15],
]  # how much a street piece matters: rows = NOAH level, columns = road class
ROAD = [[1, 0.8, 0.5, 0.15, 0.03], [1.6, 1.3, 0.9, 0.3, 0.06], [1.8, 1.5, 1, 0.35, 0.07], [1.8, 1.5, 1, 0.35, 0.07]]


def load(name, keep=None):
    """Put an area into the core. keep(h) picks the street pieces of the job. The cars always drive on all of them."""
    b = gzip.decompress((ROOT / f"data/areas/{name}.bin").read_bytes())
    k = struct.unpack("<I", b[:4])[0]
    h = json.loads(b[4 : 4 + k])
    n = h["pieces"]
    o = 4 + k

    def take(t, m):
        nonlocal o
        a = np.frombuffer(b, t, m, o)
        o += a.nbytes
        return a

    ax, ay, bx, by, nm = (take("<u2", n) for _ in range(5))
    mid, hi, lo = (take("<u2", GW * GH).reshape(GH, GW) for _ in range(3))
    FINE[:] = np.cumsum(take("<i2", 300 * 350).reshape(350, 300), 1, dtype="i4")
    fine = FINE / 2
    f, bg = take("u1", n), take("u1", n)
    h.update(name_of=nm, bg=bg, fine=fine)
    RC[:n] = np.c_[ax, ay, bx, by] / 4
    RK[:n] = f >> 2 & 7
    k = np.ones(n, bool) if keep is None else keep(h)
    m = int(k.sum())
    RO[:n] = -1
    RO[:n][k] = np.arange(m)
    num("nr").value = n
    PC[:m] = RC[:n][k]
    PL[:m] = (f & 3)[k]
    PK[:m] = RK[:n][k]
    num("np").value = m
    MID[:] = mid
    HI[:] = hi
    LO[:] = lo
    h["mine"] = np.flatnonzero(k)
    h["level"] = f & 3
    num("LINK").value = 1
    ob, sp, wr = (
        h["obstacles"],
        h["spots"],
        [[*a[:2], *b[:2], a[2], b[2]] for l in h["lines"] for a, b in zip(l, l[1:])],
    )
    num("no").value, num("ns").value, num("nw").value = len(ob), len(sp), len(wr)
    for i, x in enumerate(ob):
        OB[i] = x[:4]
    for i, x in enumerate(sp):
        SP[i], SG[i] = x[:2], x[6]
    if wr:
        WR[: len(wr)] = wr
    G[G_.index("AX")], G[G_.index("AY")], G[G_.index("AR")] = (
        h["airport"]["x"],
        h["airport"]["y"],
        h["airport"]["r"] + 400,
    )
    return h


def setup(
    size=100,
    clear=35,
    maxagl=120,
    wx=0,
    wy=0,
    airport=0,
    turn=3,
    block=250,
    drive=5,
    pack=420,
    review=4,
    moves=1,
    steep=15,
    fresh=0.3,
    quiet=0.01,
    weights=FLOOD,
    agl=100,
    roads=True,
):
    for k, v in zip(G_[:6], (size, clear, maxagl, wx, wy, airport)):
        G[G_.index(k)] = v
    for k, v in dict(
        TURN=turn,
        BLOCK=block,
        DRIVE=drive,
        PACK=pack,
        REVIEW=review,
        MOVES=moves,
        STEEP=steep,
        FRESH=fresh,
        QUIET=quiet,
    ).items():
        G[G_.index(k)] = v
    WT[:] = weights
    STOP[:] = 1
    n = L.squares()
    assert n >= 0
    L.ready(agl)
    assert not roads or L.roads() >= 0
    return n


def drone(
    k,
    speed=10,
    up=4,
    down=3,
    use=1500,
    range=2000,
    agl=100,
    stop=0,
    batt=3,
    swap=240,
    charge=4200,
    spot=-1,
    start=0,
    cap=0,
    full=0,
    air=17,
    film=0,
    hubs=1,
    wind=15,
    rain=99,
):
    D[k] = [
        speed,
        up,
        down,
        use,
        range,
        agl,
        stop,
        batt,
        swap,
        charge,
        spot,
        start,
        cap,
        full or use / 0.67,
        air,
        film,
        hubs,
        wind,
        rain,
    ]


def mission(**kw):
    M[:] = [
        kw.get(k.lower(), d)
        for k, d in zip(M_, (1, 3, 0, 0.7, 0.02, 1.5, 0.06, 0.05, 0.02, 0, 0, 0, 0, 30, 0, 0, 0.012, 0, 0, 0))
    ]
    L.simulate()
    return KNOWN.copy(), dict(zip(O_, OUT.tolist()))
