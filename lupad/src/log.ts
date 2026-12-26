/** What every phone in an operation knows, and how two phones agree without a server.
 *
 * Each fact carries the time it was set and who set it. When two phones meet, the later fact wins; ties go to the higher name,
 * then the higher value. For flights, see order(). So the order of sharing never matters, sharing twice does no harm, and nobody has to be in charge.
 */
import type { Setup, Unit } from "./plan.ts";
import { deflateSync, inflateSync, strFromU8, strToU8 } from "fflate";
import { DAMAGED, checked } from "./check.ts";

export interface Mark {
  v: number;
  /** seconds since the operation began */ t: number;
  /** who: crew number, 255 for the command post */ by: number;
  /** when this phone heard of it, if somebody else set it. Stays on this phone */ got?: number;
}
/** 1 planned, 2 landed, 3 cancelled, 4 lost, 5 in the air */
export type State = 1 | 2 | 3 | 4 | 5;
export interface Leg {
  unit: number;
  n: number;
  state: State;
  /** last change */ t: number;
  /** take-off time and expected landing */ start: number;
  eta: number;
  spot: number;
  cells: number[];
  /** photos taken, counted along the route */ got: number;
  /** it came home early because the remote had lost it */ mute?: boolean;
  /** who set it last: crew number, 255 for the command post */ by: number;
  /** when this phone heard of it. Stays on this phone */ heard?: number;
}
export interface Op {
  id: string;
  /** the moment all times count from, ms since 1970. It never changes */ t0: number;
  /** last change of the set-up, seconds since t0 */ rev: number;
  setup: Setup;
  units: Unit[];
  /** when each part of the set-up was last changed, see facts() */ at?: Record<string, number>;
}
export interface Log {
  op: Op;
  squares: Map<number, Mark>;
  streets: Map<number, Mark>;
  legs: Map<number, Leg>;
  /** last contact with each crew's news, seconds since t0 */ heard: number;
  /** when this phone heard of the last change to the set-up */ opHeard?: number;
}

export const legKey = (unit: number, n: number): number => unit * 65536 + n;
export const newLog = (op: Op): Log => ({ op, squares: new Map(), streets: new Map(), legs: new Map(), heard: 0 });
export const now = (l: Log): number => Math.max(0, Math.round((Date.now() - l.op.t0) / 1000));

const newer = (a: Mark | undefined, b: Mark): boolean =>
  !a || b.t > a.t || (b.t === a.t && (b.by > a.by || (b.by === a.by && b.v > a.v)));
/** How far a flight has come: planned, cancelled, in the air, over. */
const STAGE = [0, 0, 3, 1, 3, 2];
/** Two phones say different things about one flight. What happened in the air wins over any plan, whatever the clocks say.
 *  Then the word of the drone's own crew counts, then the later one. */
const order = (a: Leg, b: Leg): number =>
  STAGE[a.state] - STAGE[b.state] ||
  +(a.by === a.unit) - +(b.by === b.unit) ||
  a.t - b.t ||
  a.state - b.state ||
  a.got - b.got ||
  +!!a.mute - +!!b.mute ||
  a.cells.length - b.cells.length ||
  a.eta - b.eta ||
  a.start - b.start ||
  a.spot - b.spot ||
  a.by - b.by ||
  compare(a.cells, b.cells);
function compare(a: number[], b: number[]): number {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i];
  return 0;
}

export function mark(m: Map<number, Mark>, key: number, v: Mark): boolean {
  if (!newer(m.get(key), v)) return false;
  m.set(key, v);
  return true;
}
export function putLeg(l: Log, g: Leg): boolean {
  const k = legKey(g.unit, g.n),
    had = l.legs.get(k);
  if (had && order(had, g) >= 0) return false;
  l.legs.set(k, g);
  return true;
}

/* ---------- the set-up ---------- */
/** Take-off spots that crews add themselves have numbered places, six for every phone, so that two phones never fill the same one. */
export const OWN = 78;
const WHERE = ["area", "job", "size", "camera", "heat", "box", "only", "first"] as const,
  AIR = ["wind", "from"] as const,
  REACH = ["range", "clear"] as const;
