/** One whole operation with everything real except the drones' bodies, the water and the people.
 *
 * Real: the app's own code on one phone per crew plus the command post, text codes, the exported flight files,
 * and ArduPilot's flight code for every drone. Phones disagree about the time, messages lose parts, crews meet by chance,
 * and one drone is lost on the way. The second person of each crew taps water while the drone films, on the square that the
 * phone shows at that moment, misses one in ten, calls it in, and plays the film back after landing.
 *
 * node sim/swarm.ts <out folder> [area] [metres from the pilot] [wind] [seed] [models, comma separated] [ports from]
 */
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { waypoints } from "../src/files.ts";
import { lonLat } from "../src/area.ts";
import { backAt } from "../src/flight.ts";
import { type Leg, type Log, legKey, merge, newLog, opText, pack, unpack } from "../src/log.ts";
import { usable } from "../src/plan.ts";
import { random } from "../test/random.ts";
type Store = typeof import("../src/store.ts");

const [
  out = "build/swarm",
  area = "north",
  range = "2000",
  wind = "3",
  seedText = "1",
  fleet = "m30t,m30t,mini4,mini4",
  ports = "10",
] = process.argv.slice(2);
const here = fileURLToPath(new URL("..", import.meta.url)),
  models = fleet.split(","),
  N = models.length,
  PACKS = 3;
mkdirSync(out, { recursive: true });
const rnd = random(Number(seedText) * 7919 + 13);
const wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm"))),
  sleep = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms));
let bad = 0;
const fail = (why: string, ...x: unknown[]): void => {
  bad++;
  console.log("FAIL", why, ...x);
};

/* ---------- phones: the same code, each with its own memory and its own idea of the time ---------- */
interface Phone {
  S: Store;
  off: number;
  name: string;
}
let clock = 0,
  off = 0;
const BASE = Date.parse("2026-12-28T00:00:00Z"); // eight in the morning in Cebu
Date.now = () => BASE + Math.round((clock + off) * 1000);
const phones: Phone[] = [];
for (let i = 0; i <= N; i++)
  phones.push({
    S: (await import(`../src/store.ts?phone=${i}`)) as Store,
    off: i ? Math.round(rnd() * 80 - 40) : 0,
    name: i ? `crew ${i}` : "command post",
  });
async function on<T>(p: Phone, f: (S: Store) => T | Promise<T>): Promise<T> {
  off = p.off;
  const r = await f(p.S);
  off = 0;
  return r;
}
const ready = async (S: Store): Promise<void> => {
  for (let i = 0; i < 2000 && (!S.get().planner || S.get().busy); i++) await sleep(5);
  if (!S.get().planner) throw new Error(S.get().busy);
};
for (const p of phones)
  await on(p, async (S) => {
    await S.begin(wasm, async (id) => new Uint8Array(readFileSync(`${here}data/areas/${id}.bin`)));
    await ready(S);
  });
const H = phones[0],
  crews = phones.slice(1);
let water = new Map<number, number>();
const under = (c: number): number => water.get(c) ?? 0;
await on(H, async (S) => {
  S.change(
    { area, range: Number(range), wind: Number(wind), from: 60 },
    models.map((m, i) => ({ name: `Drone ${i + 1}`, model: m, mins: usable(m), packs: PACKS, base: -1 })),
  );
  await sleep(5);
  await ready(S);
  water = new Map(S.flood(Number(seedText) + 100)); // the same water for every crew, as in a practice run
  S.planAll();
  if (S.active().length !== N) fail("not every drone got a first flight", S.active().length);
});
const join = await on(H, (S) => S.codes(null, 900)); // before anybody leaves: a few QR codes
for (const [i, c] of crews.entries())
  await on(c, async (S) => {
    let done = false;
    for (const t of join) done = await S.take(t);
    if (!done) fail("a phone could not join");
    await ready(S);
    S.set({ me: i });
  });
console.log(
  `Operation ${H.S.get().log.op.id.toUpperCase()} in ${area}: ${models.join(", ")}, up to ${range} m from the pilot, wind ${wind} m/s, clocks off by ${crews.map((c) => c.off).join(", ")} s, joined with ${join.length} code(s) of ${join.join("").length} characters`,
);

