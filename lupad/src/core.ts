/** Talks to the planning core (core/lupad.c, compiled to WebAssembly). Everything goes through its shared memory. */
export const GW = 120,
  GH = 140,
  MAXW = 2600,
  MAXS = 480,
  MAXNOT = 1000,
  BINS = 97,
  SKYH = 72;
export const G = {
  size: 0,
  clear: 1,
  maxAgl: 2,
  wx: 3,
  wy: 4,
  airport: 5,
  ax: 6,
  ay: 7,
  ar: 8,
  turn: 9,
  block: 10,
  drive: 11,
  pack: 12,
  review: 13,
  moves: 14,
  steep: 15,
  fresh: 16,
  quiet: 17,
  latest: 18,
} as const;
export const D = {
  speed: 0,
  up: 1,
  down: 2,
  use: 3,
  range: 4,
  agl: 5,
  stop: 6,
  batt: 7,
  swap: 8,
  charge: 9,
  spot: 10,
  start: 11,
  cap: 12,
  full: 13,
  air: 14,
  film: 15,
  hubs: 16,
  wind: 17,
  rain: 18,
} as const;
export const M = {
  seed: 0,
  hours: 1,
  mode: 2,
  sync: 3,
  lose: 4,
  windErr: 5,
  tired: 6,
  slow: 7,
  blur: 8,
  late: 9,
  live: 10,
  film: 11,
  call: 12,
  out: 13,
  learn: 14,
  find: 15,
  drain: 16,
  from: 17,
  sky: 18,
  early: 19,
} as const;
const DROW = 19;
const NAMES = [
  "G",
  "D",
  "PC",
  "PL",
  "PK",
  "WT",
  "MID",
  "HI",
  "OB",
  "SP",
  "spotOk",
  "QX",
  "QY",
  "QW",
  "QZ",
  "WHY",
  "SKIP",
  "SLICE",
  "R",
  "RT",
  "W3",
  "M",
  "KNOWN",
  "OUT",
  "np",
  "no",
  "ns",
  "nq",
  "nd",
  "nR",
  "nW",
  "time",
  "value",
  "home",
  "far",
  "dist",
  "spot",
  "POST",
  "LO",
  "SG",
  "SEEN",
  "QB",
  "P0",
  "QL",
  "WET",
  "WV",
  "SEENAT",
  "HEARD",
  "PASSED",
  "LK",
  "PW",
  "STOP",
  "KEEP",
  "QN",
  "PQ",
  "RC",
  "RK",
  "RO",
  "nr",
  "RQ",
  "SR",
  "SHUT",
  "NOGO",
  "carAt",
  "WR",
  "nw",
  "WP",
  "SKY",
  "IDLE",
  "WAY",
  "FINE",
  "LINK",
  "NOTS",
  "NOTQ",
  "nnot",
] as const;
type Name = (typeof NAMES)[number];

interface Exports {
  memory: WebAssembly.Memory;
  at(k: number): number;
  squares(): number;
  area_squares(): void;
  ready(agl: number): void;
  /** joins the streets for the car, after ready() */ roads(): number;
  by_road(from: number, limit: number): void;
  by_car(p: number): number;
  way(p: number): number;
  storm(seed: number): void;
  plan_next(d: number, from: number, away: number, simple: number): number;
  path(d: number, s: number): number;
  route(d: number, s: number): number;
  slices(): void;
  take_over(gone: number): void;
  simulate(): number;
  rehearse(): number;
  learn(): void;
  away_for(quiet: number, n: number): number;
  ground(x: number, y: number): number;
  check(s: number): void;
}

export class Core {
  readonly x: Exports;
  private p = {} as Record<Name, number>;
  /** On the screen's own thread it takes an instance: Chrome up to 114 refuses to make one there in one go. */
  constructor(wasm: WebAssembly.Module | WebAssembly.Instance) {
    const made = wasm instanceof WebAssembly.Instance ? wasm : new WebAssembly.Instance(wasm, {});
    this.x = made.exports as unknown as Exports;
    NAMES.forEach((n, i) => {
      this.p[n] = this.x.at(i);
    });
  }
  f64(n: Name, len: number): Float64Array {
    return new Float64Array(this.x.memory.buffer, this.p[n], len);
  }
  f32(n: Name, len: number): Float32Array {
    return new Float32Array(this.x.memory.buffer, this.p[n], len);
  }
  u8(n: Name, len: number): Uint8Array {
    return new Uint8Array(this.x.memory.buffer, this.p[n], len);
  }
  u16(n: Name, len: number): Uint16Array {
    return new Uint16Array(this.x.memory.buffer, this.p[n], len);
  }
  i32(n: Name, len: number): Int32Array {
    return new Int32Array(this.x.memory.buffer, this.p[n], len);
  }
  int(n: Name): number {
    return this.i32(n, 1)[0];
  }
  num(n: Name): number {
    return this.f64(n, 1)[0];
  }
  setInt(n: Name, v: number): void {
    this.i32(n, 1)[0] = v;
  }
  drone(k: number, row: Partial<Record<keyof typeof D, number>>): void {
    const d = this.f64("D", (k + 1) * DROW);
    for (const [n, v] of Object.entries(row)) d[k * DROW + D[n as keyof typeof D]] = v!;
  }
  set(row: Partial<Record<keyof typeof G, number>>): void {
    const g = this.f64("G", 19);
    for (const [n, v] of Object.entries(row)) g[G[n as keyof typeof G]] = v!;
  }
}
