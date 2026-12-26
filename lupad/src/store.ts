/** Everything the screen shows, and every action a person can take. */
import { type Area, inBox, lonLat, onMap, readArea } from "./area.ts";
import { type Pack, readAround } from "./around.ts";
import { MODELS, model } from "./drones.ts";
import type { Flight } from "./flight.ts";
import { type Job, UNSURE, jobOf } from "./jobs.ts";
import {
  type Leg,
  type Log,
  type News,
  type Op,
  OWN,
  PRACTICE,
  Parts,
  acrossOf,
  findings,
  legKey,
  lostSignal,
  mark,
  merge,
  newId,
  newLog,
  pack,
  opText,
  putLeg,
  skips,
  stamp,
  toText,
  unpack,
} from "./log.ts";
import { type Plan, Planner, type Road, type Setup, type Unit, bestSize, grounded, planned, usable } from "./plan.ts";
import { daylight, hhmm, sun } from "./sun.ts";
import type { Shot } from "./photo.ts";
import { toMetres } from "./geo.ts";
import type { Reel } from "./film.ts";
import { hosted } from "./save.ts";

export type Tab = "plan" | "fly" | "mark" | "share" | "report";
export interface State {
  tab: Tab;
  busy: string;
  note: string;
  planner: Planner | null;
  log: Log;
  /** which crew holds this phone: -1 for the command post */
  me: number;
  /** when each of the others last got this phone's news, seconds since the start: crew number, -1 for the command post */
  sent: Map<number, number>;
  /** drones whose crew has its own phone, and that the command post took over */ taken: Set<number>;
  sel: number | null;
  street: number | null;
  draw: boolean;
  /** the drone whose own take-off spot is being tapped on the map */ pick: number | null;
  /** the drone whose crew is tapping the street that water has closed */ block: number | null;
  /** somebody is tapping the place where all cars start */ base: boolean;
  /** coast and main roads beyond the planning areas, once loaded */
  around: Pack | null;
  shots: Map<number, Shot[]>;
  lost: number;
  /** minutes until 50, 85 and 99% is known (null: not within eight hours), and the share known after hours 1 to 4 */
  forecast: {
    half: number | null;
    most: number | null;
    all: number | null;
    hours: number[];
    /** share known every five minutes, for eight hours */ curve: number[];
    runs: number;
    done: boolean;
  } | null;
  /** films of landed flights, opened on this phone */
  films: Map<number, Reel>;
  /** flights whose film somebody here has watched from start to end */ watched: Set<number>;
  practice: { speed: number; offset: number; began: number } | null;
  parts: { have: number; of: number } | null;
  undo: (() => void)[];
  /** why the work is lost when this page closes: the browser keeps nothing, or another tab of this phone holds another operation. Empty when it is kept */
  loose: "" | "browser" | "tab";
  /** what is wrong with the clocks of the last two phones that swapped news, in words. Empty when they agree */ clock: string;
  /** where this phone is, once its owner has asked. It is not in the log and goes nowhere */
  here: { lon: number; lat: number; /** metres it can be off */ off: number; at: number } | null;
  /** the phone is looking for its place */ seek: boolean;
  v: number;
}
const START: Setup = {
  area: "north",
  job: "flood",
  size: 100,
  wind: 3,
  from: 45,
  range: 500,
  clear: false,
  heat: false,
  camera: "film",
  only: [],
  first: [],
};
const unit = (i: number, id: string): Unit => ({
  name: `Drone ${i + 1}`,
  model: id,
  mins: usable(id),
  packs: model(id).packs,
  hubs: 1,
  base: -1,
});
/** Times count from a day and two hours before an operation is opened. When the phone that opens it shows a time that is too late and somebody sets it right,
 *  there is still room, and nobody's time stands still at zero. */
export const HEAD = 26 * 3600;
const freshOp = (setup = START, units = [unit(0, "m30t"), unit(1, "mini4")]): Op => ({
  id: newId(),
  t0: Date.now() - HEAD * 1000,
  rev: 0,
  setup: { ...setup, size: bestSize(units, setup.heat, setup.camera) },
  units,
});

let s: State = {
  tab: "plan",
  busy: "Loading the map",
  note: "",
  planner: null,
  log: newLog(freshOp()),
  me: -1,
  sent: new Map(),
  taken: new Set(),
  sel: null,
  street: null,
  draw: false,
  pick: null,
  block: null,
  base: false,
  around: null,
  shots: new Map(),
  lost: 0,
  forecast: null,
  films: new Map(),
  watched: new Set(),
  practice: null,
  parts: null,
  undo: [],
  loose: "",
  clock: "",
  here: null,
  seek: false,
  v: 0,
};
const subs = new Set<() => void>(),
  areas = new Map<string, Area>(),
  flights = new Map<string, Plan>();
let wasm: WebAssembly.Module,
  load: (id: string) => Promise<Uint8Array>,
  timer = 0;
const collect = new Parts();
export const get = (): State => s;
export const subscribe = (f: () => void): (() => void) => {
  subs.add(f);
  return () => subs.delete(f);
};
export function set(p: Partial<State>): void {
  s = { ...s, ...p, v: s.v + 1 };
  subs.forEach((f) => f());
  /* So long after the first change and no longer, however many more follow: taps, the clock and the forecast could put it off again and again.
     Where the page may store nothing, nearly at once. What goes into a tab's name while the page is closing never reaches the next one. */
  if (!timer) timer = setTimeout(keep, s.loose ? 50 : 500) as unknown as number;
}
export const say = (note: string, ms = 6000): void => {
  set({ note });
  setTimeout(() => {
    if (s.note === note) set({ note: "" });
  }, ms);
};
export const job = (): Job => jobOf(s.log.op.setup.job);
/** The latest time this phone has shown, ms since 1970, and the last moment to which its clock was put back, seconds into the operation. */
let latest = 0,
  back = 0;
export function tnow(): number {
  const d = Date.now();
  if (s.practice) return s.practice.offset + ((d - s.practice.began) / 1000) * s.practice.speed;
  const t = Math.max(0, (d - s.log.op.t0) / 1000);
  if (d < latest - 1000) {
    const by = (latest - d) / 1000;
    latest = d;
    putBack(t, by);
  }
  latest = Math.max(latest, d);
  return t;
}
/** Somebody has set the clock right, or the network has. What is new goes by the time, so nothing may count as sent up to a time that is still to come:
 *  whatever this crew marks from now on would never leave the phone. Some news goes out twice, which does no harm. */
function putBack(t: number, by: number): void {
  back = Math.floor(t);
  s.sent = new Map([...s.sent].map(([k, v]) => [k, Math.min(v, back)]));
  shown = Math.min(shown, back);
  s.log.heard = Math.min(s.log.heard, back);
  /* a drone in the air stays where it is on the map */
  if (by)
    for (const g of [...s.log.legs.values()])
      if (g.state === 5 && runs(g.unit))
        putLeg(s.log, { ...g, ...moved(g, g.start - by), t: Math.max(g.t + 1, back), by: who() });
  setTimeout(() => set({ log: s.log }), 0); // time is also read while the screen is being drawn
}
/** Nothing in the books may lie in the future: from before the clock was put back while the page was closed, or from another tab that has not noticed. */
function check(): void {
  const t = tnow();
  if (Math.max(shown, s.log.heard, ...s.sent.values()) > t + 1) putBack(t, 0);
}
const moved = (g: Leg, start: number): Partial<Leg> => {
  const t = Math.max(0, Math.round(start));
  return { start: t, eta: t + g.eta - g.start };
};
export const begun = (): boolean => s.log.legs.size > 0 || s.log.squares.size > 0;

/* ---------- keeping the work when the page closes ---------- */
const KEY = "lupad-5"; // another number when the maps change: take-off spots are kept as numbers
interface Kept {
  log: string;
  me: number;
  sent: [number, number][];
  taken: number[];
  heard: number;
  watched: number[];
  cars: [number, number][];
  pace: [number, number][];
  shift?: [number, number][];
  shown: number;
}
/** What this page last read there or wrote. Any other text comes from Lupad in another tab of this phone. */
let mine: string | null = null,
  /** the log as it went into the last file: with nothing new since, nothing can get lost */ filed = "",
  offered = "";