/* ---------- drones: one ArduPilot each, two at a time ---------- */
interface Result {
  ok: boolean;
  accepted?: boolean;
  lost?: boolean;
  secs: number;
  used: number;
  battery: number;
  photos: [number, number, number, number, number][];
  track: [number, number, number, number, number][];
  error?: string;
}
const PORT = Number(ports),
  slots = [PORT, PORT + 1];
const queue: (() => void)[] = [];
async function autopilot(name: string, f: Record<string, unknown>, file: string): Promise<Result> {
  if (!slots.length) await new Promise<void>((r) => queue.push(r));
  const slot = slots.pop()!,
    dir = `${out}/${name}`;
  mkdirSync(dir, { recursive: true });
  writeFileSync(`${dir}/${name}.waypoints`, file);
  writeFileSync(`${dir}/flights.json`, JSON.stringify([f]));
  await new Promise<void>((r) =>
    spawn("python3", [`${here}sim/autopilot/fly.py`, dir, dir, "1", "25"], {
      env: { ...process.env, SLOT: String(slot) },
      stdio: "ignore",
    }).on("exit", () => r()),
  );
  slots.push(slot);
  queue.shift()?.();
  return JSON.parse(readFileSync(`${dir}/${name}.json`, "utf8")) as Result;
}

/* ---------- the operation ---------- */
type Event = { t: number; f: () => Promise<void>; then?: boolean };
const events: Event[] = [],
  at = (t: number, f: () => Promise<void>, then = false): void => {
    events.push({ t, f, then });
  }; // then: it happened at that moment, even if the run has gone past it
interface Air {
  /** second at which the drone was over each square, -1 for never */ pass?: number[];
  k: number;
  g: Leg;
  t: number;
  run: Promise<Result>;
  done?: Result;
  name: string;
  spot: { x: number; y: number; ground: number };
  secs: number;
}
const air: Air[] = [],
  all: Air[] = [],
  flown = Array(N).fill(0),
  LOSE = Math.floor(rnd() * N);
let photos = 0,
  sameFile = 0,
  taps = 0,
  right = 0,
  nextDoor = 0,
  corrected = 0,
  calls = 0,
  callsLost = 0,
  fromFilm = 0,
  longest = 0;
let messages = 0,
  lostParts = 0,
  chars = 0,
  taken = 0,
  losses = 0,
  lostCells: number[] = [];
const seenBy = new Map<number, number>(); // square: how often it was photographed

