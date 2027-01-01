/** Plans the first rounds of flights for four Matrice 30T over one town, with the app's own code, and writes the files that go to the autopilot.
 *  node sim/webots/flights.ts <out folder> [town] [wind at the ground, m/s] [rounds] [area] ["clear": with leave to fly near the airport] */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { readArea } from "../../src/area.ts";
import { kmz, waypoints } from "../../src/files.ts";
import { backAt } from "../../src/flight.ts";
import { Planner, type Setup, type Unit, bestSize, usable } from "../../src/plan.ts";

const L = fileURLToPath(new URL("../../", import.meta.url)),
  [out, town = "Talisay City", wind = "7.5", rounds = "1", area = "south", clear = ""] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const wasm = new WebAssembly.Module(new Uint8Array(readFileSync(L + "build/lupad.wasm"))),
  p = new Planner(wasm, readArea(new Uint8Array(readFileSync(`${L}data/areas/${area}.bin`)))),
  units: Unit[] = Array.from({ length: 4 }, (_, i) => ({
    name: `Drone ${i + 1}`,
    model: "m30t",
    mins: usable("m30t"),
    packs: 3,
    base: -1,
  })),
  setup: Setup = {
    area,
    job: "flood",
    size: bestSize(units, false, "film"),
    wind: Number(wind),
    from: 350, // where the wind of 4 November 2025 came from
    range: 2000,
    clear: clear === "clear",
    heat: false,
    camera: "film",
    only: p.area.barangays.flatMap((b, i) => (b[1] === town ? [i] : [])),
    first: [],
  };
p.configure(setup, units);
const skip = new Uint8Array(p.count),
  list: unknown[] = [];
for (let n = 1; n <= Number(rounds); n++)
  for (let k = 0; k < 4; k++) {
    const r = p.next(k, skip, new Uint8Array(p.count), -1, 0, `Lupad ${town} drone ${k + 1}`, `D${k + 1}-${n}`);
    if (!r) continue;
    for (const q of r.squares) skip[q] = 2;
    const f = r.flight,
      name = `d${k + 1}-${n}`;
    writeFileSync(`${out}/${name}.waypoints`, waypoints(f));
    writeFileSync(`${out}/${name}.kmz`, kmz(f)); // what a real Matrice 30T would get
    list.push({
      name,
      area,
      model: "m30t",
      wind: setup.wind,
      from: setup.from,
      secs: f.secs,
      metres: f.metres,
      photos: f.photos,
      home: f.home,
      halts: f.halts,
      film: f.film,
      times: f.times,
      span: f.span,
      squares: r.squares.map((q) => [p.x(q), p.y(q)]),
      back: backAt(f),
      speed: f.speed,
      spot: f.spot,
      points: f.points,
      size: setup.size,
      box: p.area.box,
    });
    console.log(
      name,
      `${(f.secs / 60).toFixed(1)} min, ${(f.metres / 1000).toFixed(1)} km, ${r.squares.length} squares, from ${f.spot.name}`,
    );
  }
writeFileSync(`${out}/flights.json`, JSON.stringify(list));