const sorted = <T extends number | [number, number]>(a: Iterable<T>): T[] =>
  [...a].sort((x, y) => +(typeof x === "number" ? x : x[0]) - +(typeof y === "number" ? y : y[0]));
const packed = (): string => {
  let t = "";
  for (const x of pack(s.log, 0, true)) t += String.fromCharCode(x);
  return btoa(t);
};
/** Everything worth keeping. Two tabs that know the same write the same text, so they do not answer each other for ever. */
const asText = (): string =>
  JSON.stringify({
    log: packed(),
    me: s.me,
    sent: sorted(s.sent),
    taken: sorted(s.taken),
    heard: s.log.heard,
    watched: sorted(s.watched),
    cars: sorted(cars),
    pace: sorted(pace),
    shift: sorted(shift),
    shown,
  } satisfies Kept);
function readKept(text: string | null | undefined): [Kept, News & { op: Op }] | null {
  try {
    const j = JSON.parse(text ?? "") as Kept,
      n = unpack(Uint8Array.from(atob(j.log), (c) => c.charCodeAt(0)));
    return n.op ? [j, n as News & { op: Op }] : null;
  } catch {
    return null;
  }
}
/** The tab has a memory of its own, its name. It lives through a reload, also where a page may store nothing, but not through closing the tab. */
const TAB = "lupad:",
  tabText = (): string | null =>
    typeof window !== "undefined" && window.name.startsWith(TAB) ? window.name.slice(TAB.length) : null;
const works = (n: News): boolean => n.legs.size > 0 || n.squares.size > 0;
/** Go on from what was kept. */
function adopt([j, n]: [Kept, News & { op: Op }]): void {
  s.log = { op: n.op, squares: n.squares, streets: n.streets, legs: n.legs, heard: j.heard ?? 0 };
  s.me = j.me ?? -1;
  s.sent = new Map(j.sent);
  s.taken = new Set(j.taken);
  s.watched = new Set(j.watched);
  s.undo = [];
  for (const [m, a] of [
    [cars, j.cars],
    [pace, j.pace],
    [shift, j.shift],
  ] as const) {
    m.clear();
    for (const [k, v] of a ?? []) m.set(k, v);
  }
  shown = j.shown ?? 0;
  check();
  const t = Math.round(tnow());
  /* what came from others may be new to the next one: pass it on once more */
  s.log.opHeard = t;
  for (const m of [...n.squares.values(), ...n.streets.values()]) if (m.by !== who()) m.got = t;
  for (const g of n.legs.values()) if (g.by !== who()) g.heard = t;
}
/** Another tab of this phone has stored something. False when that is another operation, and both have work in them. */
function other(text: string): boolean {
  const k = readKept(text);
  if (!k) return true;
  const [j, n] = k,
    had = opText(s.log.op);
  if (n.id !== s.log.op.id) {
    if (!works(n)) return true; // nothing in there to lose
    if (begun()) return false;
    adopt(k);
  } else if (asText() === mine)
    adopt(k); // nothing new here since: go on where the other tab is
  else {
    merge(s.log, n, Math.round(tnow()));
    s.log.heard = Math.max(s.log.heard, j.heard ?? 0);
    s.me = j.me ?? s.me;
    for (const [a, b] of j.sent ?? []) s.sent.set(a, Math.max(b, s.sent.get(a) ?? 0));
    for (const x of j.taken ?? []) s.taken.add(x);
    for (const x of j.watched ?? []) s.watched.add(x);
    shown = Math.max(shown, j.shown ?? 0);
    check();
  }
  mine = text;
  if (opText(s.log.op) !== had) void setArea();
  set({ log: s.log });
  return true;
}
function keep(): void {
  timer = 0;
  if (s.practice) return;
  let loose: State["loose"] = "";
  try {
    const there = localStorage.getItem(KEY);
    if (there && there !== mine && !other(there)) loose = "tab";
    else {
      const text = asText();
      if (text !== there) localStorage.setItem(KEY, text);
      mine = text;
      if (tabText()) window.name = "";
    }
  } catch {
    loose = "browser"; // storage is full or switched off
  }
  if (loose) {
    if (typeof window !== "undefined" && window === window.top) window.name = TAB + asText();
    if (filed === packed()) loose = "";
  }
  if (loose !== s.loose) set({ loose });
}
/** The whole log is in a file now. */
export const wasFiled = (): void => {
  filed = offered;
  if (s.loose) set({});
};
function restore(): void {
  let text: string | null = null;
  try {
    text = localStorage.getItem(KEY);
    mine = text;
  } catch {
    /* this browser keeps nothing: keep() will say so */
  }
  /* only there when the last try to store failed, so it is the newer one */
  const tab = tabText(),
    k = readKept(tab) ?? readKept(text);
  if (k) adopt(k);
  if (begun()) s.tab = "fly"; // the phone closed the page in the middle of the work
  if (tab) mine = null;
}
/** Two tabs of one phone stay one, and the last tap is stored before the phone puts the page to sleep. */
function watchTabs(): void {
  if (typeof document === "undefined") return;
  const look = (): void => {
    if (s.practice) return;
    try {
      const there = localStorage.getItem(KEY);
      if (there && there !== mine && !other(there)) keep();
    } catch {
      /* no storage, no other tabs */
    }
  };
  addEventListener("storage", (e) => {
    if (e.key === KEY) look();
  });
  const flush = (): void => {
    if (!timer) return;
    clearTimeout(timer);
    keep();
  };
  document.addEventListener("visibilitychange", () => (document.visibilityState === "hidden" ? flush() : look()));
  addEventListener("pagehide", flush);
  addEventListener("beforeunload", (e) => {
    flush();
    if (s.loose && begun() && !s.practice) e.preventDefault();
  });
}

/** On a phone Back is also a swipe from the edge, and crews drag the map all the time. In the middle of the work the first Back stays here and says so, the second one leaves. */
function watchBack(): void {
  if (typeof document === "undefined" || hosted()) return;
  let armed = false;
  /* a browser only counts a step in its history that follows a tap */
  addEventListener("click", () => {
    if (armed || !begun() || s.practice) return;
    armed = true;
    history.pushState(null, "");
  });
  addEventListener("popstate", () => {
    if (!armed) return;
    armed = false;
    say(
      s.loose
        ? "Back once more closes Lupad, and the work is only in this tab. Save it as a file first."
        : "Back once more closes Lupad. The work stays on this phone.",
    );
  });
}

export async function begin(module: WebAssembly.Module, loader: (id: string) => Promise<Uint8Array>): Promise<void> {
  wasm = module;
  load = loader;
  restore();
  watchTabs();
  watchBack();
  await setArea();
  try {
    set({ around: readAround(await load("around")) });
  } catch {
    /* the planning area itself is what counts */
  }
}
async function setArea(): Promise<void> {
  const id = s.log.op.setup.area;
  set({ busy: "Loading the map", planner: null });
  try {
    let a = areas.get(id);
    if (!a) {
      a = readArea(await load(id));
      areas.set(id, a);
    }
    const made = await WebAssembly.instantiate(wasm, {});
    if (s.log.op.setup.area !== id) return;
    const p = new Planner(made, a);
    set({ planner: p, busy: "" });
    configure();
  } catch (e) {
    set({ busy: `The map did not load. ${(e as Error).message}` });
  }
}
let ask = 0;
function configure(): void {
  const p = s.planner;
  if (!p) return;
  flights.clear();
  try {
    p.configure(s.log.op.setup, s.log.op.units);
  } catch (e) {
    say((e as Error).message);
    return;
  }
  set({ forecast: null });
  clearTimeout(ask);
  ask = setTimeout(() => rehearse(p.area.id, s.log.op.setup, s.log.op.units), 350) as unknown as number;
}
/** Change the set-up. Area, job and square size are fixed once flights exist, because every phone counts squares the same way. */
export function change(setup: Partial<Setup>, units?: Unit[]): void {
  const o = s.log.op,
    u = units ?? o.units,
    n: Setup = { ...o.setup, ...setup };
  if (!begun()) n.size = bestSize(u, n.heat, n.camera);
  const area = n.area !== o.setup.area;
  if (area) {
    n.only = [];
    n.first = [];
    n.box = undefined;
    n.own = undefined;
    n.bad = undefined;
    n.start = undefined;
    if (!units) for (const x of u) x.base = -1;
  }
  /* once another phone can have this set-up, every change carries its time */
  const op = { ...o, setup: n, units: u };
  s.log.op = begun() || shown >= 0 ? stamp(o, op, tnow()) : op;
  set({ log: s.log, sel: null });
  if (area) void setArea();
  else configure();
}
export const addUnit = (id = s.log.op.units.at(-1)?.model ?? "m30t"): void =>
  change({}, [...s.log.op.units, unit(s.log.op.units.length, id)]);
