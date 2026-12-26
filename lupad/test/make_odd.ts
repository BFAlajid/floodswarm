/** Film flights that are not like the usual ones: small squares, other jobs, short legs, hills. For the autopilot simulator. node test/make_odd.ts <out folder> [flights] */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { readArea } from "../src/area.ts";
import { calm, model } from "../src/drones.ts";
import { waypoints } from "../src/files.ts";
import { backAt } from "../src/flight.ts";
import { Planner, type Setup, type Unit, usable } from "../src/plan.ts";
import { random } from "./random.ts";
const out = process.argv[2],
  N = Number(process.argv[3] ?? 12),
  here = fileURLToPath(new URL("..", import.meta.url)),
  wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm")));
mkdirSync(out, { recursive: true });
const rnd = random(4242),
  ps = ["north", "south", "city", "mactan", "danao", "carcar"].map(
    (a) => new Planner(wasm, readArea(new Uint8Array(readFileSync(`${here}data/areas/${a}.bin`)))),
  ),
  list: unknown[] = [];
for (let i = 0; list.length < N && i < 200; i++) {
  const p = ps[i % ps.length],
    id = rnd() < 0.6 ? "m30t" : "mini4",
    job = ["road", "damage", "flood", "road"][i % 4],
    units: Unit[] = [{ name: "D", model: id, mins: usable(id), packs: 3, base: -1 }],
    wind = Math.min(Math.round(rnd() * 8), Math.floor(calm(model(id)))),
    from = Math.floor(rnd() * 360);
  const setup: Setup = {
    area: p.area.id,
    job,
    size: [50, 65, 80, 95, 110][Math.floor(rnd() * 5)],
    wind,
    from,
    range: [500, 1000, 2000][Math.floor(rnd() * 3)],
    clear: false,
    heat: false,
    camera: "film",
    only: [],
    first: [],
  };
  p.configure(setup, units);
  const ok = p.spots.map((_, s) => s).filter((s) => p.spotOk(s)),
    at = ok[Math.floor(rnd() * ok.length)],
    r = p.next(0, new Uint8Array(p.count), new Uint8Array(p.count), at, 0, "t", `T${i}`, true);
  if (!r) continue;
  const f = r.flight,
    name = `odd${i}-${id}-${setup.size}-${wind}`;
  writeFileSync(`${out}/${name}.waypoints`, waypoints(f));
  list.push({
    name,
    area: setup.area,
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
  console.log(
    name,
    job,
    `${f.points.length} points, plan ${(f.secs / 60).toFixed(1)} min, clock ${((f.span[1] + 25 + f.points.at(-1)!.up / f.model.down) / 60).toFixed(1)} min`,
  );
}
writeFileSync(`${out}/flights.json`, JSON.stringify(list));
