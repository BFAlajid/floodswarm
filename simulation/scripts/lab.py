"""Helper for running missions from Python. Import only; see the run_*.py scripts for use."""

import os
import subprocess
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = [
    "strat",
    "seed",
    "nd",
    "loss",
    "range",
    "interval",
    "ndead",
    "die0",
    "die1",
    "speed",
    "endur",
    "swap",
    "reserve",
    "block",
    "lease",
    "bundle",
    "disc",
    "tend",
    "mailbox",
    "nsite",
    "value",
    "spread",
    "hear",
    "relay",
    "bytes",
    "replan",
    "turn",
    "pull",
    "home",
    "trust0",
    "trust1",
    "prior",
    "deadat",
    "river",
    "near",
    "clip",
    "pace",
]
P = {n: i for i, n in enumerate(NAMES)}
SITE0, PN, NOUT, MAXMIN = 40, 64, 64, 361
assert len(NAMES) <= SITE0
SITES = [1750, 1550, 4950, 2850, 6950, 8450, 10350, 5650]  # Basak, Sambag, Talamban, Mandaue Centro
ZONES, NEAREST, BIDDING, CAREFUL = 0, 1, 2, 3
LABEL = {0: "Fixed zones", 1: "Nearest gap", 2: "Bidding", 3: "Careful bidding"}

BASE = dict(
    nd=12,
    loss=0.08,
    range=1200,
    interval=5,
    ndead=0,
    die0=300,
    die1=3600,
    speed=12,
    endur=1500,
    swap=300,
    reserve=120,
    block=4,
    lease=300,
    bundle=4,
    disc=0.98,
    tend=10800,
    mailbox=0,
    nsite=4,
    value=0,
    spread=0.1,
    hear=120,
    relay=2,
    bytes=200,
    replan=30,
    turn=2,
    pull=0,
    home=0.5,
    trust0=0.15,
    trust1=0.3,
    prior=3,
    deadat=0.04,
    river=0,
    near=150,
    clip=0,
    pace=0,
)
TOT_ALL, TOT_WET, TOT_HARD = 39276, 14072, 7721

COL = {}
for ci, c in enumerate(["found", "hands", "found_hard", "hands_hard", "held", "ever"]):
    for ti, t in enumerate([30, 60, 90, 120, 150, 180]):
        COL[f"{c}{t}"] = ci * 6 + ti
for i, c in enumerate(
    [
        "visits",
        "wasted",
        "last_diff",
        "alive",
        "sent",
        "heard",
        "flips",
        "blocks",
        "agree_end",
        "live_union",
        "t50_found",
        "t80_found",
        "t90_found",
        "t50_hands",
        "t80_hands",
        "t90_hands",
        "sorties",
        "all_found_end",
        "all_hands_end",
    ]
):
    COL[c] = 36 + i


def job(strat, seed, sites=None, tuned=None, **kw):
    """One mission as a row of numbers. `tuned` holds each strategy's own settings."""
    r = np.zeros(PN)
    cfg = dict(BASE)
    if tuned:
        cfg.update(tuned.get(strat, {}))
    cfg.update(kw)
    r[P["strat"]], r[P["seed"]] = strat, seed
    for k, v in cfg.items():
        r[P[k]] = v
    s = SITES if sites is None else sites
    r[P["nsite"]] = len(s) // 2
    r[SITE0 : SITE0 + len(s)] = s
    return r


def run(rows, workers=2, curves=False, map="cebu"):
    """Run missions. Returns (results, curves or None); curves are [mission, 8, minute]."""
    rows = np.asarray(rows, dtype="<f8")
    with tempfile.TemporaryDirectory(dir=os.path.join(ROOT, "work")) as d:
        a, b = os.path.join(d, "jobs.bin"), os.path.join(d, "out.bin")
        rows.tofile(a)
        cmd = [
            os.environ.get("BATCH") or os.path.join(ROOT, "build", "batch"),
            os.path.join(ROOT, "data", f"{map}_map.bin"),
            a,
            b,
            str(workers),
        ]
        subprocess.run(cmd + (["curves"] if curves else []), check=True, stderr=subprocess.DEVNULL)
        o = np.fromfile(b, "<f4").reshape(len(rows), -1)
    assert not (o[:, 0] < 0).any(), "a mission was refused"
    return o[:, :NOUT], (o[:, NOUT:].reshape(len(rows), 8, MAXMIN) if curves else None)


def ci(x, seed=0, n=2000):
    """Mean with a 95% bootstrap interval."""
    x = np.asarray(x, float)
    g = np.random.default_rng(seed)
    m = x[g.integers(0, len(x), (n, len(x)))].mean(1)
    return float(x.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))
