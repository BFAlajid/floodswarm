/** Plans every flight that four Matrice 30T need for one town, with the app's own code. node flights.ts <out.json> <area> <town> <wind> <from> [range] */
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { readArea } from "../../src/area.ts";
import { Planner, type Setup, type Unit, bestSize, usable } from "../../src/plan.ts";
const L = fileURLToPath(new URL("../../", import.meta.url)),
  [out, area, town, wind, from, range = "2000"] = process.argv.slice(2);
const wasm = new WebAssembly.Module(new Uint8Array(readFileSync(L + "build/lupad.wasm")));
const p = new Planner(wasm, readArea(new Uint8Array(readFileSync(`${L}data/areas/${area}.bin`))));
const units: Unit[] = Array.from({ length: 4 }, (_, i) => ({
  name: `Drone ${i + 1}`,
  model: "m30t",
  mins: usable("m30t"),
  packs: 99,
  base: -1,
}));
const setup = {
  area,
  job: "flood",
  size: bestSize(units, false, "film"),
  wind: Number(wind),
  from: Number(from),
  range: Number(range),
  clear: true,
  heat: false,
  camera: "film",
  only: p.area.barangays.flatMap((b, i) => (b[1] === town ? [i] : [])),
  first: [],
} as Setup;
p.configure(setup, units);
const skip = new Uint8Array(p.count),
  list: unknown[] = [];
let none = 0;
const last: number[][] = [];
for (let n = 0; none < 4 && n < 600; n++) {
  while (last.length > 3) for (const q of last.shift()!) skip[q] = 1; // landed: done. Only the other three are in the air
  const r = p.next(n % 4, skip, new Uint8Array(p.count), -1, 0, "t", "t");
  if (!r) {
    none++;
    last.push([]);
    continue;
  }
  none = 0;
  for (const q of r.squares) skip[q] = 2;
  last.push(r.squares);
  const f = r.flight;
  list.push({
    secs: f.secs,
    speed: f.speed,
    points: f.points.map((q: any) => [q.x, q.y, q.agl]),
    squares: r.squares.map((q) => [p.x(q), p.y(q)]),
  });
}
writeFileSync(out, JSON.stringify({ area, town, box: p.area.box, size: setup.size, count: p.count, flights: list }));
console.log(
  town,
  p.count,
  "squares,",
  list.length,
  "flights,",
  list.reduce((a: number, f: any) => a + f.squares.length, 0),
  "squares flown",
);