async function prepare(k: number): Promise<void> {
  const p = crews[k],
    g = await on(p, (S) => S.current(k));
  if (!g) return;
  at(Math.max(clock + 30, g.start - H.S.HEAD - p.off) + rnd() * 240, () => takeOff(k));
}
async function takeOff(k: number): Promise<void> {
  const p = crews[k],
    g = (await on(p, (S) => S.current(k)))!,
    r = (await on(p, (S) => S.planOf(g)))!,
    file = waypoints(r.flight),
    f = r.flight;
  const r2 = p.S.get().planner!,
    h = await on(H, (S) => {
      const o = S.get().log.legs.get(legKey(k, g.n));
      return o ? S.planOf(o) : null;
    });
  if (h) {
    if (waypoints(h.flight) === file) sameFile++;
    else fail("two phones make different files of one flight", k, g.n);
  }
  await on(p, (S) => S.tookOff(g));
  flown[k]++;
  const name = `drone${k + 1}-flight${g.n}`,
    die = k === LOSE && flown[k] === 2 ? Math.round(f.secs * (0.35 + 0.3 * rnd())) : 0;
  const a: Air = {
    k,
    g,
    t: clock,
    name,
    spot: f.spot,
    secs: f.secs,
    run: autopilot(
      name,
      {
        name,
        area,
        model: models[k],
        wind: Number(wind),
        from: 60,
        secs: f.secs,
        metres: f.metres,
        home: f.home,
        halts: f.halts,
        film: f.film,
        times: f.times,
        span: f.span,
        squares: r.squares.map((q) => [r2.x(q), r2.y(q)]),
        back: backAt(f),
        speed: f.speed,
        spot: f.spot,
        points: f.points,
        size: H.S.get().log.op.setup.size,
        box: r2.area.box,
        die,
      },
      file,
    ),
  };
  air.push(a);
  all.push(a);
}
async function landed(a: Air): Promise<void> {
  const { k, g, done } = a,
    p = crews[k],
    r = done!,
    leg = (await on(p, (S) => S.current(k)))!;
  if (!r.accepted) {
    fail("the autopilot refused the file", a.name, r.error);
    return;
  }
  if (r.lost) {
    losses++;
    lostCells = g.cells;
    await on(p, (S) => S.lostDrone(leg));
    console.log(
      `${(clock / 60).toFixed(0).padStart(4)} min  drone ${k + 1} lost on flight ${g.n}, its ${g.cells.length} squares are open again`,
    );
    return;
  }
  if (!r.ok) {
    fail("a flight did not finish", a.name, r.error);
    return;
  }
  const got = a.pass!.filter((t) => t >= 0).length;
  a.pass!.forEach((t, i) => {
    if (t >= 0) {
      photos++;
      seenBy.set(g.cells[i], (seenBy.get(g.cells[i]) ?? 0) + 1);
    }
  });
  await on(p, (S) => S.landed(leg, got, true));
  console.log(
    `${(clock / 60).toFixed(0).padStart(4)} min  drone ${k + 1} landed, flight ${g.n}: ${got} of ${g.cells.length} squares, ${(r.secs / 60).toFixed(1)} min (plan ${(a.secs / 60).toFixed(1)}), battery ${r.battery}% left`,
  );
  /* the film, played back four times as fast: whatever was missed or tapped on the wrong square is put right */
  const end = clock + 60 + r.secs / 4;
  for (const [i, t] of a.pass!.entries())
    if (t >= 0)
      at(clock + 60 + t / 4, async () => {
        const v = under(g.cells[i]),
          had = p.S.get().log.squares.get(g.cells[i])?.v ?? 0;
        if (had !== v) {
          fromFilm++;
          await on(p, (S) => S.setSquare(g.cells[i], v));
          if (v) await call(k);
        }
      });
  at(end, async () => {
    await on(p, (S) => S.watched(leg));
  });
  if (flown[k] < PACKS)
    at(clock + 240, async () => {
      if (await on(p, (S) => S.planNext(k))) await prepare(k);
      else console.log(`${(clock / 60).toFixed(0).padStart(4)} min  nothing left within reach for drone ${k + 1}`);
    });
}
/** Water goes to the command post at once, as one text. Some never arrive; then the crew tries again. */
async function call(k: number, go = 0): Promise<void> {
  const p = crews[k],
    text = await on(p, (S) => (S.unheard().length ? S.callIn() : ""));
  if (!text) return;
  calls++;
  if (rnd() < 0.15) {
    callsLost++;
    if (go < 5) at(clock + 120, () => call(k, go + 1));
    return;
  }
  if (await on(H, (S) => S.take(text))) {
    const t = await on(p, (S) => S.unheard().at(-1)?.t ?? 0);
    longest = Math.max(longest, clock + p.off + H.S.HEAD - t);
    await on(p, (S) => S.markSent());
    taken++;
  } else fail("the command post could not read a call", k, text.slice(-80));
}
/** What the second person sees and taps while the drone is in the air. */
function watch(a: Air): void {
  const { k, g, done } = a,
    p = crews[k],
    T = done!.track ?? [],
    C = 111320 * Math.cos((10.3 * Math.PI) / 180);
  if (!done!.accepted || !T.length) return;
  let from = 0;
  a.pass = g.cells.map((c) => {
    let d = 9,
      at = -1;
    const [lon, lat] = middle(p, c);
    for (let i = from; i < T.length; i++) {
      const e = Math.hypot((T[i][2] - lon) * C, (T[i][1] - lat) * 110574);
      if (e < d) {
        d = e;
        at = i;
      } else if (at >= 0 && e > 60) break;
    }
    if (at >= 0) from = at;
    return at < 0 ? -1 : T[at][0];
  });
  let told = 0;
  a.pass.forEach((s, i) => {
    if (s < 0) return;
    const c = g.cells[i],
      tap = rnd() < 0.9;
    at(
      a.t + s + 1.5,
      async () => {
        const leg = p.S.get().log.legs.get(legKey(k, g.n));
        if (!leg || leg.state !== 5) return;
        if (s - told > 300) {
          told = s;
          corrected++;
          await on(p, (S) => S.hereNow(leg, c));
        } // every five minutes the crew taps where the drone is
        const v = under(c);
        if (!v || !tap) return;
        const u = (await on(p, (S) => S.under(leg)))!;
        taps++;
        if (u.cell === c) right++;
        else if (Math.abs(u.i - i) === 1) nextDoor++;
        await on(p, (S) => S.spotWater(leg, v));
        at(clock + 60 + rnd() * 60, () => call(k), true);
      },
      true,
    );
  });
}
const middle = (p: Phone, c: number): [number, number] => {
  const P = p.S.get().planner!,
    q = P.index.get(c)!;
  return lonLat(P.area, P.x(q), P.y(q)) as [number, number];
};
/** Two phones swap text messages. Parts get lost; whoever misses one asks for it once more. */
async function meet(a: Phone, b: Phone, sure = false): Promise<void> {
  for (const [x, y] of [
    [a, b],
    [b, a],
  ]) {
    /* only what the other one has not had yet, or now and then everything */
    const to = phones.indexOf(y) - 1,
      parts = await on(x, (S) => S.codes(!sure && rnd() < 0.2 ? null : to, 200)),
      made = await on(x, (S) => S.tnow());
    let left = parts.slice().sort(() => rnd() - 0.5);
    for (let go = 0; go < (sure ? 9 : 2) && left.length; go++) {
      const next: string[] = [];
      for (const t of left) {
        messages++;
        chars += t.length;
        if (rnd() < 0.15) {
          lostParts++;
          next.push(t);
        } else if (await on(y, (S) => S.take(t))) taken++;
      }
      left = next;
    }
    if (!left.length) await on(x, (S) => S.markSent(to, made));
    else if (sure) fail("the last exchange did not get through");
  }
}
for (let k = 0; k < N; k++) await prepare(k);
const gather = (t: number): void =>
  at(t, async () => {
    for (let i = 0; i <= N; i++) for (let j = 0; j < i; j++) if (rnd() < 0.2) await meet(phones[i], phones[j]);
    if (events.some((e) => e.f.name !== "party") || air.length) gather(clock + 300);
  });