const some = (s: Setup, keys: readonly (keyof Setup)[]): unknown[] => keys.map((k) => s[k] ?? null);
/** The set-up as separate facts, each with its own time: where and what, wind, reach, every drone, whether it is out, every own spot, every spot of no use, and
 *  where the cars start. So the wind from one phone, a lost drone from another and a new spot from a third all count. */
export function facts(o: Op): Map<string, unknown> {
  const m = new Map<string, unknown>([
    ["w", some(o.setup, WHERE)],
    ["a", some(o.setup, AIR)],
    ["r", some(o.setup, REACH)],
  ]);
  o.units.forEach((u, k) => {
    m.set(`u${k}`, [u.name, u.model, u.mins, u.packs, u.hubs ?? 1, u.base]);
    m.set(`o${k}`, !!u.out);
  });
  (o.setup.own ?? []).forEach((p, i) => p && m.set(`s${i}`, p));
  (o.setup.bad ?? []).forEach((i) => m.set(`b${i}`, true));
  if (o.setup.start) m.set("c", o.setup.start);
  return m;
}
function build(o: Op, m: Map<string, unknown>, at: Record<string, number>, rev: number): Op {
  const s: Record<string, unknown> = {},
    put = (keys: readonly string[], v: unknown[]): void =>
      keys.forEach((k, i) => {
        if (v[i] !== null) s[k] = v[i];
      }),
    units: Unit[] = [],
    own: ([number, number] | null)[] = [];
  put(WHERE, m.get("w") as unknown[]);
  put(AIR, m.get("a") as unknown[]);
  put(REACH, m.get("r") as unknown[]);
  for (let k = 0; m.get(`u${k}`); k++) {
    const [name, model, mins, packs, hubs, base] = m.get(`u${k}`) as [string, string, number, number, number, number];
    units.push({ name, model, mins, packs, hubs, base, ...(m.get(`o${k}`) ? { out: true } : {}) });
  }
  for (let i = 0; i < OWN; i++) {
    const p = m.get(`s${i}`) as [number, number] | null | undefined;
    if (p) {
      while (own.length < i) own.push(null);
      own.push(p);
    }
  }
  if (own.length) s.own = own;
  const bad = [...m].flatMap(([k, v]) => (v && /^b\d+$/.test(k) ? [+k.slice(1)] : [])).sort((a, b) => a - b);
  if (bad.length) s.bad = bad;
  const start = m.get("c");
  if (start) s.start = start;
  return { id: o.id, t0: o.t0, rev, setup: s as unknown as Setup, units, at };
}
/** The same set-up with a time on everything that is different from before. */
export function stamp(before: Op, after: Op, t: number): Op {
  const a = facts(before),
    b = facts(after),
    at = { ...before.at };
  for (const k of a.keys()) if (!b.has(k)) b.set(k, null); // an own spot that was taken back
  for (const [k, v] of b)
    if (JSON.stringify(v) !== JSON.stringify(a.get(k))) at[k] = Math.max((before.at?.[k] ?? 0) + 1, Math.round(t));
  return build(after, b, at, Math.max(before.rev, ...Object.values(at)));
}
function join(a: Op, b: Op): Op {
  const x = facts(a),
    y = facts(b),
    at: Record<string, number> = {},
    m = new Map<string, unknown>();
  for (const k of new Set([...x.keys(), ...y.keys(), ...Object.keys(a.at ?? {}), ...Object.keys(b.at ?? {})])) {
    const s = a.at?.[k] ?? (x.has(k) ? 0 : -1),
      t = b.at?.[k] ?? (y.has(k) ? 0 : -1),
      later = t - s || (JSON.stringify(y.get(k) ?? null) > JSON.stringify(x.get(k) ?? null) ? 1 : 0);
    m.set(k, (later > 0 ? y : x).get(k) ?? null);
    if (Math.max(s, t) > 0) at[k] = Math.max(s, t);
  }
  return build(a, m, at, Math.max(a.rev, b.rev));
}
/** One text for one set-up, whatever order its parts came in. */
export function opText(o: Op): string {
  const by = (a: [string, unknown], b: [string, unknown]): number => (a[0] < b[0] ? -1 : 1);
  return JSON.stringify([o.t0, o.rev, [...facts(o)].sort(by), Object.entries(o.at ?? {}).sort(by)]);
}
function readOp(id: string, text: string): Op {
  const [t0, rev, f, at] = JSON.parse(text) as [number, number, [string, unknown][], [string, number][]];
  return build({ id, t0 } as Op, new Map(f), Object.fromEntries(at), rev);
}

