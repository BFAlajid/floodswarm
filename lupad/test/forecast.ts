/** The forecast that the app shows before the first take-off, for whole towns, as JSON: minutes until 50, 85 and 99 of 100 flooded streets are known.
 * node test/forecast.ts [runs] [ground wind m/s] */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { readArea } from "../src/area.ts";
import { Planner, type Setup, type Unit, bestSize, reach, usable } from "../src/plan.ts";

const here = fileURLToPath(new URL("..", import.meta.url)),
  wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm"))),
  runs = +(process.argv[2] ?? 60),
  wind = +(process.argv[3] ?? 7.5);
/* area, name on the map, drones, clearance for the airport circle */
const towns: [string, string, string, number, boolean][] = [
  ["talisay", "south", "Talisay City", 4, false],
  ["minglanilla", "south", "Minglanilla", 4, false],
  ["naga", "south", "Naga City", 4, false],
  ["compostela", "north", "Compostela", 4, false],
  ["consolacion", "north", "Consolacion", 4, true],
  ["liloan", "north", "Liloan", 4, true],
  ["mandaue", "city", "Mandaue City", 4, true],
  ["cebu", "city", "Cebu City", 12, true],
];
const out: Record<string, (number | null)[]> = {};
for (const [key, area, town, drones, clear] of towns) {
  const p = new Planner(wasm, readArea(new Uint8Array(readFileSync(`${here}data/areas/${area}.bin`)))),
    units: Unit[] = Array.from({ length: drones }, (_, i) => ({
      name: `D${i}`,
      model: "m30t",
      mins: usable("m30t"),
      packs: 3,
      base: -1,
    })),
    only = p.area.barangays.map((b, i) => (b[1] === town ? i : -1)).filter((i) => i >= 0),
    setup: Setup = {
      area,
      job: "flood",
      size: bestSize(units, false, "film"),
      camera: "film",
      wind,
      from: 45,
      range: 2000,
      clear,
      heat: false,
      only,
      first: [],
    };
  p.configure(setup, units);
  const sum = new Float64Array(97);
  for (let s = 1; s <= runs; s++) p.rehearse(s, 8, 0.7, 0.02).heard.forEach((v, i) => (sum[i] += v / runs));
  out[key] = [0.5, 0.85, 0.99].map((q) => reach(sum, q));
}
console.log(JSON.stringify(out));
