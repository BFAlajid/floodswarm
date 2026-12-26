/** From an operation (area, job, drones, what is known so far) to the next flight of one drone. */
import { type Area, type Spot, groundAt, loadCore, lonLat, spotName } from "./area.ts";
import { BINS, Core, MAXNOT, MAXS, MAXW } from "./core.ts";
import { type Camera, FIELD, PLAN, aloft, calm, footprint, halts, model } from "./drones.ts";
import { type Flight, type Place, clockOfPath, highest, toPoints } from "./flight.ts";
import { jobOf } from "./jobs.ts";

export interface Setup {
  area: string;
  job: string;
  /** side of one square in metres. All phones of one operation share it. */
  size: number;
  /** wind near the ground in m/s, as people and bulletins measure it, and the direction it comes from, degrees */
  wind: number;
  from: number;
  /** how far a drone may go from its pilot, metres */
  range: number;
  /** written leave to fly inside the airport circle */
  clear: boolean;
  /** heat camera on, for night work */
  heat: boolean;
  /** film the whole flight without stopping (the default), or stop for a photo over every square */
  camera?: Camera;
  /** only these barangays (empty for all), and which of them come first */
  only: number[];
  first: number[];
  /** take-off spots that crews added themselves, metres on the map. Every phone has its own six places in the list, see OWN in log.ts */
  own?: ([number, number] | null)[];
  /** take-off spots that somebody found to be of no use, by number. No plan sends a crew there */
  bad?: number[];
  /** drawn area for ground jobs: west, south, east, north in metres */
  box?: [number, number, number, number];
  /** the one place where all cars start, metres on the map. Without it every crew waits in its own part of town */
  start?: [number, number];
}
export interface Unit {
  name: string;
  model: string;
  /** minutes one flight may use */ mins: number;
  packs: number;
  /** chargers in the car. Each fills one battery after the other */ hubs?: number;
  /** where the crew starts, -1 to let Lupad choose */ base: number;
  out?: boolean;
}

/** Share of the flight time given up for every m/s of wind up there. */
const WINDY = 0.015;
export const MAX_UNITS = 12,
  MAX_AGL = 120,
  LAYERS = [95, 105, 115];
export const layerOf = (k: number): number => LAYERS[k % 3];
export const usable = (id: string): number => Math.round(model(id).cruise * PLAN);
/** Seconds of one battery that a plan may use in this wind. */
export const planned = (u: Unit, wind: number): number => u.mins * 60 * (1 - WINDY * aloft(wind));
/** Too much wind for this drone today. */
export const grounded = (u: Unit, wind: number): boolean => wind > calm(model(u.model));

/** The largest square that every camera in the fleet covers. A photo must hold the whole square. A film sees a strip as wide as the long side of its picture; 6 m on each side are kept for wind and GPS. */
export function bestSize(units: Unit[], heat: boolean, camera?: Camera): number {
  const film = camera !== "photo";
  let s = film ? 120 : 100;
  for (const u of units) {
    const m = model(u.model),
      [long, short] = footprint(heat && m.heat ? m.heat : m.fov, LAYERS[0]);
    s = Math.min(s, film ? long - 12 : short * 1.02);
  }
  return Math.max(50, Math.floor(s / 5) * 5);
}

export interface Plan {
  squares: number[];
  flight: Flight;
  spot: number;
  /** seconds of packing and driving before take-off */ drive: number;
  value: number;
}
/** What the crew knows about the roads: 1 for a street piece under water, 2 for one in a square with water. car: the piece where the car stands when that is not its last take-off spot. latest: seconds until the last take-off before dark. wait: seconds until the next battery is full, and what can be driven in that time costs nothing. */
export interface Road {
  shut?: Uint8Array;
  car?: number;
  latest?: number;
  wait?: number;
}

export class Planner {
  readonly core: Core;
  readonly area: Area;
  setup!: Setup;
  units: Unit[] = [];
  /** the area's spots, then the crews' own */ spots: Spot[] = [];
  /** cells across, and for every square: its cell number, centre, value, and why it cannot be flown */
  across = 0;
  count = 0;
  cell = new Int32Array(0);
  index = new Map<number, number>();
  private listStart = new Int32Array(0);
  private list = new Int32Array(0);
  /** the square of every street piece, -1 for none */ of = new Int32Array(0);
  private bins = new Map<number, number[]>();
  private bad = new Set<number>();
  /** where crews lost the signal: from this take-off spot, over this square. No flight goes there from that spot again */
  mute: [spot: number, square: number][] = [];