/** Take in another phone's news. now: the time here, so that this phone can pass on what is new to it. Returns how many facts were new. */
export function merge(
  l: Log,
  o: { op?: Op; squares: Map<number, Mark>; streets: Map<number, Mark>; legs: Map<number, Leg> },
  now?: number,
): number {
  let n = 0;
  if (o.op && o.op.id === l.op.id) {
    const had = opText(l.op),
      op = join(l.op, o.op);
    if (opText(op) !== had) {
      l.op = op;
      l.opHeard = now;
      n++;
    }
  }
  for (const [k, v] of o.squares) if (mark(l.squares, k, { ...v, got: now })) n++;
  for (const [k, v] of o.streets) if (mark(l.streets, k, { ...v, got: now })) n++;
  for (const g of o.legs.values()) if (putLeg(l, { ...g, heard: now })) n++;
  return n;
}

/* ---------- small enough for a text, a radio packet or a QR code ---------- */
/** 5 since 0.5: the maps lost the take-off spots beside towers, so the numbers of the others moved. 4 was 0.4: a landing can say that the signal was gone, a pack says when it was made, and a
 *  drone can have more than 255 flights. Old and new phones must not mix. */
const VERSION = 5;
class Out {
  a: number[] = [];
  u8(v: number): void {
    this.a.push(v & 255);
  }
  num(v: number): void {
    v = Math.max(0, Math.round(v));
    while (v > 127) {
      this.a.push((v % 128) + 128);
      v = Math.floor(v / 128);
    }
    this.a.push(v);
  }
  bytes(b: Uint8Array): void {
    this.num(b.length);
    for (const x of b) this.a.push(x);
  }
}
class In {
  a: Uint8Array;
  i = 0;
  constructor(a: Uint8Array) {
    this.a = a;
  }
  u8(): number {
    if (this.i >= this.a.length) throw new Error(DAMAGED);
    return this.a[this.i++];
  }
  num(): number {
    let v = 0,
      m = 1;
    for (;;) {
      const b = this.u8();
      v += (b & 127) * m;
      if (b < 128) return v;
      m *= 128;
      if (m > 2 ** 49) throw new Error(DAMAGED);
    }
  }
  bytes(): Uint8Array {
    const n = this.num();
    if (this.i + n > this.a.length) throw new Error(DAMAGED);
    this.i += n;
    return this.a.subarray(this.i - n, this.i);
  }
}
export function crc(a: ArrayLike<number>, n = a.length): number {
  let c = 0xffff;
  for (let i = 0; i < n; i++) {
    c ^= a[i] << 8;
    for (let k = 0; k < 8; k++) c = c & 0x8000 ? ((c << 1) ^ 0x1021) & 0xffff : (c << 1) & 0xffff;
  }
  return c;
}

