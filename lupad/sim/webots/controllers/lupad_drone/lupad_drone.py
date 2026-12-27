"""The nerves between Webots and ArduPilot: Webots moves the body, ArduPilot's own flight code moves the motors. One of these runs for every drone.

arguments: <number of the drone> <wind at 10 m, m/s> <from, degrees> <battery, Wh> <log file> [<W for a computer and a radio on board>]
Every step: read the drone's sensors in Webots, send them to ArduPilot over its JSON link, get four motor signals back, turn the motors.
Air drag, wind with height and gusts, and what the battery gives are worked out here, because Webots itself has only still air and no battery for motors.
"""

import math, random, socket, struct, sys

from controller import Supervisor

slot, wind, come, full, log = (
    int(sys.argv[1]),
    float(sys.argv[2]),
    math.radians(float(sys.argv[3])),
    float(sys.argv[4]),
    sys.argv[5],
)
bot = Supervisor()
dt_ms = int(bot.getBasicTimeStep())
dt = dt_ms / 1000
acc, gyr, gps, imu = (bot.getDevice(n) for n in ("accelerometer", "gyro", "gps", "inertial unit"))
for d in (acc, gyr, gps, imu):
    d.enable(dt_ms)
motors = [bot.getDevice(f"m{i}") for i in (1, 2, 3, 4)]
for m in motors:
    m.setPosition(math.inf)
    m.setVelocity(0)
me = bot.getSelf()
MASS, G, RHO, TOP = me.getField("mass").getSFFloat() if me.getField("mass") else 3.77, 9.81, 1.17, 880.0
AREA = 4 * math.pi * 0.203**2  # four rotors of 16 inches
LINEAR, FLAT = (
    0.018,
    0.0824,
)  # drag, fitted to two of the maker's numbers: 23 m/s at 35 degrees of tilt, and 41 minutes in the air at 10 m/s
IDLE, SHAFT, PROFILE = (
    28.0,
    0.75,
    107.0,
)  # W for the electronics, motor and controller efficiency, W for turning the rotors: 439 W in hover, the maker's 36 minutes
IDLE += float(sys.argv[6]) if len(sys.argv) > 6 else 0
rnd = random.Random(1000 + slot)
toward = (-math.sin(come), -math.cos(come))  # x east, y north
gust = [0.0, 0.0, 0.0]
slow, quick = 0.0, 0.0


def air(z):
    """Wind at this height: it grows from the ground up, with gusts of about 15 percent and a few seconds to a quarter of a minute."""
    global slow, quick
    w = wind * (max(z, 2.0) / 10) ** (1 / 7)
    for i in range(3):
        s = w * (0.13 if i < 2 else 0.06)
        T = 9.0 if i < 2 else 3.0
        gust[i] += -gust[i] * dt / T + s * math.sqrt(2 * dt / T) * rnd.gauss(0, 1)
    return toward[0] * w + gust[0], toward[1] * w + gust[1], gust[2]


sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("127.0.0.1", 9002 + 10 * slot))
sock.settimeout(60)
bot.step(dt_ms)
x0, y0, z0 = gps.getValues()
used, volts, omega, n = 0.0, 26.1, [0.0] * 4, 0
out = open(log, "wb", buffering=1 << 16) if log != "-" else None
pkt = struct.Struct("<HHI16H")
row = struct.Struct("<13f")
last, again, answer = -1, 0, b""
power = IDLE
while True:
    try:
        data, peer = sock.recvfrom(256)
    except socket.timeout:
        print(f"drone {slot}: ArduPilot is silent, stopping", flush=True)
        break
    magic, rate, count, *pwm = pkt.unpack(data[: pkt.size])
    if magic != 18458:
        continue
    if count == last:
        # The same question once more, because this computer was busy. The answer is on its way. A second one would make every later
        # motor signal a step older, and after some dozens of them the drone tumbles.
        again += 1
        if again % 3 == 0:  # or did it get lost?
            sock.sendto(answer, peer)
        continue
    last, again = count, 0
    x, y, z = gps.getValues()
    vx, vy, vz = gps.getSpeedVector()
    if vx != vx:
        vx = vy = vz = 0.0
    ax, ay, az = acc.getValues()
    p, q, r = gyr.getValues()
    qx, qy, qz, qw = imu.getQuaternion()
    # motors: a tenth of a second behind the signal at first, thrust grows with the square of the speed
    thrust, induced = 0.0, 0.0
    wx, wy, wz = air(z - z0 + 1)
    rx, ry, rz = vx - wx, vy - wy, vz - wz
    v2 = rx * rx + ry * ry
    for i in range(4):
        u = min(1.0, max(0.0, (pwm[i] - 1000) / 1000)) if pwm[i] else 0.0
        omega[i] += (math.sqrt(u) * TOP - omega[i]) * min(1.0, dt / 0.045)
        motors[i].setVelocity(omega[i])
        t = max(0.0, 3.38e-5 * omega[i] ** 2 - 1.47e-3 * omega[i] * rz)
        thrust += t
        vh2 = t / (2 * RHO * AREA / 4)
        vi = math.sqrt((-v2 + math.sqrt(v2 * v2 + 4 * vh2 * vh2)) / 2)
        induced += t * max(0.0, vi + rz * 0.9)
    s = math.sqrt(rx * rx + ry * ry + rz * rz)
    on = min(1.0, thrust / 10)
    k = LINEAR * on + 0.5 * RHO * FLAT * s
    me.addForce([-k * rx, -k * ry, -0.5 * RHO * 0.09 * abs(rz) * rz], False)
    turn = sum(o * o * o for o in omega) / (4 * 523.0**3)
    power = IDLE + (induced + PROFILE * turn * (1 + 4.65 * v2 / 107.0**2) + k * v2) / SHAFT if thrust > 0.5 else IDLE
    volts = 26.1 - 5.2 * min(1.0, used / full) - 0.018 * power / 23
    used += power * dt / 3600
    # to ArduPilot: north, east, down; nose, right, down
    m20, m21, m22 = 2 * (qx * qz - qw * qy), 2 * (qy * qz + qw * qx), 1 - 2 * (qx * qx + qy * qy)
    m00, m10 = 1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy + qw * qz)
    roll, pitch, yaw = math.atan2(m21, m22), math.asin(max(-1.0, min(1.0, m20))), math.atan2(m00, m10)
    answer = (
        b'\n{"timestamp":%.6f,"imu":{"gyro":[%.6f,%.6f,%.6f],"accel_body":[%.5f,%.5f,%.5f]},"position":[%.4f,%.4f,%.4f],"attitude":[%.6f,%.6f,%.6f],"velocity":[%.4f,%.4f,%.4f],"battery":{"voltage":%.3f,"current":%.3f},"velocity_wind":[%.3f,%.3f,%.3f]}\n'
        % (
            bot.getTime(),
            p,
            -q,
            -r,
            ax,
            -ay,
            -az,
            y - y0,
            x - x0,
            z0 - z,
            roll,
            pitch,
            yaw,
            vy,
            vx,
            -vz,
            volts,
            power / volts,
            wy,
            wx,
            -wz,
        )
    )
    sock.sendto(answer, peer)
    if out and n % (40 // dt_ms) == 0:  # 25 times a second: time, place, attitude, motors, wind along and across, power
        out.write(row.pack(bot.getTime(), x, y, z, qx, qy, qz, qw, omega[0], omega[1], wx, wy, power))
    n += 1
    if bot.step(dt_ms) == -1:
        break
if out:
    out.close()
