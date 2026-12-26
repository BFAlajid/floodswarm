/** Random operations through the very code and WebAssembly that the app ships. Every flight is checked against the rules.  node test/plan.test.ts [flights] [seed] */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { onMap, readArea } from "../src/area.ts";
import { MAXW } from "../src/core.ts";
import { MODELS } from "../src/drones.ts";
import { kmz, litchi, qgcPlan, runs, waypoints } from "../src/files.ts";
import { backAt } from "../src/flight.ts";
import { JOBS } from "../src/jobs.ts";
import { Planner, type Setup, type Unit, bestSize, grounded, usable } from "../src/plan.ts";
import { random } from "./random.ts";
const N = Number(process.argv[2] ?? 4000),
  here = fileURLToPath(new URL("..", import.meta.url)),
  wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm")));
const rnd = random(Number(process.argv[3] ?? 3)),
  pick = <T>(a: readonly T[]): T => a[Math.floor(rnd() * a.length)];
const planners = ["north", "south", "city", "mactan", "danao", "carcar"].map(
  (a) => new Planner(wasm, readArea(new Uint8Array(readFileSync(`${here}data/areas/${a}.bin`)))),
);
const late: number[] = [];
let moves = 0,
  ways = 0,
  joints = 0,
  flights = 0,
  bad = 0,
  ops = 0,
  photos = 0,
  kmTotal = 0,
  twice = 0,
  films = 0,
  bends = 0;
const t0 = Date.now(),
  perJob: Record<string, number> = {};
const fail = (why: string, ...x: unknown[]): void => {
  if (++bad < 15) console.log("FAIL", why, ...x);
};
const toLine = (o: [number, number], l: number[][]): number =>
  Math.min(
    ...l.slice(1).map((b, i) => {
      const a = l[i],
        dx = b[0] - a[0],
        dy = b[1] - a[1],
        t = Math.min(1, Math.max(0, ((o[0] - a[0]) * dx + (o[1] - a[1]) * dy) / (dx * dx + dy * dy || 1)));
      return Math.hypot(a[0] + dx * t - o[0], a[1] + dy * t - o[1]);
    }),
  );