/** Marks set together share a time and a crew, so a square costs one or two bytes. */
function putMarks(o: Out, m: Map<number, Mark>, since: number): void {
  const by = new Map<string, [number, Mark][]>();
  for (const e of m)
    if (Math.max(e[1].t, e[1].got ?? 0) >= since) {
      const k = `${e[1].t}:${e[1].by}`;
      const g = by.get(k);
      if (g) g.push(e);
      else by.set(k, [e]);
    }
  o.num(by.size);
  let t = 0;
  for (const g of [...by.values()].sort((a, b) => a[0][1].t - b[0][1].t || a[0][1].by - b[0][1].by)) {
    o.num(g[0][1].t - t);
    t = g[0][1].t;
    o.u8(g[0][1].by);
    o.num(g.length);
    let last = 0;
    for (const [k, v] of g.sort((a, b) => a[0] - b[0])) {
      o.num((k - last) * 8 + v.v);
      last = k;
    }
  }
}
function getMarks(i: In): Map<number, Mark> {
  const m = new Map<number, Mark>();
  let t = 0;
  for (let g = i.num(); g > 0; g--) {
    t += i.num();
    const by = i.u8();
    let k = 0;
    for (let n = i.num(); n > 0; n--) {
      const x = i.num();
      k += Math.floor(x / 8);
      m.set(k, { v: x % 8, t, by });
    }
  }
  return m;
}
/** A route is mostly steps to the square next door: one byte each. */
function putCells(o: Out, c: number[], across: number): void {
  o.num(c.length);
  let px = 0,
    py = 0;
  c.forEach((k, n) => {
    const x = k % across,
      y = Math.floor(k / across),
      dx = x - px,
      dy = y - py;
    if (n && Math.abs(dx) < 8 && Math.abs(dy) < 8) o.u8((dx + 8) * 16 + dy + 8);
    else {
      if (n) o.u8(0);
      o.num(k);
    }
    px = x;
    py = y;
  });
}
function getCells(i: In, across: number): number[] {
  const c: number[] = [],
    n = i.num();
  let x = 0,
    y = 0;
  for (let k = 0; k < n; k++) {
    const b = k ? i.u8() : 0;
    if (b) {
      x += (b >> 4) - 8;
      y += (b & 15) - 8;
    } else {
      const v = i.num();
      x = v % across;
      y = Math.floor(v / across);
    }
    c.push(y * across + x);
  }
  return c;
}
export const acrossOf = (s: Setup): number => Math.floor(14000 / s.size) + 1;
/** Five letters or digits that nobody mixes up over a radio: no 0, O, 1, I or L. */
const ABC = "23456789abcdefghjkmnpqrstuvwxyz",
  idNum = (id: string): number => [...id].reduce((n, c) => n * 31 + Math.max(0, ABC.indexOf(c)), 0),
  idText = (n: number): string => {
    let s = "";
    for (let i = 0; i < 5; i++) {
      s = ABC[n % 31] + s;
      n = Math.floor(n / 31);
    }
    return s;
  };
/** The name of every practice run. Its water is made up, so no phone takes its news in. */
export const PRACTICE = "pract";
export function newId(): string {
  const id = idText(Math.floor(Math.random() * 31 ** 5));
  return id === PRACTICE ? newId() : id;
}

/** Pack the log, or only what this phone learned since a moment. The set-up goes along when asked, so that a new phone can join, and whenever it changed.
 *  made: the time on this phone's clock, so that the other one notices when their clocks differ. Left out of what a phone stores for itself. */