export function editUnit(i: number, p: Partial<Unit>): void {
  change(
    {},
    s.log.op.units.map((u, k) =>
      k === i ? { ...u, ...p, ...(p.model ? { mins: usable(p.model), packs: model(p.model).packs } : {}) } : u,
    ),
  );
}
/** Another phone can have this set-up, so every drone keeps its number from now on. */
export const settled = (): boolean => begun() || shown >= 0;
/** Drone i flies no more today: it is broken, or its crew has gone home. The others take over its part. Its place in the list stays,
 *  because every crew's phone knows its own drone by that place. Before anybody else can have the list, it is simply taken off. */
export function retire(i: number): void {
  if (!settled()) {
    change(
      {},
      s.log.op.units
        .filter((_, k) => k !== i)
        .map((u, k) => ({ ...u, name: /^Drone \d+$/.test(u.name) ? `Drone ${k + 1}` : u.name })),
    );
    return;
  }
  const g = current(i);
  if (g?.state === 5) return; // it has to land first, or be lost
  if (g && runs(i)) step(g, { state: 3 });
  editUnit(i, { out: true });
  say(`${s.log.op.units[i].name} is out of action. The others take over its part. The Plan tab brings it back.`);
}

/* ---------- forecast, in a worker so that the screen never freezes ---------- */
let worker: Worker | null = null,
  askId = 0;
export let workerSource = "";
export const setWorker = (t: string): void => {
  workerSource = t;
};
function rehearse(area: string, setup: Setup, units: Unit[]): void {
  if (s.practice || !units.some((u) => !u.out && !grounded(u, setup.wind))) return;
  const id = ++askId;
  try {
    if (!worker) {
      worker = new Worker(URL.createObjectURL(new Blob([workerSource], { type: "text/javascript" })));
      worker.onmessage = (e: MessageEvent<{ id: number; forecast: State["forecast"] }>) => {
        if (e.data.id === askId) set({ forecast: e.data.forecast });
      };
      worker.onerror = () => {
        worker = null;
      };
    }
    worker.postMessage({
      id,
      wasm,
      area: areas.get(area),
      setup,
      units: units.filter((u) => !u.out && !grounded(u, setup.wind)),
    });
  } catch {
    /* no workers here: the page works without a forecast */
  }
}

/* ---------- flights ---------- */
export const legsOf = (k: number): Leg[] =>
  [...s.log.legs.values()].filter((g) => g.unit === k).sort((a, b) => a.n - b.n);
/** The flight that counts now: the one in the air, else the last one planned. */
export const current = (k: number): Leg | undefined => {
  const l = legsOf(k),
    g = l.at(-1);
  return l.filter((x) => x.state === 5).at(-1) ?? (g?.state === 1 ? g : undefined);
};
const who = (): number => (s.me < 0 ? 255 : s.me);
/** Has the crew of drone k a phone of its own? It has flown with it. */
export const crewed = (k: number): boolean => [...s.log.legs.values()].some((g) => g.unit === k && g.by === k);
/** Does this phone plan and fly drone k? A crew runs its own drone. The command post runs the drones whose crew has no phone, and those it took over. */
export const runs = (k: number): boolean => !!s.practice || (s.me < 0 ? !crewed(k) || s.taken.has(k) : k === s.me);
export const takeOver = (k: number): void => set({ taken: new Set(s.taken).add(k) });
export const active = (): Leg[] => [...s.log.legs.values()].filter((g) => g.state === 1 || g.state === 5);
const title = (k: number, n: number): string =>
  `Lupad ${s.log.op.id.toUpperCase()} ${s.log.op.units[k]?.name ?? `Drone ${k + 1}`} flight ${n}`;
/** The full route of any flight in the log, own or received. */
export function planOf(g: Leg): Plan | null {
  const p = s.planner;
  if (!p || !p.units[g.unit] || !p.spots[g.spot]?.[2]) return null; // an own spot that has not arrived yet
  const key = `${g.unit}:${g.n}:${g.spot}:${g.cells.length}:${g.cells[0]}:${g.cells.at(-1)}`;
  let r = flights.get(key);
  if (!r) {
    const q = g.cells.map((c) => p.index.get(c)).filter((x): x is number => x !== undefined);
    if (!q.length) return null;
    r = p.rebuild(g.unit, q, g.spot, title(g.unit, g.n), `D${g.unit + 1}-${g.n}`);
    flights.set(key, r);
  }
  return r;
}
const where = (k: number): number => {
  const g = legsOf(k)
    .filter((x) => x.state !== 3)
    .at(-1);
  return g ? g.spot : s.log.op.units[k].base;
};
/* ---------- roads and daylight ---------- */
/** Where a crew stood when water stopped its car: the street piece before it. Only this phone needs to know. */
const cars = new Map<number, number>();
/** What the log says about the roads. A street that somebody marked is closed for cars. When only a square is marked, one of its streets has water and nobody knows which: the planner avoids them all where it can. */
export function closed(): Uint8Array {
  const p = s.planner!,
    out = new Uint8Array(p.area.pieces),
    id = s.log.op.setup.job,
    shuts = (v: number): boolean => v !== UNSURE && (id === "flood" ? v > 0 : id === "road" && v > 1);
  if (id !== "flood" && id !== "road") return out;
  for (const [c, m] of s.log.squares)
    if (shuts(m.v)) {
      const q = p.index.get(c);
      if (q !== undefined) for (const i of p.pieces(q)) out[i] = 2;
    }
  for (const [i, m] of s.log.streets) if (i < out.length) out[i] = shuts(m.v) ? 1 : 0;
  return out;
}
const place = (): [number, number] => {
  const a = s.planner?.area;
  return a ? lonLat(a, 6000, 7000) : [123.85, 10.3];
};
/** Seconds of daylight left, or null when it does not matter: in practice, and on night work with the heat camera. */
export function lightLeft(): number | null {
  if (s.practice || s.log.op.setup.heat) return null;
  const [x, y] = place();
  return daylight(Date.now(), x, y);
}
export function sunset(): Date {
  const [x, y] = place();
  return new Date(sun(Date.now(), x, y).set);
}
export function sunrise(): Date {
  const [x, y] = place(),
    a = sun(Date.now(), x, y);
  return new Date(Date.now() < a.rise ? a.rise : sun(Date.now() + 86400000, x, y).rise);
}
/** Too much wind for drone k at the height it flies. */
export const tooWindy = (k: number): boolean => !!s.log.op.units[k] && grounded(s.log.op.units[k], s.log.op.setup.wind);
/** Seconds until drone k has a full battery again. A charger in the car fills one after the other. */
export function batteryWait(k: number): number {
  const u = s.log.op.units[k],
    pack: number[] = Array(Math.max(1, u.packs)).fill(0),
    hub: number[] = Array(Math.max(1, u.hubs ?? 1)).fill(0),
    first = (a: number[]): number => a.indexOf(Math.min(...a));
  for (const g of legsOf(k))
    if (g.state === 2 || g.state === 5) {
      const h = first(hub);
      /* a phone whose clock was put back has landings in the future */
      pack[first(pack)] = hub[h] =
        Math.max(g.state === 2 ? Math.min(g.eta, tnow()) : g.eta, hub[h]) + model(u.model).charge * 60;
    }
  return Math.max(0, Math.min(...pack) - tnow());
}
/** The street piece where the car of drone k stands, when that is not beside its last take-off spot. A crew that has not flown yet stands at the base. */
const carOf = (k: number): number | undefined =>
  cars.get(k) ?? (legsOf(k).some((g) => g.state !== 1 && g.state !== 3) ? undefined : s.planner?.base);