gather(300);
let turns = 0;
while (events.length > 1 || air.length) {
  if (++turns > 5000) {
    fail("the operation never ended");
    break;
  }
  events.sort((a, b) => a.t - b.t);
  const e = events[0];
  /* a flight is flown to its end before anything later happens, so nobody's time ever runs backwards */
  if (air.length && (!e || e.t > Math.min(...air.map((a) => a.t)))) {
    await Promise.all(
      air.map((a) =>
        a.run.then((r) => {
          a.done = r;
        }),
      ),
    );
    for (const a of air) {
      watch(a);
      at(a.t + (a.done!.track?.at(-1)?.[0] ?? 0) + 15, () => landed(a));
    }
    air.length = 0;
    continue;
  }
  events.shift();
  const now = clock;
  clock = e.then ? e.t : Math.max(clock, e.t);
  await e.f();
  clock = Math.max(now, clock);
}
/* everybody back at the command post */
clock += 600;
for (let r = 0; r < 2; r++) for (const c of crews) await meet(H, c, true);
const flat = (l: Log): string =>
  JSON.stringify([
    opText(l.op),
    [...l.squares].sort((a, b) => a[0] - b[0]).map(([k, m]) => [k, m.v, m.t, m.by]),
    [...l.legs]
      .sort((a, b) => a[0] - b[0])
      .map(([k, g]) => [k, g.unit, g.n, g.state, g.t, g.start, g.eta, g.spot, g.got, g.by, g.cells]),
  ]);
const truth = newLog(H.S.get().log.op);
for (const p of phones) merge(truth, unpack(pack(p.S.get().log)));
for (const p of phones) if (flat(p.S.get().log) !== flat(truth)) fail("a phone ends with another map", p.name);

/* how close did the drones come to each other, and how much of the area is known? */
const planner = H.S.get().planner!,
  D = 111320,
  C = D * Math.cos((10.3 * Math.PI) / 180);