  constructor(wasm: WebAssembly.Module | WebAssembly.Instance, area: Area) {
    this.core = new Core(wasm);
    this.area = area;
    loadCore(this.core, area);
  }

  configure(setup: Setup, units: Unit[]): void {
    const c = this.core,
      a = this.area,
      job = jobOf(setup.job),
      t = (setup.from * Math.PI) / 180;
    this.setup = setup;
    this.units = units;
    const w = aloft(setup.wind);
    c.set({
      size: setup.size,
      clear: 35,
      maxAgl: MAX_AGL,
      wx: -Math.sin(t) * w,
      wy: -Math.cos(t) * w,
      airport: setup.clear ? 1 : 0,
      turn: 3,
      block: 250,
      drive: 5,
      pack: 420,
      review: 4,
      moves: 1,
      steep: 15,
      fresh: 0.3,
      quiet: 0.01,
      latest: 0,
    });
    this.spots = [
      ...a.spots,
      ...(setup.own ?? [])
        .slice(0, MAXS - a.spots.length)
        .map((p): Spot =>
          p
            ? [...p, "Own spot", "", ...this.nearBarangay(...p), Math.round(groundAt(a, ...p) * 10) / 10]
            : [-9999, -9999, "", "", "", "", 0],
        ), // an empty place, never used
    ];
    c.f32("SP", this.spots.length * 2).set(this.spots.flatMap((s) => [s[0], s[1]]));
    c.f32("SG", this.spots.length).set(this.spots.map((s) => s[6]));
    c.setInt("ns", this.spots.length);
    this.bad = new Set(setup.bad);
    c.u8("STOP", this.spots.length).set(this.spots.map((s, i) => (s[2] && !this.bad.has(i) ? 1 : 0)));
    c.f32("WT", 20).set(job.weights.flat());
    const only = new Set(setup.only),
      first = new Set(setup.first),
      own = c.i32("RO", a.pieces).fill(-1);
    if (job.over === "ground") {
      const b = setup.box ?? [0, 0, 0, 0],
        s = setup.size;
      let n = 0;
      const X = c.f32("QX", 24000),
        Y = c.f32("QY", 24000),
        W = c.f32("QW", 24000);
      for (let j = Math.floor(b[1] / s); (j + 0.5) * s < b[3]; j++)
        for (let i = Math.floor(b[0] / s); (i + 0.5) * s < b[2]; i++)
          if (n < 24000 && (j + 0.5) * s >= b[1] && (i + 0.5) * s >= b[0]) {
            X[n] = (i + 0.5) * s;
            Y[n] = (j + 0.5) * s;
            W[n++] = 1;
          }
      c.setInt("nq", n);
      c.x.area_squares();
    } else {
      let n = 0;
      const P = c.f32("PC", a.pieces * 4),
        L = c.u8("PL", a.pieces),
        K = c.u8("PK", a.pieces);
      for (let i = 0; i < a.pieces; i++)
        if (!only.size || only.has(a.bgy[i])) {
          P.set(a.a.subarray(i * 4, i * 4 + 4), n * 4);
          L[n] = a.level[i];
          K[n] = a.road[i];
          own[i] = n++;
        }
      c.setInt("np", n);
      if (c.x.squares() < 0) throw new Error("Too many squares. Pick fewer barangays or larger squares.");
    }
    const n = (this.count = c.int("nq")),
      s = setup.size,
      X = c.f32("QX", n),
      Y = c.f32("QY", n);
    this.across = Math.floor(14000 / s) + 1;
    this.cell = new Int32Array(n);
    this.index = new Map();
    for (let q = 0; q < n; q++) {
      this.cell[q] = Math.floor(Y[q] / s) * this.across + Math.floor(X[q] / s);
      this.index.set(this.cell[q], q);
    }
    /* street pieces of every square. A square whose streets its neighbours have in the picture is left out, and they take its streets */
    const start = new Int32Array(n + 1),
      where = (this.of = new Int32Array(a.pieces).fill(-1)),
      Q = c.i32("PQ", a.pieces),
      mine = c.i32("RO", a.pieces);
    this.bins = new Map();
    for (let i = 0; i < a.pieces; i++) {
      const q = mine[i] < 0 ? -1 : Q[mine[i]];
      if (q < 0) continue;
      where[i] = q;
      start[q + 1]++;
      const b =
          Math.floor((a.a[i * 4 + 1] + a.a[i * 4 + 3]) / 160) * 1000 + Math.floor((a.a[i * 4] + a.a[i * 4 + 2]) / 160),
        l = this.bins.get(b);
      if (l) l.push(i);
      else this.bins.set(b, [i]);
    }
    for (let q = 0; q < n; q++) start[q + 1] += start[q];
    const fill = start.slice(),
      list = new Int32Array(start[n]);
    for (let i = 0; i < a.pieces; i++) if (where[i] >= 0) list[fill[where[i]]++] = i;
    this.listStart = start;
    this.list = list;
    if (first.size && job.over === "streets") {
      const W = c.f32("QW", n);
      for (let q = 0; q < n; q++) if (this.pieces(q).some((p) => first.has(a.bgy[p]))) W[q] *= 4;
    }
    c.f32("QB", n).set(c.f32("QW", n));
    c.x.ready(LAYERS[1]);
    if (c.x.roads() < 0) throw new Error("Too many streets on this map.");
    c.setInt("nd", Math.max(1, units.length));
    units.forEach((u, k) => this.row(k, u));
    c.x.slices();
    c.x.take_over(units.reduce((b, u, k) => (u.out || grounded(u, setup.wind) ? b | (1 << k) : b), 0));
  }
  /** Street pieces in a square. */
  pieces(q: number): Int32Array {
    return this.list.subarray(this.listStart[q], this.listStart[q + 1]);
  }
  /** The street piece nearest to a place, within reach metres, and only among those of the job. */
  streetAt(x: number, y: number, reach: number): number {
    let best = -1,
      d = reach;
    const a = this.area.a,
      I = Math.floor(x / 80),
      J = Math.floor(y / 80),
      r = Math.ceil(reach / 80) + 1;
    for (let j = J - r; j <= J + r; j++)
      for (let i = I - r; i <= I + r; i++)
        for (const p of this.bins.get(j * 1000 + i) ?? []) {
          const ax = a[p * 4],
            ay = a[p * 4 + 1],
            bx = a[p * 4 + 2] - ax,
            by = a[p * 4 + 3] - ay,
            t = Math.min(1, Math.max(0, ((x - ax) * bx + (y - ay) * by) / (bx * bx + by * by || 1))),
            e = Math.hypot(ax + t * bx - x, ay + t * by - y);
          if (e < d) {
            d = e;
            best = p;
          }
        }
    return best;
  }
  /** The street piece nearest to a place, any of the area. */
  roadAt(x: number, y: number, reach: number): number {
    const a = this.area.a;
    let best = -1,
      d = reach;
    for (let p = 0; p < this.area.pieces; p++) {
      const ax = a[p * 4],
        ay = a[p * 4 + 1];
      if (Math.abs(ax - x) > reach + 60 || Math.abs(ay - y) > reach + 60) continue;
      const bx = a[p * 4 + 2] - ax,
        by = a[p * 4 + 3] - ay,
        t = Math.min(1, Math.max(0, ((x - ax) * bx + (y - ay) * by) / (bx * bx + by * by || 1))),
        e = Math.hypot(ax + t * bx - x, ay + t * by - y);
      if (e < d) {
        d = e;
        best = p;
      }
    }
    return best;
  }
  /** The square that a drone at this place has in the picture: the one whose centre is nearest. */
  squareAt(x: number, y: number): number | undefined {
    const s = this.setup.size,
      X = this.core.f32("QX", this.count),
      Y = this.core.f32("QY", this.count),
      I = Math.floor(x / s),
      J = Math.floor(y / s);
    let best: number | undefined,
      d = s;
    for (let j = J - 1; j <= J + 1; j++)
      for (let i = I - 1; i <= I + 1; i++) {
        const q = i < 0 || i >= this.across ? undefined : this.index.get(j * this.across + i);
        if (q === undefined) continue;
        const e = Math.hypot(X[q] - x, Y[q] - y);
        if (e < d) {
          d = e;
          best = q;
        }
      }
    return best;
  }
  get why(): Uint8Array {
    return this.core.u8("WHY", this.count);
  }
  get value(): Float32Array {
    return this.core.f32("QW", this.count);
  }
  get slice(): Uint8Array {
    return this.core.u8("SLICE", this.count);
  }
  x(q: number): number {
    return this.core.f32("QX", this.count)[q];
  }
  y(q: number): number {
    return this.core.f32("QY", this.count)[q];
  }
  spotOk(s: number): boolean {
    return !!this.spots[s]?.[2] && !this.bad.has(s) && this.core.u8("spotOk", this.spots.length)[s] === 1;
  }
  private nearBarangay(x: number, y: number): [string, string] {
    const a = this.area;
    let b = 0,
      d = Infinity;
    for (let i = 0; i < a.pieces; i++) {
      const e = (a.a[i * 4] - x) ** 2 + (a.a[i * 4 + 1] - y) ** 2;
      if (e < d) {
        d = e;
        b = a.bgy[i];
      }
    }
    return a.barangays[b];
  }
  /** Allowed take-off spots, nearest first, with the distance in metres. */
  nearSpots(x: number, y: number, n: number): { s: number; d: number }[] {
    return this.spots
      .map((p, s) => ({ s, d: Math.hypot(p[0] - x, p[1] - y) }))
      .filter((e) => this.spotOk(e.s))
      .sort((p, q) => p.d - q.d)
      .slice(0, n);
  }

