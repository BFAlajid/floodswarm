/** All cars start at one place: the first drive begins there, runs along streets that hang together, the forecast counts it, and the other phones hear of it. node test/base.test.ts */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { AREAS } from "../src/area.ts";
import * as S from "../src/store.ts";
const here = fileURLToPath(new URL("../", import.meta.url)),
  wasm = new WebAssembly.Module(new Uint8Array(readFileSync(`${here}build/lupad.wasm`)));
let faults = 0,
  flights = 0,
  gaps = 0;
const check = (ok: boolean, what: string): void => {
  if (ok) return;
  faults++;
  if (faults < 12) console.log("FAULT", what);
};
await S.begin(wasm, async (id) => new Uint8Array(readFileSync(`${here}data/areas/${id}.bin`)));
const ready = async (id: string): Promise<void> => {
  for (let i = 0; i < 400 && S.get().planner?.area.id !== id; i++) await new Promise((r) => setTimeout(r, 25));
};
for (const [id] of AREAS) {
  S.fresh?.();
  S.change({ area: id, range: 2000, clear: true, wind: 3, start: undefined });
  await ready(id);
  const p = S.get().planner!,
    a = p.area,
    main = [...a.road].flatMap((c, i) => (c === 0 ? [i] : []));
  for (let r = 0; r < 4; r++) {
    const at = main[Math.floor(((r + 0.5) / 4) * main.length)],
      x = (a.a[at * 4] + a.a[at * 4 + 2]) / 2,
      y = (a.a[at * 4 + 1] + a.a[at * 4 + 3]) / 2;
    S.setBase(x, y);
    const b = S.get().planner!.base;
    check(
      b !== undefined && Math.hypot(S.get().log.op.setup.start![0] - x, S.get().log.op.setup.start![1] - y) < 30,
      `${id}: the base is somewhere else`,
    );
    check(S.baseName().length > 3, `${id}: the base has no name`);
    for (let k = 0; k < S.get().log.op.units.length; k++) {
      const t = S.get().planner!.next(k, new Uint8Array(p.count), new Uint8Array(p.count), -1, 0, "t", "t", false, {
        car: b,
      });
      if (!t) continue;
      flights++;
      const w = S.get().planner!.way(-1, t.spot, { car: b }),
        mid = (i: number): [number, number] => [
          (a.a[i * 4] + a.a[i * 4 + 2]) / 2,
          (a.a[i * 4 + 1] + a.a[i * 4 + 3]) / 2,
        ];
      if (!w.length) {
        check(p.beside(t.spot) === b || t.drive >= 420, `${id}: no way and no drive`);
        gaps++;
        continue;
      }
      check(w.at(-1) === p.beside(t.spot), `${id}: the way does not end at the take-off spot`);
      check(
        Math.hypot(mid(w[0])[0] - mid(b!)[0], mid(w[0])[1] - mid(b!)[1]) < 360,
        `${id}: the way does not begin at the base`,
      );
      let far = 0,
        metres = 0;
      for (let i = 1; i < w.length; i++) {
        const [q, z] = [mid(w[i - 1]), mid(w[i])],
          d = Math.hypot(q[0] - z[0], q[1] - z[1]);
        metres += d;
        if (d > 120) far++;
        check(d < 380, `${id}: the way jumps ${Math.round(d)} m`);
      }
      check(far <= 6, `${id}: ${far} jumps on one way`);
      check(
        t.drive >= 420 && t.drive <= 420 + Math.min(5400, metres / 3 + 200),
        `${id}: ${t.drive} s for ${Math.round(metres)} m`,
      );
    }
    /* the forecast with the base is not better than without it */
    const known = (n: number): number => {
      let s = 0;
      for (let i = 1; i <= n; i++) s += S.get().planner!.rehearse(i, 8, 0.7, 0.02).heard[24];
      return s / n;
    };
    const withBase = known(6);
    S.change({ start: undefined });
    const without = known(6);
    check(
      withBase <= without + 0.06,
      `${id}: a base made the forecast better, ${withBase.toFixed(2)} against ${without.toFixed(2)}`,
    );
    console.log(
      `${id}, base ${r + 1}: known after two hours ${(100 * withBase).toFixed(0)}% from one place, ${(100 * without).toFixed(0)}% with every crew in its part`,
    );
  }
}
console.log(`${flights} first flights from a base, ${gaps} of them right beside it: ${faults} faults`);
if (faults) process.exit(1);
