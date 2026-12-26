"""The big run: random operations on all six maps, four ways of working each, on every processor core. python3 sim/mass.py [operations per area] [film=0 for drones that stop at every photo]
On Mactan everything lies inside the airport circle, so there, and only there, the crews hold leave to fly near it.
Stop it at any time and start it again: finished parts stay, and the areas move forward together."""

import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

R = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("OUT", R / "build/mass"))
OUT.mkdir(parents=True, exist_ok=True)
PART, FIRST = (
    int(os.environ.get("PART", 500)),
    int(os.environ.get("FIRST", 7000000)),
)  # seeds that nothing was tuned on. Version 0.2 used 1000000 and up


def part(job):
    a, i = job
    f = OUT / f"{a}_{i}.csv"
    if f.exists() and sum(1 for _ in open(f)) == PART * 4:
        return
    t = f.with_suffix(".tmp")
    subprocess.run(
        [
            str(R / "build/batch"),
            str(R / f"build/{a}.raw"),
            str(FIRST + i * PART),
            str(PART),
            *(["airport=1"] if a == "mactan" else []),
            *sys.argv[2:],
        ],
        stdout=open(t, "w"),
        check=True,
    )
    t.rename(f)
    print(f.name, flush=True)


n = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
with ThreadPoolExecutor(os.cpu_count()) as ex:
    list(
        ex.map(
            part, [(a, i) for i in range(n // PART) for a in ("north", "south", "city", "mactan", "danao", "carcar")]
        )
    )
print("MASSDONE")