export function pack(l: Log, since = 0, withOp = true, made = -1): Uint8Array {
  withOp ||= l.op.rev > 0 && Math.max(l.op.rev, l.opHeard ?? 0) >= since;
  const o = new Out(),
    across = acrossOf(l.op.setup);
  o.u8(0x4c);
  o.u8(VERSION);
  o.num(idNum(l.op.id));
  o.num(across);
  o.num(made < 0 ? 0 : made + 1);
  o.u8(withOp ? 1 : 0);
  if (withOp) o.bytes(deflateSync(strToU8(opText(l.op)), { level: 9 }));
  const legs = [...l.legs.values()]
    .filter((g) => Math.max(g.t, g.heard ?? 0) >= since)
    .sort((a, b) => legKey(a.unit, a.n) - legKey(b.unit, b.n));
  o.num(legs.length);
  for (const g of legs) {
    o.u8(g.unit);
    o.num(g.n);
    o.u8(g.state + (g.mute ? 8 : 0));
    o.num(g.t);
    o.num(g.start);
    o.num(g.eta);
    o.num(g.spot + 1);
    o.num(g.got);
    o.u8(g.by);
    putCells(o, g.cells, across);
  }
  putMarks(o, l.squares, since);
  putMarks(o, l.streets, since);
  const c = crc(o.a);
  o.u8(c >> 8);
  o.u8(c);
  return Uint8Array.from(o.a);
}
export interface News {
  id: string;
  /** squares across the map, as the sender counts them */ across: number;
  /** when it was made, seconds since the operation began, by the sender's clock */ made?: number;
  op?: Op;
  squares: Map<number, Mark>;
  streets: Map<number, Mark>;
  legs: Map<number, Leg>;
}
export function unpack(a: Uint8Array): News {
  if (a.length < 8 || a[0] !== 0x4c) throw new Error("That is not a Lupad code.");
  if (a[1] !== VERSION)
    throw new Error(
      a[1] > VERSION
        ? "That code comes from a newer Lupad. Get that version from the other phone first: the file lupad.html, by Bluetooth or cable."
        : "That code comes from an older Lupad. Give the other phone this version first: the file lupad.html, by Bluetooth or cable.",
    );
  if (crc(a, a.length - 2) !== a[a.length - 2] * 256 + a[a.length - 1])
    throw new Error("Some of the code is missing or wrong. Scan or paste it again.");
  try {
    return readAll(new In(a.subarray(2, a.length - 2)));
  } catch {
    throw new Error(DAMAGED); // the check sum fits by chance, or the sender has a fault
  }
}
function readAll(i: In): News {
  const id = idText(i.num()),
    across = i.num(),
    made = i.num(),
    news: News = { id, across, squares: new Map(), streets: new Map(), legs: new Map() };
  if (made) news.made = made - 1;
  if (i.u8()) news.op = readOp(id, strFromU8(inflateSync(i.bytes())));
  for (let n = i.num(); n > 0; n--) {
    const unit = i.u8(),
      k = i.num(),
      state = i.u8(),
      t = i.num(),
      start = i.num(),
      eta = i.num(),
      spot = i.num() - 1,
      got = i.num(),
      by = i.u8();
    news.legs.set(legKey(unit, k), {
      unit,
      n: k,
      state: (state & 7) as State,
      t,
      start,
      eta,
      spot,
      got,
      by,
      cells: getCells(i, across),
      ...(state & 8 ? { mute: true } : {}),
    });
  }
  news.squares = getMarks(i);
  news.streets = getMarks(i);
  return news;
}