function road(k: number): Road {
  const l = lightLeft(),
    last = l === null ? 0 : l - s.log.op.units[k].mins * 60;
  /* with under ten minutes left the warning does the work */
  return { shut: closed(), car: carOf(k), latest: last > 600 ? last : 0, wait: batteryWait(k) };
}
/** All cars start here. */
export function setBase(x: number, y: number): void {
  const p = s.planner,
    i = p ? p.roadAt(x, y, 400) : -1;
  if (!p || i < 0) {
    say("No street there. Zoom in and tap a street.");
    return;
  }
  const a = p.area.a;
  set({ base: false });
  change({ start: [Math.round((a[i * 4] + a[i * 4 + 2]) / 2), Math.round((a[i * 4 + 1] + a[i * 4 + 3]) / 2)] });
}
/** Where that is, in words. */
export function baseName(): string {
  const p = s.planner,
    i = p?.base;
  if (!p || i === undefined) return "";
  const n = p.area.names[p.area.street[i]];
  return `${n ? `${n}, ` : ""}${p.area.barangays[p.area.bgy[i]].join(", ")}`;
}
const ways = new Map<number, { key: string; p: Planner; w: number[] }>();
/** The way by car to a planned take-off spot, round the water that is known: street pieces in order. */
export function wayOf(g: Leg): number[] {
  const p = s.planner;
  if (!p || g.state !== 1) return [];
  const car = carOf(g.unit),
    key = `${g.n}:${g.spot}:${s.log.squares.size}:${s.log.streets.size}:${car}`;
  let r = ways.get(g.unit);
  if (!r || r.key !== key || r.p !== p) {
    const from =
      legsOf(g.unit)
        .filter((x) => x.n < g.n && x.state !== 3)
        .at(-1)?.spot ?? s.log.op.units[g.unit].base;
    r = { key, p, w: from < 0 && car === undefined ? [] : p.way(from, g.spot, road(g.unit)) };
    ways.set(g.unit, r);
  }
  return r.w;
}
/** Minutes to pack up, drive the way on the map and unpack. 0 when the crew stays where it is. */
export function driveTime(g: Leg): number {
  const a = s.planner?.area,
    w = wayOf(g);
  if (!a || !w.length) return 0;
  const metres = w.reduce((m, i) => m + Math.hypot(a.a[i * 4 + 2] - a.a[i * 4], a.a[i * 4 + 3] - a.a[i * 4 + 1]), 0);
  return Math.max(1, Math.round((420 + metres / 5) / 60));
}
/** Water across the road: the crew taps the street. It counts as flooded, every phone hears of it, and this crew gets a new way or a new spot. */
export function roadShut(i: number): void {
  const k = s.block,
    p = s.planner;
  if (k === null || !p) return;
  const g = current(k),
    w = g ? wayOf(g) : [],
    at = w.indexOf(i),
    t = Math.round(tnow());
  cars.set(k, at > 0 ? w[at - 1] : at < 0 && w.length ? w[0] : p.beside(where(k)) >= 0 ? p.beside(where(k)) : i);
  mark(s.log.streets, i, {
    v: s.log.op.setup.job === "road" ? 2 : 1,
    t: Math.max((s.log.streets.get(i)?.t ?? 0) + 1, t),
    by: who(),
  });
  set({ log: s.log, block: null, tab: "fly" });
  if (g?.state === 1) {
    again(g);
    const n = current(k);
    say(
      n
        ? n.spot === g.spot
          ? "Marked as under water. The map shows another way to the same spot."
          : "Marked as under water. The next take-off spot has changed."
        : "Marked as under water. No spot is left that this car can reach.",
    );
  } else say("Marked as under water.");
}
export function skipNow(): Uint8Array {
  return skips(s.log, s.planner!.index, s.planner!.count, tnow(), UNSURE);
}
/** Minutes since this crew last heard from the others, or since the first flight was planned. */
export const quietFor = (): number =>
  s.me < 0 || !s.log.legs.size
    ? 0
    : Math.max(0, tnow() - Math.max(s.log.heard, Math.min(...[...s.log.legs.values()].map((g) => g.t)))) / 60;
/** Plan the next flight of drone k, from the best spot or from the one given. False when nothing within reach is left. */
export function planNext(k: number, at?: number): boolean {
  const p = s.planner;
  if (!p || s.log.op.units[k].out || tooWindy(k)) return false;
  p.mute = lostSignal(s.log, p.index, p.setup.size);
  const t = tnow(),
    n = (legsOf(k).at(-1)?.n ?? 0) + 1,
    quiet = quietFor(),
    base = s.log.op.units[k].base,
    next = (from: number, stay: boolean): Plan | null =>
      p.next(
        k,
        skipNow(),
        findings(s.log, p.index, p.count, UNSURE),
        from,
        quiet,
        title(k, n),
        `D${k + 1}-${n}`,
        stay,
        road(k),
      ),
    /* the first take-off that somebody picked by hand holds, unless nothing is within reach of it */
    r =
      at !== undefined
        ? next(at, true)
        : ((!legsOf(k).length && p.spotOk(base) ? next(base, true) : null) ?? next(where(k), false));
  if (!r) return false;
  const start = Math.round(t + Math.max(r.drive + 150, batteryWait(k) + 60));
  putLeg(s.log, {
    unit: k,
    n,
    state: 1,
    t: Math.round(t),
    start,
    eta: Math.round(start + r.flight.secs),
    spot: r.spot,
    cells: r.squares.map((q) => p.cell[q]),
    got: 0,
    by: who(),
  });
  set({ log: s.log });
  return true;
}
/** Every square that a drone could look at lies inside the airport circle, and nobody has written leave. */
export const walled = (): boolean => {
  const w = s.planner?.why;
  return !!w && !w.includes(0) && w.includes(1);
};
const WALLED =
  "All of this lies inside 10 km of the airport. Without written clearance from CAAP and the tower, Lupad plans nothing here.";
/** Why drone k has nothing to fly, in words. */
export function whyNot(k: number): string {
  if (walled()) return WALLED;
  const p = s.planner,
    quiet = quietFor(),
    left = (minutes: number, r: Road): boolean =>
      !!p?.next(k, skipNow(), findings(s.log, p.index, p.count, UNSURE), where(k), minutes, "", "", false, r);
  if (quiet > 120 && left(0, road(k)))
    return "This drone's own part is done, and there is no news from the others for two hours. Swap codes with them, then plan again.";
  if (left(quiet, { ...road(k), shut: undefined }))
    return "What is left lies behind water that cuts the roads. Plan again when it has drained.";
  return "Nothing within reach is left for this drone.";
}
export function planAll(): void {
  let n = 0;
  const mine = s.log.op.units.map((u, k) => (u.out || !runs(k) ? -1 : k)).filter((k) => k >= 0);
  for (const k of mine) if (!tooWindy(k) && !current(k) && planNext(k)) n++;
  if (n) set({ tab: "fly" });
  say(
    n
      ? `${n} flight${n > 1 ? "s" : ""} planned.`
      : mine.length && mine.every(tooWindy)
        ? "Too much wind for every drone here. Wait until it drops."
        : mine.length === 1
          ? whyNot(mine[0])
          : walled()
            ? WALLED
            : "Nothing left within reach. Allow a longer reach or add barangays.",
  );
}
const step = (g: Leg, p: Partial<Leg>): void => {
  putLeg(s.log, { ...g, ...p, t: Math.max(g.t + 1, Math.round(tnow())), by: who(), heard: undefined });
  set({ log: s.log });
};
export const tookOff = (g: Leg): void => {
  cars.delete(g.unit);
  const t = Math.round(tnow());
  step(g, { state: 5, start: t, eta: t + g.eta - g.start });
};
/** The flight is over. dry: the crew watched it, so every square without a mark was dry as far as they saw. */
export function landed(g: Leg, got: number, dry = false, mute = false): void {
  step(g, { state: 2, got, eta: Math.round(tnow()), ...(mute ? { mute } : {}) });
  if (!dry) return;
  const t = Math.round(tnow()),
    by = who();
  for (const c of g.cells.slice(0, got))
    if ((s.log.squares.get(c)?.t ?? -1) < g.start) mark(s.log.squares, c, { v: 0, t, by });
  set({ log: s.log });
}
/** Flights that this phone's crew filmed and nobody has played back yet. The command post sees everybody's. Marks made in the air miss some of the water. */
export const unwatched = (): Leg[] =>
  s.log.op.setup.camera === "photo" || s.practice
    ? []
    : [...s.log.legs.values()]
        .filter(
          (g) => g.state === 2 && g.got > 0 && (s.me < 0 || g.unit === s.me) && !s.watched.has(legKey(g.unit, g.n)),
        )
        .sort((a, b) => a.t - b.t);
