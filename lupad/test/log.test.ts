/** Phones meet in random order, more than once, with lost and doubled messages. In the end they must all agree.  node test/log.test.ts [rounds] [seed] */
import {
  type Leg,
  type Log,
  type Op,
  Parts,
  legKey,
  mark,
  merge,
  newLog,
  opText,
  pack,
  putLeg,
  stamp,
  toText,
  unpack,
} from "../src/log.ts";
import { random } from "./random.ts";
const N = Number(process.argv[2] ?? 100000);
const next = random(Number(process.argv[3] ?? 7)),
  rnd = (n: number): number => Math.floor(next() * n);
const op: Op = {
  id: "abc42",
  t0: 1766570000000,
  rev: 0,
  setup: {
    area: "north",
    job: "flood",
    size: 100,
    wind: 3,
    from: 60,
    range: 500,
    clear: false,
    heat: false,
    only: [3, 9],
    first: [],
  },
  units: [{ name: "Drone 1", model: "m30t", mins: 25, packs: 3, base: -1 }],
};
/** dry, three depths, and "can't tell" */
const LEVELS = [0, 1, 2, 3, 7];
const marks = (m: Log["squares"]): number[][] =>
  [...m].sort((a, b) => a[0] - b[0]).map(([k, x]) => [k, x.v, x.t, x.by]);
const flat = (l: Log): string =>
  JSON.stringify([
    opText(l.op),
    marks(l.squares),
    marks(l.streets),
    [...l.legs]
      .sort((a, b) => a[0] - b[0])
      .map(([k, g]) => [k, g.unit, g.n, g.state, g.t, g.start, g.eta, g.spot, g.got, !!g.mute, g.by, g.cells]),
  ]);
const act = (l: Log, me: number): void => {
  const t = rnd(9000),
    k = rnd(5);
  if (k < 2) mark(l.squares, rnd(400), { v: LEVELS[rnd(5)], t, by: me });
  else if (k < 3) mark(l.streets, rnd(3000), { v: LEVELS[rnd(5)], t, by: me });
  else if (k < 4) {
    const n = 1 + rnd(3),
      cells = [rnd(19000)];
    for (let i = rnd(30); i > 0; i--)
      cells.push(
        Math.max(0, cells[cells.length - 1] + rnd(3) - 1 + (rnd(3) - 1) * 141 + (rnd(20) === 0 ? rnd(4000) : 0)),
      );
    const g: Leg = {
      unit: rnd(4),
      n,
      state: (1 + rnd(5)) as Leg["state"],
      t,
      start: rnd(9000),
      eta: rnd(9999),
      spot: rnd(100) - 1,
      cells,
      got: rnd(cells.length + 1),
      by: rnd(3) ? rnd(4) : 255,
      ...(rnd(4) ? {} : { mute: true }),
    };
    putLeg(l, g);
  } else if (rnd(6) === 0) {
    /* the set-up: the wind, a drone that is out or back, one more drone, an own take-off spot, which barangays */
    const o = l.op,
      s = { ...o.setup },
      u = o.units.map((x) => ({ ...x })),
      what = rnd(6);
    if (what === 0) s.wind = rnd(12);
    else if (what === 5) {
      const b = new Set(s.bad),
        i = rnd(20);
      if (!b.delete(i)) b.add(i);
      s.bad = b.size ? [...b].sort((x, y) => x - y) : undefined;
    } else if (what === 1) u[rnd(u.length)].out = !!rnd(2);
    else if (what === 2 && u.length < 12)
      u.push({ name: `Drone ${u.length + 1}`, model: "mini4", mins: 15 + rnd(9), packs: 3, hubs: 1, base: -1 });
    else if (what === 3) {
      const i = me * 6 + rnd(6),
        own = [...(s.own ?? [])];
      while (own.length <= i) own.push(null);
      own[i] = rnd(4) ? [rnd(12000), rnd(14000)] : null;
      s.own = own;
    } else s.only = [rnd(50), 50 + rnd(50)];
    l.op = stamp(o, { ...o, setup: s, units: u }, t);
  }
};
let bad = 0,
  merges = 0,
  bytes = 0,
  most = 0;