while (flights < N) {
  const p = pick(planners),
    job = pick(JOBS),
    n = 1 + Math.floor(rnd() * 12),
    units: Unit[] = Array.from({ length: n }, (_, i) => {
      const m = pick(MODELS);
      return {
        name: `Drone ${i + 1}`,
        model: m.id,
        mins: Math.max(5, Math.round(usable(m.id) * (0.6 + 0.6 * rnd()))),
        packs: 3,
        hubs: 1,
        base: -1,
        out: rnd() < 0.08,
      };
    }),
    heat = rnd() < 0.2,
    x = rnd() * 8000,
    y = rnd() * 10000,
    own: [number, number][] = [];
  for (let i = 0; i < 6 && ops % 4 === 1; i++) {
    /* spots that crews tapped themselves, some of them right under a power line */
    const l = pick(p.area.lines),
      s = rnd() < 0.3 ? pick(l) : pick(p.area.spots),
      o: [number, number] = [Math.round(s[0] + rnd() * 300 - 150), Math.round(s[1] + rnd() * 300 - 150)];
    if (onMap(...o)) own.push(o);
  }
  const setup: Setup = {
    area: p.area.id,
    job: job.id,
    size: bestSize(units, heat, ops % 3 ? "film" : "photo"),
    wind: Math.round(rnd() * 8),
    from: Math.floor(rnd() * 360),
    range: pick([500, 1000, 2000, 4000]),
    clear: rnd() < 0.3,
    heat,
    camera: ops % 3 ? "film" : "photo",
    only: rnd() < 0.3 ? [1, 2, 3, 4, 5, 6].map(() => Math.floor(rnd() * p.area.barangays.length)) : [],
    first: rnd() < 0.3 ? [Math.floor(rnd() * p.area.barangays.length)] : [],
    box: job.over === "ground" ? [x, y, x + 500 + rnd() * 3500, y + 500 + rnd() * 3500] : undefined,
    own,
  };
  p.configure(setup, units);
  own.forEach((o, i) => {
    const wire = Math.min(...p.area.lines.map((l) => toLine(o, l)));
    if (p.spotOk(p.area.spots.length + i) && wire < 44.5) fail("a take-off spot under a power line", wire);
  });
  ops++;
  const down = (u: Unit): boolean => !!u.out || grounded(u, setup.wind);
  if (units.some((u) => !down(u)))
    for (let q = 0; q < p.count; q++)
      if (units[p.slice[q]] && down(units[p.slice[q]])) {
        fail("a part left with a drone that is lost or stays down");
        break;
      }
  const skip = new Uint8Array(p.count),
    seen = new Uint8Array(p.count),
    at = units.map(() => -1),
    out = p.core.f64("OUT", 22),
    A = p.area.airport,
    shut = new Uint8Array(p.area.pieces);
  p.mute = [];
  if (ops % 2)
    for (let i = 0; i < 600; i++) shut[Math.floor(rnd() * p.area.pieces)] = 1 + (i % 2); /* water on some roads */
  for (let round = 0; round < 3; round++)
    for (let k = 0; k < n; k++) {
      if (down(units[k])) continue;
      const mine = p.area.spots.length + Math.floor(rnd() * own.length),
        stay = own.length > 0 && rnd() < 0.5 && p.spotOk(mine),
        from = stay ? mine : at[k],
        r = p.next(k, skip, seen, from, rnd() * 200, "t", "t", stay, { shut });
      if (!r) continue;
      if (stay && r.spot !== mine) fail("not from the spot that the crew picked");
      if (from >= 0 && from !== r.spot) {
        moves++;
        const w = p.way(from, r.spot, { shut });
        if (w.length) {
          ways++;
          if (w.slice(1).some((i) => shut[i] === 1)) fail("the way leads through water");
          if (w[0] !== p.beside(from) || w[w.length - 1] !== p.beside(r.spot)) fail("the way ends elsewhere");
          for (let i = 1; i < w.length; i++) {
            const e = p.area.a,
              m = (j: number): number[] => [(e[j * 4] + e[j * 4 + 2]) / 2, (e[j * 4 + 1] + e[j * 4 + 3]) / 2],
              [ax, ay] = m(w[i - 1]),
              [bx, by] = m(w[i]);
            const d = Math.hypot(ax - bx, ay - by);
            if (d > 310) fail("a jump in the way", d);
            else if (d > 140) joints++; // where the open map left a gap of up to 250 m between two streets
          }
        }
      }
      flights++;
      photos += r.squares.length;
      kmTotal += r.flight.metres / 1000;
      perJob[job.id] = (perJob[job.id] ?? 0) + 1;
      const f = r.flight,
        m = f.model,
        S = p.spots[r.spot];
      out.fill(0);
      p.core.x.check(r.spot);
      if (out[11]) fail("inside the airport circle", p.area.id);
      if (out[12]) fail("under 20 m above ground or roofs");
      if (out[14]) fail("through a tall building or a power line");
      if (out[18]) fail("way home too low, or through the airport circle");
      if (out[20]) fail("behind a hill, out of sight of the remote");
      if (r.squares.some((q) => p.mute.some(([s, c]) => s === r.spot && c === q)))
        fail("sent where the crew had lost the signal");
      if (rnd() < 0.2) for (const q of r.squares.slice(-5)) p.mute.push([r.spot, q]);
      /* the file must hold every bend and every climb of the planned path. A climb or a descent may lie up to 6 m away from its place: the planner looks 25 m to every side */
      const W = p.core.f32("W3", MAXW * 4),
        nW = p.core.int("nW"),
        up = (i: number): number => W[i * 4 + 2] - f.spot.ground;
      for (let i = 0; i < nW; i++) {
        const x = W[i * 4],
          y = W[i * 4 + 1];
        let least = up(i),
          most = up(i),
          miss = Infinity;
        for (const s of [-1, 1])
          for (let j = i, l = 0; j + s >= 0 && j + s < nW && l < 12; j += s) {
            const e = Math.hypot(W[(j + s) * 4] - W[j * 4], W[(j + s) * 4 + 1] - W[j * 4 + 1]),
              at = (m: number): number => up(j) + (up(j + s) - up(j)) * Math.min(1, (m - l) / Math.max(e, 0.01));
            most = Math.max(most, at(12));
            if (l < 6) least = Math.min(least, at(6));
            l += e;
          }
        least -= 2;
        most += 2;
        for (let j = 1; j < f.points.length && miss > 0; j++) {
          const a = f.points[j - 1],
            b = f.points[j],
            dx = b.x - a.x,
            dy = b.y - a.y,
            t = Math.min(1, Math.max(0, ((x - a.x) * dx + (y - a.y) * dy) / (dx * dx + dy * dy || 1))),
            h = a.up + (b.up - a.up) * t;
          if (Math.hypot(a.x + dx * t - x, a.y + dy * t - y) < 7.1)
            miss = Math.min(miss, Math.max(0, least - h, h - most));
        }
        if (miss > 0) {
          fail("the file leaves the planned path", miss, "m at point", i, "of", nW, f.film ? "film" : "photos");
          break;
        }
      }
      f.points.forEach((b, i) => {
        const a = f.points[i - 1];
        if (a && !(a.photo && b.photo) && Math.hypot(a.x - b.x, a.y - b.y) < 2.9)
          fail("points too close together", Math.hypot(a.x - b.x, a.y - b.y), f.film);
      });
      if (f.secs > units[k].mins * 60 + 0.001) fail("longer than allowed", f.secs / 60, units[k].mins);
      if (m.cap && f.points.length > m.cap + 4) fail("too many points", f.points.length, m.id);
      for (const q of r.squares) {
        if (skip[q]) twice++;
        skip[q] = 2;
        if (rnd() < 0.7) {
          seen[q] = rnd() < 0.2 ? 2 : 1;
          skip[q] = 1;
        }
        if (Math.hypot(p.x(q) - S[0], p.y(q) - S[1]) > setup.range + 1) fail("out of range");
      }
      if (!f.film && f.points.filter((q) => q.photo).length !== r.squares.length) fail("photos do not match squares");
      if (
        f.times.length !== r.squares.length ||
        f.times.some((t, i) => !(t > (i ? f.times[i - 1] : 0))) ||
        f.times[f.times.length - 1] > f.span[1] + 0.01
      )
        fail("times along the route", f.times.length, r.squares.length, f.times.slice(-2), f.span, f.film);
      if (f.film) {
        const real = f.span[1] + 25 + f.points[f.points.length - 1].up / f.model.down;
        late.push(real / f.secs - 1);
        if (real > f.secs * 1.1) fail("the realistic clock is far beyond the battery plan", real / f.secs);
      }
      if (f.points.some((q) => q.up < 4.9)) fail("below the take-off height", Math.min(...f.points.map((q) => q.up)));
      if (f.film) {
        films++;
        bends += f.points.length;
        for (const q of r.squares) {
          let d = Infinity;
          for (let i = 1; i < f.points.length; i++) {
            const a = f.points[i - 1],
              b = f.points[i],
              dx = b.x - a.x,
              dy = b.y - a.y,
              t = Math.min(1, Math.max(0, ((p.x(q) - a.x) * dx + (p.y(q) - a.y) * dy) / (dx * dx + dy * dy || 1)));
            d = Math.min(d, Math.hypot(a.x + dx * t - p.x(q), a.y + dy * t - p.y(q)));
          }
          if (d > 7) fail("the film misses a square by", d);
        }
      }
      if (f.points.some((q, i) => i > 0 && Math.hypot(q.x - f.points[i - 1].x, q.y - f.points[i - 1].y) >= 1990))
        fail("leg too long");
      if (!setup.clear && f.points.some((q) => Math.hypot(q.x - A.x, q.y - A.y) < A.r))
        fail("a point inside the airport circle");
      if (f.points.some((q) => ![q.lon, q.lat, q.up].every(Number.isFinite))) fail("a point without a position");
      if (backAt(f) > 50) fail("turn-back level");
      if (flights % 10 === 0) {
        if (m.dji && kmz(f).length < 800) fail("kmz");
        if (litchi(f).split("\n").length !== f.points.length + 2) fail("csv");
        JSON.parse(qgcPlan(f));
        if (!waypoints(f).startsWith("QGC WPL 110")) fail("waypoints");
        const turns = runs(f).reduce((s, x) => s + x.metres, 0);
        if (Math.abs(turns - f.metres) > 2 + f.metres * 0.005)
          fail("turn list length", turns, f.metres, f.film, f.points.length);
      }
      at[k] = r.spot;
    }
}
if (twice) fail("squares given to two drones that share news", twice);
late.sort((a, b) => a - b);
console.log(
  `film flights by the realistic clock against the battery plan: ${(100 * late[late.length >> 1]).toFixed(1)}% in the middle, ${(100 * late[Math.floor(late.length * 0.99)]).toFixed(1)}% for 99 of 100, ${(100 * late[late.length - 1]).toFixed(1)}% at most`,
);
console.log(
  `${flights} flights from ${ops} operations (${JSON.stringify(perJob)}), ${photos} squares, ${Math.round(kmTotal)} km, ${films} film flights with ${(bends / Math.max(1, films)).toFixed(0)} points each, ${ways} of ${moves} moves with a way by road, ${joints} times over a gap in the open map: ${bad} rule breaks, ${((Date.now() - t0) / 1000).toFixed(0)} s`,
);
process.exit(bad ? 1 : 0);