/** The film was played to the end: what has no mark by now was dry. */
export function watched(g: Leg): void {
  const t = Math.round(tnow()),
    by = who();
  for (const c of g.cells.slice(0, g.got))
    if ((s.log.squares.get(c)?.t ?? -1) < g.start) mark(s.log.squares, c, { v: 0, t, by });
  set({ log: s.log, watched: new Set(s.watched).add(legKey(g.unit, g.n)) });
}
/* ---------- marking while the drone is in the air ---------- */
/** Real flights keep another pace than the clock in the plan. A correction early in a flight shifts it; a later one sets the pace of this drone, for the rest of this flight and the next ones. */
const pace = new Map<number, number>(),
  shift = new Map<number, number>();
/** Seconds into the flight by the plan's clock, with this crew's corrections. */
export const clockOf = (g: Leg): number =>
  (tnow() - g.start) * (pace.get(g.unit) ?? 1) + (shift.get(legKey(g.unit, g.n)) ?? 0);
export function nudge(g: Leg, secs: number): void {
  const k = legKey(g.unit, g.n),
    t = tnow() - g.start;
  if (t < 240) shift.set(k, Math.max(-240, Math.min(240, (shift.get(k) ?? 0) + secs)));
  else pace.set(g.unit, Math.max(0.6, Math.min(1.7, (pace.get(g.unit) ?? 1) + secs / t)));
  set({ sel: null });
}
/** The crew saw on the controller that the drone is over this square now. */
export function hereNow(g: Leg, c: number): void {
  const T = planOf(g)?.flight.times[g.cells.indexOf(c)];
  if (T === undefined) return;
  const off = T - clockOf(g);
  if (Math.abs(off) < 240) return nudge(g, off);
  /* that is no question of pace: somebody has set the phone's clock while the drone was in the air */
  step(g, moved(g, g.start - off / (pace.get(g.unit) ?? 1)));
  set({ sel: null });
}
/** The square under the drone now, and how far the flight is. Null while it is still on its way to the first one, or when the times are not known. */
export function under(g: Leg): { i: number; n: number; cell: number; wait: number } | null {
  const T = planOf(g)?.flight.times;
  if (!T?.length || g.state !== 5) return null;
  const t = clockOf(g);
  let i = 0;
  while (i < T.length - 1 && (T[i] + T[i + 1]) / 2 < t) i++;
  return { i, n: T.length, cell: g.cells[i], wait: Math.max(0, T[0] - 6 - t) };
}
export function spotWater(g: Leg, v: number): void {
  const u = under(g);
  if (u) setSquare(u.cell, v);
}
/** Barangay and streets of a square, in words. */
export function nameOf(c: number): { barangay: string; streets: string[] } {
  const p = s.planner,
    q = p?.index.get(c);
  if (!p || q === undefined) return { barangay: "", streets: [] };
  const a = p.area,
    ps = [...p.pieces(q)];
  return {
    barangay: ps.length ? a.barangays[a.bgy[ps[0]]][0] : "",
    streets: [...new Set(ps.map((i) => a.names[a.street[i]]).filter(Boolean))],
  };
}
/** The square of a flying drone's route that a tap on the map means, if there is one near. */
export function onRoute(x: number, y: number): number | undefined {
  const p = s.planner;
  let best: number | undefined,
    d = (p?.setup.size ?? 0) * 1.2;
  for (const g of active())
    if (p && g.state === 5 && runs(g.unit))
      for (const c of g.cells) {
        const q = p.index.get(c),
          e = q === undefined ? Infinity : Math.hypot(p.x(q) - x, p.y(q) - y);
        if (e < d) {
          d = e;
          best = c;
        }
      }
  return best;
}
/** Water that this crew marked and the command post has not heard about: the newest first. */
export function unheard(): { cell: number; v: number; t: number }[] {
  if (s.me < 0 || s.practice) return [];
  tnow(); // it notices a clock that was put back
  const sent = s.sent.get(-1) ?? 0;
  return [...s.log.squares]
    .filter(([, m]) => m.by === s.me && m.v > 0 && m.v !== UNSURE && m.t >= sent)
    .map(([cell, m]) => ({ cell, v: m.v, t: m.t }))
    .sort((a, b) => b.t - a.t);
}
/** One message for a radio, a text or a chat: words for people, then the code for the other phone. */
export function callIn(): string {
  const by = new Map<string, string[]>();
  for (const w of unheard()) {
    const n = nameOf(w.cell),
      l =
        job()
          .levels.find((x) => x.v === w.v)
          ?.name.toLowerCase() ?? "",
      k = n.barangay || "Unnamed place";
    by.set(k, [...(by.get(k) ?? []), `${n.streets.slice(0, 2).join(" and ") || "street without a name"} ${l}`]);
  }
  return `Lupad ${s.log.op.id.toUpperCase()}, drone ${s.me + 1}. ${[...by].map(([b, x]) => `${b}: ${[...new Set(x)].join("; ")}`).join(". ")}.\n${codes(-1, 200).join("\n")}`;
}
export const cancel = (g: Leg): void => step(g, { state: 3 });
/** Same drone, same battery, planned afresh: from where the crew stands, or from another spot. */
export function again(g: Leg, spot?: number): void {
  step(g, { state: 3 });
  if (!planNext(g.unit, spot))
    say(
      spot === undefined
        ? "Nothing within reach is left for this drone."
        : "Nothing left to photograph within reach of that spot. Pick another one.",
    );
}
/** The same, for a crew that has had the time to drive to the spot of the old plan and waits there, for a battery or for the wind. */
/** The crew stands there and cannot take off: people, trees, a fence. No plan sends anybody there again, on any phone. */
export function badSpot(g: Leg): void {
  const b = s.log.op.setup.bad ?? [];
  if (g.state !== 1) return;
  cars.set(g.unit, s.planner!.beside(g.spot));
  if (!b.includes(g.spot)) change({ bad: [...b, g.spot].sort((x, y) => x - y) });
  again(g);
  say("Marked for every crew. No plan sends anybody to that spot again.");
}
/** The crew has not flown yet and has not left for its first spot. */
export const firstDrive = (g: Leg): boolean =>
  g.state === 1 && !cars.has(g.unit) && legsOf(g.unit).every((x) => x.state === 3 || x.n === g.n);