const t0 = Date.now();
for (let r = 0; merges < N; r++) {
  const phones = Array.from({ length: 2 + rnd(5) }, () => newLog(op));
  const all: Uint8Array[] = [];
  for (let s = 0; s < 30; s++) {
    const i = rnd(phones.length),
      j = rnd(phones.length);
    if (rnd(3)) act(phones[i], i);
    else {
      const m = pack(phones[i]);
      bytes += m.length;
      most = Math.max(most, m.length);
      merge(phones[j], unpack(m));
      merges++;
      if (rnd(4) === 0) {
        merge(phones[j], unpack(m));
        merges++;
      }
      if (rnd(3) === 0) all.push(m);
    }
  }
  for (const m of all) {
    merge(phones[rnd(phones.length)], unpack(m));
    merges++;
  } // old news arriving late
  const order = phones.map((_, i) => i).sort(() => rnd(3) - 1),
    end = newLog(op),
    back = newLog(op);
  for (const i of order) {
    merge(end, unpack(pack(phones[i])));
    merges++;
  }
  for (const i of order.reverse()) {
    merge(back, unpack(pack(phones[i])));
    merges++;
  }
  if (flat(end) !== flat(back)) {
    bad++;
    if (bad < 4) console.log("order mattered in round", r);
  }
  for (const p of phones) {
    merge(p, unpack(pack(end)));
    merges++;
    if (flat(p) !== flat(end)) {
      bad++;
      if (bad < 4) console.log("a phone disagrees in round", r);
    }
  }
  if (merge(end, unpack(pack(end))) !== 0) {
    bad++;
    if (bad < 4) console.log("own news counted as new", r);
  }
}
console.log(
  `${merges} merges, ${bad} disagreements, packs ${(bytes / merges).toFixed(0)} bytes on average, ${most} at most, ${((Date.now() - t0) / 1000).toFixed(0)} s`,
);
/* text parts: any order, damage must be caught */
let caught = 0,
  passed = 0;
const tries = 3000;
for (let r = 0; r < tries; r++) {
  const l = newLog(op);
  for (let i = 0; i < 25; i++) act(l, 1);
  const m = pack(l),
    parts = toText(m, 40 + rnd(300)).sort(() => rnd(3) - 1),
    p = new Parts();
  /* older versions of Telegram remove two underscores as formatting, and other chats do the like */
  if (parts.some((x) => !/^LPD[0-9A-Za-z+/.]+$/.test(x))) throw new Error("a chat app could change this code");
  let got: Log | null = null;
  for (const x of parts) {
    const a = p.add("noise " + x + " noise");
    if (a.news.length) {
      got = newLog(a.news[0].op!);
      merge(got, a.news[0]);
    }
  }
  if (!got || flat(got) !== flat(l)) {
    bad++;
    console.log("text parts failed");
    break;
  }
  const d = m.slice();
  d[2 + rnd(d.length - 2)] ^= 1 << rnd(8);
  try {
    unpack(d);
    passed++;
  } catch {
    caught++;
  }
}
console.log(
  `${tries} text codes read back in any order. Of ${tries} damaged codes ${caught} were refused, ${passed} got through.`,
);
/* A phone that missed a part of one message must still read the next ones, and the first one once the part comes again.
 * It may read a message early, when the missing part is the same as one of another message. What it reads must be what was sent. */
const before = bad;
for (let phone = 0; phone < 100; phone++) {
  const p = new Parts(),
    sent: string[] = [],
    read = new Set<number>(),
    whole = new Set<number>(),
    late: string[] = [],
    give = (x: string): void => {
      try {
        for (const n of p.add(x).news) {
          const r = [...n.squares.keys()].find((k) => k >= 900000)! - 900000;
          if (flat({ ...newLog(op), ...n, op: n.op ?? op }) !== sent[r]) {
            bad++;
            console.log("FAIL a message came out wrong", phone, r);
          }
          read.add(r);
        }
      } catch {
        /* then it is missing in the list */
      }
    };
  for (let r = 0; r < 30; r++) {
    const l = newLog(op);
    mark(l.squares, 900000 + r, { v: 1, t: phone, by: 1 }); // no two messages are the same
    for (let i = 0; i < 4; i++) act(l, 1);
    sent.push(flat(l));
    const parts = toText(pack(l), 100).sort(() => next() - 0.5),
      gone = rnd(3) ? -1 : rnd(parts.length);
    if (gone >= 0) late.push(parts[gone]);
    else whole.add(r);
    parts.forEach((x, i) => i !== gone && give(x));
  }
  const lost = [...whole].filter((r) => !read.has(r)).length;
  late.forEach(give);
  if (lost || read.size !== 30) {
    bad++;
    console.log("FAIL a lost part spoils another message", phone, lost, read.size);
    break;
  }
}
if (bad === before)
  console.log("3000 messages, a part of every third one lost at first and sent again: all read, none wrong");
