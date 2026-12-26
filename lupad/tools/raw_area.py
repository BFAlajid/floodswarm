"""Unpack an area for the C test programs: python3 tools/raw_area.py north -> build/north.raw. With a town, only its streets are the job: python3 tools/raw_area.py "south:Talisay City" -> build/talisay_city.raw"""

import sys
from core import *


def write(path, area, town=None):
    """First the job (street pieces, heights, obstacles, take-off spots), then what the cars and the wires need: every street of the area, which of them belong to the job, and the power lines. Last the ground every 40 m for the planner, and every 30 m for the replay."""
    h = load(area, None if town is None else lambda h: np.array([b[1] == town for b in h["barangays"]])[h["bg"]])
    m, n, no, ns, nw = (num(k).value for k in ("np", "nr", "no", "ns", "nw"))
    ap = h["airport"]
    with open(path, "wb") as f:
        f.write(np.array([m, no, ns, ap["x"], ap["y"], ap["r"]], "<i4").tobytes())
        f.write(PC[:m].tobytes())
        f.write(PL[:m].tobytes())
        f.write(PK[:m].tobytes())
        f.write(MID.tobytes())
        f.write(HI.tobytes())
        f.write(LO.tobytes())
        f.write(OB[:no].tobytes())
        f.write(SP[:ns].tobytes())
        f.write(SG[:ns].tobytes())
        f.write(np.array([s[7] if len(s) > 7 else 1 for s in h["spots"]], "u1").tobytes())
        f.write(np.array([n], "<i4").tobytes())
        f.write(RC[:n].tobytes())
        f.write(RK[:n].tobytes())
        f.write(RO[:n].tobytes())
        f.write(np.array([nw], "<i4").tobytes())
        f.write(WR[:nw].tobytes())
        f.write(FINE.tobytes())
        f.write(gzip.decompress((ROOT / f"data/ground/{area}.bin.gz").read_bytes()))
    return h


if __name__ == "__main__":
    for a in sys.argv[1:] or ["north", "south", "city", "mactan", "danao", "carcar"]:
        area, _, town = a.partition(":")
        write(ROOT / f"build/{(town or area).lower().replace(' ', '_')}.raw", area, town or None)
        print(a, num("np").value, "pieces of", num("nr").value)