/** Before that drive somebody who is there says that the spot is under water. Its street counts as flooded, and no plan sends a crew there. Gives back the new flight. */
export function wetSpot(g: Leg): Leg | null {
  const p = s.planner,
    { setup, units } = s.log.op,
    b = setup.bad ?? [];
  if (!p || !firstDrive(g)) return null;
  const i = p.beside(g.spot);
  if (i >= 0)
    mark(s.log.streets, i, {
      v: 1,
      t: Math.max((s.log.streets.get(i)?.t ?? 0) + 1, Math.round(tnow())),
      by: who(),
    });
  /* a first spot that somebody picked by hand is forgotten too */
  change(
    b.includes(g.spot) ? {} : { bad: [...b, g.spot].sort((x, y) => x - y) },
    units.map((u, k) => (k === g.unit && u.base === g.spot ? { ...u, base: -1 } : u)),
  );
  again(g);
  return current(g.unit) ?? null;
}
export function renew(g: Leg): void {
  const m = driveTime(g);
  if (m && tnow() - g.t > m * 60) cars.set(g.unit, s.planner!.beside(g.spot));
  again(g);
}
/** Where this phone is on the map of this area, in metres. Null when nobody asked, or when the last word is over a minute old. */
export function hereAt(): { x: number; y: number; off: number } | null {
  const a = s.planner?.area,
    h = s.here;
  if (!a || !h || Math.abs(Date.now() - h.at) > 60000) return null;
  const [e, n] = toMetres(h.lon, h.lat, a.zone);
  return { x: e - a.box[0], y: n - a.box[1], off: h.off };
}
let watch: number | undefined, poll: ReturnType<typeof setInterval> | undefined;
/** The phone's own satellite receiver, which needs no signal. It runs while somebody wants to see where the crew stands. */
export function locate(on: boolean): void {
  const g = typeof navigator === "undefined" ? undefined : navigator.geolocation;
  if (watch !== undefined) g?.clearWatch(watch);
  watch = undefined;
  clearInterval(poll);
  if (!on) {
    set({ here: null, seek: false });
    return;
  }
  const no = (why: string): void => {
    locate(false);
    say(why, 12000);
  };
  if (!g || !window.isSecureContext || hosted()) {
    no(
      hosted()
        ? "This view may not ask the phone where it is. Lupad on a website of its own may."
        : "A page opened from a file may not ask this phone where it is. Lupad on a website may.",
    );
    return;
  }
  set({ seek: true });
  const how = { enableHighAccuracy: true, maximumAge: 5000, timeout: 30000 },
    found = ({ coords: c }: GeolocationPosition): void => {
      const h = s.here;
      if (watch === undefined) return; // switched off in the meantime
      /* a phone that lies still need not redraw the page every second */
      if (
        h &&
        Math.abs(Date.now() - h.at) < 10000 &&
        Math.abs(h.lon - c.longitude) + Math.abs(h.lat - c.latitude) < 0.00002
      )
        return;
      set({ here: { lon: c.longitude, lat: c.latitude, off: Math.max(1, c.accuracy), at: Date.now() }, seek: false });
    },
    lost = (e: GeolocationPositionError): void => {
      if (e.code === 1)
        no("This phone does not tell the page where it is. Allow the location for it in the browser's settings.");
      else if (!s.here) say("No position yet. Hold the phone under the open sky.", 9000);
    };
  watch = g.watchPosition(found, lost, how);
  /* some phones only speak up when they have moved, and an old place counts for a minute */
  poll = setInterval(() => g.getCurrentPosition(found, lost, how), 20000);
}
/** The crew tapped its own take-off spot on the map, or stands on it. */
export function ownSpot(x: number, y: number, k = s.pick): void {
  const p = s.planner;
  if (k === null || !p) return;
  /* six places for every phone. One person for all drones may also use those of crews that do not exist */
  const o = s.log.op.setup.own ?? [],
    use = (i: number): void => {
      const g = current(k);
      if (g?.state === 1) again(g, i);
      else if (!g) planNext(k, i);
    },
    near = o.findIndex((q, i) => !!q && Math.hypot(q[0] - x, q[1] - y) < 25 && p.spotOk(p.area.spots.length + i));
  if (near >= 0) {
    set({ pick: null });
    use(p.area.spots.length + near); // somebody has stood here before
    return;
  }
  const first = (s.me + 1) * 6,
    free = Array.from({ length: s.me < 0 ? OWN : 6 }, (_, i) => first + i).find(
      (i) => !o[i] && (s.me >= 0 || i < 6 || i >= (s.log.op.units.length + 1) * 6),
    );
  if (free === undefined) {
    set({ pick: null });
    say("This phone has six own spots already. Use one from the list.");
    return;
  }
  if (!onMap(x, y)) {
    set({ pick: null });
    say("Not from there. That place is off this map, so its height is not known.");
    return;
  }
  change({
    own: Array.from({ length: Math.max(o.length, free + 1) }, (_, i) =>
      i === free ? [Math.round(x), Math.round(y)] : (o[i] ?? null),
    ),
  });
  set({ pick: null });
  const i = p.area.spots.length + free;
  if (!p.spotOk(i)) {
    change({ own: o });
    say("Not from there. That place is inside the airport circle, under a power line, or right beside something tall.");
    return;
  }
  use(i);
}
/** Things a crew must know about this flight before it leaves. */
/** Does a route pass within 100 m of a building of 60 m or more? */
function beside(a: Area, f: Flight): boolean {
  const tall = a.obstacles.filter((o) => (o[4] === 0 || o[4] === 4) && o[3] >= 60);
  return f.points.some((q, i) => {
    const p = f.points[i ? i - 1 : 0],
      dx = q.x - p.x,
      dy = q.y - p.y,
      l = dx * dx + dy * dy;
    return tall.some(([x, y, r]) => {
      const t = l ? Math.max(0, Math.min(1, ((x - p.x) * dx + (y - p.y) * dy) / l)) : 0;
      return Math.hypot(p.x + dx * t - x, p.y + dy * t - y) < r + 100;
    });
  });
}
export function warnings(g: Leg): string[] {
  const p = s.planner,
    r = planOf(g),
    out: string[] = [];
  if (!p || !r) return out;
  const f = r.flight,
    u = s.log.op.units[g.unit],
    t = tnow();
  if (g.state === 1 && t > g.start + 1200) out.push("This plan is over 20 minutes old. Plan it again before take-off.");
  else if (g.state === 1 && t > g.t + 300 && batteryWait(g.unit) > 180) {
    const n = [...s.log.squares.values()].filter((m) => m.t > g.t && m.v > 0 && m.v !== UNSURE).length;
    if (n) out.push(`${n} more square${n > 1 ? "s" : ""} with news since this plan. Plan it again.`);
  }
  if (g.state === 1 && s.log.op.setup.bad?.includes(g.spot))
    out.push("Somebody could not take off from that spot. Plan it again before you drive there.");
  const l = lightLeft();
  if (g.state === 1 && l !== null && l < f.secs)
    out.push(
      l > 0
        ? `The sun sets at ${hhmm(sunset())}, before this flight is back. Night flights need CAAP's leave and the heat camera.`
        : `It is dark. The sun is up at ${hhmm(sunrise())}. Night flights need CAAP's leave and the heat camera.`,
    );
  if (f.secs > planned(u, s.log.op.setup.wind) * 1.03)
    out.push("Too long for the wind or battery now set. Plan it again.");
  const pad = p.area.marks.filter(
    (m) => m[2] === "helipad" && f.points.some((q) => Math.hypot(q.x - m[0], q.y - m[1]) < 600),
  ).length;
  if (pad)
    out.push(
      `Passes within 600 m of ${pad > 1 ? `${pad} helipads` : "a helipad"}. Ask there first. Rescue helicopters may be using it.`,
    );
  if (p.spots[g.spot][2] === "School grounds")
    out.push("Schools are often evacuation centres. Keep people 30 m back, or take off somewhere else.");
  if (beside(p.area, f))
    out.push(
      "Passes tall buildings within 100 m. Their heights are guessed from satellite photos of 2023, and newer ones are not on the map. Look along the whole route before take-off, and keep obstacle sensing on.",
    );
  if (f.top > 119)
    out.push(
      `Up to ${Math.ceil(f.top)} m above the ground, on about ${Math.max(10, Math.ceil(f.high / 10) * 10)} m of the way, to clear a cliff or a power line. More than 120 m needs CAAP's permit, and the height map can be a few metres off.`,
    );
  if (f.home > 120)
    out.push(
      `High ground on the way home. At ${Math.ceil(f.home)} m the drone is more than 120 m above the lower ground, which needs CAAP's permit. A higher take-off spot avoids this.`,
    );
  return out;
}
export function lostDrone(g: Leg): void {
  step(g, { state: 4 });
  editUnit(g.unit, { out: true });
  if (s.log.op.units.some((u) => !u.out))
    say("Its squares are open again. The drones that are left take over its part.");
}
/** Do two routes come within 50 m of each other at nearly the same height (8 m), whatever the time? A little more is counted, to be sure. */
function meet(a: Flight, b: Flight): boolean {
  const P = a.points,
    Q = b.points,
    up = b.spot.ground - a.spot.ground;
  for (let i = 1; i < P.length; i++) {
    const p = P[i - 1],
      r = P[i],
      x0 = Math.min(p.x, r.x) - 55,
      x1 = Math.max(p.x, r.x) + 55,
      y0 = Math.min(p.y, r.y) - 55,
      y1 = Math.max(p.y, r.y) + 55,
      n = Math.ceil(Math.hypot(r.x - p.x, r.y - p.y) / 12) || 1;
    for (let j = 1; j < Q.length; j++) {
      const q = Q[j - 1],
        s = Q[j];
      if ((q.x < x0 && s.x < x0) || (q.x > x1 && s.x > x1) || (q.y < y0 && s.y < y0) || (q.y > y1 && s.y > y1))
        continue;
      const dx = s.x - q.x,
        dy = s.y - q.y,
        l = dx * dx + dy * dy || 1;
      for (let k = 0; k <= n; k++) {
        /* the whole stretch of the other route within 53 m counts, not only its nearest point: long legs climb and sink on the way */
        const f = k / n,
          x = p.x + (r.x - p.x) * f,
          y = p.y + (r.y - p.y) * f,
          t = ((x - q.x) * dx + (y - q.y) * dy) / l,
          side = Math.hypot(q.x + dx * t - x, q.y + dy * t - y);
        if (side >= 53) continue;
        const w = Math.sqrt((53 * 53 - side * side) / l),
          a0 = Math.max(0, t - w),
          a1 = Math.min(1, t + w);
        if (a0 > a1) continue;
        const base = up - p.up - (r.up - p.up) * f,
          z0 = q.up + (s.up - q.up) * a0 + base,
          z1 = q.up + (s.up - q.up) * a1 + base;
        if (z0 * z1 <= 0 || Math.min(Math.abs(z0), Math.abs(z1)) < 8.3) return true;
      }
    }
  }
  return false;
}
export function crossing(g: Leg): string[] {
  const a = planOf(g);
  return a
    ? active()
        .filter((o) => {
          const b = o.unit !== g.unit && planOf(o);
          return b && (meet(a.flight, b.flight) || meet(b.flight, a.flight));
        })
        .map((o) => s.log.op.units[o.unit].name)
    : [];
}

