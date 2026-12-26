/** Messages that are well formed and make no sense: a set-up with one value replaced, a pack with changed bytes and a right check sum.
 *  Each must be refused with a sentence, or be harmless.  node test/odd.test.ts [messages] [seed] */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
import { deflateSync, strToU8 } from "fflate";
import { readArea } from "../src/area.ts";
import { MODELS } from "../src/drones.ts";
import { JOBS, UNSURE } from "../src/jobs.ts";
import {
  type Leg,
  type Log,
  Parts,
  crc,
  findings,
  merge,
  newLog,
  opText,
  pack,
  putLeg,
  skips,
  toText,
} from "../src/log.ts";
import { Planner, type Setup, type Unit, bestSize, grounded, usable } from "../src/plan.ts";
import { random } from "./random.ts";

const here = fileURLToPath(new URL("..", import.meta.url));
interface Job {
  n: number;
  seed: number;
}
if (!isMainThread) {
  const { n, seed } = workerData as Job,
    rnd = random(seed),
    pick = <T>(a: readonly T[]): T => a[Math.floor(rnd() * a.length)],
    wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm"))),
    areas = Object.fromEntries(
      ["north", "south", "city", "mactan", "danao", "carcar"].map((a) => [
        a,
        readArea(new Uint8Array(readFileSync(`${here}data/areas/${a}.bin`))),
      ]),
    );
  const log = (): Log => {
    const units: Unit[] = Array.from({ length: 1 + Math.floor(rnd() * 5) }, (_, i) => {
      const m = pick(MODELS);
      return { name: `Drone ${i + 1}`, model: m.id, mins: usable(m.id), packs: m.packs, hubs: 1, base: -1 };
    });
    const setup: Setup = {
      area: pick(["north", "south", "city", "mactan", "danao", "carcar"]),
      job: pick(JOBS).id,
      size: 100,
      wind: 3,
      from: 90,
      range: 2000,
      clear: rnd() < 0.5,
      heat: false,
      camera: pick(["film", "photo"] as const),
      only: [],
      first: [],
      own: rnd() < 0.3 ? [[5000, 5000]] : undefined,
      bad: rnd() < 0.3 ? [3] : undefined,
      box: [4000, 4000, 5000, 5000],
    };
    setup.size = bestSize(units, false, setup.camera);
    const l = newLog({ id: "abcde", t0: Date.now() - 3e6, rev: 0, setup, units });
    const g: Leg = {
      unit: 0,
      n: 1,
      state: 2,
      t: 900,
      start: 100,
      eta: 900,
      spot: 4,
      cells: [3005, 3006, 3007],
      got: 3,
      by: 0,
    };
    putLeg(l, g);
    l.squares.set(3005, { v: 2, t: 400, by: 0 });
    l.streets.set(77, { v: 1, t: 500, by: 255 });
    return l;
  };
  const JUNK: (() => unknown)[] = [
    () => null,
    () => -1,
    () => 0,
    () => 1e9,
    () => 1e-9,
    () => 0.5,
    () => 1e300,
    () => "",
    () => "mars",
    () => "x".repeat(5000),
    () => [],
    () => {},
    () => ({}),
    () => true,
    () => [1, 2, 3],
    () => Array.from({ length: 300 }, () => rnd() * 1e6),
  ];
  /** Replace one value somewhere in it. */
  const spoil = (v: unknown): unknown => {
    if (Array.isArray(v) && v.length && rnd() < 0.85) {
      const c = [...v],
        i = Math.floor(rnd() * c.length);
      if (rnd() < 0.05) c.splice(i, 1);
      else if (rnd() < 0.05) c.push(c[i]);
      else c[i] = spoil(c[i]);
      return c;
    }
    return pick(JUNK)();
  };
  const seal = (a: number[]): Uint8Array => {
    const c = crc(a);
    return Uint8Array.from([...a, c >> 8, c & 255]);
  };
  const num = (a: number[], v: number): void => {
    while (v > 127) {
      a.push((v % 128) + 128);
      v = Math.floor(v / 128);
    }
    a.push(v);
  };
  for (let k = 0; k < n; k++) {
    const l = log();
    let a: Uint8Array, what: string;
    if (rnd() < 0.7) {
      let o = JSON.parse(opText(l.op)) as unknown;
      for (let i = 1 + Math.floor(rnd() * 2); i > 0; i--) o = spoil(o);
      what = `${JSON.stringify(o)}`.slice(0, 900);
      const plain = [...pack(l, 0, false)],
        d = [...deflateSync(strToU8(`${JSON.stringify(o)}`))];
      /* the pack without a set-up: head, id, across, made, 0, then the rest */
      const at = plain.indexOf(0, 2 + 4 + 1),
        head = plain.slice(0, at);
      num(head, 0);
      head.push(1);
      num(head, d.length);
      a = seal([...head, ...d, ...plain.slice(at + 2, -2)]);
    } else {
      const p = [...pack(l, 0, rnd() < 0.5)].slice(0, -2);
      for (let i = 1 + Math.floor(rnd() * 3); i > 0; i--)
        p[2 + Math.floor(rnd() * (p.length - 2))] = Math.floor(rnd() * 256);
      what = "bytes " + p.join(",").slice(0, 900);
      a = seal(p);
    }
    parentPort!.postMessage({ k, what });
    let step = "read";
    try {
      const news = new Parts().add(toText(a, 1e7)[0]).news[0];
      step = "take in";
      const m = news.op ? newLog(news.op) : l;
      merge(m, news, 5);
      step = "write again";
      new Parts().add(toText(pack(m, 0, true), 200).join("\n"));
      step = "map";
      const area = areas[m.op.setup.area];
      if (!area) throw new Error("no such map");
      const p = new Planner(wasm, area);
      step = "set up the planner";
      p.configure(m.op.setup, m.op.units);
      step = "plan";
      const skip = skips(m, p.index, p.count, 3000, UNSURE),
        seen = findings(m, p.index, p.count, UNSURE);
      m.op.units.forEach((u, i) => {
        if (!u.out && !grounded(u, m.op.setup.wind) && i < 3) p.next(i, skip, seen, u.base, 0, "t", "t");
      });
      parentPort!.postMessage({ k, end: "fine" });
    } catch (e) {
      parentPort!.postMessage({
        k,
        end: step === "read" ? "refused" : "broke",
        step,
        why: `${(e as Error).name}: ${(e as Error).message}`.slice(0, 160),
      });
    }
  }
  parentPort!.postMessage({ k: -1, end: "all" });
} else {
  const N = Number(process.argv[2] ?? 1000),
    seed = Number(process.argv[3] ?? 1),
    seen: Record<string, number> = {},
    show: Record<string, string> = {};
  let done = 0,
    hung = 0,
    round = 0;
  while (done < N) {
    await new Promise<void>((next) => {
      const w = new Worker(fileURLToPath(import.meta.url), {
        workerData: { n: N - done, seed: seed * 1000 + round++ } satisfies Job,
      });
      let what = "",
        timer: NodeJS.Timeout;
      const stop = (why: string): void => {
        hung++;
        done++;
        seen[why] = (seen[why] ?? 0) + 1;
        show[why] ??= what;
        void w.terminate().then(() => next());
      };
      w.on("message", (m: { what?: string; end?: string; step?: string; why?: string }) => {
        clearTimeout(timer);
        if (m.end === "all") return void w.terminate().then(() => next());
        if (m.what) {
          what = m.what;
          timer = setTimeout(() => stop("hangs"), 20000);
          return;
        }
        done++;
        const key =
          m.end === "broke"
            ? `breaks at "${m.step}": ${m.why}`
            : m.end === "refused" && !/^Error: /.test(m.why!)
              ? "refused, but with a sentence for programmers"
              : `${m.end}`;
        seen[key] = (seen[key] ?? 0) + 1;
        show[key] ??= what;
      });
      w.on("error", (e) => {
        clearTimeout(timer);
        stop(`dies: ${e.message}`.slice(0, 120));
      });
    });
  }
  const rows = Object.entries(seen).sort((a, b) => b[1] - a[1]),
    bad = rows.filter(([k]) => !k.startsWith("fine") && !k.startsWith("refused"));
  for (const [k, c] of rows) console.log(String(c).padStart(6), k);
  if (process.argv[4]) for (const [k] of bad) console.log(`\n${k}\n   ${show[k].slice(0, 500)}`);
  console.log(`${done} odd messages: ${bad.reduce((a, [, c]) => a + c, 0)} got past the reader and broke something`);
  process.exit(bad.length ? 1 : 0);
}