  private row(k: number, u: Unit, wait = 0): void {
    const m = model(u.model);
    this.core.drone(k, {
      speed: m.speed,
      up: m.up,
      down: m.down,
      use: planned(u, this.setup.wind),
      range: this.setup.range,
      agl: layerOf(k),
      stop: halts(m, this.setup.camera) ? m.halt : 0,
      batt: u.packs,
      swap: Math.max(240, wait),
      charge: m.charge * 60,
      spot: u.base,
      start: 0,
      cap: m.cap,
      full: m.cruise * FIELD * 60,
      air: m.air,
      film: this.setup.camera === "photo" ? 0 : 1,
      hubs: u.hubs ?? 1,
      wind: 99,
      rain: 99,
    });
  }
  place(s: number): Place {
    const p = this.spots[s],
      [lon, lat] = lonLat(this.area, p[0], p[1]);
    return { x: p[0], y: p[1], lon, lat, ground: p[6], name: spotName(p) };
  }

  /** Next flight for unit k. skip: 1 for squares that are done, 2 for squares in someone else's flight. seen: 1 for squares marked dry, 2 for squares with water.
   *  quiet: minutes since this crew last heard from the others. stay: take off from there and nowhere else. */
  next(
    k: number,
    skip: Uint8Array,
    seen: Uint8Array,
    from: number,
    quiet: number,
    title: string,
    id: string,
    stay = false,
    road: Road = {},
  ): Plan | null {
    const c = this.core,
      on = road.car !== undefined;
    this.row(k, this.units[k], road.wait);
    c.set({ moves: stay ? 0 : 1, latest: road.latest ?? 0 });
    c.x.ready(layerOf(k));
    c.u8("SKIP", this.count).set(skip);
    this.stand(from, road);
    const learn = this.setup.job === "flood";
    if (learn) {
      c.u8("SEEN", this.count).set(seen);
      c.x.learn();
    } /* water lies next to water */
    const mute = this.mute.slice(-MAXNOT);
    c.i32("NOTS", mute.length).set(mute.map((x) => x[0]));
    c.i32("NOTQ", mute.length).set(mute.map((x) => x[1]));
    c.setInt("nnot", mute.length);
    const secs = c.x.plan_next(
      k,
      on && !stay ? -1 : from,
      c.x.away_for(quiet, this.units.filter((v) => !v.out && !grounded(v, this.setup.wind)).length),
      0,
    );
    c.setInt("nnot", 0);
    if (learn) {
      c.u8("SEEN", this.count).fill(0);
      this.value.set(c.f32("QB", this.count));
    }
    if (secs <= 0) return null;
    const s = c.int("spot"),
      plan = this.read(k, title, id),
      go = from < 0 && !on ? 0 : from === s && !on ? 0 : 420 + Math.min(5400, c.x.by_car(this.beside(s)));
    return { ...plan, drive: go };
  }
  /** The street piece beside a take-off spot, where the car stands. */
  beside(s: number): number {
    return s < 0 ? -1 : this.core.i32("SR", this.spots.length)[s];
  }
  private stand(from: number, road: Road): void {
    const c = this.core,
      s = c.u8("SHUT", this.area.pieces);
    if (road.shut) s.set(road.shut);
    else s.fill(0);
    c.u8("NOGO", this.spots.length).fill(0);
    c.setInt("carAt", road.car ?? this.beside(from));
  }
  /** The street piece where all cars start, when they share a base. */
  get base(): number | undefined {
    const b = this.setup.start,
      i = b ? this.roadAt(b[0], b[1], 400) : -1;
    return i < 0 ? undefined : i;
  }
  /** The street pieces to drive from one take-off spot to another, round the water that is known. Empty when there is no way. */
  way(from: number, to: number, road: Road): number[] {
    const c = this.core;
    if (from === to && road.car === undefined) return [];
    this.stand(from, road);
    c.x.by_road(c.int("carAt"), 1e9);
    const n = c.x.way(this.beside(to));
    return [...c.i32("WAY", n)].reverse();
  }
  /** The same flight again, from the squares and the take-off spot alone. */
  rebuild(k: number, squares: number[], spot: number, title: string, id: string): Plan {
    const c = this.core;
    this.row(k, this.units[k]);
    c.x.ready(layerOf(k));
    c.i32("R", squares.length).set(squares);
    c.setInt("nR", squares.length);
    c.x.route(k, spot);
    return { ...this.read(k, title, id), drive: 0 };
  }
  private read(k: number, title: string, id: string): Omit<Plan, "drive"> {
    const c = this.core,
      a = this.area,
      m = model(this.units[k].model),
      s = c.int("spot"),
      n = c.int("nR"),
      place = this.place(s),
      air = lonLat(a, a.airport.x, a.airport.y);
    const film = this.setup.camera !== "photo",
      points = toPoints(
        c.f32("W3", MAXW * 4),
        c.int("nW"),
        a.box,
        a.zone,
        place.ground,
        (x, y) => c.x.ground(x, y),
        film ? c.u8("KEEP", MAXW) : undefined,
      );
    let times = [...c.f32("RT", n)],
      span: [number, number] = [
        12 + (points[0]?.up ?? 0) / m.up,
        Math.max(c.num("time") - 25 - (points.at(-1)?.up ?? 0) / m.down, times.at(-1) ?? 0),
      ];
    if (film) {
      const w = c.f32("W3", MAXW * 4),
        k = c.int("nW"),
        t = clockOfPath(w, k, c.u8("KEEP", MAXW), m.speed, m.up, m.down, place.ground);
      times = [];
      for (let i = 0; i < k; i++)
        if (w[i * 4 + 3] === 1) times.push(Math.max((times.at(-1) ?? 0) + 0.1, Math.round(t[i] * 10) / 10));
      span = [t[0], Math.max(t[Math.max(0, k - 1)], times.at(-1) ?? 0)];
    } // two squares can lie a few metres apart
    const squares = [...c.i32("R", n)];
    return {
      squares,
      spot: s,
      value: c.num("value"),
      flight: {
        id,
        title,
        model: m,
        heat: this.setup.heat && !!m.heat,
        halts: halts(m, this.setup.camera),
        film,
        spot: place,
        points,
        photos: n,
        times,
        over: squares.map((q) => [this.x(q), this.y(q)]),
        span,
        home: c.num("home") - place.ground,
        ...highest(points, place.ground, (x, y) => groundAt(a, x, y)),
        speed: m.speed,
        secs: c.num("time"),
        metres: c.num("dist"),
        range: this.setup.range,
        airport: { lon: air[0], lat: air[1], r: a.airport.r, name: a.airport.name, clear: this.setup.clear },
      },
    };
  }
  /** One rehearsal: a made-up flood, then the whole operation with ordinary bad luck. Gives the share the command post knows, every five minutes for eight hours: of the streets under water,
   *  or of the value of all streets for the other jobs. */
  rehearse(seed: number, hours: number, sync: number, lose: number): { heard: Float32Array; flights: number } {
    const c = this.core,
      flood = this.setup.job === "flood";
    c.f64("M", 19).set([
      seed,
      hours,
      0,
      sync,
      lose,
      1.5,
      0.06,
      0.05,
      0.02,
      0,
      0.9,
      this.setup.camera === "photo" ? 0 : 1,
      90,
      30,
      flood ? 1 : 0,
      15,
      0.012,
      (this.base ?? -1) + 1,
      0,
    ]);
    c.setInt("nd", this.units.length);
    c.set({ moves: 1, latest: 0 });
    this.units.forEach((u, k) => this.row(k, u));
    if (flood) c.x.rehearse();
    else {
      c.u8("WP", this.area.pieces).fill(0);
      c.x.simulate();
    }
    return { heard: c.f32("POST", BINS).slice(), flights: c.f64("OUT", 1)[0] };
  }
}
/** Minutes until a share of the streets is known, from the average of the rehearsals. Null when it takes longer than they lasted. */
export function reach(heard: ArrayLike<number>, share: number): number | null {
  for (let i = 1; i < heard.length; i++)
    if (heard[i] >= share) {
      const a = heard[i - 1],
        b = heard[i];
      return 5 * (i - 1 + (b > a ? (share - a) / (b - a) : 1));
    }
  return null;
}
