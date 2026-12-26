/** Rehearses the whole operation with different made-up floods, and reports how soon the command post knows the streets. A first answer comes quickly and gets steadier. */
import "./old.ts";
import { type Area } from "./area.ts";
import { Planner, type Setup, type Unit, reach } from "./plan.ts";
let planner: Planner | null = null,
  last = "",
  latest = 0;
const RUNS = 16,
  post = postMessage as (m: unknown) => void;
onmessage = (e: MessageEvent<{ id: number; wasm: WebAssembly.Module; area: Area; setup: Setup; units: Unit[] }>) => {
  const { id, wasm, area, setup, units } = e.data;
  latest = id;
  if (last !== area.id) {
    planner = new Planner(wasm, area);
    last = area.id;
  }
  const p = planner!,
    sum = new Float64Array(97);
  let i = 0;
  const step = (): void => {
    if (latest !== id) return;
    if (!i) p.configure(setup, units);
    p.rehearse(++i, 8, 0.7, 0.02).heard.forEach((v, j) => {
      sum[j] += v;
    });
    const h = Array.from(sum, (v) => v / i);
    if (i === 2 || i === 6 || i === RUNS)
      post({
        id,
        forecast: {
          half: reach(h, 0.5),
          most: reach(h, 0.85),
          all: reach(h, 0.99),
          hours: [12, 24, 36, 48].map((k) => h[k]),
          curve: h,
          runs: i,
          done: i === RUNS,
        },
      });
    if (i < RUNS) setTimeout(step, 0);
  };
  step();
};
