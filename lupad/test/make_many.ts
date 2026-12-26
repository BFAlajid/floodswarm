/** Writes many random DJI flight files for the outside check. node test/make_many.ts <folder> [files] [seed] */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { onMap, readArea } from "../src/area.ts";
import { MODELS } from "../src/drones.ts";
import { kmz } from "../src/files.ts";
import { Planner, type Setup, type Unit, bestSize, usable } from "../src/plan.ts";
import { random } from "./random.ts";
const out = process.argv[2],
  N = Number(process.argv[3] ?? 300),
  here = fileURLToPath(new URL("..", import.meta.url)),
  wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm")));
mkdirSync(out, { recursive: true });
const rnd = random(Number(process.argv[4] ?? 77)),
  dji = MODELS.filter((m) => m.dji),
  ps = ["north", "south", "city", "mactan", "danao", "carcar"].map(
    (a) => new Planner(wasm, readArea(new Uint8Array(readFileSync(`${here}data/areas/${a}.bin`)))),
  ),
  list: unknown[] = [];
for (let i = 0; i < N; i++) {
  const p = ps[i % ps.length],
    m = dji[Math.floor(rnd() * dji.length)],
    units: Unit[] = [{ name: "D", model: m.id, mins: usable(m.id), packs: 3, base: -1 }],
    clear = rnd() < 0.5,
    own: [number, number][] = [];
  const s = p.area.spots[Math.floor(rnd() * p.area.spots.length)],
    tapped = rnd() < 0.3;
  if (tapped) own.push([Math.round(s[0] + rnd() * 400 - 200), Math.round(s[1] + rnd() * 400 - 200)]);
  const setup: Setup = {
    area: p.area.id,
    job: rnd() < 0.5 ? "flood" : "road",
    size: bestSize(units, false, i % 2 ? "photo" : "film"),
    wind: Math.round(rnd() * 7),
    from: Math.floor(rnd() * 360),
    range: [500, 1000, 2000, 4000][Math.floor(rnd() * 4)],
    clear,
    heat: false,
    camera: i % 2 ? "photo" : "film",
    only: [],
    first: [],
    own,
  };
  if (tapped && !onMap(own[0][0], own[0][1])) continue;
  p.configure(setup, units);
  const at = tapped ? p.spots.length - 1 : p.area.spots.indexOf(s);
  if (!p.spotOk(at)) continue;
  const r = p.next(0, new Uint8Array(p.count), new Uint8Array(p.count), at, 0, "t", "t", true);
  if (!r) continue;
  writeFileSync(`${out}/${i}.kmz`, kmz(r.flight));
  list.push({
    file: `${i}.kmz`,
    clear,
    range: setup.range,
    home: r.flight.home,
    top: r.flight.top,
    photos: r.flight.film ? 0 : r.squares.length,
    film: r.flight.film,
    squares: r.squares.length,
    tapped,
    mins: r.flight.secs / 60,
  });
}
writeFileSync(`${out}/list.json`, JSON.stringify(list));
console.log(list.length, "files");
