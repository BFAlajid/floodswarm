/** Several phones in one operation: crews and command post act at the same time, know different things, and lose messages.
 *  No drone and no browser, but the app's own actions. In the end every phone must show the same map, and nothing that somebody
 *  else does may change a flight that is in the air.  node test/crews.test.ts [operations] */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { waypoints } from "../src/files.ts";
import { type Leg, type Log, PRACTICE, legKey, merge, newLog, opText, pack, unpack } from "../src/log.ts";
import { type Unit, usable } from "../src/plan.ts";
import { random } from "./random.ts";
type Store = typeof import("../src/store.ts");
const OPS = Number(process.argv[2] ?? 12),
  here = fileURLToPath(new URL("..", import.meta.url)),
  wasm = new WebAssembly.Module(new Uint8Array(readFileSync(here + "build/lupad.wasm"))),
  began = performance.now();
const seed = Number(process.argv[3] ?? 5),
  rnd = random(seed),
  below = (n: number): number => Math.floor(rnd() * n);
let bad = 0;
const fail = (why: string, ...x: unknown[]): void => {
  if (++bad < 12) console.log("FAIL", why, ...x);
};
/* The app draws the number of an operation. A small one makes a shorter message, so there can be one part less to lose, and every draw after it changes. */
Math.random = random(seed + 1);
/* one clock for the world, and every phone a little off */
let clock = Date.parse("2026-12-28T00:00:00Z"),
  off = 0;
Date.now = () => Math.round(clock + off * 1000);
interface Phone {
  S: Store;
  off: number;
  k: number;
}
const phones: Phone[] = [];
for (let i = 0; i < 5; i++)
  phones.push({ S: (await import(`../src/store.ts?phone=${i}`)) as Store, off: i ? below(60) - 30 : 0, k: i - 1 });
async function on<T>(p: Phone, f: (S: Store) => T | Promise<T>): Promise<T> {
  off = p.off;
  try {
    return await f(p.S);
  } finally {
    off = 0;
  }
}
const ready = async (S: Store): Promise<void> => {
  for (let i = 0; i < 4000 && (!S.get().planner || S.get().busy); i++) await new Promise((r) => setTimeout(r, 2));
};
for (const p of phones)
  await on(p, async (S) => {
    await S.begin(wasm, async (id) => new Uint8Array(readFileSync(`${here}data/areas/${id}.bin`)));
    await ready(S);
  });
const H = phones[0],
  count = {
    flights: 0,
    swaps: 0,
    lost: 0,
    own: 0,
    marks: 0,
    meddled: 0,
    wind: 0,
    out: 0,
    useless: 0,
    wet: 0,
    home: 0,
    clocks: 0,
  },
  KINDS = ["m30t", "mini4", "m3e"];
const facts = (l: Log): string[] => [
  opText(l.op),
  ...[...l.squares, ...l.streets].map((m) => JSON.stringify([m[0], m[1].v, m[1].t, m[1].by])),
  ...[...l.legs.values()].map((g) => JSON.stringify([g.unit, g.n, g.state, g.t, g.start, g.eta, g.spot, g.got, g.by])),
];
/** x gives its news to y. Some parts get lost, and then x does not know that it arrived. */
async function give(x: Phone, y: Phone, all = false, sure = false): Promise<void> {
  const sentTo = x.S.get().sent.get(y.k) ?? 0,
    parts = await on(x, (S) => S.codes(all ? null : y.k, 200)),
    made = await on(x, (S) => S.tnow());
  count.swaps++;
  let through = true;
  await on(y, async (S) => {
    for (const t of parts.sort(() => rnd() - 0.5)) {
      if (!sure && rnd() < 0.08) {
        through = false;
        count.lost++;
      } else await S.take(t);
    }
    await ready(S);
  });
  if (!through) return;
  if (sure || rnd() < 0.8) await on(x, (S) => S.markSent(y.k, made));
  /* the whole of it, or only what is new: now nothing that x knows may be news to y */
  const y2 = newLog(y.S.get().log.op);
  merge(y2, unpack(pack(y.S.get().log)));
  const had = new Set(facts(y2)),
    miss = merge(y2, unpack(pack(x.S.get().log)));
  if (miss)
    fail(
      `something got lost between two phones, ${x.k} to ${y.k}, ${all ? "everything" : "only the news"}, ${miss} facts:`,
      ...facts(y2)
        .filter((f) => !had.has(f))
        .slice(0, 4),
      `sent up to ${sentTo}, now ${made.toFixed(0)}`,
    );
}
const flat = (l: Log): string =>
  JSON.stringify([
    opText(l.op),
    ...[l.squares, l.streets].map((m) => [...m].sort((a, b) => a[0] - b[0]).map(([k, x]) => [k, x.v, x.t, x.by])),
    [...l.legs]
      .sort((a, b) => a[0] - b[0])
      .map(([k, g]) => [k, g.unit, g.n, g.state, g.t, g.start, g.eta, g.spot, g.got, g.by, g.cells]),
  ]);