/* ---------- marks ---------- */
/** The planned square under a position, if there is one. */
export function cellAt(lon: number, lat: number): number | undefined {
  const p = s.planner;
  if (!p) return undefined;
  const [e, n] = toMetres(lon, lat, p.area.zone),
    x = e - p.area.box[0],
    y = n - p.area.box[1],
    q = inBox(x, y) ? p.squareAt(x, y) : undefined;
  return q === undefined ? undefined : p.cell[q];
}
export function setSquare(c: number, v: number): void {
  const had = s.log.squares.get(c);
  const m = { v, t: Math.max((had?.t ?? 0) + 1, Math.round(tnow())), by: who() };
  mark(s.log.squares, c, m);
  const before = given;
  const undo = () => {
    if (s.log.squares.get(c) !== m) return; // somebody has looked again since then
    /* a mark that another phone may have by now cannot be unsaid: say that nobody can tell, so that the square is flown again */
    if (had) setSquare(c, had.v);
    else if (given > before) setSquare(c, UNSURE);
    else {
      s.log.squares.delete(c);
      set({ log: s.log, sel: c });
    }
  };
  set({ log: s.log, undo: [...s.undo.slice(-20), undo] });
}
export function setStreet(i: number, v: number): void {
  mark(s.log.streets, i, {
    v,
    t: Math.max((s.log.streets.get(i)?.t ?? 0) + 1, Math.round(tnow())),
    by: who(),
  });
  set({ log: s.log });
}
export function undo(): void {
  const u = s.undo.at(-1);
  if (!u) return;
  s.undo = s.undo.slice(0, -1);
  const n = s.undo;
  u();
  set({ undo: n });
}
/** Squares that were flown but have no mark yet: the most important photo first, or a film from start to end. */
export function queue(): number[] {
  const p = s.planner;
  if (!p) return [];
  const seen = new Map<number, number>();
  for (const g of s.log.legs.values())
    if (g.state === 2) for (const c of g.cells.slice(0, g.got)) seen.set(c, Math.max(seen.get(c) ?? 0, g.t));
  const w = p.value,
    out: number[] = [];
  for (const [c, t] of seen) {
    const m = s.log.squares.get(c);
    if (p.index.has(c) && (!m || (m.v === UNSURE && m.t < t))) out.push(c);
  }
  if (s.log.op.setup.camera !== "photo") return out; // a film is watched in the order it was shot
  return out.sort(
    (a, b) => (s.shots.has(b) ? 1e6 : 0) + w[p.index.get(b)!] - (s.shots.has(a) ? 1e6 : 0) - w[p.index.get(a)!],
  );
}

/* ---------- sharing ---------- */
/** When this phone's news was last on the screen for others, or copied: -1 for never. */
let shown = -1,
  /** how many codes this page has made */ given = 0;
/** This phone's news as text parts: what one of the others has not had yet, or everything. */
export function codes(to: number | null, size: number): string[] {
  shown = Math.round(tnow()); // before anything else, because it notices a clock that was put back
  const since = to === null ? 0 : (s.sent.get(to) ?? 0);
  given++;
  return toText(pack(s.log, since, !since, shown), size);
}
export const wholeLog = (): string => {
  offered = packed();
  return codes(null, 1e7)[0];
};
/** One of the others has this phone's news, as it was at that moment. */
export const markSent = (to = -1, at = shown): void => {
  const t = at > tnow() + 1 ? back : at; // the clock was put back in between
  set({ sent: new Map(s.sent).set(to, Math.max(1, s.sent.get(to) ?? 0, Math.round(t))) });
};
const lasts = (secs: number): string =>
  secs < 90
    ? "a minute"
    : secs < 5400
      ? `${Math.round(secs / 60)} minutes`
      : `${(secs / 3600).toFixed(1).replace(".0", "")} hours`;
/** One of the two phones shows the wrong time: news from the future says so, and so does a code that is old although it came straight from the other screen (live).
 *  A phone that was empty and has had no signal since can be hours or days off. Then old news wins over new, and nobody sees which drone is still in the air. */
