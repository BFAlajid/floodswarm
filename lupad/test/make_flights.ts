/** Plans real flights with the shipping code and writes them for the autopilot simulator. node test/make_flights.ts <out folder> [photo] */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { readArea } from "../src/area.ts";
import { gpx, kml, kmz, litchi, qgcPlan, waypoints } from "../src/files.ts";
import { backAt } from "../src/flight.ts";
import { Planner, type Setup, type Unit, bestSize, usable } from "../src/plan.ts";
const out = process.argv[2] ?? "build/flights",
  here = fileURLToPath(new URL("..", import.meta.url));
mkdirSync(out, { recursive: true });
const wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm")));
const cases: [string, string, number, number, number, number][] = [
  // area, model, units, range, wind at the ground, from. The simulator blows 1.4 times as hard, as it does up there
  ["north", "m30t", 4, 2000, 0, 0],
  ["south", "m30t", 4, 2000, 6, 60],
  ["city", "m30t", 4, 2000, 4, 30],
  ["south", "m30t", 4, 4000, 8, 300],
  ["north", "mini4", 4, 500, 5, 200],
];
const list: unknown[] = [];
for (const [area, id, n, range, wind, from] of cases) {
  const p = new Planner(wasm, readArea(readFileSync(`${here}data/areas/${area}.bin`)));
  const units: Unit[] = Array.from({ length: n }, (_, i) => ({
    name: `Drone ${i + 1}`,
    model: id,
    mins: usable(id),
    packs: 3,
    base: -1,
  }));
  const camera = process.argv[3] === "photo" ? ("photo" as const) : ("film" as const),
    setup: Setup = {
      area,
      job: "flood",
      size: bestSize(units, false, camera),
      wind,
      from,
      range,
      clear: false,
      heat: false,
      camera,
      only: [],
      first: [],
    };
  p.configure(setup, units);
  const skip = new Uint8Array(p.count);
  for (let k = 0; k < n; k++) {
    const r = p.next(k, skip, new Uint8Array(p.count), -1, 0, `Lupad ${area} drone ${k + 1}`, `D${k + 1}-1`);
    if (!r) continue;
    for (const q of r.squares) skip[q] = 2;
    const f = r.flight,
      name = `${area}-${id}-${wind}-${k + 1}`;
    writeFileSync(`${out}/${name}.waypoints`, waypoints(f));
    writeFileSync(`${out}/${name}.plan`, qgcPlan(f));
    writeFileSync(`${out}/${name}.px4.plan`, qgcPlan(f, true));
    writeFileSync(`${out}/${name}.kmz`, kmz(f));
    writeFileSync(`${out}/${name}.csv`, litchi(f));
    writeFileSync(`${out}/${name}.kml`, kml(f));
    writeFileSync(`${out}/${name}.gpx`, gpx(f));
    list.push({
      name,
      area,
      model: id,
      wind,
      from,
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
  }
}
writeFileSync(`${out}/flights.json`, JSON.stringify(list));
console.log(list.length, "flights in", out);
for (const f of list as {
  name: string;
  secs: number;
  metres: number;
  photos: number;
  home: number;
  points: unknown[];
  spot: { name: string };
}[])
  console.log(
    f.name,
    `${(f.secs / 60).toFixed(1)} min ${(f.metres / 1000).toFixed(1)} km ${f.photos} photos ${f.points.length} points, home at ${f.home.toFixed(0)} m, from ${f.spot.name}`,
  );
