"""Hourly rain and wind for every storm in storms.csv, in the files that rain.py reads: raw_a.json (south, ERA), raw_b1.json and raw_b2.json (north, NERA).
Source: ERA5, Copernicus Climate Change Service, by way of the Open-Meteo archive (CC BY 4.0). One request for each storm."""

import csv, json, urllib.request
from datetime import datetime, timedelta

POINTS = ((10.25, 123.75), (10.5, 123.75))  # the ERA5 cells over Talisay and over Liloan
BEFORE, AFTER = 3, 3  # days around the hour when the storm was nearest. rain.py looks for the wettest 24 hours in them
LATE = {"156": 6, "186": 6}  # days after it for Nora and Ike, whose rain came when they had long passed
HOURLY = "precipitation", "wind_gusts_10m", "wind_speed_10m", "wind_direction_10m"


def fetch(near, after):
    a, b = (near - timedelta(days=BEFORE)).date(), (near + timedelta(days=after)).date()
    lat, lon = (",".join(str(p[k]) for p in POINTS) for k in (0, 1))
    url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={a}&end_date={b}&hourly={','.join(HOURLY)}&wind_speed_unit=ms&models=era5"
    with urllib.request.urlopen(url, timeout=60) as r:
        cells = json.load(r)
    for p, c in zip(POINTS, cells, strict=True):
        if (c["latitude"], c["longitude"]) != p:
            raise SystemExit(f"asked for the cell {p}, got {c['latitude']}, {c['longitude']}")
    return [c["hourly"] for c in cells]


def line(kind, i, h):
    """Rain in tenths of a millimetre, two figures of base 36 an hour. One figure each for gust in m/s, wind in half m/s and direction in tens of degrees, where due north counts as 350."""
    rain, gust, wind, to = (h[k] for k in HOURLY)
    if None in rain + gust + wind + to:
        raise SystemExit(f"storm {i}: the archive has hours without a value")
    whole = lambda v: int(v + 0.5)  # a half goes up. round() would take it to the even number
    one = lambda v: "0123456789abcdefghijklmnopqrstuvwxyz"[min(35, whole(v))]
    tenths = [divmod(whole(v * 10), 36) for v in rain]
    return " ".join(
        (
            kind,
            str(i),
            h["time"][0],
            str(len(rain)),
            "".join(one(a) + one(b) for a, b in tenths),
            "".join(map(one, gust)),
            "".join(one(v * 2) for v in wind),
            "".join(one(v / 10) for v in to),
        )
    )


if __name__ == "__main__":
    near = {r["id"]: datetime.fromisoformat(r["utc"]) for r in csv.DictReader(open("near_all2.csv"))}
    south, north = [], []
    for i in [r["id"] for r in csv.DictReader(open("storms.csv"))]:
        a, b = fetch(near[i], LATE.get(i, AFTER))
        south.append(line("ERA", i, a))
        north.append(line("NERA", i, b))
    half = len(north) // 2
    for name, lines in (("raw_a", south), ("raw_b1", north[:half]), ("raw_b2", north[half:])):
        with open(f"{name}.json", "w") as f:
            json.dump([{"text": json.dumps(lines)}], f)
        print(f"{name}.json: {len(lines)} storms")