let near = 1e9,
  pair = "";
const where = (a: Air, t: number): number[] | null => {
  const s = t - a.t,
    T = a.done!.track;
  if (!T?.length || s < T[0][0] || s > T[T.length - 1][0]) return null;
  let i = 0,
    j = T.length - 1;
  while (j - i > 1) {
    const m = (i + j) >> 1;
    if (T[m][0] <= s) i = m;
    else j = m;
  }
  const u = (s - T[i][0]) / Math.max(0.01, T[j][0] - T[i][0]),
    v = (n: number): number => T[i][n] + (T[j][n] - T[i][n]) * u;
  return [v(2) * C, v(1) * D, v(3) + a.spot.ground, v(3)];
};
for (let i = 0; i < all.length; i++)
  for (let j = 0; j < i; j++)
    if (all[i].k !== all[j].k)
      for (let t = Math.max(all[i].t, all[j].t); t < Math.max(all[i].t, all[j].t) + 2400; t++) {
        const a = where(all[i], t),
          b = where(all[j], t);
        if (!a || !b) continue;
        const d = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
        if (d < near) {
          near = d;
          pair = `${all[i].name} and ${all[j].name}`;
        }
      }
const open = [...planner.why].filter((w) => !w).length,
  seen = seenBy.size,
  again = [...seenBy.values()].reduce((s, v) => s + v - 1, 0);
let all_ = 0,
  got = 0;
planner.value.forEach((v, q) => {
  if (!planner.why[q]) {
    all_ += v;
    if (seenBy.has(planner.cell[q])) got += v;
  }
});
/* the map at the command post against the water that was really there */
let wetFlown = 0,
  wetKnown = 0,
  dryWrong = 0;
for (const c of seenBy.keys()) {
  const v = under(c),
    m = H.S.get().log.squares.get(c)?.v ?? -1;
  if (v) {
    wetFlown++;
    if (m > 0) wetKnown++;
  } else if (m > 0) dryWrong++;
}
if (!wetFlown || !taps) fail("no water in the whole operation, so nothing was tested", water.size);
if (wetKnown < wetFlown) fail("water that was filmed is missing on the map", wetFlown - wetKnown);
if (dryWrong) fail("dry squares marked wet", dryWrong);
const taught = lostCells.filter((c) => seenBy.has(c)).length,
  sum = {
    operation: H.S.get().log.op.id,
    area,
    models,
    range: Number(range),
    wind: Number(wind),
    clocks: crews.map((c) => c.off),
    minutes: Math.round(Math.max(...all.map((a) => a.t + (a.done!.track?.at(-1)?.[0] ?? 0))) / 60),
    flights: all.length,
    finished: all.filter((a) => a.done!.ok && !a.done!.lost).length,
    lost: losses,
    squaresFilmed: photos,
    liveTaps: taps,
    onTheRightSquare: right,
    oneSquareOff: nextDoor,
    corrections: corrected,
    putRightFromTheFilm: fromFilm,
    calls,
    callsLost,
    longestToCommandPost: Math.round(longest),
    wetSquaresFilmed: wetFlown,
    wetSquaresOnTheMap: wetKnown,
    sameFile,
    squaresSeen: seen,
    squaresOpen: open,
    seenTwice: again,
    valueKnown: got / all_,
    lostSquares: lostCells.length,
    lostSquaresFlownByOthers: taught,
    messages,
    lostParts,
    characters: chars,
    newsTaken: taken,
    closest: Math.round(near),
    closestPair: pair,
    fails: bad,
  };
writeFileSync(
  `${out}/result.json`,
  JSON.stringify({
    ...sum,
    tracks: all.map((a) => ({
      name: a.name,
      k: a.k,
      t: Math.round(a.t),
      lost: !!a.done!.lost,
      spot: a.spot,
      track: a
        .done!.track?.filter((_, i) => i % 8 === 0)
        .map((p) => [Math.round(p[0]), +p[1].toFixed(6), +p[2].toFixed(6), Math.round(p[3])]),
    })),
  }),
);
console.log(JSON.stringify(sum, null, 1));
console.log(bad ? `${bad} FAILED` : "all agreed");
process.exit(bad ? 1 : 0);
