"""Shows flown tracks again: every drone moves exactly as ArduPilot flew it in the physics run, its camera held level by the gimbal, looking straight down.

arguments: names of the logs beside the world (d1-1 means worlds/d1-1.bin), then options: from=<s> speed=<x> shots=<folder> views=<file>
Keys: 1 to 4 follow a drone, 0 stays put, + and - change the speed, space stops the clock."""

import array, json, math, os, sys

from controller import Keyboard, Supervisor

bot = Supervisor()
dt = int(bot.getBasicTimeStep())
names = [a for a in sys.argv[1:] if "=" not in a]
opt = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
here = os.path.dirname(bot.getWorldPath())
ROW = 13


def load(n):
    a = array.array("f")
    a.frombytes(open(os.path.join(here, n + ".bin"), "rb").read())
    return a


logs = [load(n) for n in names]
# the moment of the first take-off
start = min(next((a[i * ROW] for i in range(len(a) // ROW) if a[i * ROW + 3] > a[3] + 0.3), 0) for a in logs) - 3
eyes = [bot.getDevice(f"eye{i}") for i in range(len(names))]
if "blind" not in opt:
    for e in eyes:
        e.enable(int(opt.get("eye", dt * 5)))
place = [
    (
        bot.getFromDef(f"D{i}").getField("translation"),
        bot.getFromDef(f"D{i}").getField("rotation"),
        bot.getFromDef(f"E{i}").getField("rotation"),
    )
    for i in range(len(names))
]


def mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def axis(q):
    x, y, z, w = q
    s = math.sqrt(x * x + y * y + z * z)
    return [0, 0, 1, 0] if s < 1e-9 else [x / s, y / s, z / s, 2 * math.atan2(s, w)]


DOWN = (0, math.sin(math.pi / 4), 0, math.cos(math.pi / 4))  # nose along x turned to look at the ground


def pose(i, t):
    """Place and attitude at t seconds after the start, between two rows of the log."""
    a = logs[i]
    n = len(a) // ROW
    u = (t + start - a[0]) / 0.04
    k = max(0, min(n - 2, int(u)))
    f = max(0.0, min(1.0, u - k))
    p, q = a[k * ROW : k * ROW + 8], a[k * ROW + ROW : k * ROW + ROW + 8]
    at = [p[j] * (1 - f) + q[j] * f for j in (1, 2, 3)]
    s = 1 if sum(p[j] * q[j] for j in (4, 5, 6, 7)) >= 0 else -1
    r = [p[j] * (1 - f) + s * q[j] * f for j in (4, 5, 6, 7)]
    l = math.sqrt(sum(v * v for v in r))
    return at, tuple(v / l for v in r)


def look(at, to):
    """Orientation of a view from one place to another, as Webots wants it: x forward, z up."""
    d = [b - a for a, b in zip(at, to)]
    yaw, pitch = math.atan2(d[1], d[0]), math.atan2(-d[2], math.hypot(d[0], d[1]))
    return axis(mul((0, 0, math.sin(yaw / 2), math.cos(yaw / 2)), (0, math.sin(pitch / 2), 0, math.cos(pitch / 2))))


def show(t):
    out = []
    for i in range(len(names)):
        at, q = pose(i, t)
        x, y, z, w = q
        yaw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
        level = mul((0, 0, math.sin(yaw / 2), math.cos(yaw / 2)), DOWN)
        place[i][0].setSFVec3f(at)
        place[i][1].setSFRotation(axis(q))
        place[i][2].setSFRotation(axis(mul((-x, -y, -z, w), level)))  # the gimbal undoes the lean
        out.append((at, yaw))
    return out


if "shots" in opt:  # pictures at given moments: a list of {t, name, eye} or {t, name, at, to, fov}
    os.makedirs(opt["shots"], exist_ok=True)
    film, cam = bot.getFromDef("FILM"), bot.getDevice("film")
    todo = json.load(open(opt["views"]))
    if any("eye" in s for s in todo):
        for e in eyes:
            e.enable(dt)
    if any("at" in s for s in todo):
        cam.enable(dt)
    for s in todo:
        now = show(s["t"])
        if "at" in s:
            base = now[s["with"]][0] if "with" in s else (0, 0, 0)
            at, to = ([u + v for u, v in zip(s[k], base)] for k in ("at", "to"))
            film.getField("translation").setSFVec3f(at)
            film.getField("rotation").setSFRotation(look(at, to))
            cam.setFov(s.get("fov", 0.85))
        bot.step(dt)
        bot.step(dt)
        if "at" in s:
            cam.saveImage(os.path.join(opt["shots"], s["name"]), 95)
        if "eye" in s:
            eyes[s["eye"]].saveImage(os.path.join(opt["shots"], s["name"]), 100)
        print(s["name"], flush=True)
    bot.simulationQuit(0)
    bot.step(dt)
    sys.exit()

keys = Keyboard()
keys.enable(dt)
speed, follow, t, held = float(opt.get("speed", 4)), 0, float(opt.get("from", 0)), -1
view = bot.getFromDef("VIEW")
end = max(a[len(a) - ROW] for a in logs) - start
while bot.step(dt) != -1:
    t = (t + dt / 1000 * speed) % end
    now = show(t)
    k = keys.getKey()
    if k != held:
        held = k
        if k in range(ord("1"), ord("1") + len(names)):
            follow = k - ord("0")
        elif k == ord("0"):
            follow = 0
        elif k in (ord("+"), ord("="), ord("+") + Keyboard.SHIFT):
            speed = min(64, speed * 2 or 1)
        elif k in (ord("-"), ord("_")):
            speed = speed / 2 if speed > 0.3 else 0
        elif k == ord(" "):
            speed = 0 if speed else 4
    if follow and view:
        (x, y, z), yaw = now[follow - 1]
        view.getField("position").setSFVec3f([x - 9 * math.cos(yaw), y - 9 * math.sin(yaw), z + 3.2])
        c = mul((0, 0, math.sin(yaw / 2), math.cos(yaw / 2)), (0, math.sin(0.16), 0, math.cos(0.16)))
        view.getField("orientation").setSFRotation(axis(c))
    bot.setLabel(
        0,
        f"{int(t) // 60}:{int(t) % 60:02d} after the first take-off, {speed:g} times real time. Keys 1 to {len(names)}: follow a drone. 0: stay. + and -: speed",
        0.01,
        0.01,
        0.06,
        0xFFFFFF,
        0,
        "Arial",
    )