/* a whole chat pasted at once: every message in it counts, and the one that is not complete is named */
{
  const p = new Parts(),
    chat = [3, 4, 5].flatMap((k) => {
      const l = newLog(op);
      for (let i = 0; i < 9; i++) mark(l.squares, 900 + 10 * k + i, { v: 1, t: k, by: 1 });
      return toText(pack(l), 90);
    }),
    a = p.add(chat.slice(0, -1).join("\nok, thanks\n")),
    b = p.add(chat.at(-1)!);
  if (a.news.length !== 2 || a.have !== a.of - 1 || b.news.length !== 1 || b.of) {
    bad++;
    console.log("FAIL a chat with three messages", a.news.length, a.have, a.of, b.news.length);
  }
}
/* two phones change different things at the same moment: both count */
{
  const want = (what: string, yes: boolean): void => {
    if (!yes) {
      bad++;
      console.log("FAIL", what);
    }
  };
  const A = newLog({ ...op, units: [op.units[0], { ...op.units[0], name: "Drone 2" }] }),
    B = newLog(A.op),
    C = newLog(A.op),
    own = (n: number, p: [number, number]): ([number, number] | null)[] => [...Array(n).fill(null), p];
  A.op = stamp(A.op, { ...A.op, setup: { ...A.op.setup, wind: 6 } }, 100);
  B.op = stamp(B.op, { ...B.op, units: [{ ...B.op.units[0], out: true }, B.op.units[1]] }, 100);
  B.op = stamp(B.op, { ...B.op, setup: { ...B.op.setup, own: own(6, [1000, 2000]) } }, 101);
  C.op = stamp(C.op, { ...C.op, setup: { ...C.op.setup, own: own(12, [3000, 4000]) } }, 100);
  /* one flight, three opinions: its crew has it in the air, the command post plans it afresh later on, and a third phone guesses that it landed */
  const leg: Leg = { unit: 1, n: 1, state: 1, t: 50, start: 90, eta: 900, spot: 7, cells: [5, 6, 7], got: 0, by: 255 };
  for (const x of [A, B, C]) putLeg(x, leg);
  putLeg(B, { ...leg, state: 5, t: 110, by: 1 });
  putLeg(A, { ...leg, state: 3, t: 400, by: 255 });
  putLeg(A, { ...leg, n: 2, t: 401, cells: [8, 9] });
  putLeg(C, { ...leg, n: 2, t: 200, cells: [1, 2, 3], by: 1 });
  for (const [x, y] of [
    [A, B],
    [B, C],
    [C, A],
    [A, B],
    [B, C],
  ])
    merge(y, unpack(pack(x)));
  for (const x of [A, B, C]) {
    want("the wind stays", x.op.setup.wind === 6);
    want("the lost drone stays out", !!x.op.units[0].out && !x.op.units[1].out);
    want("both own spots stay", `${x.op.setup.own?.[6]};${x.op.setup.own?.[12]}` === "1000,2000;3000,4000");
    want("the flight stays in the air", x.legs.get(legKey(1, 1))?.state === 5);
    want("the crew's own plan stays", `${x.legs.get(legKey(1, 2))?.cells}` === "1,2,3");
  }
  /* news passes from one phone to the next, also news that is older than the last talk */
  const D = newLog(op),
    E = newLog(op),
    F = newLog(op);
  mark(D.squares, 77, { v: 2, t: 100, by: 0 });
  merge(E, unpack(pack(D)), 500);
  merge(F, unpack(pack(E, 300, false)));
  want("old news is passed on", F.squares.get(77)?.v === 2);
  /* a long operation: more flights and changed plans than fit into one byte */
  const G = newLog(op);
  for (const n of [1, 255, 256, 257, 900]) putLeg(G, { ...leg, n, cells: [n, n + 1] });
  const all = unpack(pack(G, 0, true, 4321));
  want(
    "many flights of one drone stay apart",
    [...all.legs.values()].map((g) => `${g.n}:${g.cells[0]}`).join() === "1:1,255:255,256:256,257:257,900:900",
  );
  want("a pack says when it was made", all.made === 4321 && unpack(pack(G, 0, true, 0)).made === 0);
  want("what a phone stores for itself does not", unpack(pack(G)).made === undefined);
}
/* how big is a real flight? */
const l = newLog(op),
  cells = Array.from({ length: 108 }, (_, i) => 5000 + (i % 27) + 141 * Math.floor(i / 27));
/* times count from 26 hours before the operation, see HEAD in store.ts */
const H = 93600;
putLeg(l, { unit: 0, n: 1, state: 2, t: H + 1700, start: H + 100, eta: H + 1600, spot: 40, cells, got: 108, by: 0 });
const one = pack(l, 1, false);
cells.forEach((c, i) => mark(l.squares, c, { v: i % 5 === 0 ? 2 : 0, t: H + 2400, by: 0 }));
console.log(
  `one flight of 108 photos: ${one.length} bytes to claim it, ${pack(l, 1, false).length} bytes with every square marked, ${pack(l).length} with the whole set-up, ${toText(pack(l, 1, false), 200).length} radio messages of 200 characters`,
);
process.exit(bad ? 1 : 0);