const file = (S: Store, g: Leg): string => {
  const r = S.planOf(g);
  return r ? waypoints(r.flight) : "";
};

for (let o = 0; o < OPS; o++) {
  const N = 2 + below(3),
    crews = phones.slice(1, N + 1),
    here_ = [H, ...crews],
    /* every crew has a drone of its own kind, and may never find another one on its phone */
    fleet = crews.map(() => KINDS[below(3)]);
  for (const p of here_) await on(p, async (S) => (S.fresh(), await ready(S)));
  await on(H, async (S) => {
    S.change({ area: "south", range: 2000, wind: 3 }, [
      ...Array.from(
        { length: N },
        (_, i) =>
          ({ name: `Drone ${i + 1}`, model: fleet[i], mins: usable(fleet[i]), packs: 3, hubs: 1, base: -1 }) as Unit,
      ),
    ]);
    await ready(S);
    const a = S.get().planner!.area;
    S.change({ only: a.barangays.map((b, i) => (b[1] === "Talisay City" ? i : -1)).filter((i) => i >= 0) });
    await ready(S);
  });
  /* some join before the first plan, and the command post goes on changing the set-up after that */
  const early = crews.filter(() => rnd() < 0.4);
  for (const c of early) await give(H, c, true, true);
  await on(H, async (S) => {
    S.change({ wind: 1 + below(5) });
    /* one crew calls that its drone is broken, before anybody has flown */
    if (early.length && rnd() < 0.4) {
      S.retire(below(N));
      count.home++;
    }
    await ready(S);
    S.planAll();
    const can = S.get().log.op.units.filter((u, k) => !u.out && !S.tooWindy(k)).length;
    if (S.get().log.op.units.length !== N) fail("a drone fell off a list that others have");
    if (S.active().length !== can) fail("not every drone got a flight", S.active().length, can);
  });
  for (const c of crews)
    await on(c, async (S) => {
      if (rnd() < 0.2) {
        /* somebody was playing with a practice run before joining, and pressed everything there */
        S.practice(480);
        await ready(S);
        clock += 60000;
        S.tick();
        S.markSent(-1, 9000);
      }
    });
  for (const c of crews) {
    await give(H, c, true, true);
    await on(c, (S) => {
      S.set({ me: c.k });
      if (S.get().practice || S.get().log.op.id !== H.S.get().log.op.id) fail("a phone did not join");
      if (S.get().sent.size) fail("a new phone thinks it has sent news", [...S.get().sent]);
    });
  }
  const air = new Map<number, { n: number; file: string; until: number }>(),
    dead = new Set<number>(),
    until = clock + 3.2 * 3600e3;
  while (clock < until) {
    clock += (20 + rnd() * 100) * 1000;
    if (rnd() < 0.03) {
      /* a phone's clock jumps, by hand or by the network: to the right time, or minutes and hours away from it */
      here_[below(N + 1)].off = rnd() < 0.5 ? below(60) - 30 : [-7000, -600, -90, 90, 600, 7000][below(6)];
      count.clocks++;
    }
    const i = below(N + 1),
      p = here_[i];
    if (!i) {
      /* the command post: wind, meddling, reports from the street, plans for everyone */
      await on(p, async (S) => {
        const what = rnd();
        if (what < 0.12) {
          S.change({ wind: below(7) });
          count.wind++;
        } else if (what < 0.2) S.planAll();
        else if (what < 0.3) {
          const k = below(N),
            g = S.current(k);
          count.meddled++;
          if (rnd() < 0.5) S.takeOver(k);
          if (g?.state === 1) rnd() < 0.5 ? S.again(g) : S.cancel(g);
          else if (!g) S.planNext(k);
        } else if (what < 0.33) {
          /* it hears that a drone is broken, or that it is back. That can be old news: the drone may be in the air */
          const k = below(N);
          if (!S.get().log.op.units[k].out) {
            S.retire(k);
            count.home++;
          } else if (!dead.has(k)) S.editUnit(k, { out: false });
        } else if (what < 0.4) {
          const P = S.get().planner!;
          S.setSquare(P.cell[below(P.count)], 1 + below(3));
        }
        await ready(S);
      });
    } else if (!dead.has(p.k))
      await on(p, async (S) => {
        const k = p.k,
          g = S.current(k),
          what = rnd(),
          f = air.get(k);
        if (S.get().log.op.units[k]?.model !== fleet[k])
          fail("a crew finds another drone on its phone", o, k, fleet[k]);
        if (!f && S.get().log.op.units[k].out && !g) {
          if (what < 0.2) S.editUnit(k, { out: false }); // mended
        } else if (f) {
          if (!g || g.n !== f.n || g.state !== 5)
            fail("a flight in the air was changed from outside", o, k, g?.n, g?.state);
          else if (file(S, g) !== f.file) fail("the route of a flight in the air has changed", o, k, g.n);
          if (!g) return;
          if (clock > f.until) {
            air.delete(k);
            if (rnd() < 0.05 && dead.size < N - 1) {
              S.lostDrone(g);
              dead.add(k);
              count.out++;
            } else S.landed(g, rnd() < 0.3 ? below(g.cells.length) : g.cells.length, rnd() < 0.8, rnd() < 0.5);
            await ready(S);
          } else if (what < 0.5) {
            S.spotWater(g, 1 + below(3));
            count.marks++;
          } else if (what < 0.55) S.undo();
          else if (what < 0.6) S.hereNow(g, g.cells[below(g.cells.length)]);
        } else if (!g) S.planNext(k);
        else if (what < 0.6) {
          if (!S.planOf(g)) return fail("a planned flight has no route", o, k, g.n, g.spot);
          S.tookOff(g);
          const now = S.current(k)!;
          air.set(k, { n: now.n, file: file(S, now), until: clock + (now.eta - now.start) * 1000 });
          count.flights++;
        } else if (what < 0.75) {
          const P = S.get().planner!,
            s = P.spots[g.spot];
          S.set({ pick: k });
          S.ownSpot(s[0] + rnd() * 600 - 300, s[1] + rnd() * 600 - 300);
          await ready(S);
          if (P.spots[S.current(k)?.spot ?? 0]?.[2] === "Own spot") count.own++;
        } else if (what < 0.82) S.renew(g);
        else if (what < 0.84) {
          S.retire(k);
          count.home++;
          if (S.current(k)) fail("a broken drone still has a flight planned", o, k);
        } else if (what < 0.86) S.cancel(g);
        else if (what < 0.92) {
          const known = new Set(S.get().log.op.setup.bad).add(g.spot),
            i = S.get().planner!.beside(g.spot),
            wet = S.firstDrive(g) && rnd() < 0.7;
          if (wet) S.wetSpot(g);
          else S.badSpot(g);
          if (wet) {
            count.wet++;
            if (i >= 0 && !S.get().log.streets.get(i)?.v) fail("water at a first spot is not on the map", o, k, g.spot);
          }
          await ready(S);
          const now = S.current(k);
          if (now && known.has(now.spot)) fail("sent to a spot that somebody found to be of no use", o, k, now.spot);
          count.useless++;
        }
        /* water goes to the command post by text. What is marked after the text was copied stays on the list */
        if (rnd() < 0.3 && S.unheard().length) {
          const at = S.tnow(),
            t = S.callIn();
          clock += 30000;
          const u = S.current(k);
          if (u?.state === 5) S.spotWater(u, 2);
          const later = S.unheard().filter((x) => x.t >= at).length;
          if (rnd() < 0.8) {
            off = 0;
            await on(H, (S) => S.take(t));
            off = p.off;
            S.markSent(-1, at);
            if (S.unheard().length < later) fail("water fell off the list before anybody heard of it", o, k);
          }
        }
      });
    if (rnd() < 0.25) {
      const x = here_[below(N + 1)],
        y = here_[below(N + 1)];
      if (x !== y) {
        await give(x, y, rnd() < 0.2);
        if (rnd() < 0.7) await give(y, x, rnd() < 0.2);
      }
    }
  }
  /* everybody back at the command post: only what is new, twice */
  for (let r = 0; r < 2; r++)
    for (const c of crews) {
      await give(c, H, false, true);
      await give(H, c, false, true);
    }
  const all = here_.map((p) => p.S.get().log),
    want = flat(all[0]);
  all.forEach((l, i) => {
    if (flat(l) === want) return;
    const [x, y] = [JSON.parse(want), JSON.parse(flat(l))] as unknown[][];
    fail(
      "a phone ends with another map",
      o,
      i,
      x
        .map((v, j) => {
          const a = Array.isArray(v) ? v.map((e) => JSON.stringify(e)) : [String(v)],
            w = y[j],
            b = Array.isArray(w) ? w.map((e) => JSON.stringify(e)) : [String(w)];
          return `part ${j}: ${[...a.filter((e) => !b.includes(e)).map((e) => `- ${e.slice(0, 90)}`), ...b.filter((e) => !a.includes(e)).map((e) => `+ ${e.slice(0, 90)}`)].slice(0, 8).join(" ")}`;
        })
        .join(" "),
    );
  });
  for (const k of dead) if (!all[0].op.units[k].out) fail("a lost drone is back in the plan", o, k);
  for (const g of all[0].legs.values()) {
    const f = await on(H, (S) => file(S, S.get().log.legs.get(legKey(g.unit, g.n))!));
    for (const c of crews)
      if ((await on(c, (S) => file(S, S.get().log.legs.get(legKey(g.unit, g.n))!))) !== f)
        fail("two phones make different files of one flight", o, g.unit, g.n, g.spot);
  }
}
/* a practice run stays on its phone */
{
  const [A, B] = phones;
  await on(A, async (S) => {
    S.fresh();
    await ready(S);
    S.practice(120);
  });
  const id = B.S.get().log.op.id,
    t = await on(A, (S) => S.codes(null, 900));
  await on(B, async (S) => {
    S.fresh();
    for (const x of t) await S.take(x);
    if (S.get().log.op.id === PRACTICE || S.get().log.squares.size) fail("made-up water got into a real operation", id);
  });
}
console.log(
  `${OPS} operations with 2 to 4 crews and a command post: ${count.flights} flights, ${count.marks} live marks, ${count.own} own take-off spots, ${count.useless} spots of no use (${count.wet} of them under water before the first drive), ${count.out} drones lost, ${count.home} broken or sent home, ${count.wind} changes of the wind, ${count.clocks} clocks that jumped, ${count.meddled} times the command post meddled with a crew's drone, ${count.swaps} swaps, ${count.lost} parts lost: ${bad} faults, ${((performance.now() - began) / 1000).toFixed(0)} s`,
);
process.exit(bad ? 1 : 0);