/* ---------- text parts ---------- */
/* Letters, digits, + and /. No underscore and no hyphen: Telegram before 13.1 takes two underscores for the start of italics and removes them, and other chats have their own ideas */
const b64 = (a: Uint8Array): string => {
  let s = "";
  for (const x of a) s += String.fromCharCode(x);
  return btoa(s).replace(/=+$/, "");
};
const unb64 = (s: string): Uint8Array => {
  const t = atob(s.replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(t, (c) => c.charCodeAt(0));
};
/** Cut a pack into text parts, each at most `size` characters: LPD<part>/<parts>.<check>.<text> */
export function toText(a: Uint8Array, size: number): string[] {
  const s = b64(a),
    id = (a[a.length - 2] * 256 + a[a.length - 1]).toString(36), // the pack's own check, so that parts of two packs never mix
    room = size - 16,
    n = Math.max(1, Math.ceil(s.length / room));
  return Array.from({ length: n }, (_, i) => `LPD${i + 1}/${n}.${id}.${s.slice(i * room, (i + 1) * room)}`);
}
/** Collects parts in any order, also from a text with several messages. Gives every pack whose parts are all in, and how many parts of the last other one are.
 *  Parts of two messages can carry the same mark, so every way to put them together stays open until one of them passes the check inside the pack. */
export class Parts {
  private sets = new Map<string, string[][]>();
  add(text: string): { news: News[]; have: number; of: number } {
    const news: News[] = [];
    let have = 0,
      of = 0,
      any = false,
      wrong: unknown;
    for (const m of text.matchAll(/LPD(\d+)\/(\d+)\.([0-9a-z]+)\.([A-Za-z0-9+/_-]*)/g)) {
      const i = +m[1] - 1,
        n = +m[2],
        part = m[4];
      if (i < 0 || i >= n || n > 400 || !part) continue;
      const key = `${m[3]}/${n}`,
        old = this.sets.get(key) ?? [],
        put = (s: string[]): string[] => s.map((x, k) => (k === i ? part : x)),
        fits = old.filter((s) => !s[i] || s[i] === part),
        next = fits.length
          ? fits.map((s) => (s[i] ? s : put(s)))
          : [...old.map(put), put(Array(n).fill("") as string[])];
      any = true;
      const all = new Map([...next, ...old.filter((s) => !fits.includes(s))].map((s) => [s.join(), s]));
      let done = false;
      for (const s of next)
        if (!done && s.every(Boolean))
          try {
            news.push(checked(unpack(unb64(s.join("")))));
            all.delete(s.join());
            done = true;
          } catch (e) {
            wrong = e;
          }
      this.sets.delete(key); // the newest messages stand last
      if (all.size) this.sets.set(key, [...all.values()].slice(0, 12));
      for (const k of this.sets.keys()) if (this.sets.size > 60) this.sets.delete(k);
      have = done ? 0 : Math.max(...next.map((s) => s.filter(Boolean).length));
      of = done ? 0 : n;
    }
    if (wrong && !news.length) throw wrong as Error;
    if (!any) throw new Error("No Lupad code in there. It starts with LPD.");
    return { news, have, of };
  }
}
/** What the marks say about every square: 0 nothing yet, 1 dry, 2 water. The planner learns from it where to look next. */
export function findings(l: Log, index: Map<number, number>, count: number, unsure: number): Uint8Array {
  const s = new Uint8Array(count);
  for (const [c, m] of l.squares) {
    const q = index.get(c);
    if (q !== undefined && m.v !== unsure) s[q] = m.v ? 2 : 1;
  }
  return s;
}
/** Where crews lost the signal: from this spot, over this square and those of the same route within 250 m of it. size: metres of a square. */
export function lostSignal(l: Log, index: Map<number, number>, size: number): [number, number][] {
  const across = acrossOf(l.op.setup),
    r: [number, number][] = [];
  for (const g of l.legs.values()) {
    if (g.state !== 2 || !g.mute || g.got >= g.cells.length) continue;
    const at = g.cells[g.got];
    for (const c of g.cells.slice(g.got)) {
      const q = index.get(c),
        dx = ((c % across) - (at % across)) * size,
        dy = (Math.floor(c / across) - Math.floor(at / across)) * size;
      if (q !== undefined && dx * dx + dy * dy < 250 * 250) r.push([g.spot, q]);
    }
  }
  return r;
}
/** Which squares are done, and which are in someone's flight right now. 1 done, 2 taken. */
export function skips(l: Log, index: Map<number, number>, count: number, t: number, unsure: number): Uint8Array {
  const s = new Uint8Array(count),
    seen = new Map<number, number>();
  for (const g of l.legs.values()) {
    if ((g.state === 1 || g.state === 5) && t < g.eta + 1200)
      for (const c of g.cells) {
        const q = index.get(c);
        if (q !== undefined && !s[q]) s[q] = 2;
      }
    if (g.state === 2)
      for (const c of g.cells.slice(0, g.got)) {
        const q = index.get(c);
        if (q !== undefined) s[q] = 1;
        seen.set(c, Math.max(seen.get(c) ?? 0, g.t));
      }
  }
  /* "can't tell" puts a square back on the list, until a later flight has been over it */
  for (const [c, m] of l.squares) {
    const q = index.get(c);
    if (q !== undefined && !(m.v === unsure && (seen.get(c) ?? -1) > m.t))
      s[q] = m.v !== unsure ? 1 : s[q] === 2 ? 2 : 0;
  }
  return s;
}
