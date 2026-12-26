/** An area pack: streets, flood likelihood, barangays, ground heights, obstacles and take-off spots. Made by tools/make_area.py. */
import { gunzipSync } from "fflate";
import { type Core, GH, GW } from "./core.ts";
import { type LonLat, toLonLat } from "./geo.ts";

/** ground: exact height of the spot above the sea, in metres. Every height in a flight file counts from it. */
export type Spot = [
  x: number,
  y: number,
  what: string,
  name: string,
  barangay: string,
  town: string,
  ground: number,
  /** 1 for one of the fewest stops that see every street from 500 m. Not used since 0.4 */ stop?: number,
];
export type Obstacle = [x: number, y: number, r: number, h: number, kind: number, name: string];
/** The maps, as the app lists them, from north to south. make_area.py builds one from open data. */
export const AREAS: [id: string, name: string][] = [
  ["danao", "Danao"],
  ["north", "North"],
  ["city", "City"],
  ["mactan", "Mactan"],
  ["south", "South"],
  ["carcar", "Carcar"],
];
const FW = 300,
  FH = 350;
export interface Head {
  id: string;
  name: string;
  towns: string;
  box: [number, number, number, number];
  zone: number;
  pieces: number;
  names: string[];
  barangays: [string, string][];
  obstacles: Obstacle[];
  /** power lines: x, y and the height of the wire above the sea at every tower */
  lines: number[][][];
  spots: Spot[];
  marks: [number, number, string, string][];
  airport: { name: string; x: number; y: number; r: number };
  land: number[][][];
  isle: number[][][];
  rivers: number[][][];
  labels: [string, number, number, number][];
  credit: string;
}
export interface Area extends Head {
  a: Float32Array;
  street: Uint16Array;
  mid: Uint16Array;
  hi: Uint16Array;
  lo: Uint16Array;
  /** ground in half metres, every 40 m */ fine: Uint16Array;
  level: Uint8Array;
  road: Uint8Array;
  bridge: Uint8Array;
  bgy: Uint8Array;
  len: Float32Array;
}

export function readArea(pack: Uint8Array): Area {
  const b = gunzipSync(pack),
    k = new DataView(b.buffer, b.byteOffset).getUint32(0, true),
    h = JSON.parse(new TextDecoder().decode(b.subarray(4, 4 + k))) as Head,
    n = h.pieces;
  const body = b.slice(4 + k).buffer;
  let o = 0;
  const u16 = (m: number): Uint16Array => {
      const v = new Uint16Array(body, o, m);
      o += m * 2;
      return v;
    },
    u8 = (m: number): Uint8Array => {
      const v = new Uint8Array(body, o, m);
      o += m;
      return v;
    };
  const ax = u16(n),
    ay = u16(n),
    bx = u16(n),
    by = u16(n),
    street = u16(n),
    mid = u16(GW * GH),
    hi = u16(GW * GH),
    lo = u16(GW * GH),
    step = new Int16Array(body, o, FW * FH),
    fine = new Uint16Array(FW * FH);
  o += FW * FH * 2;
  for (let j = 0; j < FH; j++) for (let i = 0, h = 0; i < FW; i++) fine[j * FW + i] = h += step[j * FW + i];
  const f = u8(n),
    bgy = u8(n);
  const a = new Float32Array(n * 4),
    level = new Uint8Array(n),
    road = new Uint8Array(n),
    bridge = new Uint8Array(n),
    len = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    a[i * 4] = ax[i] / 4;
    a[i * 4 + 1] = ay[i] / 4;
    a[i * 4 + 2] = bx[i] / 4;
    a[i * 4 + 3] = by[i] / 4;
    level[i] = f[i] & 3;
    road[i] = (f[i] >> 2) & 7;
    bridge[i] = f[i] >> 5;
    len[i] = Math.hypot(a[i * 4] - a[i * 4 + 2], a[i * 4 + 1] - a[i * 4 + 3]);
  }
  return { ...h, a, street, mid, hi, lo, fine, level, road, bridge, bgy, len };
}
/** Is this place inside the planning area? Squares are counted row by row, so a place beyond the edge would land in the wrong row. */
export const inBox = (x: number, y: number): boolean => x >= 0 && y >= 0 && x < FW * 40 && y < FH * 40;
/** Is this place on the map, so that its ground height is known? */
export const onMap = (x: number, y: number): boolean => x >= 20 && y >= 20 && x <= FW * 40 - 20 && y <= FH * 40 - 20;
/** Ground height at any point, for a take-off spot that a crew taps on the map. */
export function groundAt(a: Area, x: number, y: number): number {
  const u = Math.min(FW - 1.001, Math.max(0, x / 40 - 0.5)),
    v = Math.min(FH - 1.001, Math.max(0, y / 40 - 0.5)),
    i = Math.floor(u),
    j = Math.floor(v),
    p = u - i,
    q = v - j,
    f = a.fine,
    k = j * FW + i;
  return ((f[k] * (1 - p) + f[k + 1] * p) * (1 - q) + (f[k + FW] * (1 - p) + f[k + FW + 1] * p) * q) / 2;
}
/** Put the fixed facts of an area into the core. */
export function loadCore(c: Core, a: Area): void {
  c.f32("PC", a.pieces * 4).set(a.a);
  c.u8("PL", a.pieces).set(a.level);
  c.u8("PK", a.pieces).set(a.road);
  c.setInt("np", a.pieces);
  c.u16("MID", GW * GH).set(a.mid);
  c.u16("HI", GW * GH).set(a.hi);
  c.u16("LO", GW * GH).set(a.lo);
  c.f32("OB", a.obstacles.length * 4).set(a.obstacles.flatMap((o) => o.slice(0, 4) as number[]));
  c.setInt("no", a.obstacles.length);
  c.f32("RC", a.pieces * 4).set(a.a);
  c.u8("RK", a.pieces).set(a.road);
  c.setInt("nr", a.pieces);
  const wires = a.lines.flatMap((l) => l.slice(1).map((q, i) => [l[i][0], l[i][1], q[0], q[1], l[i][2], q[2]]));
  c.f32("WR", wires.length * 6).set(wires.flat());
  c.setInt("nw", wires.length);
  c.u16("FINE", FW * FH).set(a.fine);
  c.setInt("LINK", 1);
  c.set({
    ax: a.airport.x,
    ay: a.airport.y,
    ar: a.airport.r + 400,
  }); /* to spare for GPS, wind, and where exactly the circle is measured from */
}
export const lonLat = (a: Head, x: number, y: number): LonLat => toLonLat(a.box[0] + x, a.box[1] + y, a.zone);
export const spotName = (s: Spot): string => (s[3] ? `${s[3]}, ${s[4]}` : `${s[2]}, ${s[4]}`);
