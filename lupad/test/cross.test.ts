/** The app must warn about every pair of routes that come within 50 m and 8 m of height of each other.  node test/cross.test.ts [operations] [seed] */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import type { Flight } from "../src/flight.ts";
import { usable } from "../src/plan.ts";
import * as S from "../src/store.ts";
import { random } from "./random.ts";
const N = Number(process.argv[2] ?? 12),
  here = fileURLToPath(new URL("..", import.meta.url)),
  wait = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms));
const rnd = random(Number(process.argv[3] ?? 21));
const ready = async (): Promise<void> => {
  do await wait(3);
  while (!S.get().planner || S.get().busy);
};
await S.begin(
  new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm"))),
  async (id) => new Uint8Array(readFileSync(`${here}data/areas/${id}.bin`)),
);
const fine = (f: Flight): number[][] => {
  const o: number[][] = [];
  for (let i = 1; i < f.points.length; i++) {
    const a = f.points[i - 1],
      b = f.points[i],
      n = Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / 8) + 1;
    for (let k = 0; k < n; k++)
      o.push([
        a.x + ((b.x - a.x) * k) / n,
        a.y + ((b.y - a.y) * k) / n,
        a.up + ((b.up - a.up) * k) / n + f.spot.ground,
      ]);
  }
  return o;
};
let pairs = 0,
  close = 0,
  warned = 0,
  missed = 0;
for (let r = 0; r < N; r++) {
  const n = 6 + Math.floor(rnd() * 7),
    area = ["north", "south", "city", "mactan", "danao", "carcar"][r % 6],
    P = S.get().planner;
  S.change(
    { area, range: rnd() < 0.5 ? 2000 : 4000, wind: Math.floor(rnd() * 7), from: Math.floor(rnd() * 360) },
    Array.from({ length: n }, (_, i) => ({
      name: `Drone ${i + 1}`,
      model: rnd() < 0.6 ? "m30t" : "mini4",
      mins: usable("m30t"),
      packs: 3,
      base: P && rnd() < 0.5 ? Math.floor(rnd() * 40) : -1,
    })),
  );
  await ready();
  S.planAll();
  const legs = S.active(),
    F = legs.map((g) => fine(S.flightOf(g)!)),
    W = legs.map((g) => S.crossing(g));
  for (let i = 0; i < legs.length; i++)
    for (let j = 0; j < i; j++) {
      const near = F[i].some((p) =>
          F[j].some(
            (q) => Math.abs(p[0] - q[0]) < 50 && Math.abs(p[2] - q[2]) < 8 && Math.hypot(p[0] - q[0], p[1] - q[1]) < 50,
          ),
        ),
        told = W[i].includes(`Drone ${legs[j].unit + 1}`) && W[j].includes(`Drone ${legs[i].unit + 1}`);
      pairs++;
      if (near) close++;
      if (told) warned++;
      if (near && !told) missed++;
    }
  S.fresh();
  await wait(2);
}
console.log(`${pairs} pairs of routes, ${close} close, ${warned} with a warning, ${missed} missed`);
process.exit(missed || !close ? 1 : 0);
