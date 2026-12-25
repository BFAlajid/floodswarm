import type { Model } from "./drones.ts";
import { toLonLat } from "./geo.ts";

export interface Point {
  x: number;
  y: number;
  lon: number;
  lat: number;
  /** metres above the take-off spot */ up: number;
  /** metres above the ground below */ agl: number;
  /** photo number, from 1 */ photo?: number;
}
export interface Place {
  x: number;
  y: number;
  lon: number;
  lat: number;
  ground: number;
  name: string;
}

/** One flight, ready to be written in any format. The first and last points hang right above the take-off spot. */
export interface Flight {
  id: string;
  title: string;
  model: Model;
  heat: boolean;
  /** stops at every photo point */ halts: boolean;
  /** films all the way, so the points are only the bends */ film: boolean;
  spot: Place;
  points: Point[];
  /** squares on the route, and when the drone is over each: seconds after take-off */ photos: number;
  times: number[];
  /** the centre of each of these squares */ over: [number, number][];
  /** when it reaches the first and the last point of the route */
  span: [number, number];
  /** safe height for flying straight home from anywhere on the route, above the take-off spot */
  home: number;
  /** the highest it gets above the ground right below it, and how many metres of the way are higher than 118 m: the legal 120, less what the height map can be off */
  top: number;
  high: number;
  speed: number;
  secs: number;
  metres: number;
  range: number;
  airport?: { lon: number; lat: number; r: number; name: string; clear: boolean };
}

/** Flight apps refuse points that lie too close together: 0.5 m, and 2 m in some versions. The planner climbs on the spot where the ground rises like a wall.
 *  Here such a climb starts a little earlier and a descent ends a little later, until all points are 3 m apart. The planner looks 25 m to every side, so a few metres of way do no harm. */
const APART = 3;
interface Bend {
  x: number;
  y: number;
  up: number;
  photo?: boolean;
}
function spread(p: Bend[]): void {
  const far = (a?: Bend, b?: Bend): number => (a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0),
    /* does the way climb steeply from the one to the other? */
    steep = (low?: Bend, high?: Bend): boolean =>
      !!low && !!high && high.up - low.up > 0.3 * Math.max(1, far(low, high)),
    /* move a point towards its other neighbour, if that leg is long enough */
    move = (a: Bend, to: Bend | undefined, by: number): boolean => {
      const l = far(a, to);
      if (!to || a.photo || l < APART + by) return false;
      a.x += ((to.x - a.x) * by) / l;
      a.y += ((to.y - a.y) * by) / l;
      return true;
    };
  for (let i = 1, guard = p.length * 30; i < p.length && guard > 0; guard--) {
    const a = p[i - 1],
      b = p[i],
      by = APART - far(a, b),
      top = Math.max(a.up, b.up),
      before = p[i - 2] as Bend | undefined,
      after = p[i + 1] as Bend | undefined;
    if (by < 0.01 || (a.photo && b.photo)) {
      i++;
      continue;
    }
    if (Math.abs(a.up - b.up) >= 1) {
      /* a step: start the climb earlier, end the descent later. No room for that: fly the low point at the upper height */
      if (!(b.up > a.up ? move(a, before, by) : move(b, after, by))) a.up = b.up = top;
    } else {
      /* on one level: one of the two goes, but not a photo. Better to move them apart than to lose the end of a climb or the start of a descent */
      const dropB = !b.photo && !steep(after, b),
        dropA = !a.photo && !steep(before, a);
      if (dropA || dropB || !(move(a, before, by) || move(b, after, by))) {
        a.up = b.up = top;
        p.splice(dropB || (!dropA && !b.photo) ? i : i - 1, 1);
      }
    }
    i = Math.max(1, i - 2);
  }
}

/** Turn the core's path (x, y, height above sea level, kind) into flight points. Kind 1 is a photo. keep: a film flight needs only these points. */
export function toPoints(
  w: ArrayLike<number>,
  n: number,
  box: number[],
  zone: number,
  spotGround: number,
  ground: (x: number, y: number) => number,
  keep?: ArrayLike<number>,
): Point[] {
  const bends: Bend[] = [],
    out: Point[] = [];
  let photo = 0;
  for (let i = 0; i < n; i++)
    if (!keep || keep[i])
      bends.push({
        x: w[i * 4],
        y: w[i * 4 + 1],
        up: w[i * 4 + 2] - spotGround,
        photo: !keep && w[i * 4 + 3] === 1,
      });
  spread(bends);
  // one square right above the take-off spot: flight apps want two points or more, so step 6 m aside and come back
  if (bends.length === 1) bends.push({ ...bends[0], y: bends[0].y + 6, photo: false }, { ...bends[0], photo: false });
  const add = (x: number, y: number, z: number, isPhoto = false): void => {
    const [lon, lat] = toLonLat(box[0] + x, box[1] + y, zone);
    out.push({
      x,
      y,
      lon,
      lat,
      up: Math.round(z * 10) / 10,
      agl: Math.round(z + spotGround - ground(x, y)),
      ...(isPhoto ? { photo: ++photo } : {}),
    });
  };
  bends.forEach((b, i) => {
    if (i) {
      // flight apps refuse legs of 2 km and more
      const a = bends[i - 1],
        k = Math.ceil(Math.hypot(a.x - b.x, a.y - b.y) / 1900);
      for (let j = 1; j < k; j++)
        add(a.x + ((b.x - a.x) * j) / k, a.y + ((b.y - a.y) * j) / k, a.up + ((b.up - a.up) * j) / k);
    }
    add(b.x, b.y, b.up, b.photo);
  });
  return out;
}

