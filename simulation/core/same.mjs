// same.mjs - the browser build must fly exactly the same missions as the native build.
// usage: node core/same.mjs   (after build.sh)
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
const PN = 64,
  NOUT = 64,
  map = fs.readFileSync("data/cebu_map.bin");
const { instance } = await WebAssembly.instantiate(fs.readFileSync("build/swarm.wasm"), {});
const E = instance.exports;
new Uint8Array(E.memory.buffer).set(map, E.map_ptr());
if (!E.map_load()) throw "map";
const jobs = [];
for (const st of [0, 1, 2, 3])
  for (const loss of [0.08, 0.6, 0.9])
    for (const dead of [0, 6])
      for (const seed of [1, 2, 3]) {
        E.defaults(0, st);
        const p = new Float64Array(E.memory.buffer, E.par(0), PN);
        p[1] = seed;
        p[3] = loss;
        p[6] = dead;
        jobs.push(Float64Array.from(p));
      }
const d = fs.mkdtempSync(path.join(os.tmpdir(), "same-")),
  all = new Float64Array(jobs.length * PN);
jobs.forEach((j, i) => all.set(j, i * PN));
fs.writeFileSync(d + "/j", Buffer.from(all.buffer));
execFileSync("build/batch", ["data/cebu_map.bin", d + "/j", d + "/o", "2"], { stdio: "ignore" });
const b = fs.readFileSync(d + "/o"),
  nat = new Float32Array(b.buffer, b.byteOffset, b.length / 4);
let bad = 0;
const t0 = performance.now();
jobs.forEach((j, i) => {
  new Float64Array(E.memory.buffer, E.par(0), PN).set(j);
  E.sim_init(0);
  E.sim_step(0, j[17]);
  const row = nat.subarray(i * NOUT),
    w = [
      [5, 35 - 24],
      [8, 36],
      [9, 37],
      [11, 38],
      [13, 40],
      [14, 41],
      [15, 42],
      [12, 45],
    ];
  const diff = w.filter(([k, c]) => E.score(0, k) !== row[c]);
  if (diff.length) {
    bad++;
    console.log(
      "differs",
      i,
      diff.map(([k, c]) => [E.score(0, k), row[c]]),
    );
  }
});
console.log(
  `${jobs.length} missions, ${bad} differ, browser build ${((performance.now() - t0) / jobs.length).toFixed(0)} ms per mission`,
);
process.exit(bad ? 1 : 0);
