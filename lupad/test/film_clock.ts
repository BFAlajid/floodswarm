/** Does the film viewer land on the right street? Uses flights that the ArduPilot simulator flew: their real clock, not the planned one.   node test/film_clock.ts <flights> <results> */
import { existsSync, readFileSync } from "node:fs";
import { type Reel, byPlan, correct, moment, part, readSrt, squareAt } from "../src/film.ts";
import { type Flight, clockOfPath } from "../src/flight.ts";
import { model } from "../src/drones.ts";
const [dir, res] = process.argv.slice(2),
  flights = JSON.parse(readFileSync(`${dir}/flights.json`, "utf8")),
  z = (n: number, l = 2): string => String(n).padStart(l, "0"),
  K = 110574;
const err: Record<string, number[]> = {
  "planned second only": [],
  "film length": [],
  "film length and two corrections": [],
  "crew presses record itself": [],
  "positions in the .SRT file": [],
};
let n = 0,
  bad = 0;
const live: Record<string, number[]> = {
  "no correction": [],
  "one correction after five minutes": [],
  "one correction every five minutes": [],
};
const lonLat = (x: number, y: number, spot: { x: number; y: number; lon: number; lat: number }): [number, number] => [
  spot.lon + (x - spot.x) / (111320 * Math.cos((spot.lat * Math.PI) / 180)),
  spot.lat + (y - spot.y) / K,
];
/** The clock of today for a flight that was exported earlier: its bends, with the squares put back in between. */
function retime(f: {
  points: { x: number; y: number; up: number }[];
  squares: [number, number][];
  model: string;
  speed: number;
}): { times: number[]; span: [number, number] } {
  const P = f.points,
    w: number[] = [],
    keep: number[] = [],
    at: number[] = [];
  let q = 0;
  const put = (x: number, y: number, z: number, k: number): void => {
    w.push(x, y, z, 0);
    keep.push(k);
  };
  for (let i = 0; i < P.length; i++) {
    put(P[i].x, P[i].y, P[i].up, 1);
    while (q < f.squares.length && Math.hypot(f.squares[q][0] - P[i].x, f.squares[q][1] - P[i].y) < 3)
      at[q++] = keep.length - 1;
    if (i === P.length - 1) break;
    const dx = P[i + 1].x - P[i].x,
      dy = P[i + 1].y - P[i].y,
      l = Math.hypot(dx, dy) || 1;
    for (; q < f.squares.length; q++) {
      const x = f.squares[q][0] - P[i].x,
        y = f.squares[q][1] - P[i].y,
        u = (x * dx + y * dy) / l;
      if (Math.abs(x * dy - y * dx) / l > 4.5 || u < 0 || u > l - 3) break;
      put(f.squares[q][0], f.squares[q][1], P[i].up + ((P[i + 1].up - P[i].up) * u) / l, 0);
      at[q] = keep.length - 1;
    }
  }
  if (q < f.squares.length) throw new Error(`square ${q} is not on the route`);
  const m = model(f.model),
    t = clockOfPath(w, keep.length, keep, f.speed, m.up, m.down, 0);
  return { times: at.map((i) => t[i]), span: [t[0], t[t.length - 1]] };
}
for (const f of flights) {
  if (!f.film || !existsSync(`${res}/${f.name}.json`)) continue;
  const r = JSON.parse(readFileSync(`${res}/${f.name}.json`, "utf8"));
  if (!r.ok) continue;
  n++;
  Object.assign(f, retime(f));
  const tr: number[][] = r.track,
    first = f.points[0],
    last = f.points[f.points.length - 1],
    d = (p: number[], q: { lon: number; lat: number }): number =>
      Math.hypot((p[2] - q.lon) * 111320 * Math.cos((q.lat * Math.PI) / 180), (p[1] - q.lat) * K);
  const a = tr.find((p) => p[3] > first.up - 3)![0],
    b = tr.find((p) => p[0] > f.secs * 0.5 && d(p, last) < 8)![0],
    end = tr[tr.length - 1][0],
    F = (app: string): Flight => ({ ...f, model: { ...model(f.model), app } }) as unknown as Flight;
  const real = f.squares.map(([x, y]: [number, number], i: number) => {
    const [lon, lat] = lonLat(x, y, f.spot);
    let m = Infinity,
      t = 0;
    for (const p of tr)
      if (p[0] >= a && p[0] <= b) {
        const e = d(p, { lon, lat }) + Math.abs(p[0] - f.times[i]) / 60;
        if (e < m) {
          m = e;
          t = p[0];
        }
      }
    return [t, lon, lat];
  });
  /* a route can cross a square twice, and then the film may show it on either pass: seconds from t to the nearest moment over the square */
  const off = f.squares.map(([x, y]: [number, number]) => {
    const [lon, lat] = lonLat(x, y, f.spot),
      inside = tr.filter((p) => p[0] >= a && p[0] <= b).map((p) => [p[0], d(p, { lon, lat })]),
      least = Math.min(...inside.map((p) => p[1])),
      over = inside.filter((p) => p[1] < least + 5).map((p) => p[0]);
    return (t: number): number => Math.min(...over.map((s) => Math.abs(s - t)));
  });
  real.forEach(([t]: number[], i: number) => {
    /* the phone during the flight: how many squares off is "under the drone now"? */
    const wrong = (p: number): number => Math.abs(squareAt(f.times, p) - i),
      own = (s: number): number => {
        let e = 1;
        for (let u = 300; u <= s; u += 300) {
          const k = real.findIndex((q: number[]) => q[0] >= u);
          if (k > 0) e = f.times[k] / real[k][0];
        }
        return e;
      };
    live["no correction"].push(wrong(t));
    live["one correction after five minutes"].push(wrong(t * (t < 300 ? 1 : own(300))));
    live["one correction every five minutes"].push(wrong(t * own(t)));
  });
  const auto: Reel = {
      files: [
        { name: "a", url: "", secs: (b - a) * 0.55 },
        { name: "b", url: "", secs: (b - a) * 0.45 },
      ],
      track: [],
      fix: [],
    },
    hand: Reel = { files: [{ name: "a", url: "", secs: end + 9 }], track: [], fix: [] }; // recording runs from 3 s before take-off to 6 s after landing
  let two = auto;
  for (const i of [Math.floor(real.length * 0.3), Math.floor(real.length * 0.8)])
    two = correct(two, f.times[i], real[i][0] - a);
  const srt = tr
    .filter((p) => p[0] >= a && p[0] <= b)
    .map((p, i) => {
      const s = p[0] - a,
        w = (x: number): string =>
          `${z(Math.floor(x / 3600))}:${z(Math.floor(x / 60) % 60)}:${z(Math.floor(x) % 60)},${z(Math.floor((x % 1) * 1000), 3)}`;
      return (
        `${i + 1}\n${w(s)} --> ${w(s + 0.25)}\n` +
        (n % 3 === 0
          ? `<font size="28">SrtCnt : ${i + 1}, DiffTime : 250ms\n[iso : 110] [shutter : 1/1000.0] [latitude: ${p[1].toFixed(6)}] [longitude: ${p[2].toFixed(6)}] [rel_alt: ${p[3].toFixed(3)} abs_alt: 80.1] </font>`
          : n % 3 === 1
            ? `[iso : 100] [latitude : ${p[1].toFixed(6)}] [longtitude : ${p[2].toFixed(6)}] [altitude: 100.0]`
            : `GPS(${p[2].toFixed(4)},${p[1].toFixed(4)},18) BAROMETER:95.0M`)
      );
    })
    .join("\n\n");
  const sub: Reel = { ...auto, track: readSrt(srt) };
  if (sub.track.length < (b - a) * 0.8) bad++;
  real.forEach(([, lon, lat]: number[], i: number) => {
    err["planned second only"].push(off[i](f.times[i] - f.span[0] + a));
    err["film length"].push(off[i](moment(F("pilot2"), auto, i, lon, lat) + a));
    err["film length and two corrections"].push(off[i](byPlan(F("pilot2"), two, f.times[i]) + a));
    err["crew presses record itself"].push(off[i](moment(F("fly"), hand, i, lon, lat) - 3));
    const m = moment(F("pilot2"), sub, i, lon, lat);
    err["positions in the .SRT file"].push(off[i](m + a));
    const p = part(auto, m);
    if (Math.abs(p.at + (p.file ? auto.files[0].secs : 0) - m) > 0.01 || p.at > auto.files[p.file].secs + 1) bad++;
  });
}
console.log(`${n} flights, ${err["film length"].length} squares. A drone needs about 10 s to cross a square.`);
for (const [k, v] of Object.entries(err)) {
  v.sort((x, y) => x - y);
  console.log(
    `${k.padEnd(34)} off by ${v[v.length >> 1].toFixed(1)} s in the middle, ${v[Math.floor(v.length * 0.95)].toFixed(1)} s for 95 of 100, ${v[v.length - 1].toFixed(1)} s at worst`,
  );
}
console.log("On the phone while the drone flies, squares off:");
for (const [k, v] of Object.entries(live)) {
  v.sort((x, y) => x - y);
  console.log(
    `${k.padEnd(38)} right or next door ${((100 * v.filter((x) => x <= 1).length) / v.length).toFixed(0)}%, ${v[Math.floor(v.length * 0.95)]} for 95 of 100, ${v[v.length - 1]} at worst`,
  );
}
if (bad || err["positions in the .SRT file"][Math.floor(n && err["film length"].length * 0.99)] > 2) {
  console.log("FAILED", bad);
  process.exit(1);
}
