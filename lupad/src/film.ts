/** Which second of a film shows a square. Even a good clock drifts, and a real drone is quicker or slower than the simulated one: judging by the planned second alone can put water on the
 *  wrong street. Three things put it right, best first: the positions the drone wrote down, the length of the film, and what the crew corrects. */
import type { Flight } from "./flight.ts";

export interface Reel {
  /** a long film comes in several files, in this order */
  files: { name: string; url: string; secs: number }[];
  /** second of the film, longitude, latitude */
  track: [number, number, number][];
  /** corrections: planned second, and the second of the film that it turned out to be */
  fix: [number, number][];
}

/** DJI writes an .SRT file next to the film when video subtitles are on, with the drone's position in every block. The spelling differs by model:
 *  [latitude: 10.24] [longitude: 123.83], [longtitude: 123.83], GPS(123.83,10.24,18). One position a second is kept. */
export function readSrt(text: string, from = 0): [number, number, number][] {
  const out: [number, number, number][] = [];
  for (const b of text.split(/\r?\n[ \t]*\r?\n/)) {
    const t = /(\d+):(\d+):(\d+)[,.](\d+)\s*-->/.exec(b);
    if (!t) continue;
    const la = /\blat\w*\s*[:=]?\s*(-?\d+\.\d+)/i.exec(b),
      lo = /\blon\w*\s*[:=]?\s*(-?\d+\.\d+)/i.exec(b),
      g = /GPS\s*\(\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)/i.exec(b);
    let y = la ? +la[1] : NaN,
      x = lo ? +lo[1] : NaN;
    if (g && !(la && lo)) {
      x = +g[1];
      y = +g[2];
      if (Math.abs(x) < Math.abs(y)) [x, y] = [y, x];
    } // in the Philippines the longitude is always the larger number
    if (!(Math.abs(x) > 1 && Math.abs(y) > 1)) continue; // no fix yet
    const s = from + +t[1] * 3600 + +t[2] * 60 + +t[3] + +t[4] / 10 ** t[4].length;
    if (!out.length || s - out[out.length - 1][0] >= 0.95) out.push([s, x, y]);
  }
  return out;
}

/** The second at which the drone passes over square i, going by plan and film length. Pilot 2 starts the film at the first point of the route and stops it at the last.
 *  With the other apps the crew presses record before take-off and stops after landing. */
export function byPlan(f: Flight, r: Reel, T: number): number {
  const film = r.files.reduce((n, x) => n + x.secs, 0),
    auto = f.model.app === "pilot2",
    a = auto ? f.span[0] : 0,
    b = auto ? f.span[1] : f.span[1] + 30 + f.points[f.points.length - 1].up / f.model.down;
  const share = film / (b - a),
    slow = share > 0.7 && share < 1.4 ? share : 1,
    s = (T - a) * slow,
    k = [...r.fix].sort((x, y) => x[0] - y[0]);
  if (!k.length) return s;
  const off = ([t, w]: [number, number]): number => w - (t - a) * slow,
    i = k.findIndex((x) => x[0] >= T); // between two corrections the shift changes evenly
  if (i === 0) return s + off(k[0]);
  if (i < 0) return s + off(k[k.length - 1]);
  const u = (T - k[i - 1][0]) / (k[i][0] - k[i - 1][0]);
  return s + off(k[i - 1]) * (1 - u) + off(k[i]) * u;
}
export function moment(f: Flight, r: Reel, i: number, lon: number, lat: number): number {
  const guess = byPlan(f, r, f.times[i] ?? 0);
  if (r.track.length < 10) return Math.max(0, guess);
  const kx = 111320 * Math.cos((lat * Math.PI) / 180);
  let best = guess,
    d = Infinity;
  for (const [s, x, y] of r.track) {
    const e = Math.hypot((x - lon) * kx, (y - lat) * 110574) + Math.abs(s - guess) / 60;
    if (e < d) {
      d = e;
      best = s;
    }
  } // the nearest pass. Of two equal ones, the one closer to the plan
  return d < 80 ? best : Math.max(0, guess);
}
/** The file that holds a second of the film, and the second inside it. */
export function part(r: Reel, s: number): { file: number; at: number } {
  let i = 0;
  while (i < r.files.length - 1 && r.files[i].secs > 0 && s >= r.files[i].secs) s -= r.files[i++].secs;
  return { file: i, at: Math.max(0, s) };
}
/** Put a correction in: at planned second T the film shows the square at second s. */
export const correct = (r: Reel, T: number, s: number): Reel => ({
  ...r,
  fix: [...r.fix.filter((x) => Math.abs(x[0] - T) > 20), [T, s]],
});
/** The square under the drone at a second of the film, from the moments of all squares in flight order. */
export function squareAt(m: number[], s: number): number {
  let i = 0;
  while (i < m.length - 1 && (m[i] + m[i + 1]) / 2 < s) i++;
  return i;
}
