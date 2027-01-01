/** Every drive that the planner proposes must follow a road. Some streets hang together with nothing on their map, most of them because
 *  the junction lies beyond its edge, and a take-off spot beside one can only be reached in a straight line.
 *  For every take-off spot that no road reaches, and for every n-th of the others: the only streets left to film lie around it. Where
 *  does the first crew start, and where does a crew drive that is already out?  node test/drives.test.ts [n] */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { AREAS, readArea } from "../src/area.ts";
import { Planner, type Unit, bestSize, usable } from "../src/plan.ts";
import { random } from "./random.ts";

const EVERY = Number(process.argv[2] ?? 8),
  here = fileURLToPath(new URL("..", import.meta.url)),
  wasm = new WebAssembly.Module(new Uint8Array(readFileSync(`${here}build/lupad.wasm`))),
  units: Unit[] = [{ name: "Drone 1", model: "m30t", mins: usable("m30t"), packs: 3, base: -1 }],
  rnd = random(11),
  AROUND = 700, // metres
  began = performance.now();
let spots = 0,
  drives = 0,
  straight = 0,
  starts = 0,
  lost = 0;
for (const [id] of AREAS) {
  const p = new Planner(wasm, readArea(new Uint8Array(readFileSync(`${here}data/areas/${id}.bin`))));
  p.configure(
    { area: id, job: "flood", size: bestSize(units, false), wind: 0, from: 0, range: 2000, clear: true, heat: false, only: [], first: [] },
    units,
  );
  const X = p.core.f32("QX", p.count).slice(),
    Y = p.core.f32("QY", p.count).slice(),
    seen = new Uint8Array(p.count);
  const road = (a: number, b: number): boolean => a === b || p.way(a, b, {}).length > 0,
    reach = (a: number): number => p.spots.filter((_, b) => road(a, b)).length;
  /* a crew on the net of roads that reaches most spots */
  let base = 0;
  for (let i = 0; i < 5; i++) {
    const s = Math.floor(rnd() * p.spots.length);
    if (reach(s) > reach(base)) base = s;
  }
  for (let s = 0; s < p.spots.length; s++) {
    if (s % EVERY && road(base, s)) continue;
    const skip = new Uint8Array(p.count).map((_, q) => (Math.hypot(X[q] - p.spots[s][0], Y[q] - p.spots[s][1]) > AROUND ? 1 : 0));
    spots++;
    const first = p.next(0, skip, seen, -1, 0, "t", "t"),
      then = p.next(0, skip, seen, base, 0, "t", "t");
    if (first) {
      starts++;
      if (!road(base, first.spot)) lost++;
    }
    if (then && then.spot !== base) {
      drives++;
      if (!road(base, then.spot)) straight++;
    }
  }
}
console.log(
  `${spots} take-off spots tried on ${AREAS.length} maps in ${((performance.now() - began) / 1000).toFixed(0)} s. ${drives} drives, ${straight} of them in a straight line where no road leads. ${starts} first flights, ${lost} of them from a street that hangs together with nothing.`,
);
if (!drives || !starts) throw new Error("nothing was planned");
if (straight || lost) throw new Error("a crew was sent where no road leads");