/** How high above the ground right below it does a route get, and on how many metres of the way is it higher than 118 m? */
export function highest(
  points: Point[],
  spotGround: number,
  ground: (x: number, y: number) => number,
): { top: number; high: number } {
  let top = 0,
    high = 0;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1],
      b = points[i],
      l = Math.hypot(b.x - a.x, b.y - a.y),
      n = Math.ceil(l / 10) || 1;
    for (let k = 0; k <= n; k++) {
      const f = k / n,
        h = a.up + (b.up - a.up) * f + spotGround - ground(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f);
      top = Math.max(top, h);
      if (h > 118 && k < n) high += l / n;
    }
  }
  return { top, high };
}

/** When a film flight really passes each point of the path, in seconds after take-off. The core's own times are longer on purpose, because the battery has to last for them.
 *  Fitted to 71 flights of ArduPilot in the simulator, 4,700 legs, wind 0 to 10 m/s: off by 17 s on average at the end of a flight. A real drone may differ, so crews can correct it. */
export function clockOfPath(
  w: ArrayLike<number>,
  n: number,
  keep: ArrayLike<number>,
  speed: number,
  up: number,
  down: number,
  ground: number,
): Float64Array {
  const t = new Float64Array(n),
    at = (i: number, k: number): number => w[i * 4 + k];
  if (!n) return t;
  t[0] = 4 + Math.max(0, at(0, 2) - ground) / up;
  let a = 0,
    px = 0,
    py = 0;
  for (let b = 1; b < n; b++) {
    if (!keep[b]) continue;
    const dx = at(b, 0) - at(a, 0),
      dy = at(b, 1) - at(a, 1),
      dz = at(b, 2) - at(a, 2),
      l = Math.hypot(dx, dy),
      p = Math.hypot(px, py);
    if (l > 0 && p > 0)
      t[a] += 2.8 * Math.min(1, 1.25 * Math.sqrt(Math.max(0, (1 - (dx * px + dy * py) / (l * p)) / 2))); // slower round the bend: 0.5 s at 15 degrees, 2.5 at a right angle, 2.8 when it turns back
    const leg = Math.max(l / speed, dz > 0 ? dz / up : -dz / down) + 6 * Math.max(0, 1 - l / 60); // a short leg is never flown at full speed
    for (let i = a + 1; i <= b; i++) {
      const u = l > 1 ? Math.min(1, Math.hypot(at(i, 0) - at(a, 0), at(i, 1) - at(a, 1)) / l) : 1;
      t[i] = t[a] + leg * u;
    }
    a = b;
    px = dx;
    py = dy;
  }
  return t;
}

/** Battery percent at which this flight must turn back: enough to fly home from its farthest point and land on a battery that has lost a third of its capacity, plus ten. */
export function backAt(f: Flight): number {
  const far = Math.max(...f.points.map((p) => Math.hypot(p.x - f.spot.x, p.y - f.spot.y))),
    up = Math.max(f.home, ...f.points.map((p) => p.up)),
    secs = far / f.speed + up / f.model.down + 40;
  return Math.min(50, Math.max(20, Math.ceil((secs / (f.model.cruise * 60 * 0.92 * 0.72)) * 100) + 10));
}
/** What the app's own height limit must allow, above the take-off spot: the highest point of the route or the way home, and a little more. DJI's apps start at 120 m and stop the climb there. */
export const limit = (f: Flight): number =>
  Math.ceil(Math.max(20, f.home, ...f.points.map((p) => p.up)) / 10) * 10 + 10;
export const clock = (s: number): string =>
  `${Math.floor(s / 60)} min ${String(Math.round(s % 60)).padStart(2, "0")} s`;
export const bearing = (a: Point, b: Point): number =>
  (Math.round((Math.atan2(b.x - a.x, b.y - a.y) * 180) / Math.PI) + 360) % 360;