function clockOff(n: News, live: boolean): string {
  if (s.practice) return "";
  const here = (Date.now() - s.log.op.t0) / 1000;
  let t = Math.max(n.made ?? -Infinity, n.op ? n.op.rev : -Infinity);
  for (const m of [n.legs, n.squares, n.streets]) for (const x of m.values()) t = Math.max(t, x.t);
  if (t - here > 150)
    return `The other phone's clock is ${lasts(t - here)} ahead of this one. Set both to the right time, or old news can win over new.`;
  if (live && n.made !== undefined && here - n.made > 1200)
    return `By this phone's clock that code was made ${lasts(here - n.made)} ago. If the other phone has only now put it up, one of the two clocks is wrong. Set it right, or old news can win over new.`;
  return "";
}
/** News from another phone, as text: one part of a message, a whole one, or a chat with several. live: straight from the other phone's screen. True when something was read. */
export async function take(text: string, live = false): Promise<boolean> {
  let r: { news: News[]; have: number; of: number };
  try {
    r = collect.add(text);
  } catch (e) {
    say((e as Error).message);
    return false;
  }
  set({ parts: r.of ? { have: r.have, of: r.of } : null });
  let read = false,
    facts = 0;
  for (const n of r.news.sort((a, b) => +!!b.op - +!!a.op)) {
    const had = known();
    read = (await takeOne(n, live)) || read;
    facts += Math.max(0, known() - had);
  }
  if (read && r.news.length > 1) say(`${r.news.length} messages read, ${facts} new squares and streets in them.`);
  return read;
}
const known = (): number => s.log.squares.size + s.log.streets.size;
async function takeOne(n: News, live: boolean): Promise<boolean> {
  if (n.id === PRACTICE) {
    say("That code comes from a practice run. Its water is made up, so it stays out.");
    return false;
  }
  if (n.id !== s.log.op.id) {
    if (!n.op) {
      say("That news is from another operation. Ask for the full code first, so this phone can join it.");
      return false;
    }
    if (begun() && !s.practice) {
      say("That is another operation. Save this one and start a new one before joining.");
      return false;
    }
    if (Date.now() < n.op.t0) {
      say(
        "That operation begins in the future, so one of the two phones shows the wrong date. Set it right, start a new operation on the other phone, and join again.",
        12000,
      );
      return false;
    }
    const t = Math.round((Date.now() - n.op.t0) / 1000),
      me = !s.practice && s.me < n.op.units.length ? s.me : -1;
    clean();
    s.log = newLog(n.op);
    s.practice = null;
    const c = merge(s.log, n, t);
    s.log.heard = s.log.opHeard = t;
    shown = t;
    set({ log: s.log, me, tab: "fly", clock: clockOff(n, live) });
    await setArea();
    say(
      `Joined operation ${n.id.toUpperCase()}, which began ${lasts(Math.max(0, t - HEAD))} ago. ${c ? `${c} facts so far.` : "Nobody has flown yet."}`,
      9000,
    );
    return true;
  }
  if (n.across !== acrossOf(s.log.op.setup) && (begun() || !n.op)) {
    say("The two phones count squares differently. Start again from one set-up.");
    return false;
  }
  const had = opText(s.log.op),
    t = Math.round(tnow()),
    c = merge(s.log, n, t);
  s.log.heard = t;
  set({ log: s.log, clock: clockOff(n, live) });
  if (opText(s.log.op) !== had) await setArea();
  say(c ? `${c} new facts taken in.` : "Nothing new in there.");
  return true;
}
/** Everything on this phone that belongs to one operation and is not in its log. */
function clean(): void {
  for (const l of s.shots.values()) for (const x of l) URL.revokeObjectURL(x.url);
  for (const f of s.films.values()) for (const x of f.files) URL.revokeObjectURL(x.url);
  pace.clear();
  shift.clear();
  cars.clear();
  ways.clear();
  shown = -1;
  set({
    sel: null,
    pick: null,
    block: null,
    shots: new Map(),
    films: new Map(),
    watched: new Set(),
    lost: 0,
    sent: new Map(),
    taken: new Set(),
    me: -1,
    undo: [],
    parts: null,
    clock: "",
  });
}
export function fresh(): void {
  const o = s.log.op;
  clean();
  s.log = newLog(
    freshOp(
      { ...o.setup, own: undefined, bad: undefined },
      o.units.map((u) => ({ ...u, out: false, base: u.base < (s.planner?.area.spots.length ?? 0) ? u.base : -1 })),
    ),
  );
  set({ log: s.log, tab: "plan", practice: null });
  configure();
}

/* ---------- practice: made-up water, real planning ---------- */
const hash = (n: number): number => {
  let x = Math.imul(n ^ 0x9e3779b9, 0x85ebca6b);
  x ^= x >>> 13;
  x = Math.imul(x, 0xc2b2ae35);
  return ((x ^ (x >>> 16)) >>> 0) / 4294967296;
};
let pool = new Map<number, number>();
/** Made-up water for a practice run: where the core's rehearsal puts it, clumped like the flood that a satellite saw after Tino. */
export function flood(seed = 1 + Math.floor(Math.random() * 1e6)): Map<number, number> {
  const p = s.planner!,
    top = Math.max(
      ...job()
        .levels.filter((x) => x.v !== UNSURE)
        .map((x) => x.v),
    );
  pool = new Map();
  for (let q = 0; q < p.count; q++) {
    const c = p.cell[q];
    if (job().over === "ground") {
      const h = hash(c);
      if (h < 0.05) pool.set(c, h < 0.01 ? 2 : 1);
      continue;
    }
    if (!q) p.core.x.storm(seed);
    if (p.core.u8("WET", p.count)[q]) {
      let l = 0;
      for (const i of p.pieces(q)) l = Math.max(l, p.area.level[i]);
      pool.set(c, Math.min(top, Math.max(1, l - (hash(c + 7) < 0.4 ? 1 : 0))));
    }
  }
  p.core.u8("WET", p.count).fill(0);
  p.core.u8("WP", p.area.pieces).fill(0);
  return pool;
}
export const truth = (c: number): number => pool.get(c) ?? 0;
const due = new Map<number, number>(),
  passed = new Map<number, number>();
export function practice(speed: number): void {
  if (!s.practice) {
    const o = s.log.op;
    s.log = newLog({
      ...freshOp(
        o.setup,
        o.units.map((u) => ({ ...u, out: false })),
      ),
      id: PRACTICE,
    });
    due.clear();
    passed.clear();
    flood();
  }
  s.practice = { speed, offset: s.practice ? tnow() : 0, began: Date.now() };
  set({ log: s.log, tab: "fly", me: -1, forecast: s.forecast });
  if (!begun()) planAll();
}
export const stopPractice = (): void => {
  if (s.practice) {
    s.practice = null;
    fresh();
  }
};
/** Moves the practice run along: flights leave, land, get marked and are planned again. */
export function tick(): void {
  if (!s.practice || !s.planner) return;
  const t = tnow();
  let moved = false;
  for (const g of [...s.log.legs.values()]) {
    if (g.state === 1 && t >= g.start) {
      putLeg(s.log, { ...g, state: 5, t: g.start });
      moved = true;
    }
    const now = s.log.legs.get(legKey(g.unit, g.n))!;
    if (now.state !== 5) continue;
    /* the second person marks what is under the drone, and misses one wet square in ten: those come from the film after landing */
    const key = legKey(g.unit, g.n),
      T = planOf(g)?.flight.times ?? [],
      end =
        hash(g.unit * 97 + g.n) < 0.08
          ? Math.round(g.cells.length * (0.4 + 0.5 * hash(g.n * 31 + g.unit)))
          : g.cells.length;
    let i = passed.get(key) ?? 0;
    for (; i < end && now.start + (T[i] ?? 0) + 10 <= t; i++) {
      const c = g.cells[i],
        at = Math.round(now.start + T[i] + 10);
      if (truth(c) && hash(c + 5) < 0.1) due.set(c, g.eta + 60 + T[i] / 4);
      else mark(s.log.squares, c, { v: truth(c), t: at, by: 255 });
      moved = true;
    }
    passed.set(key, i);
    if (t >= g.eta) {
      putLeg(s.log, { ...now, state: 2, t: g.eta, got: end });
      moved = true;
    }
  }
  for (const [c, at] of due)
    if (t >= at) {
      due.delete(c);
      mark(s.log.squares, c, { v: hash(c + 99) < 0.015 ? UNSURE : truth(c), t: Math.round(at), by: 255 });
      moved = true;
    }
  if (moved) set({ log: s.log });
  s.log.op.units.forEach((u, k) => {
    const g = legsOf(k).at(-1);
    if (!u.out && g && g.state === 2 && t >= g.t + 240) planNext(k);
  });
  if (t > 6 * 3600) s.practice = { ...s.practice, speed: 0, offset: 6 * 3600, began: Date.now() };
}
export const flightOf = (g: Leg): Flight | null => planOf(g)?.flight ?? null;
export { MODELS, legKey };
